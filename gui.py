#!/usr/bin/env python3
"""Small window for the droidloom-input-kit installer.

The command line is the main path. This window is a thin front end: it asks
install.sh what the machine looks like, runs the same script for the buttons,
and shows the build log. The password prompt needs a terminal, so every step
that installs opens the installer in a terminal window.
"""

import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

KIT = Path(__file__).resolve().parent
INSTALL = KIT / "install.sh"
PATCH = KIT / "patches" / "droidloom-input.patch"
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "droidloom-input-kit"
LOG = STATE / "build.log"

PIN_COMMIT = "708779dbbbc729502261c829978820ca839e6c52"
PIN_SHORT = PIN_COMMIT[:7]
TESTED_VERSION = "0.1.0-88"

CHECKOUTS = [
    "droidloom",
    "src/droidloom",
    "git/droidloom",
    "dev/droidloom",
    "Code/droidloom",
    "Projects/droidloom",
]

TERMINALS = [
    ("konsole", ["konsole", "-e"]),
    ("x-terminal-emulator", ["x-terminal-emulator", "-e"]),
    ("gnome-terminal", ["gnome-terminal", "--"]),
    ("xfce4-terminal", ["xfce4-terminal", "-e"]),
    ("alacritty", ["alacritty", "-e"]),
    ("kitty", ["kitty"]),
    ("xterm", ["xterm", "-e"]),
]


def command(argv, cwd=None):
    """Run a command and return its exit code and its output."""
    try:
        done = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False)
    except OSError as error:
        return 127, str(error)
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def find_checkout():
    given = os.environ.get("DROIDLOOM_SRC", "")
    for path in [given] + [str(Path.home() / name) for name in CHECKOUTS] + [
        "/opt/droidloom",
        "/usr/src/droidloom",
    ]:
        if path and (Path(path) / "graphics/droidloom-wayland/Cargo.toml").is_file():
            return Path(path)
    return None


def terminal_command(arguments):
    for name, prefix in TERMINALS:
        if shutil.which(name):
            return prefix + arguments
    return None


def package(name):
    code, out = command(["pacman", "-Q", name])
    return out.split()[1] if code == 0 and len(out.split()) >= 2 else None


def facts():
    """What the kit found, as a list of (text, state) pairs."""
    lines = []
    checkout = find_checkout()
    if checkout is None:
        lines.append(("Droidloom: not found. Install will offer to clone it.", "bad"))
    else:
        lines.append((f"Droidloom: {checkout}", "good"))
        code, out = command(["git", "-C", str(checkout), "rev-parse", "HEAD"])
        commit = out.strip() if code == 0 else ""
        if commit == PIN_COMMIT:
            lines.append((f"Source commit: {PIN_SHORT} (the tested commit)", "good"))
        elif commit:
            lines.append((f"Source commit: {commit[:7]} (not the tested {PIN_SHORT})", "bad"))
        else:
            lines.append(("Source commit: cannot read (no git checkout?)", "bad"))
        if not PATCH.is_file():
            lines.append(("Patch: missing from this kit", "bad"))
        else:
            forward, _ = command(["git", "-C", str(checkout), "apply", "--check", str(PATCH)])
            reverse, _ = command(
                ["git", "-C", str(checkout), "apply", "--check", "--reverse", str(PATCH)]
            )
            if forward == 0:
                lines.append(("Patch: applies to this checkout (not applied yet)", "good"))
            elif reverse == 0:
                lines.append(("Patch: already applied to this checkout", "good"))
            else:
                lines.append(("Patch: does not fit this checkout", "bad"))
    image = package("droidloom-image")
    runtime = package("droidloom-runtime")
    if image and runtime:
        lines.append((f"Installed: image {image}, runtime {runtime}", "good"))
    elif image or runtime:
        lines.append((f"Installed: image {image or 'none'}, runtime {runtime or 'none'}", "bad"))
    else:
        lines.append(("Installed: Droidloom packages are not installed", "bad"))
    return lines


class Window(tk.Tk):
    def __init__(self, selftest=False):
        super().__init__()
        self.selftest = selftest
        self.title("Droidloom Input Kit")
        self.geometry("820x560")
        self.minsize(620, 420)
        STATE.mkdir(parents=True, exist_ok=True)

        ttk.Label(
            self,
            text="Mouse and keyboard for Droidloom\n"
            "Early alpha, Minecraft Bedrock only. Not official. Use at your own risk.",
            padding=10,
            justify="center",
        ).pack(fill="x")

        self.status = ttk.Label(self, text="Reading the machine…", padding=(12, 4), justify="left")
        self.status.pack(fill="x")

        buttons = ttk.Frame(self, padding=(10, 2))
        buttons.pack(fill="x")
        self.check_button = ttk.Button(buttons, text="Check", command=self.check)
        self.check_button.pack(side="left")
        self.install_button = ttk.Button(
            buttons, text="Install", command=lambda: self.in_terminal("Install", [])
        )
        self.install_button.pack(side="left", padx=6)
        self.rebuild_button = ttk.Button(
            buttons, text="Rebuild", command=lambda: self.in_terminal("Rebuild", ["--rebuild"])
        )
        self.rebuild_button.pack(side="left", padx=6)
        self.undo_button = ttk.Button(
            buttons, text="Uninstall", command=lambda: self.in_terminal("Uninstall", ["--undo"])
        )
        self.undo_button.pack(side="left")
        self.buttons = [
            self.check_button,
            self.install_button,
            self.rebuild_button,
            self.undo_button,
        ]

        needle = ttk.Frame(self, padding=(10, 2))
        needle.pack(fill="x")
        ttk.Button(needle, text="Open the log", command=self.open_log).pack(side="left")
        ttk.Button(needle, text="Read the patch", command=lambda: self.open_file(PATCH)).pack(
            side="left", padx=6
        )

        box = ttk.Frame(self, padding=10)
        box.pack(fill="both", expand=True)
        self.text = tk.Text(box, wrap="word", height=16, state="disabled")
        bar = ttk.Scrollbar(box, command=self.text.yview)
        self.text.configure(yscrollcommand=bar.set)
        self.text.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")

        self.log_id = None
        self.log_inode = None
        self.log_position = 0
        self.pending = 0
        self.refresh_status()
        self.follow_log()

    # ------------------------------------------------------------ status --

    def say(self, text, state="good"):
        marks = {"good": "", "bad": "\u2716 ", "busy": "… "}
        self.status.configure(text=f"{marks.get(state, '')}{text}",
                              foreground="red" if state == "bad" else "")

    def refresh_status(self):
        if self.pending:
            return
        lines = facts()
        bad = [text for text, state in lines if state == "bad"]
        if bad:
            self.show_status_lines(lines)
            self.say(bad[0], "bad")
        else:
            self.show_status_lines(lines)
            self.say(lines[0][0], "good")

    def show_status_lines(self, lines):
        self.status.configure(
            text="\n".join(text for text, _ in lines),
            foreground="red" if any(state == "bad" for _, state in lines) else "",
        )

    # ----------------------------------------------------------- buttons --

    def set_busy(self, busy, step=""):
        self.pending = 1 if busy else 0
        state = "disabled" if busy else "normal"
        for button in self.buttons:
            button.configure(state=state)
        if busy:
            self.say(f"{step}: running. The buttons come back when it is done.", "busy")

    def check(self):
        self.set_busy(True, "Check")
        self.append("\n$ ./install.sh --check\n")

        def work():
            code, out = command(["bash", str(INSTALL), "--check"], cwd=str(KIT))
            self.after(0, lambda: self.check_done(code, out))

        threading.Thread(target=work, daemon=True).start()

    def check_done(self, code, output):
        self.append(output)
        self.set_busy(False)
        self.refresh_status()
        if code == 0:
            self.say("Check passed. Nothing was built or installed.", "good")
        else:
            self.say(
                "Check failed. Read the box below, then fix the line it names.",
                "bad",
            )
            messagebox.showerror(
                "Check failed",
                "install.sh --check stopped with an error.\n\n"
                f"{last_error(output) or 'See the log box in the window.'}",
                parent=self,
            )

    def in_terminal(self, step, arguments):
        terminal = terminal_command(["bash", str(INSTALL), *arguments])
        if terminal is None:
            messagebox.showerror(
                "No terminal found",
                "No terminal emulator is installed. Run this in a terminal instead:\n\n"
                f"bash {INSTALL} {' '.join(arguments)}".strip(),
                parent=self,
            )
            return
        try:
            process = subprocess.Popen(terminal, cwd=str(KIT))
        except OSError as error:
            messagebox.showerror("Cannot start the terminal", str(error), parent=self)
            return
        self.set_busy(True, step)
        self.append(f"\n$ {' '.join(arguments) or '(install)'}  in {terminal[0]}\n")

        def wait():
            code = process.wait()
            self.after(0, lambda: self.step_done(step, arguments, code))

        threading.Thread(target=wait, daemon=True).start()

    def step_done(self, step, arguments, code):
        self.set_busy(False)
        self.refresh_status()
        if code == 0:
            self.say(f"{step}: the terminal closed without an error.", "good")
        else:
            self.say(
                f"{step}: the installer exited with code {code}. "
                "Read its terminal and the log before you try again.",
                "bad",
            )

    # -------------------------------------------------------------- log --

    def append(self, text):
        if not text:
            return
        self.text.configure(state="normal")
        self.text.insert("end", text)
        self.text.see("end")
        self.text.configure(state="disabled")

    def open_log(self):
        if LOG.exists():
            self.open_file(LOG)
        else:
            messagebox.showinfo(
                "No log yet", "The log appears after the first build.", parent=self
            )

    def open_file(self, path):
        if not path.is_file() and not path.exists():
            messagebox.showinfo("Not found", f"{path} is not there.", parent=self)
            return
        viewer = next(
            (name for name in ("xdg-open", "gio") if shutil.which(name)),
            None,
        )
        if viewer is None:
            messagebox.showinfo("No viewer found", f"Open this file yourself:\n\n{path}",
                                parent=self)
            return
        argv = [viewer, str(path)] if viewer == "xdg-open" else [viewer, "open", str(path)]
        subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def follow_log(self):
        """Read new log lines, and reopen the file when the build starts a new one."""
        try:
            if LOG.exists():
                target = Path(os.path.realpath(LOG))
                info = target.stat()
                if self.log_inode != info.st_ino:
                    # A new build, or the first one: start at the top.
                    self.log_inode = info.st_ino
                    self.log_position = 0
                if info.st_size < self.log_position:
                    self.log_position = 0
                if info.st_size > self.log_position:
                    with target.open("r", errors="replace") as handle:
                        handle.seek(self.log_position)
                        self.append(handle.read())
                        self.log_position = handle.tell()
        except OSError:
            pass
        self.log_id = self.after(1000, self.follow_log)

    def destroy(self):
        if self.log_id is not None:
            self.after_cancel(self.log_id)
            self.log_id = None
        super().destroy()


def last_error(output):
    lines = [line for line in output.splitlines() if line.strip()]
    for line in reversed(lines):
        if line.startswith("error:"):
            return line
    return lines[-1] if lines else ""


def selftest():
    """Open the window, run every step once, and exit. Used to check it starts."""
    window = Window(selftest=True)
    window.update()
    window.say("Self test: the window opened.", "good")
    window.update()
    print("status lines:")
    for text, state in facts():
        print(f"  [{state}] {text}")
    print("buttons:", ", ".join(str(button["state"]) for button in window.buttons))
    window.destroy()
    print("self test passed")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        Window().mainloop()
