"""Reusable drawing helpers and widgets."""

import tkinter as tk
import tkinter.font as tkfont

from ui.theme import FONT, FONT_BOLD, mix


def rounded_rect(canvas, x1, y1, x2, y2, r=10, **kwargs):
    """Draw a rounded rectangle on a canvas (a smoothed polygon)."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
              x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(points, smooth=True, **kwargs)


def fit_text(text, font, max_width):
    """Shorten text with '…' so it fits in max_width pixels."""
    f = tkfont.Font(font=font)
    if f.measure(text) <= max_width:
        return text
    while text and f.measure(text + "…") > max_width:
        text = text[:-1]
    return text + "…"


class Pill(tk.Canvas):
    """A rounded, colored button."""

    def __init__(self, parent, text, command, bg, fg, parent_bg, font=FONT_BOLD,
                 padx=14, pady=7, hover=None, outline=""):
        f = tkfont.Font(font=font)
        width = f.measure(text) + padx * 2
        height = f.metrics("linespace") + pady * 2
        super().__init__(parent, width=width, height=height, bg=parent_bg,
                         highlightthickness=0, cursor="hand2")
        self.command = command
        self.bg, self.hover_bg = bg, hover or mix(bg, fg, 0.12)
        self.shape = rounded_rect(self, 1, 1, width - 1, height - 1, r=height / 2,
                                  fill=bg, outline=outline)
        self.create_text(width / 2, height / 2, text=text, fill=fg, font=font)
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Enter>", lambda e: self.itemconfig(self.shape, fill=self.hover_bg))
        self.bind("<Leave>", lambda e: self.itemconfig(self.shape, fill=self.bg))


class LinkLabel(tk.Label):
    """Clickable text."""

    def __init__(self, parent, text, command, fg, bg, font=FONT):
        super().__init__(parent, text=text, fg=fg, bg=bg, font=font, cursor="hand2")
        self.bind("<Button-1>", lambda e: command())


def styled_entry(parent, theme, font=FONT, width=20):
    return tk.Entry(parent, font=font, bg=theme["input"], fg=theme["text"], width=width,
                    insertbackground=theme["text"], relief="flat", highlightthickness=1,
                    highlightbackground=theme["input_border"],
                    highlightcolor=theme["primary"])


class ScrollFrame(tk.Frame):
    """A frame that scrolls with the mouse wheel. Put widgets in `self.inner`."""

    def __init__(self, parent, bg):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.window = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.pack(fill="both", expand=True)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=(0, 0, self.inner.winfo_reqwidth(), self.inner.winfo_reqheight())))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self.window, width=e.width))
        bind_wheel(self, self.scroll)

    def scroll(self, step):
        if self.inner.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(step, "units")

    def to_top(self):
        self.canvas.yview_moveto(0)


def bind_wheel(widget, scroll):
    """Scroll with the mouse wheel while the pointer is over `widget`."""
    def on(_):
        widget.bind_all("<MouseWheel>", lambda e: scroll(-1 if e.delta > 0 else 1))
        widget.bind_all("<Button-4>", lambda e: scroll(-1))
        widget.bind_all("<Button-5>", lambda e: scroll(1))

    def off(_):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.unbind_all(seq)

    widget.bind("<Enter>", on, add="+")
    widget.bind("<Leave>", off, add="+")
