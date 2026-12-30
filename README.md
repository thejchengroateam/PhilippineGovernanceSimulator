# Philippine Governance Simulator

**Preview Build 26.1** - the first build of 2026. Releases follow
`year.build.patch`: `26.1` is the base release, with numeric package/Windows
metadata `26.1.0` (patch zero). Subsequent fixes use `26.1.1`, `26.1.2`, etc.
The window title and executable properties identify the release.

A 2D and text-based simulator of Philippine politics and government.

The current milestone includes the start screen, character/new-game wizard,
persistent application controller, local save manager, settings, and dashboard.
Two foundational engines now run the settlement: a district-based city simulator
and a game-time engine. Story starts include populated households, businesses,
public facilities, treasury reserves, and stocked supplies. Sandbox is restricted.
Government actions are not implemented; the Action Center is navigation only.

![Start screen](docs/start-screen.png)

*The screenshots illustrate the interface design; some predate the latest controls.*

## Quick start

Python 3.11 or newer is required. Development is verified on Python 3.14.

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m philippine_governance_simulator
```

The same setup and launch steps are wrapped by:

```powershell
.\scripts\setup.ps1
.\scripts\run.ps1
```

The app starts on the main menu. With no saves, choose **Start Game**. With
saves, **Continue Game** loads the most recently saved session and **Load Game**
opens the Save Manager. **Settings → Game → Save Manager** opens it even when the library is
empty, so you can always import saves or create another game.

A small **Exit** button below the start-screen language button closes the app
immediately. **Escape on the start screen always opens an exit confirmation**,
even when Confirm before quitting is disabled. Cancel is selected by default;
Escape cancels the dialog. The dialog blocks background actions.

## Character and new-game setup

![Character editor](docs/new-game-character.png)

The wizard has three steps: Character, Mode, and Setup. Completed steps can be
revisited from the left rail; Back returns through the wizard or cancels setup.

### Character

- **Name:** required, up to 40 characters. Supports Ctrl+A, Ctrl+C/X/V,
  Left/Right, Home/End, Shift selection, Ctrl word navigation/deletion, and
  held Backspace/Delete. Selected text is highlighted; the caret remains
  visible in long names. Losing focus stops held-key editing.
- **Age:** click the number to type, or use the **+ / -** buttons. Only digits
  are accepted, and the valid range is **21–80**. An empty or out-of-range age
  prevents continuing until corrected. Enter commits; Escape cancels the age
  edit. Tab switches between name and age.
- **Background:** cycle through the provided backgrounds. Randomize replaces
  the character with a sample character.

The name, monogram, background, and committed age appear in the preview card.
All character fields are preserved in the local save.

### Mode and setup

Choose **Story Mode**, then City, Municipality, Barangay, Poblacion, or Region.
**Sandbox is locked** during this engine milestone, including through the
controller. Existing Sandbox saves can still be managed/exported, but cannot run.

![Story setup](docs/new-game-story.png)

Your term begins on **1 July 2035 at 08:00 AM**, stated in the inherited story.
Each start already has households, commercial establishments, public offices,
power/water plants, police, clinics/hospitals, groceries, palengke, farms,
telecom, waste services, and schools. Water reserves cover three days and food
stocks cover five days. Starting power storage covers six hours.

| Story scale | Residents | Initial treasury |
| --- | --- | --- |
| City | 24,000 | PHP 48.6M |
| Municipality | 12,000 | PHP 12.0M |
| Barangay | 3,200 | PHP 2.8M |
| Poblacion | 5,600 | PHP 4.5M |
| Region | 96,000 | PHP 180.0M |

The same district model is used for each scale in this first implementation;
it is not yet a multi-city regional simulation. **Begin Story** creates and
saves the populated world immediately, then opens the dashboard. A failed
initial save leaves the wizard intact and shows an error.

## The two engines

`engines/city.py` owns population, household finances, jobs/business activity,
public-service funding, physical supply stocks, approval, and treasury flows.
Household cohorts account for every resident and household; businesses and
facilities are establishment groups distributed across six districts. This
keeps large settlements and save files compact. The map is a district overview
of these groups, not a road/pathfinding or individual-agent simulation.

Each game minute updates electricity and water generation/consumption, food
production/imports/distribution, healthcare/police/telecom coverage, waste
collection/treatment, and employment. Utilities and public funding affect
business output and service delivery. Income includes household/business taxes
and an allotment; operating expenses include facilities and food imports.
Household savings and approval respond to conditions. Migration is evaluated
at midnight. Values are game parameters, not calibrated economic forecasts.

Treasury transactions use integer centavos, with fractional accrual retained:
`current cash = initial cash + total income - total expenses`. The city cannot
spend below zero; insufficient funds reduce service funding instead. Stocks
and service percentages are bounded. There are no player government actions,
event feeds, task histories, or activity logs in the UI.

`engines/time.py` owns the story calendar, elapsed whole minutes, fractional
minute progress, pause, and speed. The game never uses the system date for a
running city and does not simulate time while the application is closed.

## Dashboard, time controls, and Action Center

![Live city dashboard](docs/home-screen.png)

The compact top bar shows the leader, settlement, **simulation date/time**,
calendar-driven weather presentation, days in office, and menu. The bottom
bar updates treasury, estimated net cashflow per game day, all eight services,
population/daily change, approval/employment, and time controls. Hover the cash
icon for exact reserves, income, expenses, and net flow; hover districts or the
map info icon for live city counts, facility condition, stocks, and funding.

At the **right end of the bottom bar**, use Pause/Resume or **1x, 5x, 30x, 120x**.
At 1x, one real second advances one game minute; the other buttons advance 5,
30, or 120 game minutes per real second. Choosing a speed resumes time. Menus,
settings, new-game setup, and the Save Manager suspend simulation; the expanded
department directory stays in the running game. A long stalled frame is limited
to one second of catch-up to keep the interface responsive.

The Action Center starts with its department tiles. Clicking a tile replaces
**the entire panel** with that department's heading and Back control; clicking
the heading/Back control returns to the grid. No logs, task descriptions, or
sample queues appear. Government actions inside these panels are deliberately
unimplemented. **Expand** opens a separate full-screen department directory,
including additional departments; these entries are also navigation shells.

![Expanded department directory](docs/departments-screen.png)

## Automatic saves

Time-speed, pause, and navigation changes save synchronously before being
accepted. The running city/clock autosave **once per real second**, and pending
state is flushed before opening menus/managers, switching worlds, or gracefully
closing the game. Fractional minutes, speed, pause, inventories, all entities,
and the treasury ledger are preserved. A forced process termination can lose
up to the latest autosave interval; normal window close flushes the exact state.

If a simulation autosave fails, the city pauses, the error is shown, and further
simulation stops until saving succeeds. Manual save remains available under
**Settings → Game → Save game**. Continue restores the saved city/calendar
without offline catch-up. Hovering does not trigger writes. Settings persist
separately. No F5–F8 action shortcuts or bottom-left debug labels are used.

## Save Manager

![Save Manager design](docs/load-save-screen.png)

Click the body of a save card to load it. **New game**, or **N**, opens a fresh
wizard. Scroll the mouse wheel to page through saves. Taller windows show
more cards per page (four at 1280×800, five at 1280×960 logical units).

- **Rename:** changes the save's display name and the active session name.
- **Download:** exports one `.pgsave` through a native Save As dialog.
- **Delete:** asks for confirmation, then removes the save and its backup.
- **Import saves:** accepts a `.pgsave`, `.pgbundle`, or `.bak` backup. Imports
  receive new identifiers, so existing saves are never overwritten.
- **Export saves:** exports the library as a bundle of 1–100 saves. Use individual
  downloads for larger libraries. An empty library cannot be exported.

Dialogs can be cancelled without changes. Failures show an error and are logged.
Unreadable saves are skipped and reported; their files remain available for
inspection and recovery.

## Menu and settings

Open the menu with the dashboard hamburger or the configured menu key. The
start screen also has Settings and a language shortcut.

![Pause/settings menu design](docs/menu-screen.png)

| Opened from | Tabs |
| --- | --- |
| Home | Game, Display, Controls, Languages |
| Start / language shortcut | Game (Save Manager only), Display, Controls, Languages |

Up/Down selects rows, Left/Right adjusts values, Enter/Space activates, and
Tab/Shift+Tab moves through tabs and the Exit button. Escape returns or cancels
capture/confirmation. A separate **Exit game** box below Languages closes the
application immediately, independently of the Game tab's quit-confirmation
preference.
Settings persist immediately in SQLite; there is no Apply button.

### Game

- **Save game:** manually save the active session; autosave stays enabled.
- **Save Manager:** manage local saves, including from start-screen settings.
- **Return to main menu:** leave the dashboard for the start screen.
- **Pause when the window loses focus:** opens the menu when switching away.
- **Confirm before quitting:** asks before **Quit to desktop** in the Game tab.
  The separate direct Exit buttons bypass this preference; start-screen Escape
  always confirms.
- **Quit to desktop:** exits the application.

### Display

- **Window size:** Auto (DPI), Desktop fit, or one of the common resolution
  presets below. Presets are physical pixels and fit within the desktop,
  leaving room for the taskbar and frame. Auto retains the standard DPI-aware
  starting size; Desktop fit uses 90% of the desktop in its native shape.
- **Fullscreen:** fills the desktop at its current native resolution. Turning
  it off restores the selected window-size preference.

| Display shape | Window presets |
| --- | --- |
| 16:9 / common laptops | 960×540, 1280×720, 1366×768, 1600×900, 1920×1080, 2560×1440, 3840×2160 |
| 16:10 | 1280×800, 1440×900, 1680×1050, 1920×1200, 2560×1600, 2880×1800 |
| 4:3 | 1024×768, 1600×1200 |
| 5:4 | 1280×1024 |
| Ultrawide | 2560×1080, 3440×1440, 3840×1600, 5120×1440 |

The interface adapts to the entire window, without forced 16:9 bars or
stretched text. Taller screens get more vertical space in panels, maps, and
save lists; wider screens get wider content and dashboard areas. Font and
control scaling stays uniform. Fullscreen and Desktop fit also work with
native resolutions that are not in the preset list.

![Dashboard using the full 16:10 window](docs/home-screen-16-10.png)

- **Frame rate limit:** 30, 60, 90, 120, 144, or Uncapped.
- **Show FPS counter:** displays a live frame-rate readout.

Display changes apply immediately while preserving the current screen, menu
tab, wizard draft, and session. Preferences survive restarting. If the driver
rejects a display change, the previous window mode and preferences are restored.

### Controls and languages

The Open menu key defaults to Escape. Start capture with Enter, then press a
letter, Tab, or a function key; Escape cancels. Reset restores Escape.

Language choices are English, Filipino, Cebuano, and Ilocano. The preference is
saved and reflected in the start screen's code, but translations are not yet
implemented; the interface text remains English.

## Controller and save format

`controller.py` owns navigation, session lifecycle, autosave commits, and
save-manager actions. `session.py` contains the immutable session snapshot and
story setup/presentation helpers. The two engines are under `engines/`.
`saves.py` owns persistence. `display.py`
handles physical display sizing and interface viewport coordinates.

Save files use UTF-8 JSON with a format marker, UUID, UTC file timestamps,
and a schema version. **Version 2** includes the complete city and game clock
alongside character, settlement/history, starting conditions, and panel state.
The clock and city minute counters must match and the treasury ledger must
balance; malformed imports and unsupported versions are rejected.

Version-1 setup-only saves remain readable. Loading an old **Story** save
creates an established world from its saved starting population/treasury and
starts the new story calendar at 1 July 2035. The upgraded version-2 file keeps
the original as a backup. Older files without panel state start on the tile
overview. Old Sandbox saves remain restricted and are not silently converted.

Writes use a temporary file in the destination directory, flush and sync its
contents, then atomically replace the target. Updating or renaming a save first
preserves its previous valid contents as `<id>.bak`. Failed replacement leaves
the original save intact. Import a backup as a new copy to recover a damaged
save, or use `SaveStore.restore_backup(id)` to restore its original identifier.

Inputs are limited to 8 MB, and bundles support 1–100 saves. Entire bundles are
validated before writes; newly imported copies are rolled back if a write
fails. Save IDs are validated independently of display names. Exports cannot
target the managed save directory.

New session-changing user actions should call `GameController.update_session()`
so they commit before being accepted. Engine ticks use the periodic autosave
and transition/shutdown flush. Unchanged sessions skip disk writes.
The library supports one running game instance; it does not coordinate
concurrent writers across processes or provide cloud synchronization.

The legacy `preview/` package remains for historical preview tests and is not
used by the application. `PGS_PREVIEW_SAVES` no longer populates runtime saves.

## Runtime data and isolated local testing

The game writes user data separately from its installation. Windows defaults to:

```text
%LOCALAPPDATA%\PhilippineGovernanceSimulator\
├─ game.db                 # settings and application metadata
├─ saves\<id>.pgsave       # current session snapshot
├─ saves\<id>.bak          # previous valid snapshot after an update
└─ logs\app.log            # rotating application log
```

Logs rotate at 1 MB and retain up to three older files. Set `PGS_DATA_DIR` to
use a separate library for local testing:

```powershell
$env:PGS_DATA_DIR = "D:\pgs-test-data"
.\scripts\run.ps1
```

On macOS the default is `~/Library/Application Support/PhilippineGovernanceSimulator`.
On Linux it is `$XDG_DATA_HOME/PhilippineGovernanceSimulator`, or
`~/.local/share/PhilippineGovernanceSimulator`.

## Build the standalone executable

```powershell
.\scripts\build.ps1
& ".\dist\Philippine Governance Simulator.exe"
```

The build creates **`dist/Philippine Governance Simulator.exe`**, a single
windowed executable without a console. PyInstaller packages the GUI theme,
fonts, icons/licenses, and native dialog support. Build output is git-ignored.
Rebuild after source changes to refresh the executable.

A packaged `--smoke-test` launch initializes the game, renders one frame,
releases resources, and exits. Use an isolated `PGS_DATA_DIR` for this check.
Normal launches continue using the user's existing saves and settings.
With an isolated prepopulated Story save, `--smoke-test --smoke-city` also loads
the city, advances one real second, renders it, and verifies shutdown saving.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Window tests use dummy SDL video/audio drivers and require no physical display.
Coverage includes configuration, runtime paths, database migrations, settings,
text selection/clipboard/held-key editing, age validation, wizard flows, menus,
Home rendering, high-DPI input, save-manager actions/pagination, restart and
Continue, action autosave, corrupt saves, backup recovery, atomic-write failures,
import/export validation and rollback, display changes, fullscreen restoration,
and display-failure rollback, adaptive 16:10/4:3/5:4/ultrawide layouts, native
viewport input, and save pagination after aspect changes. Dependency smoke
tests cover the installed stack. Engine tests cover deterministic stepping,
clock independence from frame rate, pause/speed, monthly runs, supply outages,
zero-cash funding, ledger balance, populated-world persistence, legacy upgrade,
Sandbox restriction, no offline catch-up, and simulation save-failure pause.

## Tech stack

| Purpose | Technology |
| --- | --- |
| Window/events/rendering | pygame-ce |
| UI hit targets and manager | pygame-gui |
| Settings database | Python sqlite3 |
| Local session files | Versioned JSON with atomic replacement |
| Native file/confirmation dialogs | Python tkinter |
| Numerical tools for future systems | NumPy |
| Future map generation | OpenSimplex |
| Avatar cropping/masking | Pillow |
| Future geographical data | GeoPandas |
| Packaging | PyInstaller |
| Tests | pytest |

Dependency ranges are declared in `pyproject.toml`.

## Project layout and useful files

```text
src/philippine_governance_simulator/
├─ app.py                 # lifecycle, physical display, event/render loop
├─ controller.py          # navigation, sessions, local save orchestration
├─ session.py             # session state, stocked stories, live HUD adaptation
├─ engines/
│  ├─ city.py             # household/business/facility simulation and ledger
│  └─ time.py             # game calendar, fractional minutes, speed and pause
├─ saves.py               # validated save repository and import/export
├─ display.py             # window fitting, viewport, pointer translation
├─ file_dialogs.py        # native local dialogs
├─ settings.py            # settings validation and SQLite persistence
├─ paths.py               # per-user data locations
├─ logging_setup.py       # rotating logging
├─ db/                    # database connection and migrations
├─ preview/               # legacy fixtures, unused by app
└─ ui/
   ├─ new_game_screen.py  # character/mode/setup wizard
   ├─ text_editor.py      # single-line selection/cursor/clipboard editing
   ├─ start_screen.py     # main menu
   ├─ load_save_screen.py # save cards and management
   ├─ menu_screen.py      # game/display/controls/language settings
   ├─ home_screen.py      # live dashboard, time controls, toggleable panels
   ├─ simulation_map.py   # engine-backed district/facility overview
   ├─ departments_screen.py # expanded department navigation
   ├─ home_view.py        # presentation contracts
   ├─ new_game_view.py    # setup models and limits
   ├─ save_view.py        # save summary contract
   └─ ...                # theme, fonts, icons, DPI and drawing helpers
```

Screens consume view models and injected callbacks. Only the city and time
engines run; future government actions and other systems remain unimplemented.

## Rendering and attribution

The UI uses a minimum 1280×720 logical layout. Its logical width or height
grows to match the physical window aspect ratio. Fonts, icons, and controls
use one uniform scale; panels and map layouts use the extra space. Windows
declares native per-monitor DPI awareness. pygame-gui hit rectangles and
fonts use the same scale, so native-aspect pointer input stays aligned.

Text uses Noto Sans files bundled with pygame-gui. The subset does not include
every currency symbol, so cash uses `PHP`. Icons use Material Icons Outlined,
licensed under Apache 2.0; the font and license are bundled in
`src/philippine_governance_simulator/ui/assets/`.
