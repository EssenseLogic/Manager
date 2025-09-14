
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QPushButton, QHBoxLayout, QMessageBox

class NudgeCenter(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        self.table = QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(["Title","Category","Description","Reference"])
        lay.addWidget(self.table)
        btns = QHBoxLayout(); lay.addLayout(btns)
        apply_btn = QPushButton("Mark Nudge Applied"); apply_btn.clicked.connect(self.apply_nudge); btns.addWidget(apply_btn)
        self.refresh()

    def refresh(self):
        ns = self.repo.all_nudges()
        self.table.setRowCount(0)
        for n in ns:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(n['title']))
            self.table.setItem(r,1,QTableWidgetItem(n['category']))
            self.table.setItem(r,2,QTableWidgetItem(n['description']))
            self.table.setItem(r,3,QTableWidgetItem(n['reference']))
            self.table.setVerticalHeaderItem(r, QTableWidgetItem(str(n['id'])))

    def apply_nudge(self):
        r = self.table.currentRow()
        if r < 0: QMessageBox.information(self, "Select", "Select a row."); return
        nid = int(self.table.verticalHeaderItem(r).text())
        self.repo.apply_nudge(nid, note="applied via UI")
        QMessageBox.information(self, "Logged", "Nudge application logged.")
