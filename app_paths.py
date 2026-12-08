"""Where SN Filter keeps its files.

The database lives in the user's app-data folder so it survives updates and
works the same whether the app runs from source or as a PyInstaller exe
(a one-file exe unpacks to a temporary folder that is deleted on exit, so a
path relative to the code would lose data every run).

Exports go to Documents/SN Filter so they are easy to find.

Set SN_FILTER_DATA_DIR to override the data folder (handy for testing).
"""
import os
import shutil
import sys

APP_NAME = "SN Filter"
DB_FILENAME = "serial_numbers.db"


def _default_data_dir():
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, APP_NAME)
    if sys.platform == "darwin":
        return os.path.join(os.path.expanduser("~/Library/Application Support"), APP_NAME)
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "sn-filter")


def data_dir():
    path = os.environ.get("SN_FILTER_DATA_DIR") or _default_data_dir()
    os.makedirs(path, exist_ok=True)
    return path


def _documents_dir():
    if sys.platform == "win32":
        # Asks Windows for the real Documents folder, which OneDrive often moves
        try:
            import ctypes
            from ctypes import wintypes
            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf)  # 5 = CSIDL_PERSONAL
            if buf.value:
                return buf.value
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def exports_dir():
    documents = _documents_dir()
    base = documents if os.path.isdir(documents) else data_dir()
    path = os.path.join(base, APP_NAME, "exports")
    os.makedirs(path, exist_ok=True)
    return path


def _legacy_db_paths():
    """Places older versions stored the database (instance/ next to the code or the exe)."""
    here = os.path.dirname(os.path.abspath(__file__))
    folders = {here, os.getcwd()}
    if getattr(sys, "frozen", False):
        folders.add(os.path.dirname(sys.executable))
    return [os.path.join(folder, "instance", DB_FILENAME) for folder in folders]


def db_path():
    """Returns the database path, copying an old instance/ database across the first time."""
    path = os.path.join(data_dir(), DB_FILENAME)
    if not os.path.exists(path):
        for legacy in _legacy_db_paths():
            if os.path.isfile(legacy):
                shutil.copy2(legacy, path)
                print(f"Copied existing database from {legacy} to {path}")
                break
    return path
