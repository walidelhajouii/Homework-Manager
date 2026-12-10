"""The detail panel on the right: task editor, day overview, or a friendly welcome."""

import copy
import tkinter as tk
from datetime import timedelta
from tkinter import ttk

from models import HomeworkBook, Task, friendly_date, parse_date, days_word
from ui.list_view import icon_text
from ui.theme import (FONT, FONT_BOLD, FONT_CARD, FONT_H2, FONT_SMALL, FONT_TINY,
                      PRIORITY_COLORS, mix, subject_colors)
from ui.widgets import LinkLabel, Pill, ScrollFrame, rounded_rect, styled_entry

PANEL_W = 390


class Panel(tk.Frame):
    def __init__(self, parent, app):
        th = app.theme
        super().__init__(parent, bg=th["card"], width=PANEL_W,
                         highlightthickness=1, highlightbackground=th["card_border"])
        self.app = app
        self.pack_propagate(False)
        self.scroller = ScrollFrame(self, th["card"])
        self.scroller.pack(fill="both", expand=True)
        self.body = self.scroller.inner
        self.mode = None
        self.draft = None

    def clear(self):
        for child in self.body.winfo_children():
            child.destroy()
        self.scroller.to_top()

    def section(self, text):
        th = self.app.theme
        tk.Label(self.body, text=text, font=FONT_BOLD, bg=th["card"],
                 fg=th["subtext"]).pack(anchor="w", padx=22, pady=(14, 6))

    # ================= Welcome =================

    def show_empty(self):
        self.mode, self.draft = "empty", None
        self.clear()
        th = self.app.theme
        art = tk.Canvas(self.body, width=PANEL_W - 4, height=220, bg=th["card"],
                        highlightthickness=0)
        art.pack(pady=(30, 0))
        cx = (PANEL_W - 4) / 2
        art.create_oval(cx - 90, 20, cx + 90, 200, fill=th["primary_soft"], outline="")
        rounded_rect(art, cx - 46, 56, cx + 46, 170, r=12, fill=th["card"],
                     outline=th["card_border"], width=2)
        for i, color in enumerate((th["tiles"]["done"][1], th["primary"],
                                   th["tiles"]["today"][1])):
            y = 82 + i * 26
            art.create_oval(cx - 30, y - 6, cx - 18, y + 6, fill=color, outline="")
            rounded_rect(art, cx - 10, y - 4, cx + 30 - i * 8, y + 4, r=4,
                         fill=th["card_border"], outline="")
        art.create_oval(cx + 34, 40, cx + 64, 70, fill=th["tiles"]["today"][0], outline="")
        art.create_text(cx + 49, 55, text="★", fill=th["tiles"]["today"][1], font=FONT_BOLD)

        tk.Label(self.body, text="Ready when you are", font=FONT_H2, bg=th["card"],
                 fg=th["text"]).pack(pady=(16, 4))
        tk.Label(self.body, text="Pick a task to see its details,\nor add a new one.",
                 font=FONT, bg=th["card"], fg=th["subtext"], justify="center").pack()
        Pill(self.body, "+ New task", self.app.new_task, th["primary"], th["on_primary"],
             th["card"]).pack(pady=18)
        tk.Label(self.body, text="Ctrl+N  new task     Ctrl+F  search\n"
                                 "Ctrl+Z  undo     Ctrl+Y  redo",
                 font=FONT_TINY, bg=th["card"], fg=th["muted"],
                 justify="center").pack(pady=(10, 0))

    # ================= Day overview (calendar) =================

    def show_day(self, day):
        self.mode, self.draft = "day", None
        self.clear()
        th, app = self.app.theme, self.app
        today = app.today()
        tk.Label(self.body, text=day.strftime("%A"), font=FONT_SMALL, bg=th["card"],
                 fg=th["subtext"]).pack(anchor="w", padx=22, pady=(22, 0))
        title = f"{day.day} {day.strftime('%B')}"
        if day == today:
            title += " · Today"
        tk.Label(self.body, text=title, font=FONT_H2, bg=th["card"],
                 fg=th["text"]).pack(anchor="w", padx=22)

        tasks = app.book.tasks_on(day)
        if not tasks:
            tk.Label(self.body, text="Nothing due on this day.", font=FONT, bg=th["card"],
                     fg=th["subtext"]).pack(anchor="w", padx=22, pady=16)
        for task in tasks:
            self.day_row(task, today)
        Pill(self.body, "+ Add task for this day", lambda: app.new_task(due=day),
             th["primary"], th["on_primary"], th["card"]).pack(anchor="w", padx=22, pady=18)

    def day_row(self, task, today):
        th, app = self.app.theme, self.app
        subject = app.book.subjects.get(task.subject_id)
        soft, strong = (subject_colors(subject.color, th) if subject
                        else th["tiles"]["later"])
        bg = th["exam_bg"] if task.kind == "exam" and not task.done else th["input"]
        row = tk.Frame(self.body, bg=bg, padx=10, pady=8, cursor="hand2")
        row.pack(fill="x", padx=22, pady=4)
        dot = tk.Canvas(row, width=30, height=30, bg=bg, highlightthickness=0)
        dot.create_oval(1, 1, 29, 29, fill=soft, outline="")
        dot.create_text(15, 15, text=icon_text(subject) if subject else "•", fill=strong,
                        font=FONT_SMALL)
        dot.pack(side="left", padx=(0, 10))
        text = tk.Frame(row, bg=bg)
        text.pack(side="left", fill="x", expand=True)
        title_font = (FONT_BOLD[0], FONT_BOLD[1], "bold overstrike") if task.done else FONT_BOLD
        tk.Label(text, text=task.title, font=title_font, bg=bg,
                 fg=th["muted"] if task.done else th["text"], anchor="w").pack(fill="x")
        kind = "Exam" if task.kind == "exam" else f"{task.priority.capitalize()} priority"
        line = " · ".join(x for x in (subject.name if subject else "", kind,
                                      "Done" if task.done else "") if x)
        tk.Label(text, text=line, font=FONT_TINY, bg=bg, fg=th["subtext"],
                 anchor="w").pack(fill="x")
        for widget in (row, dot, text, *text.winfo_children()):
            widget.bind("<Button-1>", lambda e, tid=task.id: app.open_task(tid))

    # ================= Task editor =================

    def show_task(self, task=None, due=None):
        """Edit an existing task, or start a new one (task=None)."""
        app = self.app
        self.is_new = task is None
        if task is None:
            subject_id = app.subject_filter if app.subject_filter in app.book.subjects else None
            task = Task("", subject_id, due.isoformat() if due else "")
        self.draft = copy.deepcopy(task)
        self.mode = "task"
        self.build_editor()

    def build_editor(self):
        self.clear()
        th, app, d = self.app.theme, self.app, self.draft
        card = th["card"]

        top = tk.Frame(self.body, bg=card)
        top.pack(fill="x", padx=22, pady=(20, 4))
        tk.Label(top, text="New task" if self.is_new else "Edit task", font=FONT_H2,
                 bg=card, fg=th["text"]).pack(side="left")
        LinkLabel(top, "✕", self.app.close_panel, th["subtext"], card,
                  font=FONT_CARD).pack(side="right")

        # Title
        self.title_entry = styled_entry(self.body, th, font=FONT_CARD)
        self.title_entry.insert(0, d.title)
        self.title_entry.pack(fill="x", padx=22, pady=(8, 0), ipady=8)
        self.title_entry.bind("<Return>", lambda e: self.save())
        if self.is_new:
            self.title_entry.focus_set()

        # Homework / exam
        self.section("Type")
        self.kind_row = tk.Frame(self.body, bg=card)
        self.kind_row.pack(anchor="w", padx=22)
        self.draw_kind_row()

        # Subject
        self.section("Subject")
        row = tk.Frame(self.body, bg=card)
        row.pack(fill="x", padx=22)
        subjects = sorted(app.book.subjects.values(), key=lambda s: s.name.lower())
        self.subject_ids = [None] + [s.id for s in subjects]
        names = ["No subject"] + [s.name for s in subjects]
        self.subject_var = tk.StringVar(value=names[self.subject_ids.index(d.subject_id)]
                                        if d.subject_id in self.subject_ids else names[0])
        combo = ttk.Combobox(row, values=names, textvariable=self.subject_var,
                             state="readonly", font=FONT, width=22)
        combo.pack(side="left", ipady=4)
        LinkLabel(row, "Manage", app.manage_subjects, th["primary"], card,
                  font=FONT_BOLD).pack(side="left", padx=12)

        # Due date
        self.section("Due date")
        row = tk.Frame(self.body, bg=card)
        row.pack(fill="x", padx=22)
        self.due_var = tk.StringVar(value=d.due)
        due_entry = styled_entry(row, th, width=14)
        due_entry.config(textvariable=self.due_var)
        due_entry.pack(side="left", ipady=6)
        self.due_hint = tk.Label(row, text="", font=FONT_SMALL, bg=card, fg=th["subtext"])
        self.due_hint.pack(side="left", padx=10)
        self.due_var.trace_add("write", lambda *_: self.update_due_hint())
        self.update_due_hint()

        quick = tk.Frame(self.body, bg=card)
        quick.pack(fill="x", padx=22, pady=(8, 0))
        today = app.today()
        for label, value in (("Today", today), ("Tomorrow", today + timedelta(days=1)),
                             ("Next lesson", "next"), ("+1 week", today + timedelta(days=7))):
            Pill(quick, label, lambda v=value: self.set_due(v), th["input"], th["text"],
                 card, font=FONT_SMALL, padx=10, pady=4,
                 outline=th["input_border"]).pack(side="left", padx=(0, 6))

        # Priority
        self.section("Priority")
        self.priority_row = tk.Frame(self.body, bg=card)
        self.priority_row.pack(anchor="w", padx=22)
        self.draw_priority_row()

        # Checklist
        self.section("Checklist")
        self.checklist_frame = tk.Frame(self.body, bg=card)
        self.checklist_frame.pack(fill="x", padx=22)
        self.draw_checklist()
        self.step_entry = styled_entry(self.body, th)
        self.step_entry.pack(fill="x", padx=22, pady=(6, 0), ipady=5)
        self.step_entry.bind("<Return>", lambda e: self.add_step())
        # Placeholder text is a separate label, so it can never end up in a step
        self.step_hint = tk.Label(self.body, text="Add a step and press Enter", font=FONT,
                                  bg=th["input"], fg=th["muted"], cursor="xterm")
        self.step_hint.bind("<Button-1>", lambda e: self.step_entry.focus_set())
        self.step_entry.bind("<FocusIn>", lambda e: self.step_hint.place_forget())
        self.step_entry.bind("<FocusOut>", lambda e: self.update_step_hint())
        self.step_entry.bind("<KeyRelease>", lambda e: self.update_step_hint(), add="+")
        self.after_idle(self.update_step_hint)

        # Notes
        self.section("Notes")
        self.notes = tk.Text(self.body, height=4, font=FONT, bg=th["input"], fg=th["text"],
                             insertbackground=th["text"], relief="flat", wrap="word",
                             highlightthickness=1, highlightbackground=th["input_border"],
                             highlightcolor=th["primary"], padx=8, pady=6)
        self.notes.insert("1.0", d.notes)
        self.notes.pack(fill="x", padx=22)

        self.error = tk.Label(self.body, text="", font=FONT_SMALL, bg=card, fg=th["danger"],
                              wraplength=PANEL_W - 50, justify="left")
        self.error.pack(anchor="w", padx=22, pady=(8, 0))

        # Buttons
        buttons = tk.Frame(self.body, bg=card)
        buttons.pack(fill="x", padx=22, pady=(4, 24))
        Pill(buttons, "Save" if not self.is_new else "Add task", self.save, th["primary"],
             th["on_primary"], card).pack(side="left")
        if not self.is_new:
            done_bg, done_fg = th["tiles"]["done"]
            Pill(buttons, "Mark as not done" if d.done else "✓ Mark as done",
                 self.toggle_done, done_bg, done_fg, card).pack(side="left", padx=8)
            LinkLabel(buttons, "Delete", lambda: app.delete_task(d.id), th["danger"], card,
                      font=FONT_BOLD).pack(side="right")

    # ----- Small parts of the editor -----

    def draw_kind_row(self):
        th = self.app.theme
        for child in self.kind_row.winfo_children():
            child.destroy()
        for kind, label in (("homework", "✎ Homework"), ("exam", "★ Exam")):
            active = self.draft.kind == kind
            Pill(self.kind_row, label, lambda k=kind: self.set_kind(k),
                 th["primary"] if active else th["input"],
                 th["on_primary"] if active else th["text"], th["card"],
                 outline="" if active else th["input_border"]).pack(side="left", padx=(0, 6))

    def set_kind(self, kind):
        self.draft.kind = kind
        self.draw_kind_row()

    def draw_priority_row(self):
        th = self.app.theme
        for child in self.priority_row.winfo_children():
            child.destroy()
        for priority in ("low", "medium", "high"):
            active = self.draft.priority == priority
            color = PRIORITY_COLORS[priority]
            Pill(self.priority_row, priority.capitalize(),
                 lambda p=priority: self.set_priority(p),
                 color if active else th["input"],
                 "#ffffff" if active else th["text"], th["card"],
                 outline="" if active else th["input_border"]).pack(side="left", padx=(0, 6))

    def set_priority(self, priority):
        self.draft.priority = priority
        self.draw_priority_row()

    def draw_checklist(self):
        th = self.app.theme
        for child in self.checklist_frame.winfo_children():
            child.destroy()
        if not self.draft.checklist:
            tk.Label(self.checklist_frame, text="Break big tasks into small steps.",
                     font=FONT_SMALL, bg=th["card"], fg=th["muted"]).pack(anchor="w")
        for i, item in enumerate(self.draft.checklist):
            row = tk.Frame(self.checklist_frame, bg=th["card"])
            row.pack(fill="x", pady=2)
            box = tk.Canvas(row, width=22, height=22, bg=th["card"], highlightthickness=0,
                            cursor="hand2")
            if item["done"]:
                box.create_oval(2, 2, 20, 20, fill=th["success"], outline="")
                box.create_text(11, 11, text="✓", fill=th["card"], font=FONT_TINY)
            else:
                box.create_oval(2, 2, 20, 20, outline=th["muted"], width=2)
            box.pack(side="left")
            box.bind("<Button-1>", lambda e, i=i: self.toggle_step(i))
            font = (FONT[0], FONT[1], "overstrike") if item["done"] else FONT
            tk.Label(row, text=item["text"], font=font, bg=th["card"],
                     fg=th["muted"] if item["done"] else th["text"], anchor="w",
                     wraplength=PANEL_W - 110, justify="left").pack(side="left", padx=8,
                                                                 fill="x", expand=True)
            LinkLabel(row, "✕", lambda i=i: self.remove_step(i), th["muted"],
                      th["card"], font=FONT_SMALL).pack(side="right")

    def update_step_hint(self):
        if not self.step_entry.winfo_exists():
            return
        if self.step_entry.get() or self.focus_get() == self.step_entry:
            self.step_hint.place_forget()
        else:
            self.step_hint.place(in_=self.step_entry, x=6, rely=0.5, anchor="w")

    def add_step(self):
        text = self.step_entry.get().strip()
        if text:
            self.draft.checklist.append({"text": text, "done": False})
            self.step_entry.delete(0, "end")
            self.draw_checklist()

    def toggle_step(self, index):
        self.draft.checklist[index]["done"] = not self.draft.checklist[index]["done"]
        self.draw_checklist()

    def remove_step(self, index):
        del self.draft.checklist[index]
        self.draw_checklist()

    def set_due(self, value):
        if value == "next":
            name = self.subject_var.get()
            if name == "No subject":
                self.show_error("Choose a subject first.")
                return
            day, message = self.app.next_lesson_for(name)
            if day is None:
                self.show_error(message)
                return
            value = day
        self.due_var.set(value.isoformat())
        self.show_error("")

    def update_due_hint(self):
        th, today = self.app.theme, self.app.today()
        try:
            day = parse_date(self.due_var.get(), today)
        except ValueError:
            self.due_hint.config(text="Use 2026-11-20 or 20.11.2026", fg=th["danger"])
            return
        if day is None:
            self.due_hint.config(text="No due date", fg=th["subtext"])
            return
        delta = (day - today).days
        when = (f"in {days_word(delta)}" if delta > 1 else
                f"{days_word(-delta)} ago" if delta < -1 else "")
        label = f"{day.strftime('%a')} {day.day} {day.strftime('%b')}"
        if friendly_date(day, today) in ("Today", "Tomorrow", "Yesterday"):
            label = friendly_date(day, today)
        self.due_hint.config(text=f"{label} {('· ' + when) if when else ''}".strip(),
                             fg=th["danger"] if delta < 0 else th["subtext"])

    def show_error(self, message):
        self.error.config(text=message)

    # ----- Saving -----

    def collect(self):
        """Copy the widget values into the draft. Returns False if something is invalid."""
        d = self.draft
        d.title = self.title_entry.get().strip()
        if not d.title:
            self.show_error("Give the task a title.")
            self.title_entry.focus_set()
            return False
        try:
            due = parse_date(self.due_var.get(), self.app.today())
        except ValueError as error:
            self.show_error(str(error))
            return False
        d.due = due.isoformat() if due else ""
        names = ["No subject"] + [self.app.book.subjects[s].name for s in self.subject_ids[1:]]
        d.subject_id = self.subject_ids[names.index(self.subject_var.get())]
        d.notes = self.notes.get("1.0", "end").strip()
        # A step typed but not yet added with Enter still counts
        self.add_step()
        return True

    def sync_draft(self):
        """Copy what's typed into the draft without checking it (used before a rebuild)."""
        d = self.draft
        d.title = self.title_entry.get()
        d.due = self.due_var.get()
        d.notes = self.notes.get("1.0", "end").strip()
        name = self.subject_var.get()
        d.subject_id = next((s.id for s in self.app.book.subjects.values()
                             if s.name == name), None)

    def save(self):
        if self.collect():
            self.app.save_task(copy.deepcopy(self.draft), is_new=self.is_new)

    def toggle_done(self):
        if self.collect():
            self.draft.done = not self.draft.done
            self.app.save_task(copy.deepcopy(self.draft), is_new=False,
                               celebrate=self.draft.done)
