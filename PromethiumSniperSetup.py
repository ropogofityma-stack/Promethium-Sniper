import json
import os
import subprocess
import threading
import urllib.error
import urllib.request
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

OWNER = "ropogofityma-stack"
REPO = "Promethium-Sniper"
APP_ASSET = "PromethiumSniper.exe"
INSTALL_DEFAULT = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "Programs", "Promethium Sniper"
)

BG, PANEL, PURPLE = "#101018", "#191927", "#9b5cff"
TEXT, MUTED = "#f3efff", "#aaa3bd"


class Installer:
    def __init__(self, root):
        self.root = root
        root.title("Promethium Sniper Setup")
        root.geometry("520x370")
        root.resizable(False, False)
        root.configure(bg=BG)
        self.folder = tk.StringVar(value=INSTALL_DEFAULT)
        self.status = tk.StringVar(value="Ready to install Promethium Sniper.")

        tk.Label(root, text="PROMETHIUM", bg=BG, fg=PURPLE,
                 font=("Segoe UI", 22, "bold")).pack(pady=(22, 2))
        tk.Label(root, text="SNIPER  •  INSTALLER", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(pady=(0, 20))

        panel = tk.Frame(root, bg=PANEL, padx=18, pady=16)
        panel.pack(fill="x", padx=24)
        tk.Label(panel, text="Installation folder", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")

        row = tk.Frame(panel, bg=PANEL)
        row.pack(fill="x", pady=(8, 0))
        tk.Entry(row, textvariable=self.folder, bg="#242437", fg=TEXT,
                 insertbackground=TEXT, relief="flat",
                 font=("Segoe UI", 9)).pack(side="left", fill="x", expand=True, ipady=7)
        tk.Button(row, text="Browse", command=self.browse, bg="#34304a",
                  fg=TEXT, relief="flat", padx=12).pack(side="left", padx=(8, 0), ipady=4)

        tk.Label(root, text="Downloads the latest app release from the official GitHub repository.",
                 bg=BG, fg=MUTED, wraplength=460,
                 font=("Segoe UI", 9)).pack(pady=(18, 8))
        self.progress = ttk.Progressbar(root, mode="indeterminate", length=460)
        self.progress.pack(padx=30, pady=(0, 8))
        tk.Label(root, textvariable=self.status, bg=BG, fg=TEXT,
                 wraplength=460, font=("Segoe UI", 9)).pack(pady=(0, 10))
        self.button = tk.Button(root, text="INSTALL", command=self.start,
                                bg=PURPLE, fg="white", activebackground="#8144d6",
                                relief="flat", font=("Segoe UI", 10, "bold"),
                                padx=28, pady=9)
        self.button.pack()

    def browse(self):
        chosen = filedialog.askdirectory(initialdir=self.folder.get())
        if chosen:
            self.folder.set(chosen)

    def start(self):
        folder = self.folder.get().strip()
        if not folder:
            messagebox.showerror("Setup", "Choose an installation folder.")
            return
        self.button.config(state="disabled")
        self.progress.start(12)
        threading.Thread(target=self.install, args=(folder,), daemon=True).start()

    def install(self, folder):
        try:
            self.set_status("Checking the latest GitHub release...")
            api = f"https://api.github.com/repos/{OWNER}/{REPO}/releases/latest"
            req = urllib.request.Request(api, headers={
                "User-Agent": "Promethium-Sniper-Installer",
                "Accept": "application/vnd.github+json"
            })
            with urllib.request.urlopen(req, timeout=30) as response:
                release = json.loads(response.read().decode("utf-8"))

            asset = next((a for a in release.get("assets", [])
                          if a.get("name") == APP_ASSET), None)
            if not asset or not asset.get("browser_download_url"):
                raise RuntimeError(
                    f"The latest release has no {APP_ASSET}. "
                    "Publish a release using the included GitHub Actions workflow first."
                )

            os.makedirs(folder, exist_ok=True)
            target = os.path.join(folder, APP_ASSET)
            temporary = target + ".download"
            self.set_status("Downloading the latest app...")
            download_req = urllib.request.Request(
                asset["browser_download_url"],
                headers={"User-Agent": "Promethium-Sniper-Installer"}
            )
            with urllib.request.urlopen(download_req, timeout=90) as response:
                with open(temporary, "wb") as output:
                    while True:
                        chunk = response.read(256 * 1024)
                        if not chunk:
                            break
                        output.write(chunk)

            if os.path.getsize(temporary) < 1024:
                raise RuntimeError("The downloaded file appears incomplete.")
            os.replace(temporary, target)
            self.set_status("Creating shortcuts...")
            self.shortcuts(target)
            self.root.after(0, self.progress.stop)
            self.root.after(0, self.status.set, "Installation complete!")
            self.root.after(0, self.finish, target)

        except urllib.error.HTTPError as exc:
            self.fail(f"GitHub returned HTTP {exc.code}. Check the repository release.")
        except Exception as exc:
            self.fail(str(exc))

    def set_status(self, value):
        self.root.after(0, self.status.set, value)

    def shortcuts(self, target):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        start = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                             "Microsoft", "Windows", "Start Menu", "Programs")
        os.makedirs(start, exist_ok=True)
        ps = r'''
$w = New-Object -ComObject WScript.Shell
$app = $args[0]
$desktop = $args[1]
$start = $args[2]
foreach ($p in @((Join-Path $desktop "Promethium Sniper.lnk"),
                 (Join-Path $start "Promethium Sniper.lnk"))) {
  $s = $w.CreateShortcut($p)
  $s.TargetPath = $app
  $s.WorkingDirectory = Split-Path $app
  $s.Save()
}
'''
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                        "-Command", ps, target, desktop, start],
                       check=True, capture_output=True, text=True)

    def fail(self, message):
        self.root.after(0, self.progress.stop)
        self.root.after(0, self.status.set, "Installation failed.")
        self.root.after(0, self.button.config, {"state": "normal"})
        self.root.after(0, messagebox.showerror, "Promethium Setup", message)

    def finish(self, target):
        self.button.config(state="normal", text="INSTALL AGAIN / UPDATE")
        if messagebox.askyesno("Promethium Sniper",
                               "Installation completed. Launch the app now?"):
            try:
                os.startfile(target)
            except OSError as exc:
                messagebox.showerror("Launch failed", str(exc))


if __name__ == "__main__":
    window = tk.Tk()
    Installer(window)
    window.mainloop()
