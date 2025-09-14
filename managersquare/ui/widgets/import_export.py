
from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QFileDialog, QLabel, QMessageBox

class ImportExport(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Import/Export Tasks as CSV"))
        btn_e = QPushButton("Export Tasks → CSV"); btn_e.clicked.connect(self.export_csv); lay.addWidget(btn_e)
        btn_i = QPushButton("Import Tasks ← CSV"); btn_i.clicked.connect(self.import_csv); lay.addWidget(btn_i)
        self.status = QLabel(""); lay.addWidget(self.status)

    def export_csv(self):
        from pathlib import Path
        default = str(Path.home()/".managersquare"/"exports"/"tasks.csv")
        path, _ = QFileDialog.getSaveFileName(self, "Save CSV", default, "CSV Files (*.csv)")
        if not path: return
        p = self.repo.export_tasks_csv(path); self.status.setText(f"Exported: {p}")
        QMessageBox.information(self, "Exported", f"Tasks CSV saved to:\n{p}")

    def import_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open CSV", "", "CSV Files (*.csv)")
        if not path: return
        self.repo.import_tasks_csv(path); self.status.setText("Import complete."); QMessageBox.information(self, "Imported", "Tasks imported.")
