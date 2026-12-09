"""
password_gui.py - Advanced tier: tkinter password generator.

Length slider, character type checkboxes, ambiguous-character filter,
strength bar, automatic copy to clipboard and an in-memory history
of the last 5 passwords (never written to a file).

Run:  python password_gui.py
"""

import tkinter as tk
from collections import deque
from tkinter import messagebox, ttk

from password_core import CHARSETS, MAX_LENGTH, MIN_LENGTH, generate_password, strength

try:
    import pyperclip
except ImportError:
    pyperclip = None

BG = "#1e2230"
CARD = "#2a2f42"
FG = "#e8eaf2"
ACCENT = "#4f8cff"
STRENGTH_COLOURS = {"Weak": "#e5484d", "Medium": "#f5a524", "Strong": "#30a46c"}


class PasswordApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Password Generator")
        self.geometry("480x760")
        self.minsize(440, 720)
        self.configure(bg=BG)

        self.history = deque(maxlen=5)  # memory only, for security
        self.length_var = tk.IntVar(value=16)
        self.type_vars = {name: tk.BooleanVar(value=True) for name in CHARSETS}
        self.ambiguous_var = tk.BooleanVar(value=False)
        self.password_var = tk.StringVar(value="Click Generate")

        self._styles()
        self._build()

    def _styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TCheckbutton", background=CARD, foreground=FG, font=("Segoe UI", 11))
        s.map("TCheckbutton", background=[("active", CARD)])
        s.configure("Horizontal.TScale", background=CARD)
        for label, colour in STRENGTH_COLOURS.items():
            s.configure(f"{label}.Horizontal.TProgressbar", troughcolor="#3a4058",
                        background=colour, thickness=12)

    def _card(self, title):
        frame = tk.Frame(self, bg=CARD, padx=16, pady=12)
        frame.pack(fill="x", padx=20, pady=6)
        tk.Label(frame, text=title, bg=CARD, fg="#9aa3c0", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        return frame

    def _build(self):
        tk.Label(self, text="Password Generator", bg=BG, fg=FG,
                 font=("Segoe UI", 18, "bold")).pack(pady=(16, 8))

        # --- output
        out = self._card("YOUR PASSWORD")
        tk.Entry(out, textvariable=self.password_var, font=("Consolas", 14), bg="#141722",
                 fg="#ffffff", relief="flat", readonlybackground="#141722",
                 state="readonly", justify="center").pack(fill="x", ipady=8, pady=(6, 8))
        self.strength_bar = ttk.Progressbar(out, maximum=100, style="Weak.Horizontal.TProgressbar")
        self.strength_bar.pack(fill="x")
        self.strength_label = tk.Label(out, text="Strength: -", bg=CARD, fg=FG, font=("Segoe UI", 10))
        self.strength_label.pack(anchor="w", pady=(4, 0))

        # --- length
        length = self._card("LENGTH")
        row = tk.Frame(length, bg=CARD)
        row.pack(fill="x")
        ttk.Scale(row, from_=MIN_LENGTH, to=64, variable=self.length_var,
                  command=lambda v: self.length_var.set(int(float(v)))).pack(side="left", fill="x", expand=True)
        ttk.Spinbox(row, from_=MIN_LENGTH, to=MAX_LENGTH, textvariable=self.length_var,
                    width=5).pack(side="left", padx=(10, 0))

        # --- options
        opts = self._card("CHARACTER TYPES")
        for name, var in self.type_vars.items():
            ttk.Checkbutton(opts, text=name.capitalize(), variable=var).pack(anchor="w")
        ttk.Checkbutton(opts, text="Exclude ambiguous characters (0 O o 1 l I)",
                        variable=self.ambiguous_var).pack(anchor="w", pady=(6, 0))

        # --- buttons
        btns = tk.Frame(self, bg=BG)
        btns.pack(pady=8)
        tk.Button(btns, text="Generate", command=self.generate, bg=ACCENT, fg="white",
                  font=("Segoe UI", 11, "bold"), relief="flat", padx=18, pady=6,
                  activebackground="#3a73e0").pack(side="left", padx=5)
        tk.Button(btns, text="Copy", command=self.copy, bg="#3a4058", fg=FG,
                  font=("Segoe UI", 11), relief="flat", padx=18, pady=6).pack(side="left", padx=5)

        # --- history
        hist = self._card("LAST 5 PASSWORDS (this session only)")
        self.history_list = tk.Listbox(hist, height=5, bg="#141722", fg=FG, font=("Consolas", 10),
                                       relief="flat", selectbackground=ACCENT)
        self.history_list.pack(fill="x", pady=(6, 0))
        self.history_list.bind("<Double-Button-1>", self.copy_from_history)

        self.status = tk.Label(self, text="", bg=BG, fg="#9aa3c0", font=("Segoe UI", 9))
        self.status.pack()

    # ---------------------------------------------------------- actions
    def generate(self):
        selected = [name for name, var in self.type_vars.items() if var.get()]
        try:
            length = int(self.length_var.get())
            password = generate_password(length, selected, self.ambiguous_var.get())
        except (ValueError, tk.TclError) as err:
            messagebox.showwarning("Invalid options", str(err))
            return

        self.password_var.set(password)
        label, score, bits = strength(password)
        self.strength_bar.configure(value=score, style=f"{label}.Horizontal.TProgressbar")
        self.strength_label.configure(text=f"Strength: {label}  ({bits} bits)",
                                      fg=STRENGTH_COLOURS[label])

        self.history.appendleft(password)
        self.history_list.delete(0, "end")
        for item in self.history:
            self.history_list.insert("end", item)
        self.copy(silent=True)

    def _to_clipboard(self, text):
        if pyperclip:
            try:
                pyperclip.copy(text)
                return True
            except pyperclip.PyperclipException:
                pass
        self.clipboard_clear()  # fallback: tkinter's own clipboard
        self.clipboard_append(text)
        return True

    def copy(self, silent=False):
        password = self.password_var.get()
        if not self.history:
            if not silent:
                messagebox.showinfo("Copy", "Generate a password first.")
            return
        self._to_clipboard(password)
        self.status.configure(text="Copied to clipboard ✓")
        self.after(2500, lambda: self.status.configure(text=""))

    def copy_from_history(self, _event):
        sel = self.history_list.curselection()
        if sel:
            self._to_clipboard(self.history_list.get(sel[0]))
            self.status.configure(text="Copied from history ✓")


if __name__ == "__main__":
    PasswordApp().mainloop()
