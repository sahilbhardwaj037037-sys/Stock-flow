"""
Animation utilities for Stock Flow (Step 5).
Uses Tkinter after() with cubic ease-out easing (never time.sleep) and
tracks pending after() IDs so animations can be cancelled cleanly on
page switch, logout, or widget destruction.
"""

import tkinter as tk

from theme import COLORS, FONT_BODY_BOLD, SPACING


def ease_out_cubic(t: float) -> float:
    """Smooth deceleration curve for t in [0.0, 1.0]."""
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def lerp_color(start_hex: str, end_hex: str, t: float) -> str:
    """Linearly interpolate between two #RRGGBB hex colors."""
    r1, g1, b1 = _hex_to_rgb(start_hex)
    r2, g2, b2 = _hex_to_rgb(end_hex)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


class AnimationTracker:
    """Tracks after() jobs for a view or shell so all pending animations cancel cleanly."""

    def __init__(self, owner: tk.Misc):
        self.owner = owner
        self._jobs: set[str] = set()
        owner.bind("<Destroy>", lambda _e: self.cancel_all(), add="+")

    def schedule(self, delay_ms: int, callback) -> str | None:
        try:
            if not self.owner.winfo_exists():
                return None
            job_id = self.owner.after(delay_ms, lambda: self._run(job_id, callback))
            self._jobs.add(job_id)
            return job_id
        except tk.TclError:
            return None

    def _run(self, job_id: str, callback) -> None:
        self._jobs.discard(job_id)
        try:
            if self.owner.winfo_exists():
                callback()
        except tk.TclError:
            pass

    def cancel_all(self) -> None:
        for job_id in list(self._jobs):
            try:
                self.owner.after_cancel(job_id)
            except tk.TclError:
                pass
        self._jobs.clear()


def fade_in_window(root: tk.Tk, duration_ms: int = 220, steps: int = 12) -> None:
    """Smoothly fade in a Tk window using attributes('-alpha')."""
    try:
        root.attributes("-alpha", 0.0)
    except tk.TclError:
        return

    step_delay = max(10, duration_ms // steps)

    def tick(step: int) -> None:
        try:
            if not root.winfo_exists():
                return
            alpha = ease_out_cubic(step / steps)
            root.attributes("-alpha", alpha)
            if step < steps:
                root.after(step_delay, lambda: tick(step + 1))
        except tk.TclError:
            pass

    tick(1)


def animate_progress(
    tracker: AnimationTracker,
    on_frame,
    duration_ms: int = 280,
    steps: int = 14,
) -> None:
    """Drive an eased 0.0 -> 1.0 animation using AnimationTracker."""
    step_delay = max(12, duration_ms // steps)

    def tick(step: int) -> None:
        eased = ease_out_cubic(step / steps)
        on_frame(eased)
        if step < steps:
            tracker.schedule(step_delay, lambda: tick(step + 1))

    tick(1)


def count_up_var(
    tracker: AnimationTracker,
    var: tk.StringVar,
    target: float,
    is_currency: bool = False,
    duration_ms: int = 280,
) -> None:
    """Animate a StringVar counting up from 0 to target."""
    if target <= 0:
        var.set("0.00" if is_currency else "0")
        return

    def on_frame(progress: float) -> None:
        val = target * progress
        if is_currency:
            var.set(f"{val:,.2f}")
        else:
            var.set(str(int(round(val))))

    animate_progress(tracker, on_frame, duration_ms=duration_ms, steps=14)


def show_toast(
    root: tk.Misc,
    message: str,
    kind: str = "success",
    duration_ms: int = 2600,
) -> None:
    """
    Show a non-blocking toast notification at the bottom-right of the window.
    kind: 'success', 'error', or 'info'.
    """
    top = root.winfo_toplevel()
    palette = {
        "success": COLORS["success"],
        "error": COLORS["danger"],
        "info": COLORS["primary"],
    }
    bg = palette.get(kind, COLORS["primary"])

    # Remove any existing toast on this toplevel
    old_toast = getattr(top, "_active_toast", None)
    if old_toast is not None:
        try:
            if old_toast.winfo_exists():
                old_toast.destroy()
        except tk.TclError:
            pass

    toast = tk.Frame(top, bg=bg, padx=SPACING["md"], pady=SPACING["sm"])
    top._active_toast = toast

    tk.Label(
        toast,
        text=message,
        bg=bg,
        fg="#FFFFFF",
        font=FONT_BODY_BOLD,
        wraplength=340,
        justify="left",
    ).pack()

    steps = 10
    slide_px = 24

    def place_toast(offset_y: int) -> None:
        try:
            if toast.winfo_exists():
                toast.place(relx=1.0, rely=1.0, x=-20, y=-20 + offset_y, anchor="se")
                toast.lift()
        except tk.TclError:
            pass

    def animate_in(step: int) -> None:
        eased = ease_out_cubic(step / steps)
        offset = int(slide_px * (1.0 - eased))
        place_toast(offset)
        if step < steps:
            toast.after(15, lambda: animate_in(step + 1))
        else:
            toast.after(duration_ms, dismiss)

    def dismiss() -> None:
        try:
            if toast.winfo_exists():
                toast.destroy()
        except tk.TclError:
            pass

    animate_in(1)
