"""Window for adding, editing, deleting and importing subjects."""

import tkinter as tk

from models import ICONS, guess_icon
from ui.theme import (FONT, FONT_BOLD, FONT_H2, FONT_SMALL, SUBJECT_COLORS, subject_colors)
from ui.widgets import LinkLabel, Pill, ScrollFrame, styled_entry


class SubjectsDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        th = app.theme
        self.title("Subjects")
        self.configure(bg=th["card"])
        self.geometry("540x780")
        self.minsize(500, 700)
        self.transient(parent)
        self.bind("<Escape>", lambda e: self.destroy())

        self.editing = None   # subject id being edited, or None for a new one
        self.color = "blue"
        self.icon = ""

        head = tk.Frame(self, bg=th["card"])
        head.pack(fill="x", padx=22, pady=(18, 6))
        tk.Label(head, text="Subjects", font=FONT_H2, bg=th["card"],
                 fg=th["text"]).pack(side="left")
        Pill(head, "Import from Timetable…", app.import_from_timetable, th["primary_soft"],
             th["primary"], th["card"], font=FONT_SMALL, padx=12, pady=5).pack(side="right")

        link = app.settings.get("timetable_path")
        info = ("Linked to your Timetable: 'Next lesson' works." if link else
                "Tip: import from the Timetable app to reuse your subjects and colors.")
        tk.Label(self, text=info, font=FONT_SMALL, bg=th["card"], fg=th["subtext"],
                 wraplength=470, justify="left").pack(anchor="w", padx=22)

        self.list = ScrollFrame(self, th["card"])
        self.list.pack(fill="both", expand=True, padx=22, pady=10)

        self.form = tk.Frame(self, bg=th["input"], padx=16, pady=14)
        self.form.pack(fill="x", side="bottom")
        self.refresh()
        self.start_new()

    # ----- List -----

    def refresh(self):
        th = self.app.theme
        for child in self.list.inner.winfo_children():
            child.destroy()
        subjects = sorted(self.app.book.subjects.values(), key=lambda s: s.name.lower())
        if not subjects:
            tk.Label(self.list.inner, text="No subjects yet. Add one below.", font=FONT,
                     bg=th["card"], fg=th["subtext"]).pack(anchor="w", pady=8)
        for s in subjects:
            soft, strong = subject_colors(s.color, th)
            row = tk.Frame(self.list.inner, bg=th["card"], pady=4)
            row.pack(fill="x")
            dot = tk.Canvas(row, width=34, height=34, bg=th["card"], highlightthickness=0)
            dot.create_oval(1, 1, 33, 33, fill=soft, outline="")
            dot.create_text(17, 17, text=s.icon or s.name[:1].upper(), fill=strong,
                            font=FONT_BOLD)
            dot.pack(side="left", padx=(0, 10))
            count = sum(1 for t in self.app.book.tasks if t.subject_id == s.id)
            text = tk.Frame(row, bg=th["card"])
            text.pack(side="left", fill="x", expand=True)
            tk.Label(text, text=s.name, font=FONT_BOLD, bg=th["card"], fg=th["text"],
                     anchor="w").pack(fill="x")
            tk.Label(text, text=f"{count} task{'s' if count != 1 else ''}", font=FONT_SMALL,
                     bg=th["card"], fg=th["subtext"], anchor="w").pack(fill="x")
            LinkLabel(row, "Delete", lambda sid=s.id: self.delete(sid), th["danger"],
                      th["card"], font=FONT_SMALL).pack(side="right", padx=(10, 0))
            LinkLabel(row, "Edit", lambda sid=s.id: self.start_edit(sid), th["primary"],
                      th["card"], font=FONT_BOLD).pack(side="right")

    # ----- Form -----

    def start_new(self):
        self.editing, self.color, self.icon = None, "blue", ""
        self.build_form("")

    def start_edit(self, subject_id):
        s = self.app.book.subjects[subject_id]
        self.editing, self.color, self.icon = subject_id, s.color, s.icon
        self.build_form(s.name)

    def build_form(self, name):
        th = self.app.theme
        bg = th["input"]
        for child in self.form.winfo_children():
            child.destroy()
        tk.Label(self.form, text="Edit subject" if self.editing else "New subject",
                 font=FONT_BOLD, bg=bg, fg=th["text"]).pack(anchor="w")
        self.name_entry = styled_entry(self.form, th, width=30)
        self.name_entry.config(bg=th["card"])
        self.name_entry.insert(0, name)
        self.name_entry.pack(fill="x", pady=(6, 10), ipady=5)
        self.name_entry.bind("<Return>", lambda e: self.save())
        self.name_entry.bind("<KeyRelease>", lambda e: self.auto_icon())

        tk.Label(self.form, text="Color", font=FONT_SMALL, bg=bg,
                 fg=th["subtext"]).pack(anchor="w")
        self.color_canvas = tk.Canvas(self.form, height=36, bg=bg, highlightthickness=0)
        self.color_canvas.pack(fill="x")
        self.color_canvas.bind("<Button-1>", self.pick_color)

        tk.Label(self.form, text="Icon", font=FONT_SMALL, bg=bg,
                 fg=th["subtext"]).pack(anchor="w", pady=(6, 0))
        self.icon_canvas = tk.Canvas(self.form, height=72, bg=bg, highlightthickness=0)
        self.icon_canvas.pack(fill="x")
        self.icon_canvas.bind("<Button-1>", self.pick_icon)
        self.draw_choices()

        self.error = tk.Label(self.form, text="", font=FONT_SMALL, bg=bg, fg=th["danger"])
        self.error.pack(anchor="w")
        buttons = tk.Frame(self.form, bg=bg)
        buttons.pack(fill="x")
        Pill(buttons, "Save" if self.editing else "Add subject", self.save, th["primary"],
             th["on_primary"], bg).pack(side="left")
        if self.editing:
            LinkLabel(buttons, "Cancel", self.start_new, th["subtext"], bg,
                      font=FONT_BOLD).pack(side="left", padx=12)

    def draw_choices(self):
        th = self.app.theme
        c = self.color_canvas
        c.delete("all")
        for i, name in enumerate(SUBJECT_COLORS):
            soft, strong = subject_colors(name, th)
            x = 4 + i * 40
            if name == self.color:
                c.create_oval(x - 2, 2, x + 32, 34, outline=th["text"], width=2)
            c.create_oval(x + 3, 7, x + 27, 29, fill=strong, outline="")

        soft, strong = subject_colors(self.color, th)
        c = self.icon_canvas
        c.delete("all")
        name = self.name_entry.get().strip() if hasattr(self, "name_entry") else ""
        choices = [""] + ICONS  # "" = first letter
        for i, icon in enumerate(choices):
            col, row = i % 9, i // 9
            x, y = 4 + col * 40, 2 + row * 36
            active = icon == self.icon
            c.create_oval(x, y, x + 32, y + 32, fill=soft if active else th["card"],
                          outline=strong if active else th["input_border"],
                          width=2 if active else 1)
            label = icon or (name[:1].upper() if name else "A")
            c.create_text(x + 16, y + 16, text=label, fill=strong if active else th["text"],
                          font=FONT_BOLD if len(label) == 1 else FONT_SMALL)

    def pick_color(self, event):
        index = int((event.x - 4) // 40)
        names = list(SUBJECT_COLORS)
        if 0 <= index < len(names):
            self.color = names[index]
            self.draw_choices()

    def pick_icon(self, event):
        col, row = int((event.x - 4) // 40), int((event.y - 2) // 36)
        index = row * 9 + col
        choices = [""] + ICONS
        if 0 <= col < 9 and 0 <= index < len(choices):
            self.icon = choices[index]
            self.icon_manual = True
            self.draw_choices()

    def auto_icon(self):
        """Suggest an icon from the name, until the user picks one themselves."""
        if not self.editing and not getattr(self, "icon_manual", False):
            self.icon = guess_icon(self.name_entry.get())
        self.draw_choices()

    def save(self):
        name = self.name_entry.get().strip()
        if not name:
            self.error.config(text="Enter a name.")
            return
        if self.editing:
            ok = self.app.change(lambda: self.app.book.update_subject(
                self.editing, name, self.color, self.icon), f"Updated {name}.")
        else:
            ok = self.app.change(lambda: self.app.book.add_subject(
                name, self.color, self.icon), f"Added {name}.")
        if ok:
            self.icon_manual = False
            self.refresh()
            self.start_new()
        else:
            self.error.config(text=self.app.last_error)

    def delete(self, subject_id):
        name = self.app.book.subjects[subject_id].name
        if self.app.change(lambda: self.app.book.delete_subject(subject_id),
                           f"Deleted {name}. Its tasks were kept."):
            if self.app.subject_filter == subject_id:
                self.app.subject_filter = None
                self.app.refresh()
            self.refresh()
            self.start_new()
