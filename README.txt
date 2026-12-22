PROMETHIUM SNIPER
=================

A Windows desktop username-candidate generator and local verification tracker.
Candidates are generated locally. Verify them in Discord's official interface
and mark them Available, Taken, or Unverified in the app. The app does not
bulk-query Discord or use its private availability endpoint.

INSTALL OR UPDATE
-----------------
Download only PromethiumSniperSetup.exe from the latest published release:
https://github.com/ropogofityma-stack/Promethium-Sniper/releases/latest

Run it on 64-bit Windows. Setup downloads PromethiumSniper.exe from the latest
published release, installs it under %LOCALAPPDATA%\Programs\Promethium Sniper
by default, and creates Desktop and Start Menu shortcuts. Choose a different
writable parent folder to install into its Promethium Sniper subfolder.
You can optionally launch the app after installation.

Run the same setup again to update. Close the app first. Setup replaces the
application in the Promethium Sniper subfolder and leaves its saved data there.
If you choose another parent folder, setup installs there instead. Internet access and a
public GitHub release containing the application are required.

FEATURES
--------
- Black and purple desktop interface.
- Custom username length (2-32) and character groups.
- Optional filtering of leading, trailing, and consecutive periods.
- Randomized or sequential local generation.
- Search, multi-select, copy, and Copy + Open Discord.
- Mark candidates Available, Taken, or Unverified.
- Automatic local save and CSV or TXT export.

RUN FROM SOURCE
---------------
Install Windows Python 3.12 with Tcl/Tk, then run RUN_APP.bat or:
    py -3.12 promethium_sniper.py

The app and installer use only Python's standard library. The source checkout
includes promethium_sniper_data.json. The standalone build does not bundle it.
The app saves data and its optional error log beside the executable or script.
Use a writable directory. Back up the JSON file before moving an installation.

BUILD ON WINDOWS
----------------
Install 64-bit Python 3.12 with Tcl/Tk. Run BUILD_EXE.bat, or run these commands
from the repository root in PowerShell:
    py -3.12 -m pip install -r requirements-build.txt
    py -3.12 -m unittest discover -s tests -v
    py -3.12 -m PyInstaller --noconfirm --clean PromethiumSniper.spec
    py -3.12 -m PyInstaller --noconfirm --clean PromethiumSniperSetup.spec

The outputs are dist\PromethiumSniper.exe and
dist\PromethiumSniperSetup.exe. Both are one-file, windowed builds.
PyInstaller must build Windows executables on Windows.

PUBLISH A RELEASE
-----------------
1. Commit and push the source and workflow to the repository.
2. On GitHub, check Settings > Actions > General > Workflow permissions.
   The workflow requests contents: write for its publishing job. Repository or
   organization policy must allow that permission.
3. Create and push a new stable tag on the desired commit, for example:
       git tag v2.1.2
       git push origin v2.1.2
4. Open Actions > Build and publish Windows release. The Windows job tests and
   builds both files. The publishing job creates a draft if needed, uploads
   both assets, and publishes the draft as the latest stable release.

To rebuild an existing tag, open the workflow in Actions, choose Run workflow,
and enter the existing stable tag (for example v2.1.2). This uses the code at
that tag. Existing release assets with the same names are replaced. An already
published stable release keeps its latest designation. Draft or prerelease
entries for that tag are published as the latest stable release after upload.
The workflow never creates a second tag or release for the same tag.

Users should download only PromethiumSniperSetup.exe. The app EXE remains a
release asset so setup can download it. GitHub's latest endpoint excludes drafts
and prereleases. If setup reports a missing app asset, check the latest release
and rerun the workflow for its tag.

TROUBLESHOOTING
---------------
If updating fails, close all running copies of Promethium Sniper and retry.
GitHub may rate-limit unauthenticated downloads or be unavailable. Retry later
if needed. Shortcuts are created in the current user's Windows folders.
Discord controls username availability. A generated candidate is only an idea
until Discord's official interface confirms it.
