import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import storage  # noqa: E402
from models import (History, HomeworkBook, Task, guess_icon, import_subjects,  # noqa: E402
                    next_lesson, parse_date, read_timetable)

TODAY = date(2026, 11, 17)  # a Tuesday


@pytest.fixture
def book():
    b = HomeworkBook()
    b.add_subject("Math", "blue")
    b.add_subject("English", "coral")
    return b


def task(book, title, due="", subject="Math", **kw):
    subject_id = book.find_subject(subject).id if subject else None
    return book.save_task(Task(title, subject_id, due, **kw))


# ----- Dates -----

@pytest.mark.parametrize("text,expected", [
    ("2026-11-20", date(2026, 11, 20)),
    ("20.11.2026", date(2026, 11, 20)),
    ("20/11/2026", date(2026, 11, 20)),
    ("20.11", date(2026, 11, 20)),
    ("5/1/27", date(2027, 1, 5)),
    ("", None),
])
def test_parse_date(text, expected):
    assert parse_date(text, TODAY) == expected


@pytest.mark.parametrize("text", ["tomorrow-ish", "32.01.2026", "2026-13-01"])
def test_parse_date_rejects_bad_input(text):
    with pytest.raises(ValueError):
        parse_date(text, TODAY)


# ----- Status and labels -----

def test_status(book):
    assert book.status(task(book, "a", "2026-11-16"), TODAY) == "overdue"
    assert book.status(task(book, "b", "2026-11-17"), TODAY) == "today"
    assert book.status(task(book, "c", "2026-11-22"), TODAY) == "week"  # Sunday
    assert book.status(task(book, "d", "2026-11-23"), TODAY) == "later"
    assert book.status(task(book, "e", ""), TODAY) == "later"


def test_due_labels(book):
    assert book.due_label(task(book, "a", "2026-11-14"), TODAY) == "3 days late"
    assert book.due_label(task(book, "b", "2026-11-16"), TODAY) == "1 day late"
    assert book.due_label(task(book, "c", "2026-11-18"), TODAY) == "Tomorrow"
    assert book.due_label(task(book, "d", "2026-11-20"), TODAY) == "Fri"
    assert book.due_label(task(book, "e", "2026-12-24"), TODAY) == "24 Dec"


def test_done_task_is_never_late(book):
    t = task(book, "a", "2026-11-10")
    book.set_done(t.id, True, TODAY)
    assert book.status(t, TODAY) == "done"
    assert book.due_label(t, TODAY) == "10 Nov"


# ----- Saving tasks -----

def test_task_needs_title(book):
    with pytest.raises(ValueError):
        task(book, "   ")


def test_save_replaces_existing(book):
    t = task(book, "Old")
    t2 = Task("New", t.subject_id, id=t.id)
    book.save_task(t2)
    assert len(book.tasks) == 1 and book.tasks[0].title == "New"


def test_empty_checklist_items_are_dropped(book):
    t = task(book, "a", checklist=[{"text": "step", "done": False},
                                   {"text": "  ", "done": False}])
    assert t.progress() == (0, 1)


def test_deleting_subject_keeps_tasks(book):
    t = task(book, "a")
    book.delete_subject(t.subject_id)
    assert book.get(t.id).subject_id is None


def test_duplicate_subject(book):
    with pytest.raises(ValueError):
        book.add_subject("math")


# ----- Lists and numbers -----

def test_grouped_sorting_and_filters(book):
    task(book, "Late", "2026-11-15")
    task(book, "Exam", "2026-11-19", kind="exam")
    task(book, "Essay", "2026-11-19", subject="English", priority="high")
    done = task(book, "Done", "2026-11-17")
    book.set_done(done.id, True, TODAY)

    groups = book.grouped(TODAY)
    assert list(groups) == ["overdue", "week"]
    assert [t.title for t in groups["week"]] == ["Exam", "Essay"]  # exams first

    english = book.find_subject("English").id
    assert [t.title for t in book.grouped(TODAY, subject_id=english)["week"]] == ["Essay"]
    assert list(book.grouped(TODAY, status_filter="overdue")) == ["overdue"]
    assert book.grouped(TODAY, search="essay")["week"][0].title == "Essay"


def test_summary_and_progress(book):
    task(book, "a", "2026-11-16")   # Monday, overdue
    b = task(book, "b", "2026-11-17")
    task(book, "c", "2026-11-21")
    task(book, "d", "2026-12-01")   # next week, not counted
    book.set_done(b.id, True, TODAY)
    assert book.summary(TODAY) == {"overdue": 1, "today": 0, "week": 1, "done": 1}
    assert book.week_progress(TODAY) == (1, 3)


# ----- Icons -----

def test_guess_icon():
    assert guess_icon("Mathematics") == "∑"
    assert guess_icon("English") == "Aa"
    assert guess_icon("PE") == "⚽"
    assert guess_icon("Pottery") == ""
    assert guess_icon("Biology") == "✿"
    assert guess_icon("Geography") == "✈"
    assert guess_icon("Earth science") == "✿"   # not "art"
    assert guess_icon("Digital art") == "✂"


# ----- Timetable link -----

TIMETABLE = {
    "subjects": [{"id": "m1", "name": "Math", "color": "blue"},
                 {"id": "a1", "name": "Art", "color": "peach"}],
    "lessons": [{"subject_id": "m1", "day": 3, "period": 0, "week": "A"},
                {"subject_id": "a1", "day": 0, "period": 0, "week": "B"}],
    "ab_weeks": True,
    "week_a_start": "2026-11-16",
}


def test_next_lesson():
    assert next_lesson(TIMETABLE, "math", TODAY) == date(2026, 11, 19)   # Thursday, week A
    assert next_lesson(TIMETABLE, "Art", TODAY) == date(2026, 11, 23)    # Monday, week B
    assert next_lesson(TIMETABLE, "History", TODAY) is None


def test_next_lesson_is_after_today():
    assert next_lesson(TIMETABLE, "Math", date(2026, 11, 19)) == date(2026, 12, 3)  # skips B


def test_import_subjects(book):
    added = import_subjects(book, TIMETABLE)
    assert added == 1  # Math already exists
    assert book.find_subject("Art").color == "orange"


def test_read_timetable_rejects_other_files(tmp_path):
    path = tmp_path / "x.json"
    path.write_text('{"book": {}}')
    with pytest.raises(ValueError):
        read_timetable(str(path))


# ----- Undo and storage -----

def test_undo_redo(book):
    history = History()
    history.record(book)
    task(book, "a")
    book = history.undo(book)
    assert book.tasks == []
    book = history.redo(book)
    assert len(book.tasks) == 1


def test_roundtrip(book, tmp_path):
    task(book, "Essay", "2026-11-20", subject="English",
         checklist=[{"text": "Outline", "done": True}], notes="2 pages")
    path = str(tmp_path / "hw.json")
    storage.save(book, {"theme": "night"}, path)
    loaded, settings = storage.load(path)
    assert loaded.to_dict() == book.to_dict() and settings == {"theme": "night"}
