"""
Authentication UI for Stock Flow.
Displays a centered split-pane card: teal welcome panel on the left,
and smoothly sliding Login / Signup forms on the right.
"""

import tkinter as tk
from tkinter import ttk

from auth import authenticate_user, register_user
from config import APP_NAME, APP_TAGLINE
from theme import (
    COLORS,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_HEADING,
    FONT_SMALL,
    FONT_SUBHEADING,
    FONT_TITLE,
    SPACING,
    ThemedButton,
)


class AuthView(tk.Frame):
    """Split-pane authentication view with animated Login/Signup slide."""

    PANEL_WIDTH = 440
    ANIM_STEPS = 14
    ANIM_DELAY_MS = 14

    def __init__(self, master: tk.Misc, on_login_success):
        super().__init__(master, bg=COLORS["bg"])
        self.on_login_success = on_login_success
        self.current_view = "login"
        self.is_animating = False

        self._build_layout()

    def _build_layout(self) -> None:
        # Outer card container with subtle border
        card = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        card.pack(fill="both", expand=True)

        # Left panel: Teal welcome panel
        left_panel = tk.Frame(card, bg=COLORS["primary"], width=340)
        left_panel.pack(side="left", fill="y")
        left_panel.pack_propagate(False)

        left_inner = tk.Frame(left_panel, bg=COLORS["primary"], padx=SPACING["xl"], pady=SPACING["xl"])
        left_inner.place(relx=0, rely=0.5, anchor="w", relwidth=1.0)

        tk.Label(
            left_inner,
            text=APP_NAME,
            bg=COLORS["primary"],
            fg="#FFFFFF",
            font=(FONT_TITLE[0], 26, "bold"),
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            left_inner,
            text=APP_TAGLINE,
            bg=COLORS["primary"],
            fg="#CCFBF1",
            font=FONT_SUBHEADING,
            anchor="w",
        ).pack(fill="x", pady=(SPACING["xs"], SPACING["lg"]))

        tk.Frame(left_inner, bg=COLORS["accent"], height=2).pack(
            fill="x", pady=(0, SPACING["lg"])
        )

        highlights = [
            "Real-time stock level tracking",
            "Low-stock reorder alerts",
            "Supplier & category organization",
            "Clean IN / OUT audit history",
        ]
        for item in highlights:
            tk.Label(
                left_inner,
                text=f"•  {item}",
                bg=COLORS["primary"],
                fg="#E2E8F0",
                font=FONT_BODY,
                anchor="w",
                justify="left",
            ).pack(fill="x", pady=SPACING["xs"])

        # Right panel: Viewport that clips sliding Login & Signup frames
        self.viewport = tk.Frame(card, bg=COLORS["card"], width=self.PANEL_WIDTH)
        self.viewport.pack(side="right", fill="both", expand=True)
        self.viewport.pack_propagate(False)

        self.login_frame = tk.Frame(self.viewport, bg=COLORS["card"])
        self.signup_frame = tk.Frame(self.viewport, bg=COLORS["card"])

        self._build_login_form()
        self._build_signup_form()

        # Show login initially; keep signup off-screen to the right
        self.login_frame.place(x=0, y=0, relwidth=1, relheight=1)
        self.signup_frame.place(x=self.PANEL_WIDTH, y=0, relwidth=1, relheight=1)

    def _build_login_form(self) -> None:
        wrap = tk.Frame(self.login_frame, bg=COLORS["card"], padx=SPACING["xl"], pady=SPACING["xl"])
        wrap.place(relx=0.5, rely=0.5, anchor="center", relwidth=1.0)

        tk.Label(
            wrap,
            text="Welcome Back",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_HEADING,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            wrap,
            text="Sign in to manage your inventory.",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
            anchor="w",
        ).pack(fill="x", pady=(SPACING["xs"], SPACING["lg"]))

        # Username
        tk.Label(
            wrap, text="Username", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        self.login_user_var = tk.StringVar()
        self.login_user_entry = ttk.Entry(wrap, textvariable=self.login_user_var, font=FONT_BODY)
        self.login_user_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["md"]))

        # Password + Show/Hide toggle
        pw_header = tk.Frame(wrap, bg=COLORS["card"])
        pw_header.pack(fill="x")
        tk.Label(
            pw_header, text="Password", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD
        ).pack(side="left")

        self.login_show_pw = False
        self.login_toggle_lbl = tk.Label(
            pw_header,
            text="Show",
            bg=COLORS["card"],
            fg=COLORS["primary"],
            font=FONT_SMALL,
            cursor="hand2",
        )
        self.login_toggle_lbl.pack(side="right")
        self.login_toggle_lbl.bind("<Button-1>", lambda _e: self._toggle_login_password())

        self.login_pw_var = tk.StringVar()
        self.login_pw_entry = ttk.Entry(
            wrap, textvariable=self.login_pw_var, show="•", font=FONT_BODY
        )
        self.login_pw_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Error message label
        self.login_error_var = tk.StringVar()
        tk.Label(
            wrap,
            textvariable=self.login_error_var,
            bg=COLORS["card"],
            fg=COLORS["danger"],
            font=FONT_SMALL,
            wraplength=360,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["md"]))

        # Sign In button
        ThemedButton(
            wrap,
            text="Sign In",
            command=self._handle_login,
        ).pack(fill="x", pady=(0, SPACING["md"]))

        # Switch to Signup link
        footer = tk.Frame(wrap, bg=COLORS["card"])
        footer.pack(fill="x")
        tk.Label(
            footer, text="New to Stock Flow?", bg=COLORS["card"], fg=COLORS["muted"], font=FONT_SMALL
        ).pack(side="left")
        go_signup = tk.Label(
            footer,
            text="Create an account",
            bg=COLORS["card"],
            fg=COLORS["primary"],
            font=(FONT_SMALL[0], FONT_SMALL[1], "bold"),
            cursor="hand2",
        )
        go_signup.pack(side="left", padx=(SPACING["xs"], 0))
        go_signup.bind("<Button-1>", lambda _e: self.slide_to("signup"))

        # Enter & Escape key support
        self.login_user_entry.bind("<Return>", lambda _e: self._handle_login())
        self.login_pw_entry.bind("<Return>", lambda _e: self._handle_login())
        self.login_user_entry.bind("<Escape>", lambda _e: self._clear_login())
        self.login_pw_entry.bind("<Escape>", lambda _e: self._clear_login())

    def _build_signup_form(self) -> None:
        wrap = tk.Frame(self.signup_frame, bg=COLORS["card"], padx=SPACING["xl"], pady=SPACING["lg"])
        wrap.place(relx=0.5, rely=0.5, anchor="center", relwidth=1.0)

        tk.Label(
            wrap,
            text="Create Account",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_HEADING,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            wrap,
            text="Get started with Stock Flow in seconds.",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
            anchor="w",
        ).pack(fill="x", pady=(SPACING["xs"], SPACING["md"]))

        # Full Name
        tk.Label(
            wrap, text="Full Name", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        self.signup_name_var = tk.StringVar()
        self.signup_name_entry = ttk.Entry(wrap, textvariable=self.signup_name_var, font=FONT_BODY)
        self.signup_name_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Username
        tk.Label(
            wrap, text="Username", bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY_BOLD, anchor="w"
        ).pack(fill="x")
        self.signup_user_var = tk.StringVar()
        self.signup_user_entry = ttk.Entry(wrap, textvariable=self.signup_user_var, font=FONT_BODY)
        self.signup_user_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Password + Show/Hide toggle
        pw_header = tk.Frame(wrap, bg=COLORS["card"])
        pw_header.pack(fill="x")
        tk.Label(
            pw_header,
            text="Password (min 8 chars)",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_BODY_BOLD,
        ).pack(side="left")

        self.signup_show_pw = False
        self.signup_toggle_lbl = tk.Label(
            pw_header,
            text="Show",
            bg=COLORS["card"],
            fg=COLORS["primary"],
            font=FONT_SMALL,
            cursor="hand2",
        )
        self.signup_toggle_lbl.pack(side="right")
        self.signup_toggle_lbl.bind("<Button-1>", lambda _e: self._toggle_signup_password())

        self.signup_pw_var = tk.StringVar()
        self.signup_pw_entry = ttk.Entry(
            wrap, textvariable=self.signup_pw_var, show="•", font=FONT_BODY
        )
        self.signup_pw_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Confirm Password
        tk.Label(
            wrap,
            text="Confirm Password",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONT_BODY_BOLD,
            anchor="w",
        ).pack(fill="x")
        self.signup_confirm_var = tk.StringVar()
        self.signup_confirm_entry = ttk.Entry(
            wrap, textvariable=self.signup_confirm_var, show="•", font=FONT_BODY
        )
        self.signup_confirm_entry.pack(fill="x", pady=(SPACING["xs"], SPACING["sm"]))

        # Error message label
        self.signup_error_var = tk.StringVar()
        tk.Label(
            wrap,
            textvariable=self.signup_error_var,
            bg=COLORS["card"],
            fg=COLORS["danger"],
            font=FONT_SMALL,
            wraplength=360,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, SPACING["sm"]))

        # Sign Up button
        ThemedButton(
            wrap,
            text="Create Account",
            command=self._handle_signup,
        ).pack(fill="x", pady=(0, SPACING["md"]))

        # Switch to Login link
        footer = tk.Frame(wrap, bg=COLORS["card"])
        footer.pack(fill="x")
        tk.Label(
            footer,
            text="Already have an account?",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
        ).pack(side="left")
        go_login = tk.Label(
            footer,
            text="Sign In",
            bg=COLORS["card"],
            fg=COLORS["primary"],
            font=(FONT_SMALL[0], FONT_SMALL[1], "bold"),
            cursor="hand2",
        )
        go_login.pack(side="left", padx=(SPACING["xs"], 0))
        go_login.bind("<Button-1>", lambda _e: self.slide_to("login"))

        # Enter & Escape key support
        for entry in (
            self.signup_name_entry,
            self.signup_user_entry,
            self.signup_pw_entry,
            self.signup_confirm_entry,
        ):
            entry.bind("<Return>", lambda _e: self._handle_signup())
            entry.bind("<Escape>", lambda _e: self._clear_signup())

    def _clear_login(self) -> None:
        self.login_user_var.set("")
        self.login_pw_var.set("")
        self.login_error_var.set("")

    def _clear_signup(self) -> None:
        self.signup_name_var.set("")
        self.signup_user_var.set("")
        self.signup_pw_var.set("")
        self.signup_confirm_var.set("")
        self.signup_error_var.set("")

    def _toggle_login_password(self) -> None:
        self.login_show_pw = not self.login_show_pw
        self.login_pw_entry.configure(show="" if self.login_show_pw else "•")
        self.login_toggle_lbl.configure(text="Hide" if self.login_show_pw else "Show")

    def _toggle_signup_password(self) -> None:
        self.signup_show_pw = not self.signup_show_pw
        mask = "" if self.signup_show_pw else "•"
        self.signup_pw_entry.configure(show=mask)
        self.signup_confirm_entry.configure(show=mask)
        self.signup_toggle_lbl.configure(text="Hide" if self.signup_show_pw else "Show")

    def slide_to(self, target: str) -> None:
        """Smoothly slide between 'login' and 'signup' using Tkinter after()."""
        if self.is_animating or target == self.current_view:
            return

        self.is_animating = True
        width = self.viewport.winfo_width() or self.PANEL_WIDTH

        # Clear previous error messages when switching forms
        self.login_error_var.set("")
        self.signup_error_var.set("")

        outgoing = self.login_frame if target == "signup" else self.signup_frame
        incoming = self.signup_frame if target == "signup" else self.login_frame
        direction = -1 if target == "signup" else 1  # -1 slides left, +1 slides right

        def animate(step: int) -> None:
            # Ease-out progress from 0.0 to 1.0
            t = step / self.ANIM_STEPS
            eased = 1 - (1 - t) ** 3

            out_x = int(direction * width * eased)
            in_x = out_x - (direction * width)

            outgoing.place(x=out_x, y=0, relwidth=1, relheight=1)
            incoming.place(x=in_x, y=0, relwidth=1, relheight=1)

            if step < self.ANIM_STEPS:
                self.after(self.ANIM_DELAY_MS, lambda: animate(step + 1))
            else:
                self.current_view = target
                self.is_animating = False
                if target == "signup":
                    self.signup_name_entry.focus_set()
                else:
                    self.login_user_entry.focus_set()

        animate(1)

    def _handle_login(self) -> None:
        self.login_error_var.set("")
        ok, result = authenticate_user(
            self.login_user_var.get(),
            self.login_pw_var.get(),
        )
        if not ok:
            self.login_error_var.set(result)
            return
        self.on_login_success(result)

    def _handle_signup(self) -> None:
        self.signup_error_var.set("")
        ok, result = register_user(
            self.signup_name_var.get(),
            self.signup_user_var.get(),
            self.signup_pw_var.get(),
            self.signup_confirm_var.get(),
        )
        if not ok:
            self.signup_error_var.set(result)
            return
        self.on_login_success(result)
