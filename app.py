import json
import sys
import uuid
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import (
    Qt, QDate, QEasingCurve, QEvent, QObject, QPropertyAnimation, QVariantAnimation,
    QAbstractAnimation
)
from PySide6.QtGui import QColor, QPalette, QTextCharFormat
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QFrame, QLineEdit, QComboBox, QDoubleSpinBox,
    QDateEdit, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QDialog, QDialogButtonBox, QFileDialog, QAbstractItemView, QStackedWidget,
    QButtonGroup, QListView, QCalendarWidget, QAbstractSpinBox,
    QGraphicsDropShadowEffect, QGraphicsOpacityEffect
)

import theme

try:
    from exporter import export_workbook
except ImportError:  # openpyxl não instalado
    export_workbook = None


APP_NAME = "Mix Moda | Banco de Horas"
STORES = ["Sitio São João", "Palmeiras", "Sapiranga", "Pedras", "Mix Cosmeticos"]
ALL_STORES = "Todas as lojas"
DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_FILE = DATA_DIR / "banco_horas.json"


def default_data():
    return {"employees": [], "entries": []}


def fmt_hours(value, signed=False):
    """1234.5 -> '1.234,50 h'. Com signed=True, saldos positivos levam '+'."""
    text = f"{abs(value):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if value < -0.004:
        sign = "-"
    elif signed and value > 0.004:
        sign = "+"
    else:
        sign = ""
    return f"{sign}{text} h"


def tone_color(value):
    """Verde para saldo positivo, vermelho para negativo, texto normal para zero."""
    if value > 0.004:
        return theme.POSITIVE
    if value < -0.004:
        return theme.NEGATIVE
    return theme.INK


def confirm(parent, title, text, yes="Sim", no="Cancelar"):
    """Pergunta de confirmação com botões em português; True se o usuário confirmou."""
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    box.setIcon(QMessageBox.Icon.Question)
    yes_button = box.addButton(yes, QMessageBox.ButtonRole.AcceptRole)
    no_button = box.addButton(no, QMessageBox.ButtonRole.RejectRole)
    yes_button.setObjectName("primaryButton")
    box.setDefaultButton(no_button)
    box.exec()
    return box.clickedButton() is yes_button


def make_label(text, object_name=""):
    label = QLabel(text)
    if object_name:
        label.setObjectName(object_name)
    return label


def make_button(text, object_name="", on_click=None):
    button = QPushButton(text)
    if object_name:
        button.setObjectName(object_name)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    if on_click is not None:
        button.clicked.connect(lambda checked=False: on_click())
    if object_name == "primaryButton":
        HoverShadow(button, color=theme.RED, alpha=95, blur=10, y=2, hover_blur=24, hover_y=6)
    elif object_name == "exportButton":
        HoverShadow(button, color=theme.RED_DEEP, alpha=110, blur=10, y=2, hover_blur=26, hover_y=6)
    return button


def make_combo():
    """Select com lista clara e estilizável (QListView) e cursor de clique."""
    combo = QComboBox()
    combo.setView(QListView())
    combo.setMaxVisibleItems(10)
    combo.setCursor(Qt.CursorShape.PointingHandCursor)
    return combo


class HoverShadow(QObject):
    """Sombra leve que cresce e sobe um pouco quando o mouse passa por cima do widget."""

    def __init__(self, widget, color="#7A5A12", alpha=40, blur=18, y=3, hover_blur=34, hover_y=9):
        super().__init__(widget)
        self.rest = (blur, y)
        self.hover = (hover_blur, hover_y)
        self.effect = QGraphicsDropShadowEffect(widget)
        shade = QColor(color)
        shade.setAlpha(alpha)
        self.effect.setColor(shade)
        self.effect.setBlurRadius(blur)
        self.effect.setOffset(0, y)
        widget.setGraphicsEffect(self.effect)
        self.blur_anim = QPropertyAnimation(self.effect, b"blurRadius", self)
        self.y_anim = QPropertyAnimation(self.effect, b"yOffset", self)
        for anim in (self.blur_anim, self.y_anim):
            anim.setDuration(180)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        widget.installEventFilter(self)

    def eventFilter(self, obj, event):
        kind = event.type()
        if kind == QEvent.Type.Enter:
            self.animate(*self.hover)
        elif kind == QEvent.Type.Leave:
            self.animate(*self.rest)
        return False

    def animate(self, blur, y):
        for anim, target in ((self.blur_anim, blur), (self.y_anim, y)):
            anim.stop()
            anim.setEndValue(float(target))
            anim.start()


class CountUp(QObject):
    """Faz o número de um cartão 'contar' do valor anterior até o novo."""

    def __init__(self, label, formatter, colored=False):
        super().__init__(label)
        self.label = label
        self.formatter = formatter
        self.colored = colored
        self.current = 0.0
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(550)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self.step)

    def step(self, value):
        self.current = float(value)
        self.label.setText(self.formatter(self.current))

    def go(self, target):
        target = float(target)
        if self.colored:
            self.label.setStyleSheet(f"color: {tone_color(target)};")
        self.anim.stop()
        if abs(target - self.current) < 1e-9:
            self.label.setText(self.formatter(target))
            return
        self.anim.setStartValue(self.current)
        self.anim.setEndValue(target)
        self.anim.start()


def fade_in(widget, duration=240):
    """Aparece suavemente (opacidade 0 -> 1); o efeito é removido no fim para não pesar."""
    effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity", widget)
    anim.setDuration(duration)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.finished.connect(lambda: widget.setGraphicsEffect(None))
    anim.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
    return anim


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
        self.setMinimumWidth(430)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 24)
        layout.setSpacing(8)

        layout.addWidget(make_label("Editar funcionário" if employee else "Novo funcionário",
                                    "dialogTitle"))
        bar = QFrame()
        bar.setObjectName("titleBar")
        bar.setFixedSize(64, 4)
        layout.addWidget(bar, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addSpacing(14)

        layout.addWidget(make_label("NOME COMPLETO", "fieldLabel"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Ex.: Maria Oliveira")
        layout.addWidget(self.name_input)
        layout.addSpacing(6)

        layout.addWidget(make_label("LOJA", "fieldLabel"))
        self.store_input = make_combo()
        self.store_input.addItems(STORES)
        layout.addWidget(self.store_input)
        layout.addSpacing(18)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        save = buttons.button(QDialogButtonBox.StandardButton.Save)
        cancel = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        save.setText("Salvar")
        save.setObjectName("primaryButton")
        cancel.setText("Cancelar")
        cancel.setObjectName("secondaryButton")
        for b in (save, cancel):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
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
    NAV_ITEMS = ["Visão geral", "Lançamentos", "Funcionários"]

    def __init__(self):
        super().__init__()
        self.store = DataStore()
        self.setWindowTitle(APP_NAME)
        self.resize(1260, 810)
        self.setMinimumSize(1060, 700)
        self.build_ui()
        self.refresh_all()

    # ------------------------------------------------------------------ layout
    def build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.pages = QStackedWidget()
        self.pages.addWidget(self.dashboard_page())
        self.pages.addWidget(self.entries_page())
        self.pages.addWidget(self.employees_page())

        outer.addWidget(self.build_sidebar())

        content = QWidget()
        content.setObjectName("content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(38, 32, 38, 28)
        content_layout.addWidget(self.pages)
        outer.addWidget(content, 1)

    def build_sidebar(self):
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(252)
        layout = QVBoxLayout(side)
        layout.setContentsMargins(0, 30, 0, 24)
        layout.setSpacing(0)

        brand = QVBoxLayout()
        brand.setContentsMargins(28, 0, 28, 0)
        brand.setSpacing(7)
        brand.addWidget(make_label("MIX MODA", "logo"))
        bar = QFrame()
        bar.setObjectName("logoBar")
        bar.setFixedSize(56, 4)
        brand.addWidget(bar, 0, Qt.AlignmentFlag.AlignLeft)
        brand.addWidget(make_label("BANCO DE HORAS", "logoSub"))
        layout.addLayout(brand)
        layout.addSpacing(38)

        caption = make_label("MENU", "navCaption")
        caption.setContentsMargins(28, 0, 28, 8)
        layout.addWidget(caption)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        for index, text in enumerate(self.NAV_ITEMS):
            button = make_button(text, "navButton")
            button.setCheckable(True)
            self.nav_group.addButton(button, index)
            layout.addWidget(button)
        self.nav_group.button(0).setChecked(True)
        self.nav_group.idClicked.connect(self.switch_page)

        layout.addStretch()

        bottom = QVBoxLayout()
        bottom.setContentsMargins(22, 0, 22, 0)
        bottom.setSpacing(12)
        self.export_btn = make_button("Exportar para Excel", "exportButton", self.export_excel)
        bottom.addWidget(self.export_btn)
        self.save_status = make_label("●  Dados salvos automaticamente", "saveStatus")
        bottom.addWidget(self.save_status)
        bottom.addWidget(make_label("MIX MODA  •  CONTROLE INTERNO", "sideFooter"))
        layout.addLayout(bottom)
        return side

    def switch_page(self, index):
        if index == self.pages.currentIndex():
            return
        self.pages.setCurrentIndex(index)
        self.page_fade = fade_in(self.pages.currentWidget())

    def page_header(self, title, subtitle, actions=()):
        row = QHBoxLayout()
        row.setSpacing(10)
        column = QVBoxLayout()
        column.setSpacing(6)
        column.addWidget(make_label(title, "pageTitle"))
        bar = QFrame()
        bar.setObjectName("titleBar")
        bar.setFixedSize(72, 4)
        column.addWidget(bar, 0, Qt.AlignmentFlag.AlignLeft)
        column.addSpacing(2)
        column.addWidget(make_label(subtitle, "muted"))
        row.addLayout(column)
        row.addStretch()
        for action in actions:
            row.addWidget(action, 0, Qt.AlignmentFlag.AlignTop)
        return row

    def make_card(self, object_name, accent, heading, heading_name, value_name, value, foot, foot_name):
        """Cartão com faixa de cor à esquerda, título, valor grande e uma linha de apoio."""
        card = QFrame()
        card.setObjectName(object_name)
        row = QHBoxLayout(card)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        stripe = QFrame()
        stripe.setObjectName(accent)
        stripe.setFixedWidth(6)
        body = QVBoxLayout()
        body.setContentsMargins(20, 18, 20, 18)
        body.setSpacing(5)
        card.heading_label = make_label(heading, heading_name)
        card.value_label = make_label(value, value_name)
        card.foot_label = make_label(foot, foot_name)
        body.addWidget(card.heading_label)
        body.addWidget(card.value_label)
        body.addWidget(card.foot_label)
        row.addWidget(stripe)
        row.addLayout(body, 1)
        HoverShadow(card)
        return card

    def make_table(self, headers, stretch=(), right=()):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(46)
        table.setShowGrid(False)
        header = table.horizontalHeader()
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        for col in range(len(headers)):
            mode = QHeaderView.ResizeMode.Stretch if col in stretch else QHeaderView.ResizeMode.ResizeToContents
            header.setSectionResizeMode(col, mode)
        for col in right:
            table.horizontalHeaderItem(col).setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return table

    def make_empty_state(self, text):
        label = make_label(text, "emptyState")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return label

    def make_store_filter(self, on_change):
        combo = make_combo()
        combo.addItem(ALL_STORES)
        combo.addItems(STORES)
        combo.setMinimumWidth(190)
        combo.currentIndexChanged.connect(on_change)
        return combo

    # ------------------------------------------------------------------- páginas
    def dashboard_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(24)
        layout.addLayout(self.page_header(
            "Visão geral", "Saldos e movimentações da equipe, em um só lugar."))

        cards = QHBoxLayout()
        cards.setSpacing(18)
        self.card_employees = self.make_card(
            "statCard", "accentYellow", "EQUIPE CADASTRADA", "cardHeading",
            "cardValue", "0", "Funcionários ativos", "muted")
        self.card_entries = self.make_card(
            "statCard", "accentRed", "LANÇAMENTOS", "cardHeading",
            "cardValue", "0", "Registros realizados", "muted")
        self.card_balance = self.make_card(
            "statCard", "accentGold", "SALDO GERAL", "cardHeading",
            "cardValue", "0,00 h", "Soma do banco de horas", "muted")
        for card in (self.card_employees, self.card_entries, self.card_balance):
            cards.addWidget(card, 1)
        layout.addLayout(cards)

        layout.addWidget(make_label("Resumo por loja", "sectionTitle"))
        grid = QGridLayout()
        grid.setSpacing(18)
        self.store_cards = {}
        for i, name in enumerate(STORES):
            card = self.make_card("storeCard", "accentYellow", name, "storeName",
                                  "storeBalance", "0,00 h", "0 funcionários", "storeMeta")
            self.store_cards[name] = card
            grid.addWidget(card, i // 3, i % 3)
        for col in range(3):
            grid.setColumnStretch(col, 1)
        layout.addLayout(grid)
        layout.addStretch()

        # Números que "contam" até o valor novo sempre que o painel é atualizado.
        self.counters = {
            "employees": CountUp(self.card_employees.value_label, lambda v: str(round(v))),
            "entries": CountUp(self.card_entries.value_label, lambda v: str(round(v))),
            "balance": CountUp(self.card_balance.value_label, lambda v: fmt_hours(v, signed=True),
                               colored=True),
        }
        for name, card in self.store_cards.items():
            self.counters[name] = CountUp(card.value_label, lambda v: fmt_hours(v, signed=True),
                                          colored=True)
        return page

    def entries_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)
        layout.addLayout(self.page_header(
            "Lançamentos", "Adicione horas extras ou desconte horas do saldo do funcionário."))

        form = QFrame()
        form.setObjectName("formCard")
        grid = QGridLayout(form)
        grid.setContentsMargins(22, 20, 22, 20)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)
        grid.addWidget(make_label("Novo lançamento", "sectionTitle"), 0, 0, 1, 4)
        grid.setRowMinimumHeight(1, 6)

        for col, text in enumerate(["FUNCIONÁRIO", "DATA", "HORAS (+/-)", "OBSERVAÇÃO"]):
            grid.addWidget(make_label(text, "fieldLabel"), 2, col)

        self.entry_employee = make_combo()
        self.entry_date = QDateEdit()
        self.entry_date.setCalendarPopup(True)
        self.entry_date.setDisplayFormat("dd/MM/yyyy")
        self.entry_date.setDate(QDate.currentDate())
        self.entry_date.setCursor(Qt.CursorShape.PointingHandCursor)
        self.style_calendar(self.entry_date.calendarWidget())
        self.entry_hours = QDoubleSpinBox()
        self.entry_hours.setRange(-24.0, 24.0)
        self.entry_hours.setDecimals(2)
        self.entry_hours.setSingleStep(0.5)
        self.entry_hours.setSuffix(" h")
        self.entry_hours.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.entry_note = QLineEdit()
        self.entry_note.setPlaceholderText("Ex.: Horas extras de fechamento")
        self.entry_note.returnPressed.connect(self.add_entry)
        self.add_entry_btn = make_button("＋  Adicionar lançamento", "primaryButton", self.add_entry)

        grid.addWidget(self.entry_employee, 3, 0)
        grid.addWidget(self.entry_date, 3, 1)
        grid.addWidget(self.entry_hours, 3, 2)
        grid.addWidget(self.entry_note, 3, 3)
        hint = make_label("Positivo = hora extra  ·  negativo = desconto", "muted")
        grid.addWidget(hint, 4, 0, 1, 2)
        grid.addLayout(self.step_chips(), 4, 2)
        grid.addWidget(self.add_entry_btn, 4, 3, Qt.AlignmentFlag.AlignRight)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(2, 3)
        grid.setColumnStretch(3, 4)
        HoverShadow(form, blur=20, y=3, hover_blur=20, hover_y=3)
        layout.addWidget(form)

        bar = QHBoxLayout()
        bar.setSpacing(10)
        bar.addWidget(make_label("Histórico de movimentações", "sectionTitle"))
        bar.addStretch()
        self.entry_filter = self.make_store_filter(self.refresh_entries)
        bar.addWidget(self.entry_filter)
        self.delete_entry_btn = make_button("Excluir selecionado", "secondaryButton", self.delete_entry)
        bar.addWidget(self.delete_entry_btn)
        layout.addLayout(bar)

        self.entries_table = self.make_table(
            ["DATA", "FUNCIONÁRIO", "LOJA", "HORAS", "OBSERVAÇÃO"], stretch=(1, 4), right=(3,))
        self.entries_empty = self.make_empty_state("Nenhum lançamento por aqui ainda.")
        layout.addWidget(self.entries_table, 1)
        layout.addWidget(self.entries_empty, 1)
        return page

    def step_chips(self):
        """Botões de passo rápido (−1, −0,5, +0,5, +1) para o campo de horas."""
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        for delta, text in ((-1.0, "−1"), (-0.5, "−0,5"), (0.5, "+0,5"), (1.0, "+1")):
            chip = make_button(text, "chipNegative" if delta < 0 else "chipButton",
                               lambda d=delta: self.step_hours(d))
            chip.setToolTip(f"{'Descontar' if delta < 0 else 'Somar'} {abs(delta):g} h".replace(".", ","))
            row.addWidget(chip, 1)
        return row

    def step_hours(self, delta):
        self.entry_hours.setValue(max(-24.0, min(24.0, self.entry_hours.value() + delta)))

    @staticmethod
    def style_calendar(calendar):
        """Calendário limpo: sem coluna de semanas e com fim de semana em vermelho da marca."""
        calendar.setGridVisible(False)
        calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        weekend = QTextCharFormat()
        weekend.setForeground(QColor(theme.RED_DARK))
        calendar.setWeekdayTextFormat(Qt.DayOfWeek.Saturday, weekend)
        calendar.setWeekdayTextFormat(Qt.DayOfWeek.Sunday, weekend)
        header = QTextCharFormat()
        header.setForeground(QColor(theme.GOLD))
        header.setBackground(QColor(theme.YELLOW_PALE))
        calendar.setHeaderTextFormat(header)

    def employees_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        self.edit_employee_btn = make_button("Editar", "secondaryButton", self.edit_employee)
        self.delete_employee_btn = make_button("Excluir", "secondaryButton", self.delete_employee)
        add = make_button("＋  Novo funcionário", "primaryButton", self.add_employee)
        layout.addLayout(self.page_header(
            "Equipe", "Cadastre e organize os funcionários por unidade.",
            actions=(add, self.edit_employee_btn, self.delete_employee_btn)))

        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)
        filter_row.addWidget(make_label("Mostrar:", "muted"))
        self.employee_filter = self.make_store_filter(self.refresh_employees)
        filter_row.addWidget(self.employee_filter)
        filter_row.addStretch()
        layout.addLayout(filter_row)

        self.employees_table = self.make_table(["FUNCIONÁRIO", "LOJA", "SALDO ATUAL"], stretch=(0,), right=(2,))
        self.employees_empty = self.make_empty_state("Nenhum funcionário cadastrado ainda.")
        layout.addWidget(self.employees_table, 1)
        layout.addWidget(self.employees_empty, 1)
        return page

    # ------------------------------------------------------------------ atualizar
    @staticmethod
    def fmt_hours(value, signed=False):
        return fmt_hours(value, signed)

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
        self.counters["employees"].go(len(employees))
        self.counters["entries"].go(len(entries))
        self.counters["balance"].go(total)
        for store_name in STORES:
            group = [e for e in employees if e["store"] == store_name]
            ids = {e["id"] for e in group}
            balance = sum(float(x.get("hours", 0)) for x in entries if x.get("employee_id") in ids)
            self.counters[store_name].go(balance)
            card = self.store_cards[store_name]
            card.foot_label.setText("1 funcionário" if len(group) == 1 else f"{len(group)} funcionários")

    def refresh_employees(self):
        if not hasattr(self, "employees_table"):
            return
        selected = self.employee_filter.currentText()
        employees = [e for e in self.store.employees()
                     if selected == ALL_STORES or e["store"] == selected]
        employees.sort(key=lambda x: x["name"].casefold())
        self.employees_table.setRowCount(len(employees))
        for row, emp in enumerate(employees):
            self.set_cell(self.employees_table, row, 0, emp["name"])
            self.set_cell(self.employees_table, row, 1, emp["store"])
            balance = self.store.balance(emp["id"])
            self.set_cell(self.employees_table, row, 2, fmt_hours(balance, signed=True),
                          Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                          color=tone_color(balance), bold=True)
            self.employees_table.item(row, 0).setData(Qt.ItemDataRole.UserRole, emp["id"])
        self.employees_table.setVisible(bool(employees))
        self.employees_empty.setVisible(not employees)
        self.edit_employee_btn.setEnabled(bool(employees))
        self.delete_employee_btn.setEnabled(bool(employees))

    def refresh_entries(self):
        if not hasattr(self, "entries_table"):
            return
        selected = self.entry_filter.currentText()
        rows = []
        for entry in self.store.entries():
            emp = self.store.employee(entry.get("employee_id"))
            if not emp:
                continue
            if selected != ALL_STORES and emp["store"] != selected:
                continue
            rows.append((entry, emp))
        rows.sort(key=lambda pair: (pair[0].get("date", ""), pair[0].get("created_at", "")), reverse=True)
        self.entries_table.setRowCount(len(rows))
        for row, (entry, emp) in enumerate(rows):
            self.set_cell(self.entries_table, row, 0, self.display_date(entry.get("date", "")))
            self.set_cell(self.entries_table, row, 1, emp["name"])
            self.set_cell(self.entries_table, row, 2, emp["store"])
            hours = float(entry.get("hours", 0))
            self.set_cell(self.entries_table, row, 3, fmt_hours(hours, signed=True),
                          Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                          color=tone_color(hours), bold=True)
            self.set_cell(self.entries_table, row, 4, entry.get("note", ""))
            self.entries_table.item(row, 0).setData(Qt.ItemDataRole.UserRole, entry["id"])
        self.entries_table.setVisible(bool(rows))
        self.entries_empty.setVisible(not rows)
        self.entries_empty.setText("Nenhum lançamento por aqui ainda." if selected == ALL_STORES
                                   else "Nenhum lançamento para esta loja.")
        self.delete_entry_btn.setEnabled(bool(rows))

    @staticmethod
    def display_date(iso_text):
        """'2026-11-03' -> '03/11/2026' (texto em outro formato é mostrado como veio)."""
        try:
            return datetime.strptime(iso_text, "%Y-%m-%d").strftime("%d/%m/%Y")
        except (ValueError, TypeError):
            return iso_text

    @staticmethod
    def set_cell(table, row, col, text, alignment=None, color=None, bold=False):
        item = QTableWidgetItem(str(text))
        if alignment is not None:
            item.setTextAlignment(alignment)
        if color:
            item.setForeground(QColor(color))
        if bold:
            font = item.font()
            font.setBold(True)
            item.setFont(font)
        table.setItem(row, col, item)

    # --------------------------------------------------------------------- ações
    def add_employee(self):
        dialog = EmployeeDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            name, store_name = dialog.values()
            self.store.employees().append({"id": str(uuid.uuid4()), "name": name, "store": store_name})
            self.persist()
            self.refresh_all()

    def selected_employee_id(self):
        row = self.employees_table.currentRow()
        if row < 0:
            return None
        return self.employees_table.item(row, 0).data(Qt.ItemDataRole.UserRole)

    def edit_employee(self):
        employee_id = self.selected_employee_id()
        emp = self.store.employee(employee_id) if employee_id else None
        if not emp:
            QMessageBox.information(self, "Selecione um funcionário", "Selecione um funcionário na tabela.")
            return
        dialog = EmployeeDialog(self, emp)
        if dialog.exec() == QDialog.DialogCode.Accepted:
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
        if confirm(self, "Confirmar exclusão", f'Deseja excluir {emp["name"]}?', yes="Excluir"):
            self.store.data["employees"] = [e for e in self.store.employees() if e["id"] != employee_id]
            self.persist()
            self.refresh_all()

    def add_entry(self):
        if not self.add_entry_btn.isEnabled():
            return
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
        entry_id = self.entries_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        if confirm(self, "Excluir lançamento", "Deseja realmente excluir este lançamento?", yes="Excluir"):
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
        if export_workbook is None:
            QMessageBox.critical(self, "Dependência ausente",
                                 "Instale as dependências com:\n\npip install -r requirements.txt")
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Exportar banco de horas",
            f"Banco_de_Horas_Mix_Moda_{date.today():%Y-%m-%d}.xlsx",
            "Planilha Excel (*.xlsx)"
        )
        if not filename:
            return
        if not filename.lower().endswith(".xlsx"):
            filename += ".xlsx"
        try:
            export_workbook(filename, STORES, self.store.employees(), self.store.entries())
        except PermissionError:
            QMessageBox.critical(self, "Arquivo em uso",
                                 "Não foi possível salvar a planilha.\n\nSe ela estiver aberta no Excel, "
                                 "feche-a e tente novamente, ou escolha outro nome/local.")
        except Exception as exc:
            QMessageBox.critical(self, "Erro na exportação", f"Não foi possível gerar o Excel:\n{exc}")
        else:
            QMessageBox.information(self, "Exportação concluída",
                                    f"Planilha exportada com sucesso!\n\n{filename}")


def apply_light_palette(app):
    """Força o tema claro: sem isso, listas, calendário e menus herdam o tema escuro do sistema."""
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)  # Qt 6.8+
    except AttributeError:
        pass
    colors = {
        QPalette.ColorRole.Window: theme.BG,
        QPalette.ColorRole.WindowText: theme.INK,
        QPalette.ColorRole.Base: "#FFFFFF",
        QPalette.ColorRole.AlternateBase: theme.YELLOW_PALE,
        QPalette.ColorRole.Text: theme.INK,
        QPalette.ColorRole.Button: "#F1E9D6",
        QPalette.ColorRole.ButtonText: "#5A4A2E",
        QPalette.ColorRole.ToolTipBase: theme.INK,
        QPalette.ColorRole.ToolTipText: "#FFFFFF",
        QPalette.ColorRole.Highlight: theme.RED,
        QPalette.ColorRole.HighlightedText: "#FFFFFF",
        QPalette.ColorRole.PlaceholderText: "#A99F90",
        QPalette.ColorRole.Link: theme.RED_DARK,
    }
    palette = QPalette()
    for role, color in colors.items():
        palette.setColor(role, QColor(color))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#A99F90"))
    app.setPalette(palette)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    apply_light_palette(app)
    app.setStyleSheet(theme.build_stylesheet())
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
