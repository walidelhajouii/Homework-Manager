"""Saving and loading homework and settings as JSON."""

import json
import os

from models import HomeworkBook

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "homework.json")


def load(path=DATA_FILE):
    """Return (book, settings). Starts fresh if the file is missing or broken."""
    if not os.path.exists(path):
        return HomeworkBook(), {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return HomeworkBook.from_dict(data.get("book", {})), data.get("settings", {})
    except (json.JSONDecodeError, OSError, TypeError, KeyError, ValueError):
        return HomeworkBook(), {}


def save(book, settings, path=DATA_FILE):
    data = {"book": book.to_dict(), "settings": settings}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)  # write-then-rename, so a crash can't corrupt the file
