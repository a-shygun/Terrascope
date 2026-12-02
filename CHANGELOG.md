# Changelog

## Unreleased

- Fix `--offline` with nothing cached leaving the first-run card on QUEUED at 0%: the map file is now marked unavailable and the card shows "OFFLINE, NO CACHE".
- Fix `--help` ignoring `app.language` in a `--config` file: the help now uses the language that file sets, after `--lang` and before the environment.
- Fix a layer switched off with `--disable-layer` still making requests at startup: `--disable-layer flights` fetched the OpenSky feed once anyway, using up its quota and showing HTTP 429 on the screen.
- Fix place labels being cut by the map's status lines and by the layer legend (e.g. "... [X]eira" left from "Limeira"): a label that touches either is left out whole. Status lines stop above the credits at the map's bottom-left; the ones that do not fit are summed up as "+N".
- Fix Ctrl+C ending the app with a traceback (and, in the standalone build, "Failed to execute script"): the terminal is restored and the process ends as the platform expects (SIGINT on POSIX, STATUS_CONTROL_C_EXIT on Windows). Ctrl+C read as a key (PDCurses on Windows) quits the same way.
- Fix the side panel's info box staying three rows high when it shows another layer's selection (a warning, a plugin layer's region) while the weather layer owns the panel: the box is sized from the selected layer's rows. `panel_layout_for` may take `info_rows=`; one without it still works.
- Reuse the screen layout until the screen size, the panel or the flights search row changes, instead of recomputing it on every pointer event.

## 1.1.0 — 2026-12-02

- Add interactive place search on the Map, Time, and Weather tabs; selecting a place recentres the map, and Weather shows its forecast.
- Add an optional `view: {lat, lon, zoom}` to a tab: the map moves there each time the tab is opened, so a tab can start on its own region (built-in and plugin tabs).
- Add plugin entry points: installed packages can register layers (`terrascope.layers`) and top-row tabs (`terrascope.tabs`) without editing Terrascope. A broken plugin is skipped with a warning; `--list-layers` and `--list-tabs` show each entry's origin. See "Writing a plugin" in the README.
- Add translations (gettext) and Brazilian Portuguese (`pt_BR`): the interface, help, map labels, country names (from the downloaded file's `NAME_PT`), tab names and key texts follow the system language (`--lang`, `app.language`).
- Add regional formats: 24 h clock, °C / km/h, decimal comma and `dd/mm/yyyy` dates in `pt_BR`, with `--time-format 12h` and `--units imperial` (or `app.time_format` / `app.units` in the config) to choose them explicitly (issue #24).
- Support Windows 10/11: `windows-curses` and `tzdata` are installed automatically on Windows, so the curses UI starts and the time zone selector lists every IANA zone.
- Fix mouse wheel zoom and drag-to-pan under PDCurses (`windows-curses`), which reports wheel and button-held motion events with an empty button state.
- Fix colours under PDCurses: the colour-pair budget was computed as 1 (every colour reused the first pair, losing the water/land fill), bold coloured text switched palette slots, and dim text was drawn at full brightness.
- Show the UTC offset instead of Windows' long localised zone name in the clock and the CLOCK panel.
- Build a standalone `windows_x86_64` zip with each release, with generated Scoop and winget manifests; add Windows to the CI matrix.
- Fix Homebrew source builds by declaring the `jpeg-turbo` library required by Pillow.
- Add a broad automated test suite, isolated offline fixtures, pseudo-terminal UI checks, and CI test jobs for Linux, macOS, and Windows.
- Include `pyte` in the development extra for terminal end-to-end tests.

## 1.0.0

- First stable release of Terrascope.

## 0.2.3

- Handle malformed flight `last_contact` values and skip invalid cached history timestamps. (PR #8)
- Reject non-integer radar frame timestamps instead of failing later during rendering. (PR #9)
- Restrict search and country-filter shortcuts to the Planes tab, fixing the hidden modal freeze reported in issue #3.
- Update package-manager configuration: Homebrew reads the release version from `pyproject.toml` and supports `--HEAD`; the Arch recipe tracks `main` as `terrascope-git`.

## 0.2.1

- Switch the radar overlay to RainViewer's Weather Maps API.
- Improve weather forecast readability, chart sizing, and dynamic city details.
- Refine map footer spacing, panel controls, and weather error messages.
