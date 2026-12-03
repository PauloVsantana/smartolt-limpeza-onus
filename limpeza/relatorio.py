"""Relatório Excel das ONUs listadas ou excluídas."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .regras import Candidata

COLUNAS = ["Data", "OLT", "Serial", "Nome", "Status", "Dias no status", "PON", "Última mudança", "ID externo"]


def salvar_excel(linhas: list[Candidata], caminho: Path, olt: str, excluidas: bool) -> Path:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Excluídas" if excluidas else "Simulação"
    ws.append(COLUNAS)
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    for c in linhas:
        ws.append([agora, olt, c.sn, c.nome, c.status, c.dias if c.dias is not None else "Sem data",
                   c.posicao, c.ultima_mudanca, c.external_id])
    cor = "B91C1C" if excluidas else "1D4ED8"
    for cel in ws[1]:
        cel.font = Font(bold=True, color="FFFFFF")
        cel.fill = PatternFill("solid", fgColor=cor)
        cel.alignment = Alignment(horizontal="center")
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(12, min(40, max(len(str(c.value or "")) for c in col) + 2))
    ws.freeze_panes = "A2"
    wb.save(caminho)
    return caminho
