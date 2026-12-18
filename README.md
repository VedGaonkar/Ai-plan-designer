# JARVIS | House design studio

JARVIS is a Windows Python application for rectangular residential concept studies. It collects a brief, compares two editable zoning options, asks you to approve one for export and creates a new set of project files. Keep the design and structural reviews separate. Every output requires qualified professional review before construction.

## Start here

On the development PC, double-click **Start JARVIS.cmd** inside the existing JARVIS folder. The launcher can use the isolated Python 3.11 environment in the parent directory.

On another PC, extract the ZIP into a new writable folder, install x64 Python 3.11, and run these commands from the extracted JARVIS folder in PowerShell.

```powershell
.\Install.ps1
.\.venv\Scripts\python.exe main.py --status
.\.venv\Scripts\python.exe main.py
```

If the Python launcher cannot find 3.11, use ` .\Install.ps1 -Python 'C:\Path\To\Python311\python.exe' `. The optional `-WithStaad` flag adds Bentley's Python wrapper. [Installation and host setup](documentation/INSTALL.md) includes the manual procedure.

## Try the workflow

1. Choose **Load training site** to explore fictional 35 × 50 ft inputs, or type a command such as “Design a 35 ft × 50 ft house with ground plus two floors, three bedrooms, three bathrooms, parking, kitchen, living room, staircase and balcony”.
2. Select **Edit brief**. Supply missing lengths with units, true room requirements, orientation, applicable regulations, occupancy and preferences. Parking needs an explicit car count. Enter a factual status such as “not set” for a genuinely undecided budget. Never copy demo setbacks into a real project.
3. Review **Compare**, both options and every level. Use **Brief** to check the interpreted inputs. Teal segments mark side windows. The lower edge faces the road. Preview labels use the selected units.
4. Try “make it four bedrooms” or `hall=1.4 m; front=6 ft; balcony=yes`. A revision resets the export selection. The offline parser extracts supported details only. Verify the entire brief after every command.
5. Select **Review and export selected option**. Only confirm a concept you have inspected. **Files** lists the resulting package. Double-click a main file or use **Output folder**. **Office** opens read-only copies for inspection. Use Save As for a separate edited version.
6. **New project** starts a fresh brief and retains earlier versions. **Load project JSON** restores an output brief or a revision under logs. All JSON lengths are metres. Keep only one running editor per project folder.

## What gets written

| File | Purpose |
| --- | --- |
| Concept.dxf | Editable AutoCAD-compatible plan geometry, dimensions, schematic elevation and section, paper layouts |
| Concept.jarvis.json | Reviewed geometry for manual selection in the Revit add-in |
| BOQ.xlsx | Quantity inputs, source-backed rates, direct costs and labour |
| Review.docx | Project review, specification prompts and room schedule |
| Concept.pptx | One slide per storey with editable room shapes |
| brief.json, inputs.json | Project settings and optional measurement/rate data |
| complete.json | Written last. Treat a folder without this marker as an incomplete architectural export. |

Structural files use a separate input and approval. No engineering frame is inferred from rooms. The included [Excel template](templates/BOQ.xlsx) and [Word template](templates/Review.docx) are editable independently.

## Online and voice

Text works offline. To use OpenAI, copy .env.example to .env only if .env does not exist, and supply OPENAI_API_KEY locally or as a Windows environment variable. Do not put keys in commands. **OpenAI** sends the current brief and command with each online request. Review proposed edits before applying. The Responses API gets only one strict tool, revise_brief. The model cannot export, approve, execute code or control applications.

**Voice** asks before recording eight seconds and sending the WAV to OpenAI. Check the transcript before Send. **Speak** uses Windows SAPI. Online operations require network access and may incur API charges. Logs, briefs and costing inputs are stored locally in plaintext. Keep them private. No automatic deletion or cloud sync is implemented.

## Further reading

- [Installation, CLI, Revit build and integration checks](documentation/INSTALL.md)
- [Costing and structural data contracts](documentation/INPUTS.md)
- [Test evidence](documentation/TESTING.md)
- [Known limits and next steps](documentation/LIMITS.md)
- [Delivery checklist](documentation/CHECKLIST.md)
