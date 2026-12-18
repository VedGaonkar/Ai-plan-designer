import os, sys, importlib.util
from pathlib import Path


def status():
    result = {
        "Python": sys.version.split()[0],
        "OpenAI": "Key set" if os.getenv("OPENAI_API_KEY") else "Offline",
    }
    if sys.platform == "win32":
        import winreg
        from win32com.client import GetActiveObject

        for app, key in {
            "AutoCAD": "AutoCAD.Application.25.1",
            "STAAD": "StaadPro.OpenSTAAD",
            "Excel": "Excel.Application",
            "Word": "Word.Application",
            "PowerPoint": "PowerPoint.Application",
        }.items():
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, key + "\\CLSID"):
                    pass
                result[app] = "Registered"
                try:
                    obj = GetActiveObject(key)
                    result[app] = "Active"
                    del obj
                except Exception:
                    pass
            except OSError:
                result[app] = "Not found"
    revit = Path(os.getenv("REVIT_DIR") or r"C:\Program Files\Autodesk\Revit 2026")
    result["Revit"] = (
        "API found"
        if all((revit / p).is_file() for p in ("RevitAPI.dll", "RevitAPIUI.dll", "Revit.exe"))
        else "Not found"
    )
    result["OpenSTAADpy"] = "Installed" if importlib.util.find_spec("openstaadpy") else "Missing"
    return result
