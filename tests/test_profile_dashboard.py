import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
from scripts import profile_dashboard as dashboard
from scripts import public_activity as activity

FIXTURE = ROOT / "tests" / "fixtures" / "public-profile.json"
TOTALS = {"commits_12m": 495, "prs": 11, "issues": 1, "reviews": 0, "stars": 0, "followers": 0}
DAY = date(2026, 12, 7)
PUBLIC = {"id": "public", "isPrivate": False, "visibility": "PUBLIC"}
PRIVATE = {"id": "hidden", "isPrivate": True, "visibility": "PRIVATE"}


def page(nodes, after=None):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": bool(after), "endCursor": after}}


def outputs(folder):
    return {f.name: f.read_bytes() for f in folder.iterdir()}


class DashboardTests(unittest.TestCase):
    def test_percentile(self):
        self.assertEqual(dashboard.rank(dict.fromkeys(TOTALS, 0)), (100, "C"))
        medians = {k: m for k, (_, m) in dashboard.METRICS.items()}
        self.assertEqual(dashboard.rank(medians), (50, "B+"))
        percentile, grade = dashboard.rank(TOTALS)
        self.assertAlmostEqual(percentile, 83.79442497)
        self.assertEqual(grade, "C+")

    def test_minimum_increments_and_unreachable_levers(self):
        goal = dashboard.next_goal(TOTALS)
        assert goal is not None
        level, threshold, progress, options = goal
        self.assertEqual((level, threshold, options), ("B-", 75, [(18, "stars"), (39, "prs")]))
        self.assertTrue(0 < progress < 1)
        cases = [TOTALS, dict.fromkeys(TOTALS, 0), {**TOTALS, "reviews": 2, "stars": 15}]
        for totals in cases:
            goal = dashboard.next_goal(totals)
            assert goal is not None
            _, threshold, _, options = goal
            for n, key in options:
                self.assertLessEqual(dashboard.rank({**totals, key: totals[key] + n})[0], threshold)
                self.assertGreater(dashboard.rank({**totals, key: totals[key] + n - 1})[0], threshold)
        self.assertIsNone(dashboard.next_goal(dict.fromkeys(TOTALS, 10**6)))

    def test_streaks(self):
        daily = {DAY - n * activity.DAY: 1 for n in (1, 2, 5, 6, 7)}
        self.assertEqual(dashboard.streaks(daily, DAY), (2, 3))
        self.assertEqual(dashboard.streaks(daily, DAY + activity.DAY), (0, 3))
        self.assertEqual(dashboard.streaks({}, DAY), (0, 0))
        daily[DAY] = 4
        self.assertEqual(dashboard.streaks(daily, DAY), (3, 3))

    def test_warsaw_clock_transitions_and_rolling_window(self):
        repo = {**PUBLIC, "timestamps": [
            "2026-03-29T00:30:00Z", "2026-03-29T01:30:00Z",  # 01:30 and 03:30
            "2026-10-25T00:30:00Z", "2026-10-25T01:30:00Z",  # 02:30 twice
            "2025-12-07T23:59:59Z", "2026-12-08T00:00:00Z",
        ], "events": [["2025-12-07", "commits", 4], ["2025-12-08", "commits", 2],
                      ["2024-01-01", "prs", 1], ["2026-12-08", "issues", 5]]}
        _, totals, daily, _, hours = dashboard.summarize({
            "date": DAY.isoformat(), "repositories": [repo], "followers": 0,
        })
        self.assertEqual((sum(hours), hours[1:4]), (4, [1, 2, 1]))
        self.assertEqual((totals["commits_12m"], totals["prs"], totals["issues"]), (2, 1, 0))
        self.assertEqual(dict(daily), {date(2025, 12, 8): 2})
        self.assertEqual(activity.year_start(date(2024, 2, 29)), date(2023, 3, 1))

    def test_history_replacement_and_first_observation(self):
        history = dashboard.update_history([], DAY, TOTALS)
        self.assertEqual(dashboard.update_history(history, DAY, TOTALS), history)
        later = dashboard.update_history(history, DAY + activity.DAY, TOTALS)
        updated = dashboard.update_history(later, DAY + activity.DAY, {**TOTALS, "stars": 5})
        self.assertEqual([r["stars"] for r in updated], [0, 5])
        with self.assertRaises(ValueError):
            dashboard.update_history(later, DAY, TOTALS)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            data = {"date": DAY.isoformat(), "repositories": [], "followers": 0}
            dashboard.generate(data, folder)
            self.assertNotIn(" since ", (folder / "stats.svg").read_text())
            data["date"] = (DAY + activity.DAY).isoformat()
            dashboard.generate(data, folder)
            self.assertEqual(len(json.loads((folder / "history.json").read_text())), 2)
            self.assertIn(" since ", (folder / "stats.svg").read_text())
            (folder / "history.json").write_text("broken")
            with self.assertRaises(ValueError):
                dashboard.generate(data, folder)
            self.assertEqual((folder / "history.json").read_text(), "broken")

    def test_private_repo_does_not_change_any_output(self):
        data = json.loads(FIXTURE.read_text())
        self.assertEqual(dashboard.summarize(data)[1], TOTALS)
        private_repo = {**PRIVATE, "name": "secret-repository-fixture", "owned": True,
                        "stars": 25000, "fork": False, "timestamps": ["2026-12-01T22:00:00Z"],
                        "events": [["2026-12-01", key, 1000] for key in ("commits", "prs", "reviews", "issues")]}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            dashboard.generate(data, folder)
            original = outputs(folder)
            data["repositories"].extend([private_repo, {**private_repo, "visibility": "INTERNAL", "isPrivate": False}])
            dashboard.generate(data, folder)
            self.assertEqual(outputs(folder), original)
            self.assertFalse(any(b"secret-repository-fixture" in v for v in original.values()))

    def test_offline_cli_and_readme_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, "-B", str(ROOT / "scripts/profile_dashboard.py"),
                            "--fixture", str(FIXTURE), "--out", tmp], check=True, env={})
            folder = Path(tmp)
            expected = json.loads((folder / "history.json").read_text())[-1]
            self.assertEqual(expected["grade"], "C+")
            self.assertEqual(expected["commits_12m"], 495)
            self.assertIn(">83.8%<", (folder / "stats.svg").read_text())
            self.assertEqual({f.name for f in folder.glob("*.svg")}, {"stats.svg", "stats-dark.svg"})
            for svg in folder.glob("*.svg"):
                self.assertEqual(ET.parse(svg).getroot().get("role"), "img")
                self.assertIn("/output/" + svg.name, (ROOT / "README.md").read_text())


class CollectionTests(unittest.TestCase):
    def test_paginated_api_with_mixed_visibility(self):
        dates = ["2026-12-01T12:00:00Z", "2026-12-02T13:00:00Z"]
        private_queries = []

        def query(document, variables):
            cursor = variables.get("after")
            if "followers {" in document:
                return {"user": {"id": "me", "createdAt": dates[0], "followers": {"totalCount": 4}}}
            for field in ("issues", "pullRequests", "repositories"):
                if f"{field}(first" in document:
                    if field == "repositories":
                        nodes = [{**repo, "createdAt": dates[0], "pushedAt": dates[1], "isFork": fork, "stargazerCount": n}
                                 for repo, fork, n in [(PUBLIC, False, 8), (PRIVATE, False, 300),
                                                       ({**PUBLIC, "id": "fork"}, True, 900)]]
                        return {"user": {field: page(nodes)}}
                    node = {"repository": PUBLIC if cursor else PRIVATE, "createdAt": dates[0]}
                    return {"user": {field: page([node], None if cursor else "next")}}
            if "contributionsCollection" in document:
                groups = {}
                for kind in ("reviews", "commits"):
                    groups[kind] = [{"repository": repo, "contributions": page([
                        {"occurredAt": dates[0], **({"commitCount": 5} if kind == "commits" else {})}
                    ])} for repo in (PUBLIC, PRIVATE)]
                return {"user": {"contributionsCollection": groups}}
            if variables["repo"] not in (PUBLIC["id"], "fork"):
                private_queries.append(variables["repo"])
            self.assertEqual(variables["author"], "me")
            history = page([{"oid": f"shared-{cursor}", "authoredDate": dates[int(bool(cursor))]}],
                           None if cursor else "next")
            commit = {"oid": "sha", "history": history}
            if cursor:
                self.assertEqual(variables["tip"], "sha")
            return {"node": {**PUBLIC, **({"object": commit} if cursor else {"defaultBranchRef": {"target": commit}})}}

        data = activity.collect(query, "me", datetime(2026, 12, 7, tzinfo=timezone.utc))
        _, totals, _, _, hours = dashboard.summarize(data)
        self.assertEqual(totals, {"commits_12m": 5, "prs": 1, "issues": 1, "reviews": 1, "stars": 8, "followers": 4})
        self.assertEqual(sum(hours), 2)
        self.assertEqual(private_queries, [])

    def test_saturated_contribution_window_is_split(self):
        def query(document, variables):
            day = variables["from"][:10]
            saturated = day != variables["to"][:10]
            nodes = page([{"occurredAt": day}])
            nodes["pageInfo"]["hasNextPage"] = saturated
            return {"user": {"contributionsCollection": {"reviews": [{"repository": PUBLIC, "contributions": nodes}]}}}
        groups = list(activity.contributions(query, "me", DAY - activity.DAY, DAY, False))
        self.assertEqual([g[2] for g in groups], ["2026-12-06", "2026-12-07"])

    def test_api_errors_hide_repository_names(self):
        from io import BytesIO
        error = BytesIO(b'{"errors":[{"message":"secret-repository-fixture"}]}')
        with patch("urllib.request.urlopen", return_value=error):
            with self.assertRaises(RuntimeError) as caught:
                activity.api("test")("query {}", {})
        self.assertNotIn("secret", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
