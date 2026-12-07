"""Gather public activity without using viewer-dependent contribution totals."""

import json
import urllib.request
from calendar import monthrange
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

WARSAW = ZoneInfo("Europe/Warsaw")
DAY = timedelta(days=1)
PAGE = "pageInfo { hasNextPage endCursor }"
VISIBILITY = "id isPrivate visibility"


def public(repo):
    return repo["isPrivate"] is False and repo["visibility"] == "PUBLIC"


def instant(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def year_start(end):
    # Include the anniversary only once, also when the end falls on leap day.
    return end.replace(year=end.year - 1, day=min(end.day, monthrange(end.year - 1, end.month)[1])) + DAY


def api(token):
    def query(document, variables):
        body = json.dumps({"query": document, "variables": variables}).encode()
        request = urllib.request.Request("https://api.github.com/graphql", body, {
            "Authorization": f"Bearer {token}", "Content-Type": "application/json",
        })
        with urllib.request.urlopen(request, timeout=60) as response:
            answer = json.load(response)
        if answer.get("errors"):
            # GraphQL messages can include viewer-visible private repository names.
            raise RuntimeError("GitHub rejected the public activity query")
        return answer["data"]
    return query


def pages(fetch):
    cursor = None
    while True:
        connection = fetch(cursor)
        yield from connection["nodes"]
        info = connection["pageInfo"]
        if not info["hasNextPage"]:
            return
        if not info["endCursor"] or info["endCursor"] == cursor:
            raise ValueError("Invalid pagination cursor")
        cursor = info["endCursor"]


def contributions(query, login, start, end, include_commits):
    fields = {"reviews": "pullRequestReviewContributionsByRepository"}
    if include_commits:
        fields["commits"] = "commitContributionsByRepository"
    parts = []
    for key, field in fields.items():
        extra = "commitCount" if key == "commits" else ""
        parts.append(f"""{key}: {field}(maxRepositories: 100) {{
            repository {{ {VISIBILITY} }}
            contributions(first: 100) {{ nodes {{ occurredAt {extra} }} pageInfo {{ hasNextPage }} }}
        }}""")
    document = """
        query($login: String!, $from: DateTime!, $to: DateTime!) {
          user(login: $login) { contributionsCollection(from: $from, to: $to) {
    """ + " ".join(parts) + "} } }"
    variables = {"login": login, "from": start.isoformat() + "T00:00:00Z",
                 "to": end.isoformat() + "T23:59:59Z"}
    groups = query(document, variables)["user"]["contributionsCollection"]
    # These repository lists have no cursor. Split full windows instead of truncating.
    if any(len(items) >= 100 or any(public(g["repository"]) and
           g["contributions"]["pageInfo"]["hasNextPage"] for g in items) for items in groups.values()):
        if start == end:
            raise RuntimeError("A daily contribution window exceeds GitHub's page limit")
        middle = start + (end - start) // 2
        yield from contributions(query, login, start, middle, include_commits)
        yield from contributions(query, login, middle + DAY, end, include_commits)
        return
    for key, items in groups.items():
        for group in items:
            repo = group["repository"]
            if public(repo):
                for item in group["contributions"]["nodes"]:
                    yield repo, key, item["occurredAt"][:10], item.get("commitCount", 1)


def authored_commits(query, repo_id, author, since, until):
    # Pin later pages to the original tip even if the default branch advances.
    tip = None
    def fetch(cursor):
        nonlocal tip
        history = f"""... on Commit {{ oid history(first: 100, after: $after, author: {{id: $author}},
          since: $since, until: $until) {{ nodes {{ oid authoredDate }} {PAGE} }} }}"""
        target = ("defaultBranchRef { target { " + history + " } }" if tip is None else
                  "object(oid: $tip) { " + history + " }")
        variables = {"repo": repo_id, "author": author, "since": since, "until": until, "after": cursor}
        tip_arg = ""
        if tip is not None:
            variables["tip"] = tip
            tip_arg = ", $tip: GitObjectID!"
        document = f"""query($repo: ID!, $author: ID!, $since: GitTimestamp!, $until: GitTimestamp!,
          $after: String {tip_arg}) {{ node(id: $repo) {{ ... on Repository {{ {VISIBILITY} {target} }} }} }}"""
        repo = query(document, variables)["node"]
        if repo is None or not public(repo):
            raise RuntimeError("Repository visibility changed during collection")
        if tip is None and not repo["defaultBranchRef"]:
            return {"nodes": [], "pageInfo": {"hasNextPage": False}}
        commit = repo["defaultBranchRef"]["target"] if tip is None else repo["object"]
        tip = commit["oid"]
        return commit["history"]
    return pages(fetch)


def collect(query, login, now):
    today = now.date()
    start = year_start(today)
    user = query("""query($login: String!) { user(login: $login) {
        id createdAt followers { totalCount }
    } }""", {"login": login})["user"]
    repositories = {}
    commit_repos = set()

    def entry(repo):
        return repositories.setdefault(repo["id"], {
            "isPrivate": False, "visibility": "PUBLIC", "events": [], "timestamps": [],
        })

    connections = {
        "repositories": ("privacy: PUBLIC, ownerAffiliations: [OWNER]", f"{VISIBILITY} isFork stargazerCount pushedAt"),
        "pullRequests": ("", "repository { " + VISIBILITY + " }"),
        "issues": ("", "repository { " + VISIBILITY + " }"),
    }
    for field, (filters, selection) in connections.items():
        document = f"""query($login: String!, $after: String) {{ user(login: $login) {{
          {field}(first: 100, after: $after {filters}) {{ nodes {{ createdAt {selection} }} {PAGE} }}
        }} }}"""
        for node in pages(lambda cursor: query(document, {"login": login, "after": cursor})["user"][field]):
            repo = node if field == "repositories" else node["repository"]
            if not public(repo):
                continue
            record = entry(repo)
            if field == "repositories":
                record["owned"] = True
                record["fork"] = repo["isFork"]
                record["stars"] = repo["stargazerCount"]
                if repo["pushedAt"] and repo["pushedAt"][:10] >= start.isoformat():
                    commit_repos.add(repo["id"])
            kind = {"repositories": "repos", "pullRequests": "prs", "issues": "issues"}[field]
            record["events"].append([node["createdAt"][:10], kind, 1])

    # Reviews are lifetime contributions, while commits use the rolling year.
    window = date.fromisoformat(user["createdAt"][:10])
    while window <= today:
        if window < start:
            end = min(window + 364 * DAY, start - DAY)
        else:
            end = min(window.replace(day=monthrange(window.year, window.month)[1]), today)
        for repo, kind, day, count in contributions(query, login, window, end, window >= start):
            if kind == "commits":
                if day < start.isoformat():
                    continue
                commit_repos.add(repo["id"])
            entry(repo)["events"].append([day, kind, count])
        window = end + DAY
    since = datetime.combine(start, time.min, timezone.utc).isoformat()
    seen_commits = set()
    for repo_id in sorted(commit_repos):
        for commit in authored_commits(query, repo_id, user["id"], since, now.isoformat()):
            # Forks and upstream histories can contain the very same commit.
            if commit["oid"] not in seen_commits:
                repositories[repo_id]["timestamps"].append(commit["authoredDate"])
                seen_commits.add(commit["oid"])
    return {"date": today.isoformat(), "followers": user["followers"]["totalCount"],
            "repositories": list(repositories.values())}
