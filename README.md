I build Linux desktop tools and reverse-engineer how devices talk (HID++, BLE, serial): small utilities that are finished and documented.

## Projects

- [ai-usage-widget](https://github.com/Berkayr/ai-usage-widget): desktop widget that shows Claude Code, Codex and Gemini quota usage and reset times on Windows and Linux. MIT, v0.4.0, installers on Releases.
- [miband11-probe](https://github.com/Berkayr/miband11-probe): pairs a Xiaomi Smart Band 11 and retrieves its auth key on Linux without Mi Fitness, and records which bind routes work and which fail. Measured on one band; v0.1.0.
- [bw-esp32-flasher](https://github.com/Berkayr/bw-esp32-flasher): unofficial ESP32 / MicroPython port of ScooterTeam's bw-flasher; flashes Brightway and LEQI scooter controllers over Wi-Fi or Web Serial. Full flash tested on a Xiaomi Scooter 5 (251 s); v0.1.0.

## Open source contributions

Merged, in [OpenLogi](https://github.com/AprilNEA/OpenLogi) (Rust, Logitech HID++ alternative to Options+):

- [#2718](https://github.com/AprilNEA/OpenLogi/pull/2718): isolated tests that raced under parallel runs and made CI fail intermittently.
- [#2707](https://github.com/AprilNEA/OpenLogi/pull/2707): the agent warned about an unreadable Unifying receiver UID on every probe pass (360 lines an hour with a C534 Nano receiver); it now warns once per receiver product ID.
- [#2705](https://github.com/AprilNEA/OpenLogi/pull/2705): `openlogi api reload`, so a script can ask the running agent to reload `config.toml` and see whether it was accepted.

Open pull requests in OpenLogi (not merged yet):

- [#2706](https://github.com/AprilNEA/OpenLogi/pull/2706) `config check` command
- [#2710](https://github.com/AprilNEA/OpenLogi/pull/2710) named submenus in the Actions Ring
- [#2711](https://github.com/AprilNEA/OpenLogi/pull/2711) emoji or text glyph on an Actions Ring slot
- [#2715](https://github.com/AprilNEA/OpenLogi/pull/2715) Actions Ring layouts selected by held modifier
- [#2716](https://github.com/AprilNEA/OpenLogi/pull/2716) reset device settings to defaults
- [#2717](https://github.com/AprilNEA/OpenLogi/pull/2717) volume control for held-wheel bindings
