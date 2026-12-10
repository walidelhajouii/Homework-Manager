"""
Data models for the Homework Manager.

No GUI code in here, so all the logic can be tested on its own.
"""

from __future__ import annotations

import copy
import json
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

PRIORITIES = ["low", "medium", "high"]
KINDS = ["homework", "exam"]

# Order in which the groups appear in the list
GROUPS = ["overdue", "today", "week", "later"]
GROUP_TITLES = {"overdue": "Overdue", "today": "Today", "week": "This week",
                "later": "Later", "done": "Done"}


def new_id() -> str:
    return uuid.uuid4().hex[:8]


# ---------- Dates ----------

def parse_date(text: str, today: date | None = None) -> date | None:
    """Read a date the user typed.

    Accepts 2026-11-20, 20.11.2026, 20/11/2026, 20.11 and 20/11
    (the last two mean "this year"). Empty text means "no due date".
    Raises ValueError for anything else.
    """
    today = today or date.today()
    text = text.strip()
    if not text:
        return None
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.fullmatch(r"(\d{1,2})[./](\d{1,2})(?:[./](\d{2}|\d{4}))?", text)
    if m:
        year = int(m[3]) if m[3] else today.year
        if year < 100:
            year += 2000
        return date(year, int(m[2]), int(m[1]))
    raise ValueError("Use a date like 2026-11-20 or 20.11.2026.")


def end_of_week(day: date) -> date:
    """The Sunday of the week `day` is in."""
    return day + timedelta(days=6 - day.weekday())


def friendly_date(day: date, today: date) -> str:
    """'Today', 'Tomorrow', 'Fri' (this week) or '20 Nov'."""
    delta = (day - today).days
    if delta == 0:
        return "Today"
    if delta == 1:
        return "Tomorrow"
    if delta == -1:
        return "Yesterday"
    if 1 < delta < 7:
        return day.strftime("%a")
    label = f"{day.day} {day.strftime('%b')}"
    return label if day.year == today.year else f"{label} {day.year}"


def days_word(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


# ---------- Data classes ----------

@dataclass
class Subject:
    name: str
    color: str = "blue"   # a palette name, or a hex color
    icon: str = ""        # a symbol; empty means "use the first letter"
    id: str = field(default_factory=new_id)


@dataclass
class Task:
    title: str
    subject_id: str | None = None
    due: str = ""               # ISO date, or "" for no due date
    priority: str = "medium"
    kind: str = "homework"      # "homework" or "exam"
    notes: str = ""
    checklist: list = field(default_factory=list)  # [{"text": ..., "done": bool}]
    done: bool = False
    done_on: str = ""
    id: str = field(default_factory=new_id)

    @property
    def due_date(self) -> date | None:
        return date.fromisoformat(self.due) if self.due else None

    def progress(self) -> tuple[int, int]:
        """(finished steps, total steps) of the checklist."""
        return sum(1 for item in self.checklist if item["done"]), len(self.checklist)


# ---------- The homework book ----------

class HomeworkBook:
    def __init__(self):
        self.subjects: dict[str, Subject] = {}
        self.tasks: list[Task] = []

    # ----- Subjects -----

    def find_subject(self, name) -> Subject | None:
        name = name.strip().lower()
        return next((s for s in self.subjects.values() if s.name.lower() == name), None)

    def add_subject(self, name, color="blue", icon="") -> Subject:
        name = name.strip()
        if not name:
            raise ValueError("The subject needs a name.")
        if self.find_subject(name):
            raise ValueError(f"'{name}' already exists.")
        subject = Subject(name, color, icon or guess_icon(name))
        self.subjects[subject.id] = subject
        return subject

    def update_subject(self, subject_id, name, color, icon):
        name = name.strip()
        if not name:
            raise ValueError("The subject needs a name.")
        other = self.find_subject(name)
        if other and other.id != subject_id:
            raise ValueError(f"'{name}' already exists.")
        s = self.subjects[subject_id]
        s.name, s.color, s.icon = name, color, icon

    def delete_subject(self, subject_id):
        """Delete a subject. Its tasks are kept, just without a subject."""
        self.subjects.pop(subject_id, None)
        for task in self.tasks:
            if task.subject_id == subject_id:
                task.subject_id = None

    # ----- Tasks -----

    def get(self, task_id) -> Task | None:
        return next((t for t in self.tasks if t.id == task_id), None)

    def save_task(self, task: Task) -> Task:
        """Add a new task, or replace an existing one with the same id."""
        if not task.title.strip():
            raise ValueError("Give the task a title.")
        if task.priority not in PRIORITIES or task.kind not in KINDS:
            raise ValueError("Unknown priority or task type.")
        if task.subject_id and task.subject_id not in self.subjects:
            raise ValueError("Unknown subject.")
        task.title = task.title.strip()
        task.checklist = [i for i in task.checklist if i["text"].strip()]
        for i, existing in enumerate(self.tasks):
            if existing.id == task.id:
                self.tasks[i] = task
                return task
        self.tasks.append(task)
        return task

    def delete_task(self, task_id):
        self.tasks = [t for t in self.tasks if t.id != task_id]

    def set_done(self, task_id, done: bool, today: date | None = None):
        task = self.get(task_id)
        task.done = done
        task.done_on = (today or date.today()).isoformat() if done else ""

    # ----- Status and labels -----

    @staticmethod
    def status(task: Task, today: date) -> str:
        """'done', 'overdue', 'today', 'week' or 'later'."""
        if task.done:
            return "done"
        due = task.due_date
        if due is None:
            return "later"
        if due < today:
            return "overdue"
        if due == today:
            return "today"
        if due <= end_of_week(today):
            return "week"
        return "later"

    @staticmethod
    def due_label(task: Task, today: date) -> str:
        due = task.due_date
        if due is None:
            return "No date"
        if not task.done and due < today:
            return f"{days_word((today - due).days)} late"
        return friendly_date(due, today)

    @staticmethod
    def days_until(task: Task, today: date) -> int | None:
        return (task.due_date - today).days if task.due_date else None

    # ----- Lists, filters, numbers -----

    def matches(self, task, subject_id=None, search=""):
        if subject_id and task.subject_id != subject_id:
            return False
        search = search.strip().lower()
        if search:
            subject = self.subjects.get(task.subject_id)
            haystack = " ".join([task.title, task.notes,
                                 subject.name if subject else "",
                                 *(i["text"] for i in task.checklist)]).lower()
            return search in haystack
        return True

    def grouped(self, today, status_filter=None, subject_id=None, search=""):
        """Open tasks per group, sorted. Returns {group: [tasks]} without empty groups."""
        groups = {g: [] for g in GROUPS}
        for task in self.tasks:
            if task.done or not self.matches(task, subject_id, search):
                continue
            status = self.status(task, today)
            if status_filter in GROUPS and status != status_filter:
                continue
            groups[status].append(task)
        rank = {"high": 0, "medium": 1, "low": 2}
        for tasks in groups.values():
            tasks.sort(key=lambda t: (t.due or "9999", t.kind != "exam",
                                      rank[t.priority], t.title.lower()))
        return {g: ts for g, ts in groups.items() if ts}

    def done_tasks(self, subject_id=None, search=""):
        tasks = [t for t in self.tasks if t.done and self.matches(t, subject_id, search)]
        return sorted(tasks, key=lambda t: t.done_on, reverse=True)

    def summary(self, today) -> dict:
        counts = {"overdue": 0, "today": 0, "week": 0, "done": 0}
        for task in self.tasks:
            status = self.status(task, today)
            if status in counts:
                counts[status] += 1
        return counts

    def week_progress(self, today) -> tuple[int, int]:
        """(done, total) for tasks due this week, Monday to Sunday."""
        monday = today - timedelta(days=today.weekday())
        sunday = end_of_week(today)
        this_week = [t for t in self.tasks if t.due_date and monday <= t.due_date <= sunday]
        return sum(1 for t in this_week if t.done), len(this_week)

    def tasks_on(self, day: date):
        return sorted((t for t in self.tasks if t.due_date == day),
                      key=lambda t: (t.done, t.kind != "exam", t.title.lower()))

    # ----- Saving / loading -----

    def to_dict(self):
        return {"subjects": [asdict(s) for s in self.subjects.values()],
                "tasks": [asdict(t) for t in self.tasks]}

    @classmethod
    def from_dict(cls, data):
        book = cls()
        for s in data.get("subjects", []):
            subject = Subject(**s)
            book.subjects[subject.id] = subject
        for t in data.get("tasks", []):
            task = Task(**t)
            if task.subject_id not in book.subjects:
                task.subject_id = None
            book.tasks.append(task)
        return book


# ---------- Icons ----------

ICONS = ["∑", "π", "✎", "Aa", "⚛", "⚗", "✿", "♪", "✂", "⚽", "✈", "☀", "♥", "★", "⌂", "✦"]

ICON_HINTS = [
    (("math", "algebra", "geometry", "calculus", "statistic"), "∑"),
    (("physic",), "⚛"),
    (("chem",), "⚗"),
    (("bio", "science", "nature"), "✿"),
    (("music", "choir", "band"), "♪"),
    (("art", "design", "drawing", "craft"), "✂"),
    (("sport", "pe", "gym", "football"), "⚽"),
    (("geo", "travel"), "✈"),
    (("english", "german", "french", "spanish", "arabic", "latin", "language",
      "literature", "deutsch"), "Aa"),
    (("history", "social", "politic", "economics"), "✎"),
    (("computer", "it", "coding", "informatics", "programming"), "★"),
]


def guess_icon(name: str) -> str:
    lowered = name.lower()
    words = re.findall(r"[a-z]+", lowered)
    for keys, icon in ICON_HINTS:
        for key in keys:
            if len(key) <= 2:              # "pe", "it": whole word only
                found = key in words
            elif len(key) == 3:            # "bio", "geo", "art": start of a word
                found = any(w.startswith(key) for w in words)
            else:                          # longer keys: anywhere in the name
                found = key in lowered
            if found:
                return icon
    return ""


# ---------- Link with the Timetable app ----------

# Timetable color names -> Homework Manager color names
TIMETABLE_COLORS = {"blue": "blue", "peach": "orange", "green": "green", "purple": "purple",
                    "yellow": "yellow", "pink": "pink", "teal": "teal", "rose": "coral"}


def read_timetable(path) -> dict:
    """Read the Timetable app's timetable.json. Raises ValueError if it isn't one."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Couldn't read that file ({error}).")
    timetable = data.get("timetable") if isinstance(data, dict) else None
    if not isinstance(timetable, dict) or "subjects" not in timetable:
        raise ValueError("That doesn't look like a timetable.json from the Timetable app.")
    return timetable


def import_subjects(book: HomeworkBook, timetable: dict) -> int:
    """Copy subjects from a timetable into the book. Returns how many were added."""
    added = 0
    for s in timetable.get("subjects", []):
        name = s.get("name", "").strip()
        if not name or book.find_subject(name):
            continue
        color = s.get("color", "blue")
        color = TIMETABLE_COLORS.get(color, color if str(color).startswith("#") else "blue")
        book.add_subject(name, color)
        added += 1
    return added


def next_lesson(timetable: dict, subject_name: str, today: date) -> date | None:
    """Date of the next lesson of a subject after today, or None."""
    subject = next((s for s in timetable.get("subjects", [])
                    if s.get("name", "").lower() == subject_name.lower()), None)
    if subject is None:
        return None
    lessons = [l for l in timetable.get("lessons", []) if l.get("subject_id") == subject["id"]]
    if not lessons:
        return None
    ab = timetable.get("ab_weeks", False)
    try:
        week_a = date.fromisoformat(timetable.get("week_a_start", today.isoformat()))
    except ValueError:
        week_a = today
    week_a -= timedelta(days=week_a.weekday())

    for offset in range(1, 29):
        day = today + timedelta(days=offset)
        if day.weekday() > 4:
            continue
        week = "A"
        if ab:
            monday = day - timedelta(days=day.weekday())
            week = "A" if ((monday - week_a).days // 7) % 2 == 0 else "B"
        if any(l["day"] == day.weekday() and l.get("week", "A") == week for l in lessons):
            return day
    return None


# ---------- Undo / redo ----------

class History:
    def __init__(self, limit=100):
        self.undo_stack, self.redo_stack, self.limit = [], [], limit

    def record(self, book):
        self.undo_stack.append(copy.deepcopy(book.to_dict()))
        if len(self.undo_stack) > self.limit:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def discard_last(self):
        if self.undo_stack:
            self.undo_stack.pop()

    def undo(self, book):
        if not self.undo_stack:
            return None
        self.redo_stack.append(copy.deepcopy(book.to_dict()))
        return HomeworkBook.from_dict(self.undo_stack.pop())

    def redo(self, book):
        if not self.redo_stack:
            return None
        self.undo_stack.append(copy.deepcopy(book.to_dict()))
        return HomeworkBook.from_dict(self.redo_stack.pop())
