
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QTextEdit, QPushButton, QMessageBox
from PySide6.QtCore import QDate
from string import Template
import os, sys

class OneOnOne(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        t = QLabel("1:1 Journal"); t.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(t)
        row = QHBoxLayout(); lay.addLayout(row)
        self.member = QComboBox()
        for (id_, name) in self.repo.list_member_pairs():
            self.member.addItem(name, id_)
        self.text = QTextEdit(); self.text.setPlaceholderText("Notes… Use the 'Template' button.")
        row.addWidget(self.member); lay.addWidget(self.text)
        actions = QHBoxLayout(); lay.addLayout(actions)
        tpl = QPushButton("Insert Template"); tpl.clicked.connect(self.insert_template); actions.addWidget(tpl)
        save = QPushButton("Save Note"); save.clicked.connect(self.save_note); actions.addWidget(save)

    def _tpl_path(self):
        pkg_root = os.path.dirname(sys.modules['managersquare'].__file__)
        return os.path.join(pkg_root, 'data', 'templates', 'one_on_one.md')

    def insert_template(self):
        member = self.member.currentText(); today = QDate.currentDate().toString("yyyy-MM-dd")
        try:
            with open(self._tpl_path(), 'r', encoding='utf-8') as f: raw = f.read()
        except Exception:
            raw = "# 1:1 — ${member} (${date})\n\n- Notes..."
        s = Template(raw).safe_substitute(member=member, date=today, commit1="", commit2="")
        self.text.insertPlainText(s)

    def save_note(self):
        member_id = self.member.currentData()
        if not self.text.toPlainText().strip():
            QMessageBox.information(self, "Empty", "Nothing to save."); return
        today = QDate.currentDate().toString("yyyy-MM-dd")
        self.repo.add_one_on_one(member_id, today, mood="", highlights="", blockers="", commitments=self.text.toPlainText())
        self.text.clear(); QMessageBox.information(self, "Saved", "1:1 note saved.")
