import json
import sys
import uuid
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QFrame, QLineEdit, QComboBox, QDoubleSpinBox,
    QDateEdit, QTextEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QDialog, QDialogButtonBox, QTabWidget, QFileDialog,
    QAbstractItemView, QSizePolicy
)

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
    from openpyxl.utils import get_column_letter
except ImportError:
    Workbook = None


APP_NAME = "Mix Moda | Banco de Horas"
STORES = ["Sitio São João", "Palmeiras", "Sapiranga", "Pedras", "Mix Cosmeticos"]
DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_FILE = DATA_DIR / "banco_horas.json"


def default_data():
    return {"employees": [], "entries": []}


class DataStore:
    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.data = self.load()

    def load(self):
        if not DATA_FILE.exists():
            return default_data()
        try:
            with DATA_FILE.open("r", encoding="utf-8") as f:
                loaded = json.load(f)
            if not isinstance(loaded, dict):
                raise ValueError("Formato inválido")
            loaded.setdefault("employees", [])
            loaded.setdefault("entries", [])
            return loaded
        except (json.JSONDecodeError, OSError, ValueError) as exc:
            QMessageBox.critical(None, "Erro ao carregar dados",
                                 f"Não foi possível ler o arquivo JSON:\n{exc}\n\n"
                                 f"Verifique: {DATA_FILE}")
            return default_data()

    def save(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        temp = DATA_FILE.with_suffix(".tmp")
        with temp.open("w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        temp.replace(DATA_FILE)

    def employees(self):
        return self.data["employees"]

    def entries(self):
        return self.data["entries"]

    def employee(self, employee_id):
        return next((e for e in self.employees() if e["id"] == employee_id), None)

    def balance(self, employee_id):
        return sum(float(x.get("hours", 0)) for x in self.entries()
                   if x.get("employee_id") == employee_id)


class EmployeeDialog(QDialog):
    def __init__(self, parent=None, employee=None):
        super().__init__(parent)
        self.setWindowTitle("Editar funcionário" if employee else "Novo funcionário")
        self.setModal(True)
        self.setMinimumWidth(390)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        title = QLabel("Dados do funcionário")
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        layout.addWidget(QLabel("Nome completo"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Ex.: Maria Oliveira")
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("Loja"))
        self.store_input = QComboBox()
        self.store_input.addItems(STORES)
        layout.addWidget(self.store_input)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        if employee:
            self.name_input.setText(employee["name"])
            self.store_input.setCurrentText(employee["store"])

    def validate(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "Campo obrigatório", "Informe o nome do funcionário.")
            return
        self.accept()

    def values(self):
        return self.name_input.text().strip(), self.store_input.currentText()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.store = DataStore()
        self.setWindowTitle(APP_NAME)
        self.resize(1180, 790)
        self.setMinimumSize(980, 680)
        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        main = QVBoxLayout(root)
        main.setContentsMargins(30, 24, 30, 24)
        main.setSpacing(18)

        header = QHBoxLayout()
        brand_col = QVBoxLayout()
        brand = QLabel("MIX MODA")
        brand.setObjectName("brand")
        subtitle = QLabel("GESTÃO DE PESSOAS  /  BANCO DE HORAS")
        subtitle.setObjectName("eyebrow")
        brand_col.addWidget(brand)
        brand_col.addWidget(subtitle)
        header.addLayout(brand_col)
        header.addStretch()
        self.export_btn = QPushButton("↧   Exportar Excel")
        self.export_btn.setObjectName("primaryButton")
        self.export_btn.clicked.connect(self.export_excel)
        header.addWidget(self.export_btn)
        main.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.dashboard_tab(), "Visão geral")
        self.tabs.addTab(self.entries_tab(), "Lançamentos")
        self.tabs.addTab(self.employees_tab(), "Funcionários")
        main.addWidget(self.tabs, 1)

        footer = QHBoxLayout()
        self.save_status = QLabel("●  Dados salvos automaticamente")
        self.save_status.setObjectName("saveStatus")
        footer.addWidget(self.save_status)
        footer.addStretch()
        footer.addWidget(QLabel("MIX MODA  •  CONTROLE INTERNO"))
        footer.itemAt(2).widget().setObjectName("footerText")
        main.addLayout(footer)

    def dashboard_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 18, 0, 0)
        layout.setSpacing(18)

        intro = QHBoxLayout()
        left = QVBoxLayout()
        title = QLabel("Seu banco de horas, em um só lugar.")
        title.setObjectName("pageTitle")
        desc = QLabel("Acompanhe os saldos e mantenha os registros da equipe organizados.")
        desc.setObjectName("muted")
        left.addWidget(title)
        left.addWidget(desc)
        intro.addLayout(left)
        intro.addStretch()
        layout.addLayout(intro)

        cards = QGridLayout()
        cards.setSpacing(14)
        self.card_employees = self.make_card("EQUIPE CADASTRADA", "0", "Funcionários ativos")
        self.card_entries = self.make_card("LANÇAMENTOS", "0", "Registros realizados")
        self.card_balance = self.make_card("SALDO GERAL", "0,00 h", "Soma do banco de horas")
        cards.addWidget(self.card_employees, 0, 0)
        cards.addWidget(self.card_entries, 0, 1)
        cards.addWidget(self.card_balance, 0, 2)
        layout.addLayout(cards)

        section = QHBoxLayout()
        section_title = QLabel("Resumo por loja")
        section_title.setObjectName("sectionTitle")
        section.addWidget(section_title)
        section.addStretch()
        layout.addLayout(section)

        self.store_summary = QTableWidget(0, 3)
        self.store_summary.setHorizontalHeaderLabels(["LOJA", "FUNCIONÁRIOS", "SALDO TOTAL"])
        self.style_table(self.store_summary)
        self.store_summary.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.store_summary.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.store_summary.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        layout.addWidget(self.store_summary)
        layout.addStretch()
        return page

    def make_card(self, heading, value, foot):
        card = QFrame()
        card.setObjectName("statCard")
        box = QVBoxLayout(card)
        box.setContentsMargins(20, 17, 20, 17)
        box.setSpacing(7)
        h = QLabel(heading)
        h.setObjectName("cardHeading")
        v = QLabel(value)
        v.setObjectName("cardValue")
        f = QLabel(foot)
        f.setObjectName("muted")
        box.addWidget(h)
        box.addWidget(v)
        box.addWidget(f)
        card.value_label = v
        return card

    def entries_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 18, 0, 0)
        layout.setSpacing(15)

        top = QHBoxLayout()
        labels = QVBoxLayout()
        title = QLabel("Registrar movimentação")
        title.setObjectName("pageTitle")
        labels.addWidget(title)
        labels.addWidget(QLabel("Adicione horas extras ou desconte horas do saldo do funcionário."))
        labels.itemAt(1).widget().setObjectName("muted")
        top.addLayout(labels)
        top.addStretch()
        layout.addLayout(top)

        form = QFrame()
        form.setObjectName("formCard")
        grid = QGridLayout(form)
        grid.setContentsMargins(18, 18, 18, 18)
        grid.setHorizontalSpacing(13)
        grid.setVerticalSpacing(9)

        grid.addWidget(QLabel("FUNCIONÁRIO"), 0, 0)
        grid.addWidget(QLabel("DATA"), 0, 1)
        grid.addWidget(QLabel("HORAS (+/-)"), 0, 2)
        grid.addWidget(QLabel("OBSERVAÇÃO"), 0, 3)

        self.entry_employee = QComboBox()
        self.entry_date = QDateEdit()
        self.entry_date.setCalendarPopup(True)
        self.entry_date.setDate(QDate.currentDate())
        self.entry_hours = QDoubleSpinBox()
        self.entry_hours.setRange(-24.0, 24.0)
        self.entry_hours.setDecimals(2)
        self.entry_hours.setSingleStep(0.5)
        self.entry_hours.setSuffix(" h")
        self.entry_hours.setSpecialValueText("0,00 h")
        self.entry_note = QLineEdit()
        self.entry_note.setPlaceholderText("Ex.: Horas extras de fechamento")
        self.add_entry_btn = QPushButton("＋  Adicionar lançamento")
        self.add_entry_btn.setObjectName("primaryButton")
        self.add_entry_btn.clicked.connect(self.add_entry)

        grid.addWidget(self.entry_employee, 1, 0)
        grid.addWidget(self.entry_date, 1, 1)
        grid.addWidget(self.entry_hours, 1, 2)
        grid.addWidget(self.entry_note, 1, 3)
        grid.addWidget(self.add_entry_btn, 2, 0, 1, 4)
        layout.addWidget(form)

        bar = QHBoxLayout()
        section = QLabel("Histórico de movimentações")
        section.setObjectName("sectionTitle")
        bar.addWidget(section)
        bar.addStretch()
        self.entry_filter = QComboBox()
        self.entry_filter.addItem("Todas as lojas")
        self.entry_filter.addItems(STORES)
        self.entry_filter.currentIndexChanged.connect(self.refresh_entries)
        bar.addWidget(self.entry_filter)
        self.delete_entry_btn = QPushButton("Excluir selecionado")
        self.delete_entry_btn.setObjectName("secondaryButton")
        self.delete_entry_btn.clicked.connect(self.delete_entry)
        bar.addWidget(self.delete_entry_btn)
        layout.addLayout(bar)

        self.entries_table = QTableWidget(0, 5)
        self.entries_table.setHorizontalHeaderLabels(["DATA", "FUNCIONÁRIO", "LOJA", "HORAS", "OBSERVAÇÃO"])
        self.style_table(self.entries_table)
        self.entries_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.entries_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.entries_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.entries_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.entries_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        layout.addWidget(self.entries_table, 1)
        return page

    def employees_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 18, 0, 0)
        layout.setSpacing(15)

        bar = QHBoxLayout()
        col = QVBoxLayout()
        title = QLabel("Equipe")
        title.setObjectName("pageTitle")
        desc = QLabel("Cadastre e organize os funcionários por unidade.")
        desc.setObjectName("muted")
        col.addWidget(title)
        col.addWidget(desc)
        bar.addLayout(col)
        bar.addStretch()
        add = QPushButton("＋  Novo funcionário")
        add.setObjectName("primaryButton")
        add.clicked.connect(self.add_employee)
        bar.addWidget(add)
        self.edit_employee_btn = QPushButton("Editar")
        self.edit_employee_btn.setObjectName("secondaryButton")
        self.edit_employee_btn.clicked.connect(self.edit_employee)
        bar.addWidget(self.edit_employee_btn)
        self.delete_employee_btn = QPushButton("Excluir")
        self.delete_employee_btn.setObjectName("secondaryButton")
        self.delete_employee_btn.clicked.connect(self.delete_employee)
        bar.addWidget(self.delete_employee_btn)
        layout.addLayout(bar)

        self.employee_filter = QComboBox()
        self.employee_filter.addItem("Todas as lojas")
        self.employee_filter.addItems(STORES)
        self.employee_filter.currentIndexChanged.connect(self.refresh_employees)
        layout.addWidget(self.employee_filter, alignment=Qt.AlignLeft)

        self.employees_table = QTableWidget(0, 3)
        self.employees_table.setHorizontalHeaderLabels(["FUNCIONÁRIO", "LOJA", "SALDO ATUAL"])
        self.style_table(self.employees_table)
        self.employees_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.employees_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.employees_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        layout.addWidget(self.employees_table, 1)
        return page

    def style_table(self, table):
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(43)
        table.setShowGrid(False)

    @staticmethod
    def fmt_hours(value):
        return f"{value:,.2f} h".replace(",", "X").replace(".", ",").replace("X", ".")

    def refresh_all(self):
        self.refresh_employee_combo()
        self.refresh_dashboard()
        self.refresh_employees()
        self.refresh_entries()

    def refresh_employee_combo(self):
        current = self.entry_employee.currentData() if hasattr(self, "entry_employee") else None
        self.entry_employee.clear()
        for emp in sorted(self.store.employees(), key=lambda x: x["name"].casefold()):
            self.entry_employee.addItem(f'{emp["name"]}  ·  {emp["store"]}', emp["id"])
        if current:
            idx = self.entry_employee.findData(current)
            if idx >= 0:
                self.entry_employee.setCurrentIndex(idx)
        self.entry_employee.setEnabled(bool(self.store.employees()))
        self.add_entry_btn.setEnabled(bool(self.store.employees()))

    def refresh_dashboard(self):
        employees = self.store.employees()
        entries = self.store.entries()
        total = sum(float(e.get("hours", 0)) for e in entries)
        self.card_employees.value_label.setText(str(len(employees)))
        self.card_entries.value_label.setText(str(len(entries)))
        self.card_balance.value_label.setText(self.fmt_hours(total))
        self.store_summary.setRowCount(len(STORES))
        for row, store_name in enumerate(STORES):
            group = [e for e in employees if e["store"] == store_name]
            ids = {e["id"] for e in group}
            balance = sum(float(x.get("hours", 0)) for x in entries if x.get("employee_id") in ids)
            self.set_cell(self.store_summary, row, 0, store_name)
            self.set_cell(self.store_summary, row, 1, str(len(group)), Qt.AlignCenter)
            self.set_cell(self.store_summary, row, 2, self.fmt_hours(balance), Qt.AlignRight | Qt.AlignVCenter)

    def refresh_employees(self):
        if not hasattr(self, "employees_table"):
            return
        selected = self.employee_filter.currentText()
        employees = [e for e in self.store.employees()
                     if selected == "Todas as lojas" or e["store"] == selected]
        employees.sort(key=lambda x: x["name"].casefold())
        self.employees_table.setRowCount(len(employees))
        for row, emp in enumerate(employees):
            self.set_cell(self.employees_table, row, 0, emp["name"])
            self.set_cell(self.employees_table, row, 1, emp["store"])
            self.set_cell(self.employees_table, row, 2, self.fmt_hours(self.store.balance(emp["id"])),
                          Qt.AlignRight | Qt.AlignVCenter)
            self.employees_table.item(row, 0).setData(Qt.UserRole, emp["id"])

    def refresh_entries(self):
        if not hasattr(self, "entries_table"):
            return
        selected = self.entry_filter.currentText()
        rows = []
        for entry in self.store.entries():
            emp = self.store.employee(entry.get("employee_id"))
            if not emp:
                continue
            if selected != "Todas as lojas" and emp["store"] != selected:
                continue
            rows.append((entry, emp))
        rows.sort(key=lambda pair: (pair[0].get("date", ""), pair[0].get("created_at", "")), reverse=True)
        self.entries_table.setRowCount(len(rows))
        for row, (entry, emp) in enumerate(rows):
            self.set_cell(self.entries_table, row, 0, entry.get("date", ""))
            self.set_cell(self.entries_table, row, 1, emp["name"])
            self.set_cell(self.entries_table, row, 2, emp["store"])
            hours = float(entry.get("hours", 0))
            self.set_cell(self.entries_table, row, 3, self.fmt_hours(hours),
                          Qt.AlignRight | Qt.AlignVCenter)
            self.set_cell(self.entries_table, row, 4, entry.get("note", ""))
            self.entries_table.item(row, 0).setData(Qt.UserRole, entry["id"])

    def set_cell(self, table, row, col, text, alignment=None):
        item = QTableWidgetItem(str(text))
        if alignment is not None:
            item.setTextAlignment(alignment)
        table.setItem(row, col, item)

    def add_employee(self):
        dialog = EmployeeDialog(self)
        if dialog.exec() == QDialog.Accepted:
            name, store_name = dialog.values()
            self.store.employees().append({"id": str(uuid.uuid4()), "name": name, "store": store_name})
            self.persist()
            self.refresh_all()

    def selected_employee_id(self):
        row = self.employees_table.currentRow()
        if row < 0:
            return None
        return self.employees_table.item(row, 0).data(Qt.UserRole)

    def edit_employee(self):
        employee_id = self.selected_employee_id()
        emp = self.store.employee(employee_id) if employee_id else None
        if not emp:
            QMessageBox.information(self, "Selecione um funcionário", "Selecione um funcionário na tabela.")
            return
        dialog = EmployeeDialog(self, emp)
        if dialog.exec() == QDialog.Accepted:
            emp["name"], emp["store"] = dialog.values()
            self.persist()
            self.refresh_all()

    def delete_employee(self):
        employee_id = self.selected_employee_id()
        emp = self.store.employee(employee_id) if employee_id else None
        if not emp:
            QMessageBox.information(self, "Selecione um funcionário", "Selecione um funcionário na tabela.")
            return
        if any(x.get("employee_id") == employee_id for x in self.store.entries()):
            QMessageBox.warning(self, "Funcionário possui histórico",
                                "Este funcionário já possui lançamentos. Para preservar o histórico, "
                                "não é possível excluí-lo.\n\nVocê pode editar o cadastro ou manter o registro.")
            return
        answer = QMessageBox.question(self, "Confirmar exclusão",
                                      f'Deseja excluir {emp["name"]}?',
                                      QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            self.store.data["employees"] = [e for e in self.store.employees() if e["id"] != employee_id]
            self.persist()
            self.refresh_all()

    def add_entry(self):
        employee_id = self.entry_employee.currentData()
        hours = float(self.entry_hours.value())
        if not employee_id:
            QMessageBox.warning(self, "Sem funcionário", "Cadastre um funcionário antes de lançar horas.")
            return
        if abs(hours) < 0.001:
            QMessageBox.warning(self, "Horas inválidas", "Informe uma quantidade diferente de zero.")
            return
        entry = {
            "id": str(uuid.uuid4()),
            "employee_id": employee_id,
            "date": self.entry_date.date().toString("yyyy-MM-dd"),
            "hours": round(hours, 2),
            "note": self.entry_note.text().strip(),
            "created_at": datetime.now().isoformat(timespec="seconds")
        }
        self.store.entries().append(entry)
        self.persist()
        self.entry_hours.setValue(0)
        self.entry_note.clear()
        self.refresh_all()
        self.save_status.setText("●  Lançamento salvo")

    def delete_entry(self):
        row = self.entries_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Selecione um lançamento", "Selecione um lançamento para excluir.")
            return
        entry_id = self.entries_table.item(row, 0).data(Qt.UserRole)
        answer = QMessageBox.question(self, "Excluir lançamento",
                                      "Deseja realmente excluir este lançamento?",
                                      QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            self.store.data["entries"] = [e for e in self.store.entries() if e["id"] != entry_id]
            self.persist()
            self.refresh_all()

    def persist(self):
        try:
            self.store.save()
            self.save_status.setText("●  Dados salvos automaticamente")
        except OSError as exc:
            QMessageBox.critical(self, "Erro ao salvar", f"Não foi possível salvar os dados:\n{exc}")

    def export_excel(self):
        if Workbook is None:
            QMessageBox.critical(self, "Dependência ausente",
                                 "Instale as dependências com:\n\npip install -r requirements.txt")
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Exportar banco de horas", "Banco_de_Horas_Mix_Moda.xlsx",
            "Planilha Excel (*.xlsx)"
        )
        if not filename:
            return
        if not filename.lower().endswith(".xlsx"):
            filename += ".xlsx"
        try:
            self.write_workbook(filename)
            QMessageBox.information(self, "Exportação concluída",
                                    f"Planilha exportada com sucesso!\n\n{filename}")
        except Exception as exc:
            QMessageBox.critical(self, "Erro na exportação", f"Não foi possível gerar o Excel:\n{exc}")

    def write_workbook(self, filename):
        wb = Workbook()
        default = wb.active
        wb.remove(default)

        navy = "142B4A"
        blue = "24476B"
        pale = "EAF0F6"
        gold = "D8A84E"
        white = "FFFFFF"
        gray = "64748B"
        thin = Side(style="thin", color="DCE4EC")

        for store_name in STORES:
            ws = wb.create_sheet(store_name[:31])
            employees = sorted([e for e in self.store.employees() if e["store"] == store_name],
                               key=lambda x: x["name"].casefold())
            entries = []
            ids = {e["id"] for e in employees}
            for entry in self.store.entries():
                if entry.get("employee_id") in ids:
                    entries.append(entry)
            entries.sort(key=lambda x: (x.get("date", ""), x.get("created_at", "")))

            last_col = max(3, 2 + len(employees))
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
            ws.cell(1, 1, f"MIX MODA  |  BANCO DE HORAS  |  {store_name.upper()}")
            ws.cell(1, 1).font = Font(name="Aptos Display", size=15, bold=True, color=white)
            ws.cell(1, 1).fill = PatternFill("solid", fgColor=navy)
            ws.cell(1, 1).alignment = Alignment(vertical="center")
            ws.row_dimensions[1].height = 34

            ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
            ws.cell(2, 1, f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}  •  Valores em horas decimais")
            ws.cell(2, 1).font = Font(size=9, italic=True, color=gray)
            ws.row_dimensions[2].height = 22

            headers = ["DATA", "OBSERVAÇÃO"] + [e["name"] for e in employees]
            for col, value in enumerate(headers, 1):
                cell = ws.cell(4, col, value)
                cell.font = Font(bold=True, color=white, size=10)
                cell.fill = PatternFill("solid", fgColor=blue)
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = Border(bottom=Side(style="medium", color=gold))
            ws.row_dimensions[4].height = 32

            first_data = 5
            for idx, entry in enumerate(entries):
                row = first_data + idx
                ws.cell(row, 1, datetime.strptime(entry["date"], "%Y-%m-%d").date()
                        if entry.get("date") else None)
                ws.cell(row, 1).number_format = "dd/mm/yyyy"
                ws.cell(row, 2, entry.get("note", ""))
                for emp_index, emp in enumerate(employees, 3):
                    if emp["id"] == entry.get("employee_id"):
                        ws.cell(row, emp_index, float(entry.get("hours", 0)))
                        ws.cell(row, emp_index).number_format = '0.00;[Red]-0.00'
                for col in range(1, last_col + 1):
                    cell = ws.cell(row, col)
                    cell.border = Border(bottom=thin)
                    if idx % 2 == 1:
                        cell.fill = PatternFill("solid", fgColor="F7F9FC")
                ws.cell(row, 1).alignment = Alignment(horizontal="center")
                for col in range(3, last_col + 1):
                    ws.cell(row, col).alignment = Alignment(horizontal="center")

            total_row = first_data + len(entries) + 1
            ws.cell(total_row, 1, "TOTAL")
            ws.cell(total_row, 1).font = Font(bold=True, color=white)
            ws.cell(total_row, 1).fill = PatternFill("solid", fgColor=navy)
            ws.cell(total_row, 2, "Saldo acumulado por funcionário")
            ws.cell(total_row, 2).font = Font(bold=True, color=white)
            ws.cell(total_row, 2).fill = PatternFill("solid", fgColor=navy)
            for col in range(3, last_col + 1):
                letter = get_column_letter(col)
                cell = ws.cell(total_row, col, f"=SUM({letter}{first_data}:{letter}{total_row-2})")
                cell.number_format = '0.00;[Red]-0.00'
                cell.font = Font(bold=True, color=white)
                cell.fill = PatternFill("solid", fgColor=navy)
                cell.alignment = Alignment(horizontal="center")

            ws.freeze_panes = "C5"
            ws.auto_filter.ref = f"A4:{get_column_letter(last_col)}{max(4, total_row-2)}"
            ws.column_dimensions["A"].width = 14
            ws.column_dimensions["B"].width = 34
            for col in range(3, last_col + 1):
                ws.column_dimensions[get_column_letter(col)].width = max(18, min(28, len(headers[col-1]) + 4))
            ws.sheet_view.showGridLines = False
            ws.sheet_properties.pageSetUpPr.fitToPage = True
            ws.page_setup.fitToWidth = 1
            ws.page_setup.fitToHeight = 0
            ws.page_setup.orientation = "landscape"

        wb.save(filename)


STYLES = """
QWidget { font-family: "Segoe UI", "Arial"; font-size: 10pt; color: #1B2B40; }
QMainWindow, QWidget#root { background: #F4F6F9; }
QLabel#brand { color: #142B4A; font-size: 25pt; font-weight: 900; letter-spacing: 1px; }
QLabel#eyebrow { color: #9A793B; font-size: 8pt; font-weight: 800; letter-spacing: 2px; }
QLabel#pageTitle { color: #142B4A; font-size: 19pt; font-weight: 750; }
QLabel#sectionTitle { color: #142B4A; font-size: 12pt; font-weight: 750; }
QLabel#muted { color: #718096; font-size: 9pt; }
QLabel#footerText { color: #9AA6B5; font-size: 8pt; letter-spacing: 1px; }
QLabel#saveStatus { color: #3B8068; font-size: 8.5pt; font-weight: 650; }
QFrame#statCard, QFrame#formCard {
    background: #FFFFFF; border: 1px solid #E4EAF0; border-radius: 12px;
}
QLabel#cardHeading { color: #8190A2; font-size: 8pt; font-weight: 800; letter-spacing: 1px; }
QLabel#cardValue { color: #142B4A; font-size: 23pt; font-weight: 800; }
QTabWidget::pane { border: 0; top: -1px; }
QTabBar::tab {
    color: #718096; background: transparent; padding: 12px 20px;
    border-bottom: 2px solid transparent; font-weight: 650;
}
QTabBar::tab:selected { color: #142B4A; border-bottom: 2px solid #D3A34A; }
QTabBar::tab:hover { color: #24476B; }
QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QTextEdit {
    background: #FFFFFF; border: 1px solid #DCE4EC; border-radius: 7px;
    padding: 9px 10px; min-height: 20px; selection-background-color: #24476B;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QDoubleSpinBox:focus {
    border: 1px solid #7895B3;
}
QComboBox::drop-down { border: 0; width: 25px; }
QPushButton {
    border: 0; border-radius: 7px; padding: 10px 15px; font-weight: 650;
}
QPushButton#primaryButton { background: #173653; color: #FFFFFF; }
QPushButton#primaryButton:hover { background: #244B70; }
QPushButton#primaryButton:disabled { background: #AAB7C4; }
QPushButton#secondaryButton { background: #E8EEF4; color: #28435E; }
QPushButton#secondaryButton:hover { background: #DCE6EF; }
QTableWidget {
    background: #FFFFFF; alternate-background-color: #F8FAFC;
    border: 1px solid #E4EAF0; border-radius: 9px;
    selection-background-color: #E7EFF7; selection-color: #142B4A;
    padding: 4px;
}
QTableWidget::item { padding: 8px; border: 0; }
QHeaderView::section {
    background: #F0F4F8; color: #718096; border: 0;
    padding: 11px 8px; font-size: 8pt; font-weight: 800;
}
QScrollBar:vertical { background: transparent; width: 9px; margin: 2px; }
QScrollBar::handle:vertical { background: #C8D2DE; border-radius: 4px; min-height: 25px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QDialog { background: #F4F6F9; }
QLabel#dialogTitle { color: #142B4A; font-size: 15pt; font-weight: 750; }
"""

def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLES)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
