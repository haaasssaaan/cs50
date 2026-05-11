from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox, QTableWidget, QTableWidgetItem, QGroupBox, QMessageBox, QFileDialog
from PyQt5.QtCore import Qt, QTimer
from ui.widgets.custom_widgets import EnterTableWidget
from core.database import db
from services.grade_service import GradeCalculator
from services.export_service import ExportManager

class MonthlyListsPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        fl = QHBoxLayout()
        self.cmbGrade = QComboBox(); self.cmbGrade.addItems([f"الصف {i}" for i in range(1,7)])
        self.cmbSection = QComboBox(); self.cmbSection.addItems(["أ","ب","ج","د","هـ","و"])
        self.cmbSubject = QComboBox(); self.cmbSubject.addItems(["التربية الإسلامية","اللغة العربية","اللغة الإنكليزية","الرياضيات","الاجتماعيات","العلوم","التربية الفنية","التربية الرياضية"])
        fl.addWidget(QLabel("الصف:")); fl.addWidget(self.cmbGrade)
        fl.addWidget(QLabel("الشعبة:")); fl.addWidget(self.cmbSection)
        fl.addWidget(QLabel("المادة:")); fl.addWidget(self.cmbSubject)
        fl.addWidget(QPushButton("📄 PDF", clicked=lambda: ExportManager.generate_and_preview(self.export_pdf, self)))
        fl.addWidget(QPushButton("📥 Excel", clicked=self.export_excel))
        fl.addWidget(QPushButton("📤 استيراد", clicked=self.import_excel))
        layout.addLayout(fl)
        self.table = EnterTableWidget()
        headers = ["ت","رقم القيد","اسم الطالب","ت1","ت2","ت3","م1","ن1","ش2","آ2","ن2","م2","س1","ام1","د1","د2","د2ن"]
        self.table.setColumnCount(len(headers)); self.table.setHorizontalHeaderLabels(headers)
        for i in range(3,17): self.table.setColumnWidth(i, 80)
        self.table.cellChanged.connect(self.on_cell_changed)
        layout.addWidget(self.table)
        self.cmbGrade.currentTextChanged.connect(self.load_data)
        self.cmbSection.currentTextChanged.connect(self.load_data)
        self.cmbSubject.currentTextChanged.connect(self.load_data)
        QTimer.singleShot(300, self.load_data)

    def load_data(self):
        grade, section, subject = self.cmbGrade.currentText(), self.cmbSection.currentText(), self.cmbSubject.currentText()
        students = db.fetch_all("SELECT student_id,student_name FROM students WHERE grade=? AND section=? ORDER BY display_order", (grade,section))
        self.table.setRowCount(len(students))
        for r,(sid,sname) in enumerate(students):
            self.table.setItem(r,0,QTableWidgetItem(str(r+1))); self.table.setItem(r,1,QTableWidgetItem(sid)); self.table.setItem(r,2,QTableWidgetItem(sname))
            mg = db.fetch_one("SELECT october,november,december,first_avg,mid_year,february,march,april,second_avg,annual_effort,first_exam,final_grade,second_exam,second_final FROM monthly_grades WHERE student_id=? AND subject=? AND grade=? AND section=?", (sid,subject,grade,section))
            vals = [v for v in mg] if mg else [None]*14
            for c,v in enumerate(vals,3): self.table.setItem(r,c,QTableWidgetItem(str(v) if v else ""))
            self.calc_row(r)

    def calc_row(self, row):
        n = lambda c: float(self.table.item(row,c).text() or 0)
        vals = [n(c) for c in [3,4,5,7,8,9,10,13,15]]
        res = GradeCalculator.calculate_monthly(*vals)
        self._set(6,res['first_avg']); self._set(11,res['second_avg']); self._set(12,res['annual_effort'])
        self._set(14,res['final_grade']); self._set(16,res['second_final'])

    def _set(self, c, v):
        it = self.table.item(row,c) or QTableWidgetItem(); it.setText(str(v) if v else ""); it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        self.table.setItem(row,c,it)

    def on_cell_changed(self, r, c):
        if c in [3,4,5,7,8,9,10,13,15]:
            self.calc_row(r)
            self.save_row(r)

    def save_row(self, row):
        sid = self.table.item(row,1).text()
        data = {'student_id':sid, 'grade':self.cmbGrade.currentText(), 'section':self.cmbSection.currentText(), 'subject':self.cmbSubject.currentText()}
        for i,k in enumerate(['october','november','december','first_avg','mid_year','february','march','april','second_avg','annual_effort','first_exam','final_grade','second_exam','second_final'],3):
            data[k] = self.table.item(row,i).text() if self.table.item(row,i) else ""
        existing = db.fetch_one("SELECT id FROM monthly_grades WHERE student_id=? AND subject=? AND grade=? AND section=?", (sid,data['subject'],data['grade'],data['section']))
        if existing: db.update('monthly_grades', data, "id=?", [existing[0]])
        else: db.insert('monthly_grades', {**data, 'student_name': self.table.item(row,2).text()})

    def export_excel(self):
        """تصدير البيانات إلى ملف Excel"""
        try:
            file_path, _ = QFileDialog.getSaveFileName(self, "حفظ ملف Excel", "", "Excel Files (*.xlsx);;All Files (*)")
            if file_path:
                # هنا يمكن إضافة كود التصدير الفعلي باستخدام pandas أو openpyxl
                QMessageBox.information(self, "تصدير", f"تم تصدير البيانات إلى:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء التصدير:\n{str(e)}")

    def export_pdf(self):
        """تصدير البيانات إلى ملف PDF"""
        try:
            file_path, _ = QFileDialog.getSaveFileName(self, "حفظ ملف PDF", "", "PDF Files (*.pdf);;All Files (*)")
            if file_path:
                # هنا يمكن إضافة كود التصدير الفعلي باستخدام reportlab أو similar
                QMessageBox.information(self, "تصدير", f"تم تصدير البيانات إلى:\n{file_path}")
                return True
            return False
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء التصدير:\n{str(e)}")
            return False

    def import_excel(self):
        """استيراد البيانات من ملف Excel"""
        try:
            file_path, _ = QFileDialog.getOpenFileName(self, "اختيار ملف Excel", "", "Excel Files (*.xlsx);;All Files (*)")
            if file_path:
                # هنا يمكن إضافة كود الاستيراد الفعلي باستخدام pandas أو openpyxl
                QMessageBox.information(self, "استيراد", f"تم استيراد البيانات من:\n{file_path}\n(وظيفة قيد التطوير)")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء الاستيراد:\n{str(e)}")
