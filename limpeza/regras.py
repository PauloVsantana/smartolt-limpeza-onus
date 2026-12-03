"""Regra de seleção: quais ONUs podem ser excluídas.

Uma ONU é candidata quando:
  * o status está entre os escolhidos (LOS, Power fail, Offline);
  * está nesse status há pelo menos N dias;
  * pertence à zona escolhida;
  * NUNCA está online ou em login, mesmo sem data de status.
ONUs sem data de mudança de status só entram se o operador pedir.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

NUNCA_EXCLUIR = {"online", "login"}
PERFIS = {"los": "LOS", "powerfail": "Power fail", "offline": "Offline"}


def chave_status(texto: str) -> str:
    """'Power fail' / 'power_fail' -> 'powerfail'; 'Loss of signal' -> 'los'."""
    chave = "".join(c for c in str(texto).casefold() if c.isalnum())
    return "los" if chave == "lossofsignal" else chave


def ler_data(valor) -> datetime | None:
    if not valor:
        return None
    texto = str(valor).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto[:19], fmt)
        except ValueError:
            continue
    return None


def primeiro(row: dict, *chaves) -> str:
    for c in chaves:
        if row.get(c) not in (None, ""):
            return str(row[c]).strip()
    return ""


@dataclass
class Candidata:
    sn: str
    nome: str
    status: str
    dias: float | None
    posicao: str
    external_id: str
    ultima_mudanca: str


def selecionar(
    status_onus: list[dict],
    *,
    perfis: set[str],
    dias_minimos: int,
    zona_ids: set[str],
    incluir_sem_data: bool = False,
    agora: datetime | None = None,
) -> list[Candidata]:
    agora = agora or datetime.now()
    achadas: list[Candidata] = []
    for row in status_onus:
        if zona_ids and primeiro(row, "zone_id") not in zona_ids:
            continue
        status = primeiro(row, "status", "onu_status", "state") or "(sem status)"
        chave = chave_status(status)
        if chave in NUNCA_EXCLUIR or chave not in perfis:
            continue
        mudou = ler_data(primeiro(row, "last_status_change", "status_change_date"))
        if mudou is None:
            if not incluir_sem_data:
                continue
            dias = None
        else:
            dias = (agora - mudou).total_seconds() / 86400
            if dias < dias_minimos:
                continue
        ext = primeiro(row, "unique_external_id", "onu_external_id", "external_id")
        if not ext:
            continue
        achadas.append(Candidata(
            sn=primeiro(row, "sn", "serial_number") or "Não informado",
            nome=primeiro(row, "name", "onu_name") or "Sem nome",
            status=status,
            dias=round(dias, 1) if dias is not None else None,
            posicao="/".join(filter(None, (primeiro(row, "board"), primeiro(row, "port"), primeiro(row, "onu")))),
            external_id=ext,
            ultima_mudanca=primeiro(row, "last_status_change") or "Sem data",
        ))
    # Sem data primeiro, depois as mais antigas
    achadas.sort(key=lambda c: (c.dias is not None, -(c.dias or 0)))
    return achadas
