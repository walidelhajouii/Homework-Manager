"""Small messages that pop up at the bottom of the window and disappear."""

import tkinter as tk
import tkinter.font as tkfont

from ui.theme import FONT_BOLD
from ui.widgets import rounded_rect


class Toast:
    def __init__(self, root, theme):
        self.root = root
        self.theme = theme
        self.canvas = None
        self.timer = None

    def show(self, message, kind="info", action=None, action_label="Undo", ms=3200):
        """kind: 'info', 'success' or 'error'. `action` adds a clickable link."""
        self.hide()
        th = self.theme
        colors = {"info": (th["text"], th["card"]),
                  "success": (th["tiles"]["done"][1], th["card"]),
                  "error": (th["danger"], "#ffffff")}
        bg, fg = colors.get(kind, colors["info"])
        font = tkfont.Font(font=FONT_BOLD)
        width = font.measure(message) + 44
        if action:
            width += font.measure(action_label) + 24
        height = 44
        bg_under = th["bg"]
        self.canvas = tk.Canvas(self.root, width=width, height=height, bg=bg_under,
                                highlightthickness=0)
        rounded_rect(self.canvas, 0, 0, width, height, r=22, fill=bg, outline="")
        self.canvas.create_text(22, height / 2, text=message, anchor="w", fill=fg, font=FONT_BOLD)
        if action:
            link = self.canvas.create_text(width - 22, height / 2, text=action_label,
                                           anchor="e", fill=th["tiles"]["today"][0]
                                           if kind != "error" else "#ffffff",
                                           font=(FONT_BOLD[0], FONT_BOLD[1], "bold underline"))
            self.canvas.tag_bind(link, "<Button-1>", lambda e: (self.hide(), action()))
            self.canvas.tag_bind(link, "<Enter>", lambda e: self.canvas.config(cursor="hand2"))
            self.canvas.tag_bind(link, "<Leave>", lambda e: self.canvas.config(cursor=""))
        self.canvas.place(relx=0.5, rely=1.0, anchor="s", y=-22)
        self.canvas.tk.call("raise", self.canvas._w)  # Canvas.lift() means something else
        self.timer = self.root.after(ms, self.hide)

    def hide(self):
        if self.timer:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.canvas:
            self.canvas.destroy()
            self.canvas = None
