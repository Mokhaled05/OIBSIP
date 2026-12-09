"""
bmi_gui.py - Advanced tier: tkinter BMI calculator with
multi-user history (SQLite) and a BMI trend graph (matplotlib).

Run:  python bmi_gui.py
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from bmi_core import (  # noqa: E402
    BMIDatabase, calculate_bmi, classify, parse_height, parse_weight,
)

BG = "#f4f6fb"
ACCENT = "#3a5bd9"


class BMIApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BMI Calculator")
        self.geometry("520x620")
        self.minsize(480, 580)
        self.configure(bg=BG)

        try:
            self.db = BMIDatabase()
        except sqlite3.Error as err:
            messagebox.showerror("Database error", f"Could not open the database:\n{err}")
            self.db = None

        self._build_styles()
        self._build_form()
        self._build_result()
        self._build_history()
        self.refresh_users()

    # ---------------------------------------------------------------- UI
    def _build_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TLabel", background=BG, font=("Segoe UI", 11))
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground=ACCENT)
        style.configure("TButton", font=("Segoe UI", 11), padding=6)
        style.configure("Accent.TButton", background=ACCENT, foreground="white")
        style.map("Accent.TButton", background=[("active", "#2d48ad")])
        style.configure("TFrame", background=BG)

    def _build_form(self):
        ttk.Label(self, text="BMI Calculator", style="Title.TLabel").pack(pady=(18, 10))
        form = ttk.Frame(self)
        form.pack(padx=30, fill="x")

        ttk.Label(form, text="Name").grid(row=0, column=0, sticky="w", pady=6)
        self.name_var = tk.StringVar()
        self.name_box = ttk.Combobox(form, textvariable=self.name_var, width=24)
        self.name_box.grid(row=0, column=1, sticky="ew", pady=6)
        self.name_box.bind("<<ComboboxSelected>>", lambda e: self.show_history())

        ttk.Label(form, text="Weight (kg)").grid(row=1, column=0, sticky="w", pady=6)
        self.weight_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.weight_var, width=26).grid(row=1, column=1, sticky="ew", pady=6)

        ttk.Label(form, text="Height (m)").grid(row=2, column=0, sticky="w", pady=6)
        self.height_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.height_var, width=26).grid(row=2, column=1, sticky="ew", pady=6)

        form.columnconfigure(1, weight=1)

        buttons = ttk.Frame(self)
        buttons.pack(pady=12)
        ttk.Button(buttons, text="Calculate", style="Accent.TButton",
                   command=self.calculate).pack(side="left", padx=5)
        ttk.Button(buttons, text="Show Trend", command=self.show_graph).pack(side="left", padx=5)
        ttk.Button(buttons, text="Clear", command=self.clear).pack(side="left", padx=5)
        self.bind("<Return>", lambda e: self.calculate())

    def _build_result(self):
        self.result_frame = tk.Frame(self, bg="white", bd=1, relief="solid")
        self.result_frame.pack(padx=30, pady=6, fill="x")
        self.bmi_label = tk.Label(self.result_frame, text="--", font=("Segoe UI", 30, "bold"), bg="white")
        self.bmi_label.pack(pady=(10, 0))
        self.cat_label = tk.Label(self.result_frame, text="Enter your details",
                                  font=("Segoe UI", 13), bg="white", fg="#666")
        self.cat_label.pack(pady=(0, 10))

    def _build_history(self):
        ttk.Label(self, text="History").pack(anchor="w", padx=30, pady=(10, 2))
        cols = ("date", "weight", "height", "bmi", "category")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=7)
        widths = (140, 70, 70, 60, 100)
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col.capitalize())
            self.tree.column(col, width=w, anchor="center")
        self.tree.pack(padx=30, pady=(0, 15), fill="both", expand=True)

    # ----------------------------------------------------------- actions
    def calculate(self):
        name = self.name_var.get().strip()
        try:
            if not name:
                raise ValueError("Please enter a name so your record can be saved.")
            weight = parse_weight(self.weight_var.get())
            height = parse_height(self.height_var.get())
        except ValueError as err:
            messagebox.showwarning("Invalid input", str(err))
            return

        bmi = calculate_bmi(weight, height)
        category, colour = classify(bmi)
        self.bmi_label.config(text=f"{bmi:.2f}", fg=colour)
        self.cat_label.config(text=category, fg=colour, font=("Segoe UI", 14, "bold"))
        self.result_frame.config(highlightbackground=colour, highlightthickness=3)

        if self.db:
            try:
                self.db.add_record(name, weight, height, bmi, category)
            except sqlite3.Error as err:
                messagebox.showerror("Database error", f"Your result could not be saved:\n{err}")
                return
            self.refresh_users()
            self.show_history()

    def refresh_users(self):
        if not self.db:
            return
        try:
            self.name_box["values"] = self.db.users()
        except sqlite3.Error as err:
            messagebox.showerror("Database error", f"Could not read users:\n{err}")

    def show_history(self):
        self.tree.delete(*self.tree.get_children())
        name = self.name_var.get().strip()
        if not (self.db and name):
            return
        try:
            rows = self.db.history(name)
        except sqlite3.Error as err:
            messagebox.showerror("Database error", f"Could not read history:\n{err}")
            return
        for when, w, h, bmi, cat in reversed(rows):
            self.tree.insert("", "end", values=(when[:16], f"{w:g}", f"{h:g}", f"{bmi:.2f}", cat))

    def show_graph(self):
        name = self.name_var.get().strip()
        if not (self.db and name):
            messagebox.showinfo("Trend", "Choose or type a user name first.")
            return
        try:
            rows = self.db.history(name)
        except sqlite3.Error as err:
            messagebox.showerror("Database error", str(err))
            return
        if len(rows) < 2:
            messagebox.showinfo("Trend", "At least 2 saved records are needed to draw a trend.")
            return

        win = tk.Toplevel(self)
        win.title(f"BMI trend - {name}")
        fig = Figure(figsize=(6.5, 4), dpi=100)
        ax = fig.add_subplot(111)
        labels = [r[0][:16] for r in rows]
        values = [r[3] for r in rows]
        ax.axhspan(0, 18.5, color="#2b7bb9", alpha=0.08)
        ax.axhspan(18.5, 25, color="#2e9e4f", alpha=0.10)
        ax.axhspan(25, 30, color="#e08a00", alpha=0.10)
        ax.axhspan(30, 60, color="#d62828", alpha=0.08)
        ax.plot(range(len(values)), values, marker="o", color=ACCENT, linewidth=2)
        ax.set_xticks(range(len(values)))
        ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
        ax.set_ylim(min(values) - 3, max(values) + 3)
        ax.set_ylabel("BMI")
        ax.set_title(f"BMI over time for {name}")
        ax.grid(alpha=0.3)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def clear(self):
        self.weight_var.set("")
        self.height_var.set("")
        self.bmi_label.config(text="--", fg="black")
        self.cat_label.config(text="Enter your details", fg="#666", font=("Segoe UI", 13))
        self.result_frame.config(highlightthickness=0)


if __name__ == "__main__":
    BMIApp().mainloop()
