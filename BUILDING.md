# Building the SN Filter desktop app

The desktop app is the CustomTkinter window in `main.py`, packaged with
PyInstaller into a single `SN Filter.exe` that needs no Python on the target PC.

## Where the app keeps its files

| What | Where (Windows) | Notes |
|------|-----------------|-------|
| Database | `%LOCALAPPDATA%\SN Filter\serial_numbers.db` | Survives rebuilds and moving the exe |
| CSV exports | `Documents\SN Filter\exports\` | Shown in the "Export complete" message |

macOS uses `~/Library/Application Support/SN Filter`, Linux `~/.local/share/sn-filter`.
Set the `SN_FILTER_DATA_DIR` environment variable to use a different data folder.

On first run, if there is no database in the app-data folder yet but an old
`instance\serial_numbers.db` sits next to the code (or next to the exe), it is
copied across, so existing batches carry over. The old file is left in place.

Older builds kept the database inside the exe's temporary unpack folder, which
Windows deletes when the app closes, so anything scanned with those builds
was not kept between runs.

## Build on Windows

Needs Python 3.10+ from python.org (tick "tcl/tk and IDLE" during install,
it's on by default).

Quick way: double-click `build.bat`, or run it from a Command Prompt in this folder.

By hand:

```bat
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-build.txt
pyinstaller --clean --noconfirm sn_filter.spec
```

The exe lands in `dist\SN Filter.exe`. Copy it anywhere and run it.

## Troubleshooting

- **The window doesn't open / closes at once:** set `console=True` in
  `sn_filter.spec`, rebuild, and run the exe from a Command Prompt to see the error.
- **Antivirus flags the exe:** common with one-file PyInstaller builds. Add an
  exception, or sign the exe.
- **Custom icon:** put a `.ico` file in the repo and set `icon=` in `sn_filter.spec`.
- PyInstaller builds for the OS it runs on, so build the Windows exe on Windows.
