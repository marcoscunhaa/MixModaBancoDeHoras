"""Identidade visual da Mix Moda: fachada amarela com letreiro vermelho.

O amarelo puro não tem contraste como cor de texto em fundo claro, então ele aparece em
faixas, detalhes e botões (com texto escuro); os textos de destaque usam o vermelho.
"""

from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
ARROW_DOWN = (ASSETS / "arrow_down.png").as_posix()
ARROW_DOWN_HOVER = (ASSETS / "arrow_down_hover.png").as_posix()

RED = "#D3203B"
RED_DARK = "#A8162E"
RED_DEEP = "#7F0F22"
YELLOW = "#FFC20E"
YELLOW_SOFT = "#FFF1C2"
YELLOW_PALE = "#FFF8E1"
GOLD = "#B57E00"

INK = "#2B2118"          # texto principal (marrom quase preto, quente)
MUTED = "#7A6F63"        # texto secundário
BG = "#F8F5EE"           # fundo da área de conteúdo
CARD = "#FFFFFF"
LINE = "#EDE4D0"         # bordas

POSITIVE = "#18794E"     # saldo positivo
NEGATIVE = "#C4162F"     # saldo negativo

BRAND_GRADIENT = f"qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {YELLOW},stop:1 {RED})"
SIDEBAR_GRADIENT = f"qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {RED},stop:1 {RED_DEEP})"

FONT_FAMILY = '"Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif'


def build_stylesheet():
    return f"""
* {{ font-family: {FONT_FAMILY}; font-size: 10pt; color: {INK}; }}
QMainWindow, QDialog, QMessageBox {{ background: {BG}; }}
QWidget#content {{ background: {BG}; }}
QStackedWidget {{ background: transparent; }}
QToolTip {{ background: {INK}; color: #FFFFFF; border: 0; padding: 5px 8px; }}

/* ---------- Barra lateral ---------- */
QFrame#sidebar {{ background: {SIDEBAR_GRADIENT}; border: 0; }}
QFrame#sidebar QLabel {{ background: transparent; }}
QLabel#logo {{ color: #FFFFFF; font-size: 21pt; font-weight: 800; }}
QLabel#logoSub {{ color: {YELLOW}; font-size: 8pt; font-weight: 700; }}
QFrame#logoBar {{ background: {BRAND_GRADIENT}; border: 0; border-radius: 2px; }}
QLabel#navCaption {{ color: #F2B8C0; font-size: 8pt; font-weight: 700; }}
QPushButton#navButton {{
    background: transparent; color: #FFE9EC; text-align: left; border: 0;
    border-left: 4px solid transparent; border-radius: 0; padding: 13px 18px;
    font-size: 10.5pt; font-weight: 600;
}}
QPushButton#navButton:hover {{ background: rgba(255,255,255,0.10); }}
QPushButton#navButton:checked {{
    background: rgba(255,255,255,0.16); color: #FFFFFF; font-weight: 700;
    border-left: 4px solid {YELLOW};
}}
QPushButton#exportButton {{
    background: {YELLOW}; color: {RED_DEEP}; border: 0; border-radius: 10px;
    padding: 13px 16px; font-size: 10.5pt; font-weight: 800;
}}
QPushButton#exportButton:hover {{ background: #FFD24D; }}
QPushButton#exportButton:pressed {{ background: #F2B400; }}
QLabel#saveStatus {{ color: #FFE08A; font-size: 8.5pt; font-weight: 600; }}
QLabel#sideFooter {{ color: #F2B8C0; font-size: 7.5pt; font-weight: 600; }}

/* ---------- Títulos e textos ---------- */
QLabel#pageTitle {{ color: {RED_DARK}; font-size: 21pt; font-weight: 800; }}
QLabel#sectionTitle {{ color: {INK}; font-size: 12.5pt; font-weight: 800; }}
QLabel#muted {{ color: {MUTED}; font-size: 9.5pt; }}
QLabel#fieldLabel {{ color: {MUTED}; font-size: 8pt; font-weight: 700; }}
QLabel#dialogTitle {{ color: {RED_DARK}; font-size: 16pt; font-weight: 800; }}
QFrame#titleBar {{ background: {BRAND_GRADIENT}; border: 0; border-radius: 2px; }}
QLabel#emptyState {{
    color: {MUTED}; font-size: 10.5pt; background: {CARD};
    border: 1px dashed #E3D6B8; border-radius: 12px; padding: 36px;
}}

/* ---------- Cartões ---------- */
QFrame#statCard, QFrame#storeCard, QFrame#formCard {{
    background: {CARD}; border: 1px solid {LINE}; border-radius: 14px;
}}
QFrame#statCard QLabel, QFrame#storeCard QLabel, QFrame#formCard QLabel {{ background: transparent; }}
QFrame#accentYellow {{ background: {YELLOW}; border: 0; border-top-left-radius: 14px; border-bottom-left-radius: 14px; }}
QFrame#accentRed {{ background: {RED}; border: 0; border-top-left-radius: 14px; border-bottom-left-radius: 14px; }}
QFrame#accentGold {{ background: {GOLD}; border: 0; border-top-left-radius: 14px; border-bottom-left-radius: 14px; }}
QLabel#cardHeading {{ color: {MUTED}; font-size: 8pt; font-weight: 700; }}
QLabel#cardValue {{ color: {INK}; font-size: 24pt; font-weight: 800; }}
QLabel#storeName {{ color: {INK}; font-size: 11.5pt; font-weight: 800; }}
QLabel#storeBalance {{ font-size: 16pt; font-weight: 800; }}
QLabel#storeMeta {{ color: {MUTED}; font-size: 9pt; }}

/* ---------- Campos ---------- */
QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox {{
    background: #FFFFFF; border: 1px solid #E3D8C0; border-radius: 9px;
    padding: 9px 11px; min-height: 20px; selection-background-color: {RED}; selection-color: #FFFFFF;
}}
QLineEdit:hover, QComboBox:hover, QDateEdit:hover, QDoubleSpinBox:hover {{ border: 1px solid #D4C193; }}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QDoubleSpinBox:focus {{ border: 2px solid {RED}; padding: 8px 10px; }}
QLineEdit:disabled, QComboBox:disabled {{ background: #F3EFE6; color: #A99F90; }}
QComboBox::drop-down, QDateEdit::drop-down {{
    subcontrol-origin: padding; subcontrol-position: center right; border: 0; width: 30px;
}}
QComboBox::down-arrow, QDateEdit::down-arrow {{ image: url("{ARROW_DOWN}"); width: 14px; height: 14px; }}
QComboBox::down-arrow:hover, QDateEdit::down-arrow:hover {{ image: url("{ARROW_DOWN_HOVER}"); }}
QComboBox QAbstractItemView {{
    background: #FFFFFF; color: {INK}; border: 1px solid #F0D58A; border-radius: 8px;
    outline: 0; padding: 4px;
}}
QComboBox QAbstractItemView::item {{ min-height: 34px; padding: 2px 12px; border-radius: 7px; }}
QComboBox QAbstractItemView::item:hover {{ background: {YELLOW_SOFT}; color: {RED_DEEP}; }}
QComboBox QAbstractItemView::item:selected {{ background: {YELLOW}; color: {RED_DEEP}; font-weight: 700; }}
QDoubleSpinBox {{ padding-right: 11px; }}

/* ---------- Calendário (popup do campo de data) ---------- */
QCalendarWidget {{ background: #FFFFFF; border: 1px solid #F0D58A; border-radius: 10px; }}
QCalendarWidget QWidget {{ background: #FFFFFF; color: {INK}; }}
QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: {YELLOW_SOFT}; border-bottom: 2px solid {YELLOW}; }}
QCalendarWidget QToolButton {{
    background: transparent; color: {RED_DARK}; font-weight: 800; border: 0;
    border-radius: 8px; padding: 6px 10px; margin: 4px 2px; min-width: 0;
}}
QCalendarWidget QToolButton:hover {{ background: {YELLOW}; color: {RED_DEEP}; }}
QCalendarWidget QToolButton::menu-indicator {{ image: none; }}
QCalendarWidget QMenu {{ background: #FFFFFF; border: 1px solid #F0D58A; }}
QCalendarWidget QMenu::item:selected {{ background: {YELLOW_SOFT}; color: {RED_DEEP}; }}
QCalendarWidget QSpinBox {{ background: #FFFFFF; border: 1px solid #E3D8C0; border-radius: 6px; padding: 2px 6px; }}
QCalendarWidget QAbstractItemView:enabled {{
    background: #FFFFFF; color: {INK}; outline: 0;
    selection-background-color: {RED}; selection-color: #FFFFFF;
}}
QCalendarWidget QAbstractItemView:disabled {{ color: #BDB19B; }}

/* ---------- Botões ---------- */
QPushButton {{
    background: #F1E9D6; color: #5A4A2E; border: 0; border-radius: 9px;
    padding: 10px 16px; font-weight: 700; min-width: 70px;
}}
QPushButton:hover {{ background: #EADFC4; }}
QPushButton:pressed {{ background: #E0D3B2; }}
QPushButton#primaryButton {{ background: {RED}; color: #FFFFFF; }}
QPushButton#primaryButton:hover {{ background: {RED_DARK}; }}
QPushButton#primaryButton:pressed {{ background: {RED_DEEP}; }}
QPushButton#primaryButton:disabled {{ background: #E5C2C7; color: #FFFFFF; }}
QPushButton#secondaryButton {{ background: #FFFFFF; color: {RED_DARK}; border: 1px solid #E3C6CB; }}
QPushButton#secondaryButton:hover {{ background: #FFF3F4; border: 1px solid {RED}; }}
QPushButton#secondaryButton:disabled {{ color: #C9B0B4; border: 1px solid #EEE3E4; }}
QPushButton#chipButton, QPushButton#chipNegative {{
    border: 0; border-radius: 8px; padding: 6px 0; min-width: 0; font-size: 9pt; font-weight: 800;
}}
QPushButton#chipButton {{ background: {YELLOW_SOFT}; color: {RED_DEEP}; }}
QPushButton#chipButton:hover {{ background: {YELLOW}; }}
QPushButton#chipButton:pressed {{ background: #F2B400; }}
QPushButton#chipNegative {{ background: #FFE3E7; color: {RED_DARK}; }}
QPushButton#chipNegative:hover {{ background: #FFC2CB; }}
QPushButton#chipNegative:pressed {{ background: #FFA9B6; }}

/* ---------- Tabelas ---------- */
QTableWidget {{
    background: #FFFFFF; alternate-background-color: {YELLOW_PALE};
    border: 1px solid {LINE}; border-radius: 12px; padding: 4px; outline: 0;
    selection-background-color: {YELLOW_SOFT}; selection-color: {RED_DEEP};
}}
QTableWidget::item {{ padding: 8px 14px; border: 0; }}
QTableWidget::item:hover {{ background: #FFF6D8; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{
    background: {YELLOW_SOFT}; color: {GOLD}; border: 0; border-bottom: 2px solid {YELLOW};
    padding: 11px 14px; font-size: 8pt; font-weight: 800;
}}
QTableCornerButton::section {{ background: {YELLOW_SOFT}; border: 0; }}

/* ---------- Barras de rolagem ---------- */
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #DCCDA6; border-radius: 4px; min-height: 28px; }}
QScrollBar::handle:vertical:hover {{ background: {GOLD}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #DCCDA6; border-radius: 4px; min-width: 28px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
"""
