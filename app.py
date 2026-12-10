"""
Homework Manager - keep track of homework and exams, with a bright Tkinter GUI.

Run:  python3 app.py
"""

import tkinter as tk

from ui.main_window import HomeworkApp


def main():
    root = tk.Tk()
    HomeworkApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
