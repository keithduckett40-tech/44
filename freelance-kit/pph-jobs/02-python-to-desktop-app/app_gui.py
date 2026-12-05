"""Desktop window around existing Python code (Tkinter, ships with Python, no extra installs).

Replace `from your_script import run` with the client's function. The window:
- file picker for the input, a numeric option, a Run button
- runs the work in a background thread so the window never freezes
- shows the result or a readable error, and remembers the last file used
"""
import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from your_script import run

APP_NAME = "My Tool"
SETTINGS = Path.home() / ".my_tool_settings.json"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("520x260")
        self.resizable(False, False)
        s = json.loads(SETTINGS.read_text()) if SETTINGS.exists() else {}
        self.path = tk.StringVar(value=s.get("last_file", ""))
        self.mult = tk.StringVar(value="1.0")
        self.status = tk.StringVar(value="Choose a file and press Run.")
        pad = {"padx": 12, "pady": 6}
        ttk.Label(self, text="Input file").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(self, textvariable=self.path, width=44).grid(row=0, column=1, **pad)
        ttk.Button(self, text="Browse…", command=self.browse).grid(row=0, column=2, **pad)
        ttk.Label(self, text="Multiplier").grid(row=1, column=0, sticky="w", **pad)
        ttk.Entry(self, textvariable=self.mult, width=10).grid(row=1, column=1, sticky="w", **pad)
        self.btn = ttk.Button(self, text="Run", command=self.start)
        self.btn.grid(row=2, column=1, sticky="w", **pad)
        self.bar = ttk.Progressbar(self, mode="indeterminate", length=300)
        self.bar.grid(row=3, column=1, sticky="w", **pad)
        ttk.Label(self, textvariable=self.status, wraplength=480).grid(row=4, column=0, columnspan=3, sticky="w", **pad)

    def browse(self):
        p = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if p:
            self.path.set(p)

    def start(self):
        try:
            mult = float(self.mult.get())
        except ValueError:
            messagebox.showerror(APP_NAME, "Multiplier must be a number.")
            return
        if not Path(self.path.get()).is_file():
            messagebox.showerror(APP_NAME, "Please choose an input file.")
            return
        SETTINGS.write_text(json.dumps({"last_file": self.path.get()}))
        self.btn.state(["disabled"])
        self.bar.start(10)
        self.status.set("Working…")
        threading.Thread(target=self.work, args=(self.path.get(), mult), daemon=True).start()

    def work(self, path, mult):
        try:
            result = run(path, mult)
            self.after(0, self.done, result, None)
        except Exception as e:  # noqa: BLE001
            self.after(0, self.done, None, e)

    def done(self, result, err):
        self.bar.stop()
        self.btn.state(["!disabled"])
        if err:
            self.status.set(f"Error: {err}")
            messagebox.showerror(APP_NAME, str(err))
        else:
            self.status.set(result)


if __name__ == "__main__":
    App().mainloop()
