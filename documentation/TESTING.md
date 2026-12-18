# Verification report

Session dates were 18–19 December 2026, India time. Tests used a fictional rectangular site. None of the test inputs represent approved site, market or engineering criteria.

## Local findings

- Windows build 22621, 22H2. PATH pointed to Python 3.13.9 x64. The Python launcher initially reported no installed interpreter. The isolated project environment used CPython 3.11.18 x64. VS Code reported 1.149.0.
- Office executables were in C:\Program Files\Microsoft Office\root\Office16. Excel, Word and PowerPoint reported file version 16.0.20625.20206 and COM version 16.0.
- Searches of standard program directories, running processes and relevant COM registrations found no usable AutoCAD 2026, Revit 2026 installation or STAAD.Pro server. No installed Revit release could be matched. A private .NET SDK 8.0.428 was downloaded and checksum verified for compilation.
- An OpenAI key was absent from the environment. No project or microphone data was sent to the API.

## Results

| Check | Result and scope |
| --- | --- |
| pytest | 43 passed, including invalid plots and setbacks, mixed units, dimensions, overlap, uncovered space, area reconciliation, brief validation, rates, costs, same-clock saves, stale and declined approvals, failures and file readback |
| PySide6 | Native Windows hidden-window smoke passed. Entered a command, restored a complete brief, selected option B and level 1, round-tripped the editor, simulated confirmation, exported and invalidated the selection with a later edit. See Dashboard.png. |
| DXF | Generated, reopened and audited R2018 drawings with ezdxf. Verified metre units, six dimension entities and J-04 for the three-floor fixture. AutoCAD display and DWG conversion remain unverified. |
| Excel | Live COM opened generated workbook. Temporary synthetic data gave 644, then 646 after changing a driver. Removing the rate source restored Incomplete. Test changes were discarded. |
| Word | Live COM opened both files. Inspected printed previews of the one-page blank template and two-page training report. |
| PowerPoint | Live COM opened a generated deck and counted three editable slides. Inspected a rendered first slide. |
| Voice | Device enumeration and two SAPI voices available. SAPI generated a 98,350-byte test WAV. No microphone capture, API transcription, end-to-end audio or subjective playback test. |
| OpenAI | SDK imported. Mock-only Responses tool arguments and blocked-verb tests. No paid request. |
| AutoCAD | Mock-only COM test confirms a separate input copy, format 64 and preservation of the test source. No native DWG was produced. |
| Revit | Release x64 compile with .NET 8 against Nice3point Revit API and UI 2026.0.4 references succeeded with zero errors and warnings. No live RVT, family, stair, schedule or transaction validation. |
| STAAD | Official OpenSTAADpy 26.0.2.6 installed and imported. A live connect attempt returned application not found. Synthetic deck generation passed. Query, local force requests, guarded AnalyzeEx and prior-file protections tested with mocks. No solver run or native parser check. |

## Repeat

From the JARVIS folder, use your project Python. The Office test is optional and requires a licensed, available Office session. Close PowerPoint first. It creates a unique test directory beside JARVIS and leaves previews for inspection.

```powershell
python main.py --status
python -m pytest -q
python -m tests.desktop_smoke
python -m tests.office_live
```

The named installer was syntax-checked. A separate clean-machine installation has not been tested. The tests check software behavior and file structure. They cannot establish design compliance, buildability or structural adequacy.
