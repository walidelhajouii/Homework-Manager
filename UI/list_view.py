"""The main list: weekly progress, summary tiles, subject chips and task cards.

Everything is drawn on one Canvas so it can have rounded, colorful shapes.
Clickable areas are stored in self.hits and checked on every click.
"""

import math
import random
import tkinter as tk
import tkinter.font as tkfont

from models import GROUP_TITLES, GROUPS, HomeworkBook
from ui.theme import (FONT, FONT_BIG, FONT_BOLD, FONT_CARD, FONT_H2, FONT_SMALL,
                      FONT_TINY, PRIORITY_COLORS, mix, subject_colors)
from ui.widgets import bind_wheel, fit_text, rounded_rect

PAD = 24
CARD_H = 68
TILES = [("overdue", "!", "Overdue"), ("today", "☀", "Today"),
         ("week", "▦", "This week"), ("done", "✓", "Done")]


class ListView(tk.Canvas):
    def __init__(self, parent, app):
        super().__init__(parent, bg=app.theme["bg"], highlightthickness=0)
        self.app = app
        self.hits = []          # (x1, y1, x2, y2, kind, value)
        self.hover = None       # (kind, value) under the mouse
        self.confetti = []      # particles of the celebration animation
        self.card_pos = {}      # task id -> (check x, check y), for the confetti
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Button-1>", self.on_click)
        self.bind("<Motion>", self.on_motion)
        self.bind("<Leave>", lambda e: self.set_hover(None))
        bind_wheel(self, self.scroll)

    # ================= Drawing =================

    def redraw(self):
        self.delete("all")
        self.hits = []
        self.card_pos = {}
        app, th = self.app, self.app.theme
        width = max(self.winfo_width(), 400)
        right = width - PAD
        today = app.today()
        book = app.book
        y = 18

        # --- Weekly progress ---
        done, total = book.week_progress(today)
        self.create_text(PAD, y, text="This week", anchor="w", fill=th["subtext"], font=FONT)
        label = f"{done} of {total} done" if total else "Nothing due this week"
        self.create_text(right, y, text=label, anchor="e", fill=th["text"], font=FONT_BOLD)
        y += 16
        rounded_rect(self, PAD, y, right, y + 12, r=6, fill=th["primary_soft"], outline="")
        if total and done:
            fill_to = PAD + (right - PAD) * done / total
            rounded_rect(self, PAD, y, max(fill_to, PAD + 12), y + 12, r=6,
                         fill=th["primary"], outline="")
        y += 30

        # --- Summary tiles (click to filter) ---
        counts = book.summary(today)
        gap = 12
        tile_w = (right - PAD - gap * 3) / 4
        tile_h = 100
        for i, (key, icon, title) in enumerate(TILES):
            x1 = PAD + i * (tile_w + gap)
            bg, fg = th["tiles"][key]
            selected = app.status_filter == key
            hovered = self.hover == ("tile", key)
            fill = mix(bg, fg, 0.08) if hovered else bg
            rounded_rect(self, x1, y, x1 + tile_w, y + tile_h, r=16, fill=fill,
                         outline=fg if selected else "", width=2 if selected else 0)
            self.create_oval(x1 + 14, y + 12, x1 + 40, y + 38, fill=mix(bg, fg, 0.15),
                             outline="")
            self.create_text(x1 + 27, y + 25, text=icon, fill=fg, font=FONT_BOLD)
            self.create_text(x1 + 14, y + 62, text=str(counts[key]), anchor="w",
                             fill=fg, font=FONT_BIG)
            self.create_text(x1 + 14, y + 86, text=title, anchor="w", fill=fg, font=FONT_SMALL)
            if selected:
                self.create_text(x1 + tile_w - 12, y + 16, text="✕", anchor="e",
                                 fill=fg, font=FONT_SMALL)
            self.hits.append((x1, y, x1 + tile_w, y + tile_h, "tile", key))
        y += tile_h + 16

        # --- Subject chips ---
        y = self.draw_chips(y, right)

        # --- Task groups ---
        search = app.search_text()
        subject_filter = app.subject_filter
        if app.status_filter == "done":
            groups = {}
        else:
            groups = book.grouped(today, app.status_filter, subject_filter, search)
        for group in GROUPS:
            tasks = groups.get(group)
            if not tasks:
                continue
            color = th["tiles"][group][1] if group != "later" else th["text"]
            self.create_text(PAD, y + 10, text=GROUP_TITLES[group], anchor="w",
                             fill=color, font=FONT_H2)
            self.create_text(PAD + tkfont.Font(font=FONT_H2).measure(GROUP_TITLES[group]) + 8,
                             y + 11, text=str(len(tasks)), anchor="w",
                             fill=th["subtext"], font=FONT_SMALL)
            y += 28
            for task in tasks:
                self.draw_card(task, y, right, today)
                y += CARD_H + 10
            y += 8

        # --- Done section ---
        done_tasks = book.done_tasks(subject_filter, search)
        show_done = app.show_done or app.status_filter == "done"
        if not groups:
            y = self.draw_empty_state(y, right, has_tasks=bool(book.tasks),
                                      filtered=bool(app.status_filter or subject_filter or search))
        if done_tasks and app.status_filter in (None, "done"):
            self.create_text(PAD, y + 10, text=f"Done  {len(done_tasks)}", anchor="w",
                             fill=th["tiles"]["done"][1], font=FONT_H2)
            if app.status_filter != "done":
                toggle = "Hide" if show_done else "Show"
                tx = right
                self.create_text(tx, y + 10, text=toggle, anchor="e", fill=th["primary"],
                                 font=FONT_BOLD)
                self.hits.append((tx - 50, y - 2, tx, y + 22, "toggle_done", None))
            y += 28
            if show_done:
                for task in done_tasks[:50]:
                    self.draw_card(task, y, right, today)
                    y += CARD_H + 10

        self.configure(scrollregion=(0, 0, width, y + 30))
        self.draw_confetti()

    def draw_chips(self, y, right):
        th, app = self.app.theme, self.app
        subjects = sorted(app.book.subjects.values(), key=lambda s: s.name.lower())
        if not subjects:
            return y
        font = tkfont.Font(font=FONT_BOLD)
        x = PAD
        chips = [(None, "All subjects", None)] + [(s.id, s.name, s) for s in subjects]
        for subject_id, name, subject in chips:
            text_w = font.measure(name)
            chip_w = text_w + (52 if subject else 28)
            if x + chip_w > right and x > PAD:
                x = PAD
                y += 40
            selected = app.subject_filter == subject_id
            if subject:
                soft, strong = subject_colors(subject.color, th)
            else:
                soft, strong = th["primary_soft"], th["primary"]
            hovered = self.hover == ("chip", subject_id)
            if selected:
                fill, fg, outline = strong, th["card"], ""
            else:
                fill = mix(th["card"], soft, 0.6) if hovered else th["card"]
                fg, outline = th["text"], th["card_border"]
            rounded_rect(self, x, y, x + chip_w, y + 32, r=16, fill=fill, outline=outline)
            tx = x + 14
            if subject:
                self.create_oval(x + 8, y + 6, x + 28, y + 26,
                                 fill=th["card"] if selected else soft, outline="")
                self.create_text(x + 18, y + 16, text=icon_text(subject), fill=strong,
                                 font=FONT_TINY)
                tx = x + 36
            self.create_text(tx, y + 16, text=name, anchor="w", fill=fg, font=FONT_BOLD)
            self.hits.append((x, y, x + chip_w, y + 32, "chip", subject_id))
            x += chip_w + 8
        return y + 50

    def draw_card(self, task, y, right, today):
        th, app = self.app.theme, self.app
        x1, x2, y2 = PAD, right, y + CARD_H
        subject = app.book.subjects.get(task.subject_id)
        status = HomeworkBook.status(task, today)
        is_exam = task.kind == "exam"
        selected = app.selected_id == task.id
        hovered = self.hover in (("card", task.id), ("check", task.id))

        bg = th["exam_bg"] if is_exam and not task.done else th["card"]
        border = th["exam_border"] if is_exam and not task.done else th["card_border"]
        if hovered and not selected:
            border = mix(border, th["primary"], 0.4)
        if selected:
            border = th["primary"]
        rounded_rect(self, x1, y, x2, y2, r=16, fill=bg, outline=border,
                     width=2 if selected else 1)
        self.hits.append((x1, y, x2, y2, "card", task.id))

        # Check circle
        cx, cy = x1 + 26, y + CARD_H / 2
        self.card_pos[task.id] = (cx, cy)
        if task.done:
            self.create_oval(cx - 12, cy - 12, cx + 12, cy + 12, fill=th["success"], outline="")
            self.create_text(cx, cy, text="✓", fill=th["card"], font=FONT_BOLD)
        else:
            check_hover = self.hover == ("check", task.id)
            self.create_oval(cx - 12, cy - 12, cx + 12, cy + 12,
                             fill=th["tiles"]["done"][0] if check_hover else bg,
                             outline=th["success"] if check_hover else th["muted"], width=2)
            if check_hover:
                self.create_text(cx, cy, text="✓", fill=th["success"], font=FONT_BOLD)
        self.hits.append((cx - 16, cy - 16, cx + 16, cy + 16, "check", task.id))

        # Subject icon
        ix = x1 + 70
        if is_exam and not task.done:
            soft, strong = th["primary"], th["on_primary"]
        elif subject:
            soft, strong = subject_colors(subject.color, th)
        else:
            soft, strong = th["tiles"]["later"]
        if task.done:
            soft, strong = mix(soft, bg, 0.5), mix(strong, bg, 0.4)
        self.create_oval(ix - 19, cy - 19, ix + 19, cy + 19, fill=soft, outline="")
        self.create_text(ix, cy, text=icon_text(subject) if subject else "•", fill=strong,
                         font=FONT_BOLD)

        # Right side: due pill, or countdown for exams
        text_left = ix + 32
        right_edge = x2 - 16
        days = HomeworkBook.days_until(task, today)
        if is_exam and not task.done and days is not None and days >= 0:
            number = "Today" if days == 0 else str(days)
            self.create_text(right_edge - 20, cy - 7, text=number, fill=th["primary"],
                             font=FONT_BIG if days else FONT_CARD)
            if days:
                self.create_text(right_edge - 20, cy + 15, text="day" if days == 1 else "days",
                                 fill=th["primary"], font=FONT_TINY)
            right_edge -= 52
        else:
            label = HomeworkBook.due_label(task, today)
            pill_bg, pill_fg = th["tiles"].get(status, th["tiles"]["later"])
            if status == "later":
                pill_bg, pill_fg = th["input"], th["subtext"]
            pill_w = tkfont.Font(font=FONT_SMALL).measure(label) + 22
            rounded_rect(self, right_edge - pill_w, cy - 13, right_edge, cy + 13, r=13,
                         fill=pill_bg, outline="")
            self.create_text(right_edge - pill_w / 2, cy, text=label, fill=pill_fg,
                             font=FONT_SMALL)
            right_edge -= pill_w + 12

        # Title and second line
        max_w = right_edge - text_left
        title_font = (FONT_CARD[0], FONT_CARD[1], "bold overstrike") if task.done else FONT_CARD
        self.create_text(text_left, y + 22, text=fit_text(task.title, FONT_CARD, max_w),
                         anchor="w", font=title_font,
                         fill=th["muted"] if task.done else th["text"])
        done_steps, total_steps = task.progress()
        line_y = y + 46
        if total_steps and not task.done:
            bar_w = min(180, max_w - 50)
            rounded_rect(self, text_left, line_y - 4, text_left + bar_w, line_y + 4, r=4,
                         fill=th["input"], outline="")
            if done_steps:
                rounded_rect(self, text_left, line_y - 4,
                             text_left + max(8, bar_w * done_steps / total_steps), line_y + 4,
                             r=4, fill=subject_colors(subject.color, th)[1] if subject
                             else th["primary"], outline="")
            self.create_text(text_left + bar_w + 8, line_y, anchor="w",
                             text=f"{done_steps}/{total_steps}", fill=th["subtext"],
                             font=FONT_SMALL)
        else:
            parts = []
            if is_exam:
                parts.append("Exam")
            if subject:
                parts.append(subject.name)
            if not is_exam:
                parts.append(f"{task.priority.capitalize()} priority")
            if task.done and task.done_on:
                parts = ["Done"] + parts[:1]
            line = " · ".join(parts)
            dot_x = text_left
            if not task.done and not is_exam:
                self.create_oval(dot_x, line_y - 4, dot_x + 8, line_y + 4,
                                 fill=PRIORITY_COLORS[task.priority], outline="")
                dot_x += 14
            self.create_text(dot_x, line_y, text=fit_text(line, FONT_SMALL, max_w - 14),
                             anchor="w", fill=th["subtext"], font=FONT_SMALL)

    def draw_empty_state(self, y, right, has_tasks, filtered):
        th = self.app.theme
        cx = (PAD + right) / 2
        y += 30
        self.create_oval(cx - 46, y, cx + 46, y + 92, fill=th["tiles"]["done"][0], outline="")
        self.create_text(cx, y + 46, text="✓" if has_tasks and not filtered else "✎",
                         fill=th["tiles"]["done"][1], font=(FONT_BIG[0], 34, "bold"))
        y += 116
        if filtered:
            title, text = "Nothing here", "No tasks match your filters."
        elif has_tasks:
            title, text = "All done!", "Nothing left to do. Enjoy your free time."
        else:
            title, text = "Let's get started", "Add your first homework or exam."
        self.create_text(cx, y, text=title, fill=th["text"], font=FONT_H2)
        self.create_text(cx, y + 24, text=text, fill=th["subtext"], font=FONT)
        y += 50
        label = "Clear filters" if filtered else "+ New task"
        w = tkfont.Font(font=FONT_BOLD).measure(label) + 36
        hovered = self.hover == ("empty", None)
        rounded_rect(self, cx - w / 2, y, cx + w / 2, y + 38, r=19,
                     fill=mix(th["primary"], th["text"], 0.15) if hovered else th["primary"],
                     outline="")
        self.create_text(cx, y + 19, text=label, fill=th["on_primary"], font=FONT_BOLD)
        self.hits.append((cx - w / 2, y, cx + w / 2, y + 38, "empty", None))
        return y + 70

    # ================= Confetti =================

    def celebrate(self, task_id, origin=None):
        """Burst of confetti from the task's check circle."""
        if origin:
            x, y = origin
        elif task_id in self.card_pos:
            x, y = self.card_pos[task_id]
        else:
            x, y = self.canvasx(self.winfo_width() / 2), self.canvasy(120)
        colors = self.app.theme["confetti"]
        for _ in range(46):
            angle = random.uniform(-math.pi, 0)
            speed = random.uniform(4, 10)
            self.confetti.append({
                "x": x, "y": y, "vx": math.cos(angle) * speed * 1.4,
                "vy": math.sin(angle) * speed, "size": random.uniform(4, 8),
                "color": random.choice(colors), "life": random.randint(28, 44),
                "round": random.random() < 0.4,
            })
        if len(self.confetti) == 46:
            self.animate()

    def animate(self):
        for p in self.confetti:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vx"] *= 0.94
            p["vy"] += 0.55
            p["life"] -= 1
        self.confetti = [p for p in self.confetti if p["life"] > 0]
        self.draw_confetti()
        if self.confetti:
            self.after(25, self.animate)

    def draw_confetti(self):
        self.delete("confetti")
        for p in self.confetti:
            s = p["size"]
            shape = self.create_oval if p["round"] else self.create_rectangle
            shape(p["x"], p["y"], p["x"] + s, p["y"] + s * (1 if p["round"] else 0.6),
                  fill=p["color"], outline="", tags="confetti")

    # ================= Mouse =================

    def hit_at(self, event):
        x, y = self.canvasx(event.x), self.canvasy(event.y)
        for x1, y1, x2, y2, kind, value in reversed(self.hits):
            if x1 <= x <= x2 and y1 <= y <= y2:
                return kind, value
        return None

    def on_click(self, event):
        hit = self.hit_at(event)
        if not hit:
            return
        kind, value = hit
        app = self.app
        if kind == "check":
            app.toggle_done(value)
        elif kind == "card":
            app.open_task(value)
        elif kind == "tile":
            app.set_status_filter(value)
        elif kind == "chip":
            app.set_subject_filter(value)
        elif kind == "toggle_done":
            app.show_done = not app.show_done
            self.redraw()
        elif kind == "empty":
            if app.status_filter or app.subject_filter or app.search_text():
                app.clear_filters()
            else:
                app.new_task()

    def on_motion(self, event):
        self.set_hover(self.hit_at(event))

    def set_hover(self, hit):
        self.config(cursor="hand2" if hit else "")
        if hit != self.hover:
            self.hover = hit
            self.redraw()

    def scroll(self, step):
        top, bottom = self.yview()
        if bottom - top < 1:
            self.yview_scroll(step, "units")


def icon_text(subject):
    """The subject's icon, or its first letter."""
    return subject.icon or subject.name[:1].upper()
