"""
Logo loading and rounded-badge Canvas helper for Stock Flow.
Uses relative paths from the project root and safely returns None if missing.
"""

from pathlib import Path
import tkinter as tk

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ICONS_DIR = PROJECT_ROOT / "assets" / "icons"


def load_logo_image(filename: str, fallback: str | None = None) -> tk.PhotoImage | None:
    """Load a PNG logo from assets/icons/ without crashing if missing."""
    for name in (filename, fallback):
        if not name:
            continue
        path = ICONS_DIR / name
        if path.is_file():
            try:
                return tk.PhotoImage(file=str(path))
            except tk.TclError:
                continue
    return None


def create_rounded_logo_badge(
    parent: tk.Misc,
    image: tk.PhotoImage,
    badge_size: int = 140,
    outer_bg: str = "#0F766E",
    badge_bg: str = "#FFFFFF",
    radius: int = 20,
) -> tk.Canvas:
    """
    Draw a white rounded-rectangle badge on a tk.Canvas and center the logo inside.
    Keeps a reference to `image` on the Canvas so it never gets garbage-collected.
    """
    canvas = tk.Canvas(
        parent,
        width=badge_size,
        height=badge_size,
        bg=outer_bg,
        highlightthickness=0,
    )
    canvas._logo_img = image  # keep reference

    r = min(radius, badge_size // 2)
    x0, y0, x1, y1 = 0, 0, badge_size, badge_size
    # Draw rounded rectangle using 4 corner arcs + 2 overlapping rectangles
    canvas.create_oval(x0, y0, x0 + 2 * r, y0 + 2 * r, fill=badge_bg, outline="")
    canvas.create_oval(x1 - 2 * r, y0, x1, y0 + 2 * r, fill=badge_bg, outline="")
    canvas.create_oval(x0, y1 - 2 * r, x0 + 2 * r, y1, fill=badge_bg, outline="")
    canvas.create_oval(x1 - 2 * r, y1 - 2 * r, x1, y1, fill=badge_bg, outline="")
    canvas.create_rectangle(x0 + r, y0, x1 - r, y1, fill=badge_bg, outline="")
    canvas.create_rectangle(x0, y0 + r, x1, y1 - r, fill=badge_bg, outline="")

    canvas.create_image(badge_size // 2, badge_size // 2, image=image, anchor="center")
    return canvas
