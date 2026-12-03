"""Exportação do banco de horas para Excel (.xlsx), sem dependência de Qt.

Fica separado da interface para poder ser testado sozinho. Gera uma aba por loja,
com uma coluna por funcionário e o saldo calculado por fórmula SUM, nas cores da
Mix Moda (letreiro vermelho com fio amarelo).
"""
import re
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

# Paleta da marca Mix Moda (hex sem "#", como o openpyxl pede).
RED = "D3203B"
RED_DARK = "A8162E"
YELLOW = "FFC20E"
YELLOW_PALE = "FFF4CC"
ROW_ALT = "FFFBF0"
INK = "2B2118"
WHITE = "FFFFFF"
MUTED = "7A6F63"
LINE = "EFE6D2"

HOURS_FORMAT = "0.00;[Red]-0.00;0.00"
FIRST_DATA_ROW = 5


def _sheet_name(store_name, used):
    """Nome de aba válido no Excel: sem \\ / * ? : [ ], até 31 caracteres e sem repetir."""
    name = re.sub(r"[\\/*?:\[\]]", " ", str(store_name)).strip().strip("'")
    name = re.sub(r"\s+", " ", name)[:31] or "Loja"
    candidate, n = name, 2
    while candidate.casefold() in used:
        suffix = f" ({n})"
        candidate = f"{name[:31 - len(suffix)]}{suffix}"
        n += 1
    used.add(candidate.casefold())
    return candidate


def _parse_date(value):
    """Converte 'aaaa-mm-dd' em date; se vier em outro formato, devolve o texto original."""
    if not value:
        return None
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        return str(value)


def _paint_row(ws, row, last_col, fill=None, border=None):
    """Pinta cada célula da faixa (o LibreOffice olha todas, não só a primeira da mesclagem)."""
    for col in range(1, last_col + 1):
        cell = ws.cell(row, col)
        if fill:
            cell.fill = PatternFill("solid", fgColor=fill)
        if border:
            cell.border = border


def _write_store_sheet(ws, store_name, employees, entries, generated_at):
    employees = sorted(employees, key=lambda e: e["name"].casefold())
    ids = {e["id"] for e in employees}
    store_entries = sorted(
        (x for x in entries if x.get("employee_id") in ids),
        key=lambda x: (x.get("date", ""), x.get("created_at", "")),
    )

    last_col = max(3, 2 + len(employees))
    ws.sheet_view.showGridLines = False

    # Título: faixa vermelha com fio amarelo embaixo.
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    _paint_row(ws, 1, last_col, fill=RED, border=Border(bottom=Side(style="thick", color=YELLOW)))
    title = ws.cell(1, 1, f"MIX MODA  |  BANCO DE HORAS  |  {store_name.upper()}")
    title.font = Font(size=15, bold=True, color=WHITE)
    title.alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 36

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    sub = ws.cell(2, 1, f"Gerado em {generated_at:%d/%m/%Y %H:%M}  •  Valores em horas decimais "
                        f"(1,50 = 1h30)")
    sub.font = Font(size=9, italic=True, color=MUTED)
    sub.alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[2].height = 22

    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 36

    if not employees:
        ws.merge_cells(start_row=4, start_column=1, end_row=4, end_column=last_col)
        note = ws.cell(4, 1, "Nenhum funcionário cadastrado nesta loja.")
        note.font = Font(size=11, italic=True, color=MUTED)
        note.alignment = Alignment(vertical="center", indent=1)
        ws.row_dimensions[4].height = 30
        return

    # Cabeçalho da tabela.
    headers = ["DATA", "OBSERVAÇÃO"] + [e["name"] for e in employees]
    for col, value in enumerate(headers, 1):
        cell = ws.cell(4, col, value)
        cell.font = Font(bold=True, color=RED_DARK, size=10)
        cell.fill = PatternFill("solid", fgColor=YELLOW_PALE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(bottom=Side(style="medium", color=YELLOW))
    ws.row_dimensions[4].height = 34

    # Lançamentos: um por linha, valor na coluna do funcionário.
    column_of = {e["id"]: 3 + i for i, e in enumerate(employees)}
    border = Border(bottom=Side(style="thin", color=LINE))
    for idx, entry in enumerate(store_entries):
        row = FIRST_DATA_ROW + idx
        date_cell = ws.cell(row, 1, _parse_date(entry.get("date")))
        date_cell.number_format = "dd/mm/yyyy"
        ws.cell(row, 2, entry.get("note", ""))
        hours_cell = ws.cell(row, column_of[entry["employee_id"]], float(entry.get("hours", 0)))
        hours_cell.number_format = HOURS_FORMAT
        for col in range(1, last_col + 1):
            cell = ws.cell(row, col)
            cell.border = border
            cell.font = Font(color=INK)
            if col != 2:
                cell.alignment = Alignment(horizontal="center")
            if idx % 2 == 1:
                cell.fill = PatternFill("solid", fgColor=ROW_ALT)

    # Linha de total (fórmula SUM, que acompanha edições feitas direto na planilha).
    last_data_row = FIRST_DATA_ROW + max(len(store_entries), 1) - 1
    total_row = last_data_row + 2
    for col in range(1, last_col + 1):
        cell = ws.cell(total_row, col)
        cell.fill = PatternFill("solid", fgColor=RED_DARK)
        cell.font = Font(bold=True, color=WHITE)
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(total_row, 1, "TOTAL")
    ws.cell(total_row, 2, "Saldo acumulado por funcionário").alignment = Alignment(vertical="center")
    for col in range(3, last_col + 1):
        letter = get_column_letter(col)
        cell = ws.cell(total_row, col, f"=SUM({letter}{FIRST_DATA_ROW}:{letter}{last_data_row})")
        cell.number_format = '0.00;-0.00;0.00'
    ws.row_dimensions[total_row].height = 26

    for col in range(3, last_col + 1):
        ws.column_dimensions[get_column_letter(col)].width = max(16, min(28, len(headers[col - 1]) + 4))

    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A4:{get_column_letter(last_col)}{last_data_row}"

    # Impressão: paisagem, ajustada à largura de uma página.
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.orientation = "landscape"


def export_workbook(path, stores, employees, entries, generated_at=None):
    """Grava o .xlsx em `path`: uma aba por loja de `stores`."""
    generated_at = generated_at or datetime.now()
    wb = Workbook()
    wb.remove(wb.active)
    used_names = set()
    for store_name in stores:
        ws = wb.create_sheet(_sheet_name(store_name, used_names))
        store_employees = [e for e in employees if e["store"] == store_name]
        _write_store_sheet(ws, store_name, store_employees, entries, generated_at)
    wb.save(path)
