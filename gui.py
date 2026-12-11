#!/usr/bin/env python3
"""Small window for the droidloom-input-kit installer.

The command line is the main path. This window only runs install.sh for you
and shows the build log. The password prompt needs a terminal, so every
action opens the installer in a terminal window.
"""

import os
import shutil
import subprocess
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

KIT = Path(__file__).resolve().parent
INSTALL = KIT / "install.sh"
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "droidloom-input-kit"
LOG = STATE / "build.log"

TERMINALS = [
    ("konsole", ["konsole", "-e"]),
    ("x-terminal-emulator", ["x-terminal-emulator", "-e"]),
    ("gnome-terminal", ["gnome-terminal", "--"]),
    ("xfce4-terminal", ["xfce4-terminal", "-e"]),
    ("alacritty", ["alacritty", "-e"]),
    ("kitty", ["kitty"]),
    ("xterm", ["xterm", "-e"]),
]


def terminal_command(arguments):
    for name, prefix in TERMINALS:
        if shutil.which(name):
            return prefix + arguments
    return None


class Window(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Droidloom Input Kit")
        self.geometry("760x520")
        self.minsize(560, 380)
        STATE.mkdir(parents=True, exist_ok=True)

        heading = ttk.Label(
            self,
            text="Mouse and keyboard for Droidloom\nEarly alpha. Not official. Use at your own risk.",
            padding=10,
            justify="center",
        )
        heading.pack(fill="x")

        buttons = ttk.Frame(self, padding=(10, 4))
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Install", command=lambda: self.run_in_terminal([])).pack(side="left")
        ttk.Button(buttons, text="Rebuild", command=lambda: self.run_in_terminal(["--rebuild"])).pack(
            side="left", padx=6
        )
        ttk.Button(buttons, text="Uninstall", command=lambda: self.run_in_terminal(["--undo"])).pack(
            side="left"
        )
        ttk.Button(buttons, text="Check only", command=self.check).pack(side="left", padx=6)

        status = ttk.Label(self, text="Status box: the build log appears here.", padding=(10, 2))
        status.pack(fill="x")
        self.status = status

        box = ttk.Frame(self, padding=10)
        box.pack(fill="both", expand=True)
        self.text = tk.Text(box, wrap="none", height=18)
        scroll = ttk.Scrollbar(box, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.position = 0
        self.tick()

    def find_checkout(self):
        candidates = [
            os.environ.get("DROIDLOOM_SRC", ""),
            str(Path.home() / "droidloom"),
            str(Path.home() / "src/droidloom"),
            str(Path.home() / "git/droidloom"),
            "/opt/droidloom",
        ]
        for path in candidates:
            if path and (Path(path) / "graphics/droidloom-wayland/Cargo.toml").is_file():
                return path
        return None

    def run_in_terminal(self, arguments):
        checkout = self.find_checkout()
        if checkout:
            self.status.configure(text=f"Droidloom found at {checkout}")
        else:
            self.status.configure(text="No Droidloom checkout found. Install will ask to clone it.")
        command = terminal_command(["bash", str(INSTALL), *arguments])
        if command is None:
            messagebox.showerror(
                "No terminal found",
                "No terminal emulator is installed. Run this in a terminal instead:\n\n"
                f"bash {INSTALL} {' '.join(arguments)}",
            )
            return
        subprocess.Popen(command)

    def check(self):
        result = subprocess.run(
            ["bash", str(INSTALL), "--check"],
            capture_output=True,
            text=True,
            check=False,
        )
        output = result.stdout + result.stderr
        self.text.insert("end", output)
        self.text.see("end")
        self.status.configure(text="Check passed" if result.returncode == 0 else "Check failed, see the box")

    def tick(self):
        try:
            if LOG.is_symlink() or LOG.exists():
                target = LOG.resolve()
                if target.exists():
                    with target.open("r", errors="replace") as handle:
                        handle.seek(self.position)
                        new = handle.read()
                        self.position = handle.tell()
                    if new:
                        self.text.insert("end", new)
                        self.text.see("end")
        except OSError:
            pass
        self.after(1000, self.tick)


if __name__ == "__main__":
    Window().mainloop()
