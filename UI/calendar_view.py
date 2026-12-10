"""Month calendar with colored task pills on each day."""

import calendar
import tkinter as tk
import tkinter.font as tkfont
from datetime import date, timedelta

from ui.theme import FONT, FONT_BOLD, FONT_H1, FONT_SMALL, FONT_TINY, mix, subject_colors
from ui.widgets import fit_text, rounded_rect

PAD = 24
GAP = 8


class CalendarView(tk.Canvas):
    def __init__(self, parent, app):
        super().__init__(parent, bg=app.theme["bg"], highlightthickness=0)
        self.app = app
        self.hits = []
        self.hover = None
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Button-1>", self.on_click)
        self.bind("<Motion>", self.on_motion)
        self.bind("<Leave>", lambda e: self.set_hover(None))

    def redraw(self):
        self.delete("all")
        self.hits = []
        app, th = self.app, self.app.theme
        width = max(self.winfo_width(), 400)
        height = max(self.winfo_height(), 400)
        right = width - PAD
        month = app.cal_month
        today = app.today()

        # Header: month name and navigation
        self.create_text(PAD, 34, text=month.strftime("%B %Y"), anchor="w",
                         fill=th["text"], font=FONT_H1)
        x = right
        for key, label in (("next", "›"), ("prev", "‹"), ("today", "Today")):
            font = FONT_BOLD if key == "today" else (FONT_BOLD[0], 16, "bold")
            w = tkfont.Font(font=FONT_BOLD).measure(label) + 30 if key == "today" else 38
            hovered = self.hover == ("nav", key)
            rounded_rect(self, x - w, 16, x, 52, r=18,
                         fill=th["primary_soft"] if hovered else th["card"],
                         outline=th["card_border"])
            self.create_text(x - w / 2, 34, text=label, fill=th["primary"], font=font)
            self.hits.append((x - w, 16, x, 52, "nav", key))
            x -= w + 8

        # Weekday names
        top = 72
        cell_w = (right - PAD - GAP * 6) / 7
        for i, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            self.create_text(PAD + i * (cell_w + GAP) + cell_w / 2, top + 8, text=name,
                             fill=th["subtext"], font=FONT_BOLD)
        top += 26

        # Day cells: 6 weeks starting on the Monday on/before the 1st
        first = month.replace(day=1)
        start = first - timedelta(days=first.weekday())
        cell_h = max(72, (height - top - 20 - GAP * 5) / 6)
        line_h = 20
        max_pills = max(1, int((cell_h - 34) // line_h))
        for week in range(6):
            for wd in range(7):
                day = start + timedelta(days=week * 7 + wd)
                x1 = PAD + wd * (cell_w + GAP)
                y1 = top + week * (cell_h + GAP)
                x2, y2 = x1 + cell_w, y1 + cell_h
                in_month = day.month == month.month
                selected = app.selected_day == day
                hovered = self.hover == ("day", day)
                fill = th["card"] if in_month else mix(th["bg"], th["card"], 0.4)
                if hovered:
                    fill = mix(fill, th["primary_soft"], 0.6)
                rounded_rect(self, x1, y1, x2, y2, r=14, fill=fill,
                             outline=th["primary"] if selected else th["card_border"],
                             width=2 if selected else 1)
                self.hits.append((x1, y1, x2, y2, "day", day))

                # Day number (today in a filled circle)
                num_color = th["text"] if in_month else th["muted"]
                if day == today:
                    self.create_oval(x1 + 6, y1 + 5, x1 + 30, y1 + 29,
                                     fill=th["primary"], outline="")
                    num_color = th["on_primary"]
                self.create_text(x1 + 18, y1 + 17, text=str(day.day), fill=num_color,
                                 font=FONT_BOLD)

                # Tasks as small colored pills
                tasks = app.book.tasks_on(day)
                shown = tasks if len(tasks) <= max_pills else tasks[:max_pills - 1]
                py = y1 + 34
                for task in shown:
                    subject = app.book.subjects.get(task.subject_id)
                    if task.kind == "exam" and not task.done:
                        bg, fg = th["primary"], th["on_primary"]
                    elif subject:
                        bg, fg = subject_colors(subject.color, th)
                    else:
                        bg, fg = th["tiles"]["later"]
                    if task.done:
                        bg, fg = mix(bg, fill, 0.6), mix(fg, fill, 0.5)
                    rounded_rect(self, x1 + 5, py, x2 - 5, py + line_h - 3, r=8,
                                 fill=bg, outline="")
                    prefix = "✓ " if task.done else ("★ " if task.kind == "exam" else "")
                    self.create_text(x1 + 11, py + (line_h - 3) / 2, anchor="w",
                                     text=fit_text(prefix + task.title, FONT_TINY, cell_w - 22),
                                     fill=fg, font=FONT_TINY)
                    py += line_h
                if len(tasks) > len(shown):
                    self.create_text(x1 + 11, py + 7, anchor="w",
                                     text=f"+{len(tasks) - len(shown)} more",
                                     fill=th["subtext"], font=FONT_TINY)

    # ----- Mouse -----

    def hit_at(self, event):
        for x1, y1, x2, y2, kind, value in reversed(self.hits):
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                return kind, value
        return None

    def on_click(self, event):
        hit = self.hit_at(event)
        if not hit:
            return
        kind, value = hit
        if kind == "day":
            self.app.select_day(value)
        elif kind == "nav":
            self.app.move_month(value)

    def on_motion(self, event):
        hit = self.hit_at(event)
        self.config(cursor="hand2" if hit else "")
        if hit != self.hover:
            self.set_hover(hit)

    def set_hover(self, hit):
        self.hover = hit
        self.redraw()


def add_months(day: date, months: int) -> date:
    month = day.month - 1 + months
    year = day.year + month // 12
    month = month % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))
