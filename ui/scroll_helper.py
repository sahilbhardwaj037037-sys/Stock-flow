"""
Reusable cross-platform scroll helper for Stock Flow.
Supports:
- Tk 9.0+ <TouchpadScroll> on macOS (decoded via tk::PreciseScrollDeltas)
- Tk 8.6+ <MouseWheel> / <Shift-MouseWheel> on macOS (small deltas) & Windows (120-unit notches)
- X11/Linux <Button-4> / <Button-5> (and Shift variants)
- Smooth delta accumulation, clamping at top/bottom/left/right
- Pointer-targeted scrolling without double-scrolling native ttk.Treeview tables
"""

import sys
import tkinter as tk
from tkinter import ttk


class _ScrollManager:
    """Manages scroll bindings once per root window."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.targets: dict[tk.Widget, dict] = {}
        self.accum: dict[tk.Widget, list[float]] = {}  # [acc_x, acc_y]
        self._native_tree_events = self._detect_native_tree_events()
        self._bind_root()

    def _detect_native_tree_events(self) -> set[str]:
        try:
            raw = self.root.tk.call("bind", "Treeview")
            return set(raw) if isinstance(raw, tuple) else set(str(raw).split())
        except tk.TclError:
            return set()

    def _bind_root(self) -> None:
        self.root.bind("<MouseWheel>", lambda e: self._on_mousewheel(e, horizontal=False), add="+")
        self.root.bind("<Shift-MouseWheel>", lambda e: self._on_mousewheel(e, horizontal=True), add="+")
        self.root.bind("<Button-4>", lambda e: self._on_linux_wheel(e, -1, horizontal=False), add="+")
        self.root.bind("<Button-5>", lambda e: self._on_linux_wheel(e, 1, horizontal=False), add="+")
        self.root.bind("<Shift-Button-4>", lambda e: self._on_linux_wheel(e, -1, horizontal=True), add="+")
        self.root.bind("<Shift-Button-5>", lambda e: self._on_linux_wheel(e, 1, horizontal=True), add="+")

        if tk.TkVersion >= 9.0:
            self.root.bind("<TouchpadScroll>", self._on_touchpad_scroll, add="+")

    def register(self, widget: tk.Widget, vertical: bool = True, horizontal: bool = False) -> None:
        self.targets[widget] = {"vertical": vertical, "horizontal": horizontal}
        self.accum.setdefault(widget, [0.0, 0.0])

        # Use 1px increments on Canvas for smooth trackpad scrolling
        if isinstance(widget, tk.Canvas):
            if vertical:
                widget.configure(yscrollincrement=1)
            if horizontal:
                widget.configure(xscrollincrement=1)

        widget.bind("<Destroy>", lambda _e, w=widget: self._unregister(w), add="+")

    def _unregister(self, widget: tk.Widget) -> None:
        self.targets.pop(widget, None)
        self.accum.pop(widget, None)

    def _find_scroll_target(self, event) -> tk.Widget | None:
        """Return the registered scrollable widget directly under the pointer."""
        try:
            widget = self.root.winfo_containing(event.x_root, event.y_root)
        except (tk.TclError, AttributeError):
            return None

        while widget is not None:
            if widget in self.targets:
                try:
                    if widget.winfo_exists() and widget.winfo_ismapped():
                        return widget
                except tk.TclError:
                    return None
            widget = getattr(widget, "master", None)
        return None

    def _on_touchpad_scroll(self, event) -> None:
        target = self._find_scroll_target(event)
        if target is None:
            return
        if isinstance(target, ttk.Treeview) and "<TouchpadScroll>" in self._native_tree_events:
            return

        try:
            dx_raw, dy_raw = self.root.tk.call("tk::PreciseScrollDeltas", event.delta)
            dx = float(dx_raw)
            dy = float(dy_raw)
        except (tk.TclError, ValueError, TypeError):
            return

        # Positive dy means scroll up (content moves down -> negative scroll units)
        self._apply_scroll(target, dx=-dx, dy=-dy)

    def _on_mousewheel(self, event, horizontal: bool = False) -> None:
        target = self._find_scroll_target(event)
        if target is None:
            return
        ev_name = "<Shift-MouseWheel>" if horizontal else "<MouseWheel>"
        if isinstance(target, ttk.Treeview) and ev_name in self._native_tree_events:
            return

        raw_delta = float(getattr(event, "delta", 0))
        if raw_delta == 0:
            return

        if sys.platform == "darwin":
            # macOS sends small deltas (1, 2, -1...); do NOT divide by 120
            step = -raw_delta * (3.0 if isinstance(target, tk.Canvas) else 1.0)
        else:
            # Windows/X11 sends 120 per notch (or smaller precision values)
            notches = raw_delta / 120.0
            step = -notches * (36.0 if isinstance(target, tk.Canvas) else 3.0)

        if horizontal:
            self._apply_scroll(target, dx=step, dy=0.0)
        else:
            self._apply_scroll(target, dx=0.0, dy=step)

    def _on_linux_wheel(self, event, direction: int, horizontal: bool = False) -> None:
        target = self._find_scroll_target(event)
        if target is None:
            return
        ev_name = "<Button-4>" if direction < 0 else "<Button-5>"
        if isinstance(target, ttk.Treeview) and ev_name in self._native_tree_events:
            return

        step = direction * (36.0 if isinstance(target, tk.Canvas) else 3.0)
        if horizontal:
            self._apply_scroll(target, dx=step, dy=0.0)
        else:
            self._apply_scroll(target, dx=0.0, dy=step)

    def _apply_scroll(self, target: tk.Widget, dx: float, dy: float) -> None:
        cfg = self.targets.get(target)
        if not cfg:
            return

        acc = self.accum.setdefault(target, [0.0, 0.0])

        # Vertical scroll with accumulation and top/bottom clamping
        if cfg["vertical"] and dy != 0.0:
            acc[1] += dy
            units_y = int(acc[1])
            if units_y != 0:
                acc[1] -= units_y
                try:
                    first, last = target.yview()
                    if not (first <= 0.0 and last >= 1.0):
                        if units_y < 0 and first <= 0.0:
                            acc[1] = 0.0
                        elif units_y > 0 and last >= 1.0:
                            acc[1] = 0.0
                        else:
                            target.yview_scroll(units_y, "units")
                except tk.TclError:
                    pass

        # Horizontal scroll with accumulation and left/right clamping
        if cfg["horizontal"] and dx != 0.0:
            acc[0] += dx
            units_x = int(acc[0])
            if units_x != 0:
                acc[0] -= units_x
                try:
                    first, last = target.xview()
                    if not (first <= 0.0 and last >= 1.0):
                        if units_x < 0 and first <= 0.0:
                            acc[0] = 0.0
                        elif units_x > 0 and last >= 1.0:
                            acc[0] = 0.0
                        else:
                            target.xview_scroll(units_x, "units")
                except tk.TclError:
                    pass


_MANAGERS: dict[tk.Misc, _ScrollManager] = {}


def enable_scrolling(
    widget: tk.Widget, vertical: bool = True, horizontal: bool = False
) -> None:
    """Enable trackpad and mouse-wheel scrolling on a Canvas or Treeview."""
    root = widget.winfo_toplevel()
    manager = _MANAGERS.get(root)
    if manager is None or not root.winfo_exists():
        manager = _ScrollManager(root)
        _MANAGERS[root] = manager
        root.bind("<Destroy>", lambda _e, r=root: _MANAGERS.pop(r, None), add="+")
    manager.register(widget, vertical=vertical, horizontal=horizontal)
