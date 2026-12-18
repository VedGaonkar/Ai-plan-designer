# Installation and integration guide

## Windows

Use a new writable local directory. Install 64-bit CPython 3.11 with pip and venv. From that directory either run Install.ps1 or use PowerShell directly.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --status
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

If py cannot find Python, use the full interpreter path with PowerShell's call operator. For the existing development checkout, the working interpreter from inside JARVIS is `..\.py311\Scripts\python.exe`. The archive contains source, templates and examples. It excludes the interpreter, SDK, credentials, user logs and third-party binaries. No execution-policy changes are necessary for manual installation.

A configured OpenAI key enables the optional API calls. The dashboard indicates key presence, without testing billing or access. If microphone capture fails, check the Windows default recording device, desktop microphone permissions and support for mono 16 kHz capture. Offline text and Windows narration work independently.

## Command line

Run from JARVIS using the project interpreter. Every edit saves a revision. Use a separate folder for training if you have a real active project.

```powershell
python main.py --brief examples/brief.json
python main.py --command "hall=1.35 m; display=m"
python main.py --command compare
python main.py --export A
python main.py --export B --costs examples/costing.blank.json
```

The last two commands require interactive approval. A new output directory is created on each export. Keep backups of the whole project folder on separate storage. The application preserves prior revisions and refuses in-place replacement. Its history does not protect against disk loss.

## AutoCAD 2026

The DXF writer uses ezdxf without a CAD licence. Open Concept.dxf and inspect the J sheets. Geometry is in metres even when text and dimension values use decimal feet. For DWG conversion, open AutoCAD 2026 first, confirm its COM registration with --status, then choose DWG in the dashboard. Only a new copy of the generated DXF is opened. The controller uses AutoCAD.Application.25.1 and SaveAs format 64. Do not run on a host with unresolved modal prompts. Existing drawing edits are outside this release.

## Revit 2026

The add-in requires Windows x64, the .NET 8 SDK and a licensed Revit 2026 installation. With Revit closed, verify the actual installed file versions first. From the JARVIS folder run the following commands.

```powershell
$revit = 'C:\Program Files\Autodesk\Revit 2026'
Get-Item "$revit\Revit.exe","$revit\RevitAPI.dll","$revit\RevitAPIUI.dll" | Select-Object FullName,@{Name='Version';Expression={$_.VersionInfo.FileVersion}}
dotnet --list-sdks
dotnet build .\revit_addin\Jarvis.csproj -c Release "-p:RevitDir=$revit"
```

Use the real installation path. Set REVIT_DIR for the dashboard separately. Do not ship Autodesk DLLs. Copy your own Jarvis.dll from revit_addin\bin\Release\net8.0-windows to a new local folder. Edit a copy of Jarvis.addin so Assembly is its full path. Place the manifest in %APPDATA%\Autodesk\Revit\Addins\2026. Preserve existing files and use a new name if needed. Do not load duplicate manifest IDs.

Open Revit, open a disposable blank project, then choose the JARVIS external command under Add-Ins / External Tools. Select the Concept.jarvis.json from a complete export. Confirm the separate model. Decline template stairs for the first test. The handler creates a fresh metric document on an ExternalEvent, saves it under a unique BIM folder beside the job and exports Rooms.txt and Review.txt. The original active document is never the import target.

The metric template must supply basic system types and appropriate view types. Missing hosted door or window families are reported. A second opt-in uses StairsEditScope and template stair defaults. Review all geometry in a disposable file. If a run cannot fit or the template lacks a required type, use the shell-only import. Check for incomplete results if a later export step fails.

Compile-only check without a host uses `dotnet build revit_addin/Jarvis.csproj -c Release -p:ReferenceCheck=true`. This resolves third-party NuGet references version 2026.0.4. Always rebuild against installed DLLs for deployment.

## STAAD.Pro 2025

Install the optional wrapper in your environment using `python -m pip install -r requirements-staad.txt`. Check its version with `python -m pip show openstaadpy`. The official upstream branch can change. The tested wrapper version is recorded in TESTING.md. Launch exactly one licensed STAAD.Pro 2025 analytical model. A registered COM server alone does not mean it is ready.

- Read counts, file and base units with `python main.py --staad`.
- Read existing results with `python main.py --staad NODE MEMBER CASE`, substituting numeric IDs. Review the selected units, support and case before interpreting the JSON. Local end forces are returned at both ends.
- For separate deck generation and an optional analysis, follow [the input contract](INPUTS.md). Do not run using speculative input.

## References

The implementation follows [OpenAI function calling](https://developers.openai.com/api/docs/guides/function-calling/), [file transcription](https://developers.openai.com/api/docs/guides/speech-to-text/), [AutoCAD 2026 ActiveX changes](https://help.autodesk.com/cloudhelp/2026/CHS/AutoCAD-ActiveX/files/GUID-08A11B6E-7618-4E17-9E65-5405321D38E3.htm), [ActiveX save constants](https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-ActiveX/files/GUID-04B5A49A-96B3-4CE1-9AED-7C3DE85225F5.htm), [Autodesk external events](https://help.autodesk.com/view/RVT/2026/ENU/?guid=f265a2c9-8540-9c97-9b37-4f7442becac2), [straight runs](https://help.autodesk.com/view/RVT/2026/ENU/?guid=54fd7462-c16c-41bf-705f-ede3af0bc572) and [Bentley's OpenSTAADpy project](https://github.com/BentleySystems/openstaadpy).
