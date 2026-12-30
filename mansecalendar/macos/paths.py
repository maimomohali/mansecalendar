"""macOS per-user locations. Looking up a path never creates a directory."""
from pathlib import Path


def home():
    path = Path.home()
    if not path.is_absolute() or path == path.parent:
        raise OSError("User home unavailable")
    return path


def app_support():
    return home() / "Library" / "Application Support" / "MomoManseCalendar"


def documents():
    return home() / "Documents"


def check_store(path):
    # Refuse redirected storage, including a broken symlink to a missing DB.
    for part in (path.parent.parent, path.parent, path):
        if part.is_symlink():
            raise OSError("Unexpected storage link")
