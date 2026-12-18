import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "windows")
from PySide6.QtWidgets import QApplication
from config import ROOT
from core.session import Session
from dashboard.window import Window
from dashboard.editor import Edit
from tempfile import TemporaryDirectory
import json


def run():
    app = QApplication([])
    with TemporaryDirectory() as tmp:
        win = Window(Session(tmp))
        win.resize(1260, 780)
        win.ensurePolished()
        win.layout().activate()
        app.processEvents()
        win.text.setText(
            "Design a house on 35 ft × 50 ft with ground plus two floors and three bedrooms"
        )
        win.send()
        assert win.s.brief["floors"] == 3
        win.update_brief(json.loads((ROOT / "examples/brief.json").read_text()))
        win.option.setCurrentIndex(1)
        win.floor.setCurrentIndex(1)
        app.processEvents()
        assert win.export.isEnabled()
        win.grab().save(str(Path(tmp) / "dashboard-check.png"))
        edit = Edit(win, win.s.brief)
        edit.save()
        assert edit.data == win.s.brief
        win.confirm = lambda *a: True
        win.produce()
        app.processEvents()
        assert win.files.count() >= 7
        win.text.setText("bedrooms=4")
        win.send()
        assert win.s.folder is None
        win.close()
        print("Desktop smoke passed")


if __name__ == "__main__":
    run()
