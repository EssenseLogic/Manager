
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QComboBox, QTextEdit, QPushButton
from PySide6.QtCore import QDateTime

GUIDES = {
    "Feedback (Radical Candor)": [
        "Start with Care Personally: acknowledge effort/context.",
        "Challenge Directly: say the observation and impact plainly.",
        "Invite dialogue: 'What am I missing?'",
        "Agree on a next step and date."
    ],
    "Delegation": [
        "Clarify outcome (Definition of Done).",
        "Explain constraints and context.",
        "Decide autonomy level (high/med/low).",
        "Set check‑in cadence; ask what support they need."
    ],
    "Difficult Conversation": [
        "State intent and desired relationship.",
        "Describe facts, then feelings, then effects.",
        "Ask their view; listen fully.",
        "Co‑create options; write down commitments."
    ],
    "Leverage Review (High Output Mgmt)": [
        "List 3 areas to create 10x leverage (automation, docs, training).",
        "What can you stop doing? What can be delegated?",
        "Which system/process will you improve this week?",
        "Communicate a 1‑to‑many update."
    ]
}

class CoachPanel(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        t = QLabel("Coach Panel — Script Builder"); t.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(t)
        self.kind = QComboBox(); self.kind.addItems(list(GUIDES.keys())); lay.addWidget(self.kind)
        self.out = QTextEdit(); lay.addWidget(self.out)
        btn = QPushButton("Generate Script"); btn.clicked.connect(self.generate); lay.addWidget(btn)

    def generate(self):
        k = self.kind.currentText()
        lines = GUIDES.get(k, [])
        now = QDateTime.currentDateTime().toString("yyyy-MM-dd hh:mm")
        script = f"[{k}] {now}\n" + "\n".join(f"{i+1}. {l}" for i,l in enumerate(lines))
        self.out.setText(script)
