# Homework Manager

A bright, friendly app for keeping track of homework and exams, written in Python with Tkinter.

See what's overdue, what's due today and what's coming up at a glance. Check off tasks for a little confetti, plan with a calendar, and link it to the [Timetable](../timetable) app so due dates can be set to your next lesson with one click.

![Homework Manager](screenshots/list.png)

## Features

- **Tasks:** each one has a title, subject, due date, priority, notes and a checklist
- **Exams:** shown on their own purple cards with a big countdown
- **Smart grouping:** tasks are sorted into Overdue, Today, This week and Later, with friendly labels like "2 days late", "Tomorrow" or "Fri"
- **Summary tiles and weekly progress:** click a tile to filter the list
- **Subject chips and search:** filter by subject, or search titles, notes and steps
- **Calendar view:** a month grid with color-coded tasks. Click a day to see its tasks or add a new one.
- **Detail panel:** edit a task on the right side without leaving the list
- **Checklists:** break big tasks into steps, with a progress bar on each card
- **Subjects:** 8 colors and 16 icons, with an icon suggested automatically from the name
- **Timetable link:** import your subjects and colors from the Timetable app, and use the "Next lesson" button to set a due date
- **Small celebrations:** confetti and a "Nice work!" message when you finish a task
- **Undo / redo** for everything, including from the "Undo" link in messages
- **Sunny and Night themes**
- **Automatic saving** to `homework.json`

| Calendar | Night theme |
| --- | --- |
| ![Calendar](screenshots/calendar.png) | ![Night theme](screenshots/night.png) |

| Task done | Subjects |
| --- | --- |
| ![Confetti when a task is done](screenshots/done.png) | ![Subjects window](screenshots/subjects.png) |

## Requirements

- Python 3.8 or newer
- Tkinter (comes with Python on Windows and macOS)
- On Linux, if you get `No module named 'tkinter'`, run `sudo apt-get install python3-tk`

No other packages are needed.

## How to run

```bash
git clone https://github.com/walidelhajouii/homework-manager.git
cd homework-manager
python3 app.py
```

## How to use

| Action | How |
| --- | --- |
| Add a task | **+ New task** or Ctrl+N |
| Edit a task | Click it |
| Mark as done | Click the circle on the left of a card |
| Filter | Click a summary tile or a subject chip; click again to clear |
| Search | Type in the search box, or Ctrl+F |
| See a day | Switch to **Calendar** and click a day |
| Manage subjects | **Subjects** at the top, or **Manage** in the editor |
| Link your timetable | **Subjects → Import from Timetable…** and choose `timetable.json` |
| Undo / Redo | Ctrl+Z / Ctrl+Y, or the ↶ ↷ buttons |

Due dates can be typed as `2026-11-20`, `20.11.2026`, `20/11/2026` or just `20.11`.

## Project structure

```
homework-manager/
├── app.py                  # starts the app
├── models.py               # Task, Subject, HomeworkBook, timetable link (no GUI code)
├── storage.py              # saving and loading JSON
├── ui/
│   ├── main_window.py      # header, view switching, all actions with undo
│   ├── list_view.py        # tiles, chips, task cards and confetti, drawn on a Canvas
│   ├── calendar_view.py    # month calendar
│   ├── panel.py            # detail panel: task editor, day overview, welcome
│   ├── subjects_dialog.py  # add, edit, import subjects
│   ├── toast.py            # pop-up messages with an Undo link
│   ├── theme.py            # Sunny and Night colors
│   └── widgets.py          # rounded buttons, scrolling, drawing helpers
└── tests/
    └── test_models.py      # pytest tests for the logic
```

The list and calendar are drawn by hand on a Tkinter `Canvas`. That's what allows rounded cards, pills and colored tiles, which normal Tkinter widgets can't do. Clickable areas are stored as rectangles and checked on every mouse click.

## Running the tests

```bash
pip install pytest
python3 -m pytest
```

## What I learned

- Date math with `datetime` and `timedelta` (due labels, weeks, the next lesson)
- Drawing a custom interface on a `Canvas`, with hover effects and click detection
- A simple particle animation for the confetti
- Switching between views and keeping state in one place
- Reading another app's data file to connect two projects
- Undo / redo with snapshots, and writing unit tests with pytest

## License

Released under the MIT License. See [LICENSE](LICENSE).
