
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLineEdit, QTextEdit, QPushButton, QLabel, QMessageBox

TEMPLATE = """## How I work
- Communication preferences:
- Decision style:
- 1:1 rhythm and expectations:

## My promises to you
- Psychological safety: I welcome hard truths and experiments.
- Feedback: I'll care personally and challenge directly.

## What I expect
- Ownership, clarity before speed, visible progress on OKRs.
- Bring your agenda to 1:1s; tell me where I'm blocking you.
"""

class ManagerReadme(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Manager README — set expectations proactively"))
        self.name = QLineEdit(); self.name.setPlaceholderText("Manager name"); lay.addWidget(self.name)
        self.body = QTextEdit(); self.body.setPlainText(TEMPLATE); lay.addWidget(self.body)
        btn = QPushButton("Export Markdown"); btn.clicked.connect(self.export_md); lay.addWidget(btn)
        self.out = QLabel(""); lay.addWidget(self.out)

    def export_md(self):
        name = self.name.text().strip() or "Manager"
        path = self.repo.export_manager_readme(name, self.body.toPlainText())
        self.out.setText(f"Saved to: {path}")
        QMessageBox.information(self, "Exported", f"README saved to:\n{path}")
