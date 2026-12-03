import sys
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from exporter import export_workbook  # noqa: E402

STORES = ["Sitio São João", "Palmeiras", "Sapiranga", "Pedras", "Mix Cosmeticos"]

EMPLOYEES = [
    {"id": "1", "name": "Maria Oliveira", "store": "Palmeiras"},
    {"id": "2", "name": "João Souza", "store": "Palmeiras"},
    {"id": "3", "name": "Ana Lima", "store": "Pedras"},
]
ENTRIES = [
    {"id": "a", "employee_id": "1", "date": "2026-11-03", "hours": 2.5, "note": "Fechamento",
     "created_at": "2026-11-03T20:00:00"},
    {"id": "b", "employee_id": "1", "date": "2026-11-10", "hours": -1.0, "note": "Saiu cedo",
     "created_at": "2026-11-10T10:00:00"},
    {"id": "c", "employee_id": "2", "date": "2026-11-05", "hours": 1.5, "note": "",
     "created_at": "2026-11-05T19:00:00"},
]


def test_export_with_empty_stores(tmp_path):
    """Lojas sem funcionário não podem derrubar a exportação (bug original)."""
    path = tmp_path / "banco.xlsx"
    export_workbook(path, STORES, EMPLOYEES, ENTRIES)
    wb = load_workbook(path)
    assert wb.sheetnames == STORES


def test_export_without_any_data(tmp_path):
    path = tmp_path / "vazio.xlsx"
    export_workbook(path, STORES, [], [])
    wb = load_workbook(path)
    assert wb.sheetnames == STORES
    assert "Nenhum funcionário" in wb["Palmeiras"]["A4"].value


def test_store_with_employees_but_no_entries(tmp_path):
    path = tmp_path / "sem_lancamentos.xlsx"
    export_workbook(path, STORES, EMPLOYEES, [])
    ws = load_workbook(path)["Palmeiras"]
    assert ws["C4"].value == "João Souza"
    assert ws["C7"].value == "=SUM(C5:C5)"


def test_layout_and_formulas(tmp_path):
    path = tmp_path / "banco.xlsx"
    export_workbook(path, STORES, EMPLOYEES, ENTRIES)
    ws = load_workbook(path)["Palmeiras"]

    assert ws["A1"].value.endswith("PALMEIRAS")
    assert [ws.cell(4, c).value for c in range(1, 5)] == ["DATA", "OBSERVAÇÃO", "João Souza", "Maria Oliveira"]
    # Ordenado por data: 03/11 (Maria), 05/11 (João), 10/11 (Maria).
    assert ws["D5"].value == 2.5
    assert ws["C6"].value == 1.5
    assert ws["D7"].value == -1.0
    assert ws["A7"].number_format == "dd/mm/yyyy"
    # Total na linha 9 (uma linha em branco depois do último lançamento).
    assert ws["A9"].value == "TOTAL"
    assert ws["C9"].value == "=SUM(C5:C7)"
    assert ws["D9"].value == "=SUM(D5:D7)"
    assert ws.freeze_panes == "C5"


def test_date_in_unexpected_format_does_not_crash(tmp_path):
    entries = [{"id": "x", "employee_id": "1", "date": "03/11/2026", "hours": 1, "note": "",
                "created_at": ""}]
    export_workbook(tmp_path / "data_estranha.xlsx", STORES, EMPLOYEES, entries)
