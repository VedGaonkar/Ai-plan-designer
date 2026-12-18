import json, os
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QLabel,
    QCheckBox,
    QComboBox,
    QProgressBar,
    QListWidget,
    QTextBrowser,
    QMessageBox,
    QFileDialog,
    QTabWidget,
)
from PySide6.QtCore import QThread, Signal, Qt
from config import ROOT
from core.session import Session
from controllers.status import status
from house_design.brief import FIELDS
from house_design.layout import compare
from .editor import Edit
from .plan import Plan
from voice.assistant import listen, speak

STYLE = """
QWidget {background:#0c1520;color:#dce9ef;font:10pt 'Segoe UI'}
QPushButton,QComboBox,QLineEdit {background:#1b2b3b;border:1px solid #304455;border-radius:6px;padding:7px 11px}
QPushButton:hover {background:#254056;border-color:#59cabb}
QPushButton:disabled {color:#607689}
QPushButton#main {background:#66dbc5;color:#08232b;font-weight:bold}
QPushButton#main:disabled {background:#204248;color:#88adae}
QLabel#title {font: bold 17pt 'Segoe UI'; color:#f5fbff}
QLabel#brand {font:bold 16pt 'Segoe UI';color:#6fe3cb;letter-spacing:4px}
QLabel#small {font:bold 9pt 'Segoe UI';color:#8aaabc}
QListWidget,QTextBrowser {background:#101e2b;border:1px solid #253848;padding:7px;border-radius:6px}
QListWidget::item {padding:5px}
QTabWidget::pane {border:0}
QTabBar::tab {background:#142331;padding:9px;color:#9fb5c6}
QTabBar::tab:selected {color:#7ee4d1;border-bottom:2px solid #7ee4d1}
QProgressBar {background:#243947;border:0;max-height:5px}
QProgressBar::chunk {background:#5ddabc}
"""


class Task(QThread):
    result = Signal(object)
    failed = Signal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        import pythoncom

        pythoncom.CoInitialize()
        try:
            self.result.emit(self.fn())
        except Exception as e:
            self.failed.emit(str(e))
        finally:
            pythoncom.CoUninitialize()


def heading(text, kind="small"):
    label = QLabel(text)
    label.setObjectName(kind)
    label.setTextFormat(Qt.PlainText)
    return label


def button(title, fn, primary=False):
    b = QPushButton(title)
    if primary:
        b.setObjectName("main")
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda: fn())
    return b


class Window(QMainWindow):
    def __init__(self, session=None):
        super().__init__()
        self.s = session or Session()
        self.pricing = None
        self.task = None
        self.setWindowTitle("JARVIS  /  House design studio")
        self.setStyleSheet(STYLE)
        self.resize(1280, 840)
        body = QWidget()
        self.setCentralWidget(body)
        root = QVBoxLayout(body)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)
        top = QHBoxLayout()
        root.addLayout(top)
        top.addWidget(heading("JARVIS", "brand"))
        top.addWidget(heading("    /    HOUSE DESIGN STUDIO"))
        top.addStretch()
        top.addWidget(heading("CONCEPT ONLY    •    PROFESSIONAL REVIEW REQUIRED"))
        top.addWidget(button("New project", self.reset))
        mid = QHBoxLayout()
        mid.setSpacing(18)
        root.addLayout(mid, 1)

        def panel(width=None):
            box = QWidget()
            if width:
                box.setFixedWidth(width)
            lay = QVBoxLayout(box)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(9)
            mid.addWidget(box, 0 if width else 1)
            return lay

        left = panel(205)
        stage = panel()
        right = panel(332)
        left.addWidget(heading("PROJECT"))
        self.name = heading("Untitled", "title")
        self.name.setWordWrap(True)
        self.name.setMaximumHeight(70)
        left.addWidget(self.name)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        left.addWidget(self.progress)
        self.state = heading("")
        left.addWidget(self.state)
        left.addWidget(button("Edit brief", self.edit, True))
        left.addWidget(button("Load training site", self.demo))
        left.addWidget(button("Load project JSON", self.load))
        left.addWidget(button("Add costing JSON", self.costs))
        left.addSpacing(10)
        left.addWidget(heading("CONNECTIONS"))
        self.connections = heading("")
        self.connections.setStyleSheet("color:#b5c8d5;font:10pt Consolas")
        left.addWidget(self.connections)
        left.addStretch()
        left.addWidget(button("Refresh status", self.probe))
        nav = QHBoxLayout()
        stage.addLayout(nav)
        nav.addWidget(heading("Layout study", "title"))
        nav.addStretch()
        self.option = QComboBox()
        self.option.addItems(["Option A", "Option B"])
        nav.addWidget(self.option)
        self.floor = QComboBox()
        nav.addWidget(self.floor)
        self.canvas = Plan()
        stage.addWidget(self.canvas, 1)
        self.option.currentIndexChanged.connect(self.paint_plan)
        self.floor.currentIndexChanged.connect(self.paint_plan)
        self.export = button(
            "Review and export selected option", lambda: self.safe(self.produce), True
        )
        stage.addWidget(self.export)
        tabs = QTabWidget()
        right.addWidget(tabs, 1)
        self.review = QTextBrowser()
        self.info = QTextBrowser()
        self.files = QListWidget()
        for widget, title in [
            (self.review, "Compare"),
            (self.info, "Brief"),
            (self.files, "Files"),
        ]:
            tabs.addTab(widget, title)
        self.tabs = tabs
        self.files.itemDoubleClicked.connect(lambda item: self.safe(lambda: self.open_file(item)))
        row = QHBoxLayout()
        right.addLayout(row)
        row.addWidget(
            button(
                "Output folder",
                lambda: self.safe(lambda: os.startfile(self.s.folder or self.s.store.out)),
            )
        )
        row.addWidget(button("Office", lambda: self.safe(self.office)))
        row.addWidget(button("DWG", lambda: self.safe(self.dwg)))
        row = QHBoxLayout()
        right.addLayout(row)
        row.addWidget(button("Read STAAD", lambda: self.safe(self.staad)))
        row.addWidget(button("Review STD", lambda: self.safe(self.deck)))
        right.addWidget(heading("RECENT ACTIVITY"))
        self.recent = QListWidget()
        self.recent.setMaximumHeight(120)
        self.recent.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.recent.setTextElideMode(Qt.ElideRight)
        right.addWidget(self.recent)
        self.notice = QLabel()
        self.notice.setTextFormat(Qt.PlainText)
        self.notice.setWordWrap(True)
        self.notice.setMaximumHeight(60)
        root.addWidget(self.notice)
        bottom = QHBoxLayout()
        root.addLayout(bottom)
        self.mic = button("🎙  Voice", self.record)
        bottom.addWidget(self.mic)
        self.text = QLineEdit()
        self.text.setPlaceholderText("Design a 35 ft × 50 ft house with ground plus two floors…")
        self.text.returnPressed.connect(self.send)
        bottom.addWidget(self.text, 1)
        self.cloud = QCheckBox("OpenAI")
        self.audio = QCheckBox("Speak")
        self.cloud.setToolTip("Send the current brief and command to OpenAI")
        bottom.addWidget(self.cloud)
        bottom.addWidget(self.audio)
        bottom.addWidget(button("Send", self.send, True))
        self.probe()
        self.safe(self.s.preview)
        self.refresh()
        if not self.s.brief:
            self.say("Enter a command, edit the project brief or explore the training site.")
        elif self.s.plans:
            self.say("Last saved brief restored. Review before exporting.")
        elif len(self.s.brief) < len(FIELDS):
            self.say(self.s.preview())

    def say(self, msg, error=False):
        self.notice.setText(msg[:260])
        self.notice.setToolTip(msg)
        self.notice.setStyleSheet("color:" + ("#ffac92" if error else "#91dace"))
        self.recent.insertItem(0, msg.splitlines()[0][:100] if msg else "Updated")

    def fail(self, e):
        import re

        msg = re.sub(r"sk-[\w-]+", "[redacted]", str(e))
        self.s.store.record("error", message=msg)
        self.say(msg, True)
        self.refresh()

    def safe(self, fn):
        try:
            fn()
        except Exception as e:
            self.fail(e)

    def probe(self):
        self.connections.setText("\n".join(f"{a:<12} {v}" for a, v in status().items()))

    def refresh(self):
        b = self.s.brief
        self.name.setText(b.get("name", "Untitled"))
        self.progress.setValue(int(100 * len(b) / len(FIELDS)))
        self.state.setText(
            f"{len(b)} / {len(FIELDS)} fields" + ("   •   Rates file" if self.pricing else "")
        )
        self.info.setPlainText(
            "\n".join(f"{k}    {b.get(k,'—')}" for k in FIELDS) + "\n\nAll saved lengths in metres."
        )
        self.review.setPlainText(
            compare(self.s.plans) + "\n\n" + "\n".join(self.s.plans[0]["notes"])
            if self.s.plans
            else "Complete the brief and resolve any validation messages to compare options."
        )
        self.floor.blockSignals(True)
        self.floor.clear()
        if self.s.plans:
            self.floor.addItems(["Level " + str(i) for i in range(b["floors"])])
        self.floor.blockSignals(False)
        self.export.setEnabled(bool(self.s.plans))
        self.paint_plan()
        self.files.clear()
        if self.s.folder:
            for f in sorted(self.s.folder.rglob("*")):
                if f.is_file():
                    self.files.addItem(str(f.relative_to(self.s.folder)))

    def paint_plan(self, *args):
        self.canvas.plan = self.s.plans[self.option.currentIndex()] if self.s.plans else None
        self.canvas.index = max(0, self.floor.currentIndex())
        self.canvas.update()

    def confirm(self, title, msg):
        return (
            QMessageBox.question(self, title, msg, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            == QMessageBox.Yes
        )

    def update_brief(self, data):
        self.s.replace(data)
        self.updated()

    def updated(self):
        self.refresh()
        done = bool(self.s.plans)
        self.tabs.setCurrentIndex(0 if done else 1)
        msg = "Compare the options and inspect each floor." if done else self.s.preview()
        self.say(msg)
        if self.audio.isChecked():
            self.async_run(lambda: speak(msg), lambda _: self.say(msg), "Speaking…")

    def edit(self):
        dlg = Edit(self, self.s.brief)
        if dlg.exec():
            self.safe(lambda: self.update_brief(dlg.data))

    def reset(self):
        if self.confirm("New project", "Start a blank brief? Earlier revisions remain in logs."):
            self.pricing = None
            self.safe(lambda: self.update_brief({}))

    def demo(self):
        if self.confirm(
            "Training site",
            "Load fictional test dimensions and preferences? Your previous revision stays in logs.",
        ):
            self.pricing = None
            self.safe(
                lambda: self.update_brief(json.loads((ROOT / "examples/brief.json").read_text()))
            )

    def pick(self):
        file, _ = QFileDialog.getOpenFileName(self, "Select JSON", str(ROOT), "JSON (*.json)")
        if not file:
            raise ValueError("No file selected")
        return json.loads(Path(file).read_text(encoding="utf-8-sig"))

    def load(self):
        self.pricing = None
        self.safe(lambda: self.update_brief(self.pick()))

    def costs(self):
        def add():
            from quantity_estimation.engine import estimate

            data = self.pick()
            if type(data) != dict or set(data) - {"measurements", "rates"}:
                raise ValueError("Check costing schema")
            estimate(**data)
            self.pricing = data
            self.refresh()
            self.say("Costing data attached for next export.")

        self.safe(add)

    def async_run(self, fn, callback, msg):
        if self.task and self.task.isRunning():
            return
        self.say(msg)
        self.centralWidget().setEnabled(False)
        self.task = Task(fn)
        self.on_result = callback
        self.task.result.connect(self.receive_result)
        self.task.failed.connect(self.fail)
        self.task.finished.connect(self.task_done)
        self.task.start()

    def task_done(self):
        self.centralWidget().setEnabled(True)

    def receive_result(self, value):
        self.safe(lambda: self.on_result(value))

    def closeEvent(self, event):
        if self.task and self.task.isRunning():
            event.ignore()
        else:
            event.accept()

    def send(self):
        cmd = self.text.text()
        self.text.clear()
        self.recent.insertItem(0, cmd)
        if self.cloud.isChecked():
            from ai_engine.router import route

            if not 0 < len(cmd.strip()) <= 2000:
                self.say("Enter 1 to 2000 characters", True)
                return
            self.s.store.record("command", text=cmd, cloud=True)
            self.async_run(
                lambda: route(cmd, self.s.brief, True), self.review_ai, "Interpreting command…"
            )
        else:

            def process():
                self.s.command(cmd)
                self.updated()

            self.safe(process)

    def review_ai(self, proposal):
        changes = [f"{k} = {v}" for k, v in proposal.items() if v != self.s.brief.get(k)]
        if not changes:
            self.say("No changes proposed.")
            return
        if self.confirm(
            "Apply proposed edits?", "Lengths in metres. Review all changes.\n" + "\n".join(changes)
        ):
            self.update_brief(proposal)
        else:
            self.say("Proposed changes discarded.")

    def record(self):
        if self.confirm(
            "Voice command",
            "Record eight seconds and send the audio to OpenAI for transcription? Review the text before sending.",
        ):

            def transcribed(t):
                self.text.setText(t)
                self.say("Review the transcript, then select Send.")

            self.async_run(listen, transcribed, "Listening for eight seconds…")

    def produce(self):
        def approve(p):
            return self.confirm(
                "Approve concept export",
                f'{p["brief"]["name"]}   /   Option {p["option"]}   /   {len(p["levels"])} levels\nCreate a new DXF, BIM job and Office files?\n\nConcept only. No code or structural verification. No existing model will be edited.',
            )

        folder = self.s.output(self.option.currentIndex(), approve, self.pricing)
        self.refresh()
        self.tabs.setCurrentIndex(2)
        self.say("Created " + str(folder))

    def open_file(self, item):
        f = (self.s.folder / item.text()).resolve()
        if f.parent == self.s.folder and f.suffix in (".docx", ".xlsx", ".pptx", ".dxf", ".json"):
            os.startfile(f)

    def office(self):
        from office.com import review

        if not self.s.folder:
            raise ValueError("Export first")
        if self.confirm("Office", "Open generated documents read-only in Microsoft Office?"):
            self.s.store.record("office_review", folder=str(self.s.folder))
            self.say("Office versions " + " / ".join(review(self.s.folder, True)))

    def dwg(self):
        from autocad.controller import dwg

        if not self.s.folder:
            raise ValueError("Export first")
        if self.confirm("AutoCAD", "Open a copy in running AutoCAD 2026 and save a new DWG?"):
            self.s.store.record("dwg_requested", folder=str(self.s.folder))
            self.say(str(dwg(self.s.folder / "Concept.dxf", True)))
            self.refresh()

    def staad(self):
        from staad.controller import export

        self.say("Read-only snapshot saved to " + str(export(self.s.store)))

    def deck(self):
        from staad.controller import stage

        def approve(text):
            dlg = QMessageBox(self)
            dlg.setWindowTitle("Structural review")
            dlg.setText(
                "Create a NEW input file with these engineer-supplied members, supports, loads and combinations? Review details before approving."
            )
            dlg.setDetailedText(text)
            dlg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            dlg.setDefaultButton(QMessageBox.No)
            return dlg.exec() == QMessageBox.Yes

        self.say("Wrote " + str(stage(self.pick(), self.s.store, approve)))
