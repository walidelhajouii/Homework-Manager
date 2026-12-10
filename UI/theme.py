"""Colors and fonts. 'Sunny' is the bright default, 'Night' the dark option."""

SUNNY = {
    "name": "sunny",
    "bg": "#fff8ef",
    "card": "#ffffff",
    "card_border": "#f1e6d8",
    "text": "#3b3355",
    "subtext": "#7a7090",
    "muted": "#b3aac4",
    "primary": "#7c5cff",
    "on_primary": "#ffffff",
    "primary_soft": "#efe6ff",
    "input": "#fbf5ee",
    "input_border": "#eadfce",
    "danger": "#d63a4a",
    "success": "#1f9d5c",
    "exam_bg": "#f3edff",
    "exam_border": "#e3d8ff",
    "tiles": {
        "overdue": ("#ffe1dc", "#b4232f"),
        "today": ("#fff0b8", "#8a5a00"),
        "week": ("#dcecff", "#1d5bb5"),
        "done": ("#d6f5e3", "#17784a"),
        "later": ("#f1ece4", "#7a7090"),
    },
    "confetti": ["#7c5cff", "#ff6b6b", "#ffc93c", "#3b82f6", "#22c55e", "#ec4899", "#14b8a6"],
}

NIGHT = {
    "name": "night",
    "bg": "#1f1b2e",
    "card": "#2a2540",
    "card_border": "#3a3355",
    "text": "#efeaff",
    "subtext": "#a9a2c4",
    "muted": "#6f6890",
    "primary": "#9d85ff",
    "on_primary": "#1f1b2e",
    "primary_soft": "#3a3160",
    "input": "#241f38",
    "input_border": "#3a3355",
    "danger": "#ff8a96",
    "success": "#7fe0a8",
    "exam_bg": "#332a55",
    "exam_border": "#4a3d7a",
    "tiles": {
        "overdue": ("#4a2330", "#ff9aa5"),
        "today": ("#4a3b14", "#ffd66b"),
        "week": ("#1e3352", "#8cc1ff"),
        "done": ("#1c3d2c", "#7fe0a8"),
        "later": ("#2f2a45", "#a9a2c4"),
    },
    "confetti": ["#9d85ff", "#ff8a96", "#ffd66b", "#8cc1ff", "#7fe0a8", "#f5a3d0", "#6ee7d8"],
}

THEMES = {"sunny": SUNNY, "night": NIGHT}

# Subject colors: (soft background, strong foreground) for the sunny theme
SUBJECT_COLORS = {
    "blue": ("#dcecff", "#1d5bb5"),
    "coral": ("#ffe1dc", "#c2412d"),
    "green": ("#d6f5e3", "#17784a"),
    "purple": ("#ece4ff", "#6741d9"),
    "yellow": ("#fff0b8", "#8a5a00"),
    "pink": ("#ffe0f0", "#b02a6b"),
    "teal": ("#d2f4f1", "#0f766e"),
    "orange": ("#ffe7cc", "#b45309"),
}

PRIORITY_COLORS = {"low": "#22c55e", "medium": "#f5a524", "high": "#ef4444"}

FAMILY = "Helvetica"
FONT = (FAMILY, 11)
FONT_SMALL = (FAMILY, 10)
FONT_TINY = (FAMILY, 9)
FONT_BOLD = (FAMILY, 11, "bold")
FONT_CARD = (FAMILY, 12, "bold")
FONT_H2 = (FAMILY, 14, "bold")
FONT_H1 = (FAMILY, 22, "bold")
FONT_BIG = (FAMILY, 20, "bold")


def mix(a: str, b: str, amount: float) -> str:
    """Blend color a toward color b (amount 0..1)."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#{:02x}{:02x}{:02x}".format(*(round(x + (y - x) * amount) for x, y in zip(ca, cb)))


def subject_colors(color: str, theme: dict) -> tuple[str, str]:
    """(soft, strong) colors for a subject in the current theme."""
    if color in SUBJECT_COLORS:
        soft, strong = SUBJECT_COLORS[color]
    elif isinstance(color, str) and color.startswith("#") and len(color) == 7:
        soft, strong = mix(color, "#ffffff", 0.78), mix(color, "#000000", 0.35)
    else:
        soft, strong = SUBJECT_COLORS["blue"]
    if theme["name"] == "night":
        return mix(strong, theme["card"], 0.55), soft
    return soft, strong
