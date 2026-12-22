import hashlib
import json
import os
import queue
import subprocess
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

OWNER = "ropogofityma-stack"
REPO = "Promethium-Sniper"
APP_ASSET = "PromethiumSniper.exe"
BG, PANEL, PURPLE = "#0b0b12", "#191927", "#9b5cff"
TEXT, MUTED = "#f3efff", "#aaa3bd"
USER_AGENT = "Promethium-Sniper-Installer"
APP_FOLDER = "Promethium Sniper"


def install_default():
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        raise RuntimeError("The Windows Local AppData folder could not be located.")
    return Path(local) / "Programs" / APP_FOLDER


def installation_folder(parent):
    """Create an app-specific directory under the selected location."""
    parent = Path(parent)
    if parent.name.casefold() == APP_FOLDER.casefold():
        return parent
    return parent / APP_FOLDER


def latest_asset():
    request = urllib.request.Request(
        f"https://api.github.com/repos/{OWNER}/{REPO}/releases/latest",
        headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        release = json.load(response)
    asset = next((item for item in release.get("assets", [])
                  if item.get("name") == APP_ASSET), None)
    if not asset or not asset.get("browser_download_url"):
        raise RuntimeError(f"The latest published release does not contain {APP_ASSET}.")
    return asset


def download_app(asset, folder, progress=lambda *_: None):
    """Replace only the application after the complete download has been checked."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / APP_ASSET
    temporary = None
    try:
        request = urllib.request.Request(asset["browser_download_url"],
                                         headers={"User-Agent": USER_AGENT})
        expected_size = int(asset.get("size", 0))
        if expected_size <= 0:
            raise RuntimeError("GitHub did not provide a valid application size.")
        digest = hashlib.sha256()
        total = 0
        with urllib.request.urlopen(request, timeout=90) as response:
            with tempfile.NamedTemporaryFile(dir=folder, prefix="promethium-",
                                             suffix=".tmp", delete=False) as output:
                temporary = Path(output.name)
                while chunk := response.read(256 * 1024):
                    output.write(chunk)
                    digest.update(chunk)
                    total += len(chunk)
                    progress(total, expected_size)
        if total != expected_size:
            raise RuntimeError("The download size does not match the release asset.")
        with temporary.open("rb") as downloaded:
            if downloaded.read(2) != b"MZ":
                raise RuntimeError("The downloaded file is not a Windows executable.")
        expected_digest = asset.get("digest")
        if expected_digest and expected_digest != "sha256:" + digest.hexdigest():
            raise RuntimeError("The downloaded file does not match the release digest.")
        try:
            os.replace(temporary, target)
        except PermissionError as exc:
            raise RuntimeError("Close Promethium Sniper and try again. The existing app was kept.") from exc
        return target
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def create_shortcuts(target, locations=None):
    # Pass paths through the environment so spaces and shell characters stay literal.
    script = r"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$w = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$start = [Environment]::GetFolderPath('Programs')
if ($env:PROMETHIUM_SHORTCUT_DESKTOP -and $env:PROMETHIUM_SHORTCUT_START) {
    $desktop = $env:PROMETHIUM_SHORTCUT_DESKTOP
    $start = $env:PROMETHIUM_SHORTCUT_START
}
if (-not $desktop -or -not $start) { throw 'Windows shortcut folders could not be located.' }
[IO.Directory]::CreateDirectory($desktop) | Out-Null
[IO.Directory]::CreateDirectory($start) | Out-Null
foreach ($dir in @($desktop, $start)) {
    $s = $w.CreateShortcut((Join-Path $dir 'Promethium Sniper.lnk'))
    $s.TargetPath = $env:PROMETHIUM_SHORTCUT_TARGET
    $s.WorkingDirectory = [IO.Path]::GetDirectoryName($env:PROMETHIUM_SHORTCUT_TARGET)
    $s.Save()
}
"""
    import base64
    encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    env = os.environ.copy()
    env["PROMETHIUM_SHORTCUT_TARGET"] = str(target)
    env.pop("PROMETHIUM_SHORTCUT_DESKTOP", None)
    env.pop("PROMETHIUM_SHORTCUT_START", None)
    if locations is not None:
        env["PROMETHIUM_SHORTCUT_DESKTOP"] = str(locations[0])
        env["PROMETHIUM_SHORTCUT_START"] = str(locations[1])
    result = subprocess.run(
        [str(powershell), "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Windows could not create the shortcuts.")


class Installer:
    def __init__(self, root):
        self.root = root
        root.title("Promethium Sniper Setup")
        root.geometry("540x420")
        root.resizable(False, False)
        root.configure(bg=BG)
        self.folder = tk.StringVar(value=str(install_default().parent))
        self.status = tk.StringVar(value="Ready to install or update.")
        self.launch = tk.BooleanVar(value=True)
        self.events = queue.Queue()
        self.busy = False
        root.protocol("WM_DELETE_WINDOW", self.close)

        tk.Label(root, text="PROMETHIUM", bg=BG, fg=PURPLE,
                 font=("Segoe UI", 22, "bold")).pack(pady=(20, 2))
        tk.Label(root, text="SNIPER  •  INSTALLER", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(pady=(0, 16))
        panel = tk.Frame(root, bg=PANEL, padx=18, pady=14)
        panel.pack(fill="x", padx=24)
        tk.Label(panel, text="Install location (parent folder)", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        row = tk.Frame(panel, bg=PANEL)
        row.pack(fill="x", pady=(8, 0))
        self.entry = tk.Entry(row, textvariable=self.folder, bg="#242437", fg=TEXT,
                              insertbackground=TEXT, relief="flat", font=("Segoe UI", 9))
        self.entry.pack(side="left", fill="x", expand=True, ipady=7)
        self.browse_button = tk.Button(row, text="Browse", command=self.browse,
                                       bg="#34304a", fg=TEXT, relief="flat", padx=12)
        self.browse_button.pack(side="left", padx=(8, 0), ipady=4)
        tk.Label(panel, text="Setup creates a Promethium Sniper folder here.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 0))
        tk.Label(root, text="Downloads the latest published release from GitHub.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(pady=(14, 8))
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Purple.Horizontal.TProgressbar", background=PURPLE,
                        troughcolor=PANEL, bordercolor=PANEL)
        self.progress = ttk.Progressbar(root, mode="determinate", length=460,
                                         style="Purple.Horizontal.TProgressbar")
        self.progress.pack(padx=30)
        tk.Label(root, textvariable=self.status, bg=BG, fg=TEXT, wraplength=480,
                 font=("Segoe UI", 9)).pack(pady=(8, 4))
        tk.Checkbutton(root, text="Launch Promethium Sniper after installation",
                       variable=self.launch, bg=BG, fg=TEXT, activebackground=BG,
                       activeforeground=TEXT, selectcolor=PANEL).pack()
        self.button = tk.Button(root, text="INSTALL / UPDATE", command=self.start,
                                bg=PURPLE, fg="white", activebackground="#8144d6",
                                relief="flat", font=("Segoe UI", 10, "bold"),
                                padx=24, pady=8)
        self.button.pack(pady=(8, 0))
        root.after(100, self.poll)

    def browse(self):
        chosen = filedialog.askdirectory(initialdir=self.folder.get(), parent=self.root)
        if chosen:
            self.folder.set(chosen)

    def close(self):
        if self.busy:
            messagebox.showinfo("Setup", "Please wait for installation to finish.", parent=self.root)
        else:
            self.root.destroy()

    def start(self):
        folder = self.folder.get().strip()
        if not folder or not Path(folder).is_absolute():
            messagebox.showerror("Setup", "Choose an absolute installation folder.", parent=self.root)
            return
        self.busy = True
        self.button.config(state="disabled")
        self.entry.config(state="disabled")
        self.browse_button.config(state="disabled")
        self.progress["value"] = 0
        self.status.set("Checking the latest GitHub release...")
        threading.Thread(target=self.install, args=(installation_folder(folder),), daemon=True).start()

    def install(self, folder):
        try:
            asset = latest_asset()
            self.events.put(("status", "Downloading the latest app..."))
            target = download_app(asset, folder,
                                  lambda n, size: self.events.put(("progress", n * 100 / size)))
            self.events.put(("status", "Creating shortcuts..."))
            create_shortcuts(target)
            self.events.put(("done", target))
        except urllib.error.HTTPError as exc:
            self.events.put(("error", f"GitHub returned HTTP {exc.code}. Check the published release and try again."))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "status":
                    self.status.set(value)
                elif kind == "progress":
                    self.progress["value"] = value
                elif kind in ("done", "error"):
                    self.busy = False
                    self.button.config(state="normal")
                    self.entry.config(state="normal")
                    self.browse_button.config(state="normal")
                    if kind == "error":
                        self.status.set("Setup could not finish. You can try again.")
                        messagebox.showerror("Promethium Setup", value, parent=self.root)
                    else:
                        self.progress["value"] = 100
                        self.status.set("Installation complete.")
                        if self.launch.get():
                            try:
                                os.startfile(str(value))
                            except OSError as exc:
                                messagebox.showerror("Launch failed", str(exc), parent=self.root)
                        messagebox.showinfo("Promethium Setup", "Installation complete.", parent=self.root)
        except queue.Empty:
            pass
        self.root.after(100, self.poll)


if __name__ == "__main__":
    window = tk.Tk()
    Installer(window)
    window.mainloop()
