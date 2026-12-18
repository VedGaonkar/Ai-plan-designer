from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QScrollArea,
    QWidget,
    QVBoxLayout,
    QLineEdit,
    QMessageBox,
    QComboBox,
)
from house_design.brief import FIELDS, LENGTHS, FLAGS, from_strings


class Edit(QDialog):
    def __init__(self, parent, brief):
        super().__init__(parent)
        self.setWindowTitle("Project brief")
        self.resize(550, 675)
        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel("Include units on lengths. Side setbacks face inward from the road.")
        )
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        form = QFormLayout(body)
        self.inputs = {}
        for key in ("name", *[k for k in FIELDS if k != "name"]):
            value = brief.get(key, "")
            choices = {"shape": ["rectangle"], "display": ["m", "ft"], "parking": ["0", "1"]}
            if key in FLAGS:
                choices[key] = ["yes", "no"]
            if key in choices:
                line = QComboBox()
                line.addItems(["", *choices[key]])
                line.setCurrentText(
                    ("yes" if value else "no") if type(value) == bool else str(value)
                )
            else:
                line = QLineEdit(str(value) + (" m" if key in LENGTHS and value != "" else ""))
                line.setPlaceholderText("e.g. 1.5 m or 5 ft" if key in LENGTHS else "Required")
            self.inputs[key] = line
            form.addRow(
                {
                    "height": "Floor-to-floor height",
                    "hall": "Hall width",
                    "north": "North on plan",
                    "display": "Drawing units",
                    "parking": "Cars",
                    "stair": "Stair type (straight)",
                    "floors": "Total floors incl. ground",
                }.get(key, key.title()),
                line,
            )
        scroll.setWidget(body)
        layout.addWidget(scroll)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self):
        v = {
            k: (line.text() if isinstance(line, QLineEdit) else line.currentText()).strip()
            for k, line in self.inputs.items()
        }
        try:
            self.data = from_strings({k: s for k, s in v.items() if s})
        except Exception as e:
            QMessageBox.warning(self, "Check brief", str(e))
            return
        self.accept()
