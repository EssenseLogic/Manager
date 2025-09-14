
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QTableWidget, QTableWidgetItem, QDoubleSpinBox, QPushButton, QLabel

DIMENSIONS = ["Delivery","Communication","Systems","Coaching","Innovation"]

class GVAMap(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        hdr = QLabel("GVA Map — Guaranteed Value Add (0..1)"); hdr.setStyleSheet("font-weight:600;"); lay.addWidget(hdr)

        row = QHBoxLayout(); lay.addLayout(row)
        self.member = QComboBox()
        for m in self.repo.members(): self.member.addItem(m['name'], m['id'])
        self.member.currentIndexChanged.connect(self.refresh)
        row.addWidget(self.member)

        self.table = QTableWidget(0, 2); self.table.setHorizontalHeaderLabels(["Dimension","Score (0..1)"]); lay.addWidget(self.table)
        self.btn = QPushButton("Save GVA"); self.btn.clicked.connect(self.save); lay.addWidget(self.btn)
        self.summary = QLabel("Overall GVA: 0.00"); lay.addWidget(self.summary)
        self.refresh()

    def refresh(self):
        mid = self.member.currentData(); gva = self.repo.gva_for_member(mid)
        self.table.setRowCount(0)
        for d in DIMENSIONS:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(d))
            spin = QDoubleSpinBox(); spin.setRange(0.0,1.0); spin.setSingleStep(0.05); spin.setValue(float(gva.get(d,0.5)))
            self.table.setCellWidget(r,1,spin)
        ov = self.repo.overall_gva(mid)
        self.summary.setText(f"Overall GVA: {ov:.2f}")

    def save(self):
        mid = self.member.currentData()
        for r in range(self.table.rowCount()):
            d = self.table.item(r,0).text()
            score = self.table.cellWidget(r,1).value()
            self.repo.set_gva(mid, d, score)
        self.refresh()
