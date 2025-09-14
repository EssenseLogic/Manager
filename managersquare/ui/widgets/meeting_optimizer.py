
from PySide6.QtWidgets import QWidget, QVBoxLayout, QFormLayout, QLineEdit, QPushButton, QLabel, QSpinBox, QDoubleSpinBox

class MeetingOptimizer(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        t = QLabel("Meeting Cost & Hygiene Checker"); t.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(t)
        form = QFormLayout()
        self.people = QSpinBox(); self.people.setRange(1,1000); self.people.setValue(6)
        self.minutes = QSpinBox(); self.minutes.setRange(5,480); self.minutes.setValue(30)
        self.rate = QDoubleSpinBox(); self.rate.setRange(0,100000); self.rate.setValue(1200.0); self.rate.setDecimals(2)
        form.addRow("People count", self.people); form.addRow("Duration (minutes)", self.minutes); form.addRow("Avg hourly rate (INR)", self.rate)
        lay.addLayout(form)
        self.output = QLabel("")
        btn = QPushButton("Estimate Cost"); btn.clicked.connect(self.estimate); lay.addWidget(btn); lay.addWidget(self.output)

    def estimate(self):
        cost = self.people.value() * (self.minutes.value()/60.0) * self.rate.value()
        hygiene = "Consider async update or smaller group." if cost > 10000 else "Looks reasonable. Ensure agenda/outcomes."
        self.output.setText(f"Estimated cost: ₹{cost:,.0f} — {hygiene}")
