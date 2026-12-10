"""The main window: greeting header, list or calendar, and the detail panel."""

import os
import tkinter as tk
from datetime import date, datetime
from tkinter import filedialog, ttk

import storage
from models import History, HomeworkBook, import_subjects, next_lesson, read_timetable
from ui.calendar_view import CalendarView, add_months
from ui.list_view import ListView
from ui.panel import Panel
from ui.subjects_dialog import SubjectsDialog
from ui.theme import FONT, FONT_H1, THEMES, mix
from ui.toast import Toast
from ui.widgets import Pill


class HomeworkApp:
    def __init__(self, root):
        self.root = root
        self.book, self.settings = storage.load()
        self.theme = THEMES.get(self.settings.get("theme"), THEMES["sunny"])
        self.history = History()

        # What's on screen
        self.view = self.settings.get("view", "list")
        self.status_filter = None
        self.subject_filter = None
        self.selected_id = None
        self.show_done = False
        self.cal_month = self.today().replace(day=1)
        self.selected_day = None
        self.last_error = ""
        self.search_value = ""

        root.title("Homework Manager")
        root.geometry("1240x780")
        root.minsize(1060, 640)
        for mod in ("Control", "Command"):
            root.bind(f"<{mod}-n>", lambda e: self.new_task())
            root.bind(f"<{mod}-f>", lambda e: self.focus_search())
            root.bind(f"<{mod}-z>", lambda e: self.undo())
            root.bind(f"<{mod}-y>", lambda e: self.redo())
            root.bind(f"<{mod}-Shift-Z>", lambda e: self.redo())

        self.build_ui()
        self.root.after(700, self.startup_reminder)

    @staticmethod
    def today():
        return date.today()

    # ================= Building the window =================

    def build_ui(self):
        for child in self.root.winfo_children():
            child.destroy()
        th = self.theme
        self.root.configure(bg=th["bg"])
        self.style_ttk()
        self.toast = Toast(self.root, th)

        # ----- Header -----
        header = tk.Frame(self.root, bg=th["bg"])
        header.pack(fill="x", padx=24, pady=(18, 8))
        left = tk.Frame(header, bg=th["bg"])
        left.pack(side="left")
        self.greeting = tk.Label(left, text="", font=FONT_H1, bg=th["bg"], fg=th["text"])
        self.greeting.pack(anchor="w")
        self.subtitle = tk.Label(left, text="", font=FONT, bg=th["bg"], fg=th["subtext"])
        self.subtitle.pack(anchor="w")

        right = tk.Frame(header, bg=th["bg"])
        right.pack(side="right")
        Pill(right, "+ New task", self.new_task, th["primary"], th["on_primary"],
             th["bg"]).pack(side="right")
        night = th["name"] == "night"
        Pill(right, "☀ Sunny" if night else "☾ Night", self.toggle_theme, th["card"],
             th["text"], th["bg"], outline=th["card_border"]).pack(side="right", padx=(0, 8))
        Pill(right, "↷", self.redo, th["card"], th["text"], th["bg"],
             outline=th["card_border"], padx=11).pack(side="right", padx=(0, 6))
        Pill(right, "↶", self.undo, th["card"], th["text"], th["bg"],
             outline=th["card_border"], padx=11).pack(side="right", padx=(0, 6))
        Pill(right, "Subjects", self.manage_subjects, th["card"], th["text"], th["bg"],
             outline=th["card_border"]).pack(side="right", padx=(0, 14))

        # View tabs
        self.tabs = tk.Frame(right, bg=th["bg"])
        self.tabs.pack(side="right", padx=(0, 14))

        # Search box
        search_box = tk.Frame(right, bg=th["card"], highlightthickness=1,
                              highlightbackground=th["card_border"],
                              highlightcolor=th["primary"])
        search_box.pack(side="right", padx=(0, 14))
        tk.Label(search_box, text="⌕", font=(FONT[0], 13), bg=th["card"],
                 fg=th["subtext"]).pack(side="left", padx=(10, 0))
        self.search = tk.Entry(search_box, font=FONT, bg=th["card"], fg=th["text"],
                               insertbackground=th["text"], relief="flat", width=18,
                               highlightthickness=0, bd=0)
        self.search.pack(side="left", ipady=7, padx=(4, 10))
        self.search_hint = tk.Label(search_box, text="Search tasks", font=FONT,
                                    bg=th["card"], fg=th["muted"], cursor="xterm")
        self.search_hint.bind("<Button-1>", lambda e: self.search.focus_set())
        self.search.insert(0, self.search_value)
        self.search.bind("<KeyRelease>", lambda e: self.on_search())
        self.search.bind("<Escape>", lambda e: (self.search.delete(0, "end"), self.on_search()))
        self.search.bind("<FocusIn>", lambda e: self.update_search_hint(focused=True))
        self.search.bind("<FocusOut>", lambda e: self.update_search_hint())
        self.update_search_hint()

        # ----- Body -----
        body = tk.Frame(self.root, bg=th["bg"])
        body.pack(fill="both", expand=True, padx=(0, 24), pady=(4, 20))
        self.panel = Panel(body, self)
        self.panel.pack(side="right", fill="y")
        self.content = tk.Frame(body, bg=th["bg"])
        self.content.pack(side="left", fill="both", expand=True)
        self.list_view = ListView(self.content, self)
        self.list_view.configure(yscrollincrement=30)
        self.calendar_view = CalendarView(self.content, self)

        self.show_view(self.view, initial=True)
        task = self.book.get(self.selected_id)
        if task:
            self.panel.show_task(task)
        elif self.view == "calendar" and self.selected_day:
            self.panel.show_day(self.selected_day)
        else:
            self.panel.show_empty()

    def style_ttk(self):
        th = self.theme
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=th["input"], background=th["input"],
                        foreground=th["text"], arrowcolor=th["text"],
                        bordercolor=th["input_border"], lightcolor=th["input"],
                        darkcolor=th["input"], padding=4)
        style.map("TCombobox", fieldbackground=[("readonly", th["input"])],
                  foreground=[("readonly", th["text"])],
                  selectbackground=[("readonly", th["input"])],
                  selectforeground=[("readonly", th["text"])])
        self.root.option_add("*TCombobox*Listbox.background", th["card"])
        self.root.option_add("*TCombobox*Listbox.foreground", th["text"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", th["primary"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", th["on_primary"])

    def draw_tabs(self):
        th = self.theme
        for child in self.tabs.winfo_children():
            child.destroy()
        for view, label in (("list", "List"), ("calendar", "Calendar")):
            active = view == self.view
            Pill(self.tabs, label, lambda v=view: self.show_view(v),
                 th["text"] if active else th["card"],
                 th["bg"] if active else th["text"], th["bg"],
                 outline="" if active else th["card_border"]).pack(side="left", padx=(0, 6))

    # ================= Showing things =================

    def show_view(self, view, initial=False):
        self.view = view
        self.list_view.pack_forget()
        self.calendar_view.pack_forget()
        (self.list_view if view == "list" else self.calendar_view).pack(
            fill="both", expand=True)
        self.draw_tabs()
        if not initial:
            self.settings["view"] = view
            self.save()
            if view == "calendar" and self.selected_day and not self.selected_id:
                self.panel.show_day(self.selected_day)
        self.refresh()

    def refresh(self):
        today = self.today()
        hour = datetime.now().hour
        self.greeting.config(text="Good morning!" if hour < 12 else
                             "Good afternoon!" if hour < 18 else "Good evening!")
        counts = self.book.summary(today)
        if counts["overdue"]:
            n = counts["overdue"]
            text = f"{n} task{'s are' if n > 1 else ' is'} overdue. Let's catch up."
        elif counts["today"]:
            n = counts["today"]
            text = f"{n} task{'s' if n > 1 else ''} today. You've got this."
        elif counts["week"]:
            text = "Nothing due today. A great time to get ahead."
        elif self.book.tasks:
            text = "You're all caught up. Enjoy!"
        else:
            text = "Add your homework and exams to get started."
        self.subtitle.config(text=text)
        if self.view == "list":
            self.list_view.redraw()
        else:
            self.calendar_view.redraw()

    def update_search_hint(self, focused=False):
        """Show 'Search tasks' inside the empty search box."""
        if self.search.get() or focused:
            self.search_hint.place_forget()
        else:
            self.search_hint.place(in_=self.search, x=2, rely=0.5, anchor="w")

    def search_text(self):
        return self.search_value

    def on_search(self):
        self.search_value = self.search.get()
        if self.view != "list":
            self.show_view("list")
        else:
            self.list_view.yview_moveto(0)
            self.list_view.redraw()

    def focus_search(self):
        self.search.focus_set()
        self.search.select_range(0, "end")
        self.update_search_hint(focused=True)

    def set_status_filter(self, key):
        self.status_filter = None if self.status_filter == key else key
        self.list_view.yview_moveto(0)
        self.refresh()

    def set_subject_filter(self, subject_id):
        self.subject_filter = None if self.subject_filter == subject_id else subject_id
        self.refresh()

    def clear_filters(self):
        self.status_filter = self.subject_filter = None
        self.search.delete(0, "end")
        self.search_value = ""
        self.update_search_hint()
        self.refresh()

    def open_task(self, task_id):
        self.selected_id = task_id
        self.panel.show_task(self.book.get(task_id))
        self.refresh()

    def new_task(self, due=None):
        self.selected_id = None
        self.panel.show_task(None, due=due)
        self.refresh()

    def close_panel(self):
        self.selected_id = None
        if self.view == "calendar" and self.selected_day:
            self.panel.show_day(self.selected_day)
        else:
            self.panel.show_empty()
        self.refresh()

    def select_day(self, day):
        self.selected_day = day
        self.selected_id = None
        if day.month != self.cal_month.month or day.year != self.cal_month.year:
            self.cal_month = day.replace(day=1)
        self.panel.show_day(day)
        self.refresh()

    def move_month(self, direction):
        if direction == "today":
            self.cal_month = self.today().replace(day=1)
            self.select_day(self.today())
            return
        self.cal_month = add_months(self.cal_month, 1 if direction == "next" else -1)
        self.refresh()

    # ================= Changes (with undo) =================

    def change(self, action, message=None):
        """Run a change with undo support, save it and refresh. Returns True on success."""
        self.history.record(self.book)
        try:
            action()
        except ValueError as error:
            self.history.discard_last()
            self.last_error = str(error)
            self.toast.show(str(error), "error")
            return False
        self.save()
        self.refresh()
        if message:
            self.toast.show(message)
        return True

    def save(self):
        try:
            storage.save(self.book, self.settings)
        except OSError as error:
            self.toast.show(f"Couldn't save: {error}", "error")

    def save_task(self, task, is_new, celebrate=False):
        origin = self.list_view.card_pos.get(task.id)
        task.done_on = (task.done_on or self.today().isoformat()) if task.done else ""
        if not self.change(lambda: self.book.save_task(task)):
            self.panel.show_error(self.last_error)
            return
        self.selected_id = task.id
        self.panel.show_task(self.book.get(task.id))
        self.refresh()
        if celebrate:
            self.list_view.celebrate(task.id, origin)
            self.toast.show(f"Nice work! “{task.title}” is done.", "success",
                            action=self.undo)
        elif not task.done:
            self.toast.show("Task added." if is_new else "Saved.")

    def toggle_done(self, task_id):
        task = self.book.get(task_id)
        done = not task.done
        origin = self.list_view.card_pos.get(task_id)  # where the card was before it moved
        if not self.change(lambda: self.book.set_done(task_id, done, self.today())):
            return
        if self.selected_id == task_id:
            self.panel.show_task(self.book.get(task_id))
        if done:
            self.list_view.celebrate(task_id, origin)
            self.toast.show(f"Nice work! “{task.title}” is done.", "success",
                            action=self.undo)
        else:
            self.toast.show("Moved back to your list.")

    def delete_task(self, task_id):
        title = self.book.get(task_id).title
        if self.change(lambda: self.book.delete_task(task_id)):
            self.close_panel()
            self.toast.show(f"Deleted “{title}”.", action=self.undo)

    def undo(self):
        restored = self.history.undo(self.book)
        if restored is None:
            self.toast.show("Nothing to undo.")
            return
        self.after_history(restored, "Undone.")

    def redo(self):
        restored = self.history.redo(self.book)
        if restored is None:
            self.toast.show("Nothing to redo.")
            return
        self.after_history(restored, "Redone.")

    def after_history(self, book, message):
        self.book = book
        if self.subject_filter not in self.book.subjects:
            self.subject_filter = None
        task = self.book.get(self.selected_id)
        if task:
            self.panel.show_task(task)
        elif self.panel.mode == "task" and not getattr(self.panel, "is_new", False):
            self.close_panel()
        self.save()
        self.refresh()
        self.toast.show(message)

    # ================= Subjects and Timetable link =================

    def manage_subjects(self):
        dialog = SubjectsDialog(self.root, self)
        dialog.wait_window()
        # Rebuild the editor so its subject list is up to date (keeps what was typed)
        if self.panel.mode == "task" and self.panel.winfo_exists():
            self.panel.sync_draft()
            if self.panel.draft.subject_id not in self.book.subjects:
                self.panel.draft.subject_id = None
            self.panel.build_editor()
        self.refresh()

    def import_from_timetable(self):
        guess = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             "..", "timetable")
        path = filedialog.askopenfilename(
            title="Choose timetable.json from the Timetable app",
            initialdir=os.path.normpath(guess) if os.path.isdir(guess) else None,
            filetypes=[("Timetable data", "timetable.json"), ("JSON files", "*.json")])
        if not path:
            return
        self.link_timetable(path)

    def link_timetable(self, path):
        try:
            timetable = read_timetable(path)
        except ValueError as error:
            self.toast.show(str(error), "error")
            return False
        added = []
        self.settings["timetable_path"] = path
        self.change(lambda: added.append(import_subjects(self.book, timetable)))
        n = added[0] if added else 0
        self.toast.show(f"Linked your Timetable. {n} new subject{'s' if n != 1 else ''} "
                        "imported.", "success")
        return True

    def next_lesson_for(self, subject_name):
        path = self.settings.get("timetable_path")
        if not path:
            return None, "Link your Timetable first: Subjects → Import from Timetable."
        try:
            timetable = read_timetable(path)
        except ValueError:
            return None, "Couldn't open your timetable.json. Link it again in Subjects."
        day = next_lesson(timetable, subject_name, self.today())
        if day is None:
            return None, f"No {subject_name} lessons found in your timetable."
        return day, ""

    # ================= Other =================

    def startup_reminder(self):
        counts = self.book.summary(self.today())
        parts = []
        if counts["overdue"]:
            parts.append(f"{counts['overdue']} overdue")
        if counts["today"]:
            parts.append(f"{counts['today']} due today")
        if parts:
            self.toast.show("Heads up: " + " and ".join(parts) + ".", ms=4500)

    def toggle_theme(self):
        name = "sunny" if self.theme["name"] == "night" else "night"
        self.theme = THEMES[name]
        self.settings["theme"] = name
        self.save()
        self.build_ui()
