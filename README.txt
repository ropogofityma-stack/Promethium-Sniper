PROMETHIUM SNIPER v2.0
======================

A desktop username-candidate generator and local verification tracker.
It is our own app and runs locally on Windows.

IMPORTANT ABOUT AVAILABILITY CHECKING
-------------------------------------
This version does NOT bulk-query Discord or automate Discord's private
availability endpoint. The prior scanner received immediate HTTP 429 cooldowns.
This app avoids causing more of those cooldowns by generating candidates locally.
You can copy a candidate, open Discord's official interface, check it there,
and mark it Available or Taken in the app.

FEATURES
--------
- Dark black/purple Promethium desktop interface.
- Custom minimum and maximum username length (2-32).
- Character groups: a-z, 0-9, underscore, period.
- Optional filtering of leading/trailing/consecutive periods.
- Randomized candidate generation, with sequential option.
- Search, multi-select, copy, and Copy + Open Discord.
- Mark candidates Available, Taken, or Unverified.
- Automatic local save; export CSV or TXT.
- Responsive title that shrinks to fit smaller windows.

RUN FROM SOURCE
---------------
1. Install Python 3.10 or newer from https://www.python.org/downloads/ .
2. Extract this folder.
3. Double-click RUN_APP.bat, or run:
       py promethium_sniper.py

BUILD A STANDALONE EXE
----------------------
1. On Windows, double-click BUILD_EXE.bat.
2. It installs PyInstaller and builds the app.
3. Your EXE will be at:
       dist\PromethiumSniper.exe

The EXE build must be run on Windows. This package does not include a
precompiled Windows EXE.

DATA AND TROUBLESHOOTING
-----------------------
The app saves its data beside the script or EXE:
- promethium_sniper_data.json
- promethium_sniper_error.log (only if an error occurs)

Keep the EXE in a folder where you can write files (for example Documents\
Promethium Sniper). Do not run it directly from a read-only Program Files folder.

Discord controls username availability and its own rate limits. A generated
candidate is only an idea until Discord's official interface confirms it.
