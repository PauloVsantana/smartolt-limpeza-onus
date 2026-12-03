"""Cliente da API SmartOLT com controle de taxa e erros legíveis.

A API bloqueia acima de ~15 chamadas/s e tem orçamento por hora. O cliente
espaça as chamadas e transforma HTTP 429 em `LimiteDaApi` com o tempo de espera.
"""
from __future__ import annotations

import threading
import time

import requests

INTERVALO_MINIMO = 0.17  # ~6 chamadas/s, bem abaixo do limite


class LimiteDaApi(RuntimeError):
    def __init__(self, caminho: str, detalhe: str, espera: int | None):
        self.espera = espera
        quando = f"liberado em {espera} s" if espera else "aguarde alguns minutos"
        super().__init__(f"SmartOLT HTTP 429 em {caminho}: {detalhe} ({quando})")


def registros(payload) -> list[dict]:
    """A API devolve listas em chaves diferentes conforme o endpoint."""
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for chave in ("onus", "response", "data", "items", "results", "statuses"):
            valor = payload.get(chave)
            if isinstance(valor, list):
                return [x for x in valor if isinstance(x, dict)]
            if isinstance(valor, dict):
                aninhado = registros(valor)
                if aninhado:
                    return aninhado
    return []


class SmartOLT:
    _trava = threading.Lock()
    _ultima = 0.0

    def __init__(self, subdominio: str, token: str):
        if not subdominio or not token:
            raise ValueError("Informe SMARTOLT_SUBDOMAIN e SMARTOLT_TOKEN no .env")
        self.base = f"https://{subdominio}.smartolt.com/api"
        self.sessao = requests.Session()
        self.sessao.headers.update({"X-Token": token, "Accept": "application/json"})
        self.orcamento: dict[str, str | None] = {"restante": None, "limite": None}

    def _chamar(self, metodo: str, caminho: str, params: dict | None = None):
        with SmartOLT._trava:
            espera = INTERVALO_MINIMO - (time.monotonic() - SmartOLT._ultima)
            if espera > 0:
                time.sleep(espera)
            SmartOLT._ultima = time.monotonic()
        resp = self.sessao.request(metodo, self.base + caminho, params=params, timeout=(15, 60))
        if resp.headers.get("X-RateLimit-Remaining") is not None:
            self.orcamento = {
                "restante": resp.headers.get("X-RateLimit-Remaining"),
                "limite": resp.headers.get("X-RateLimit-Limit"),
            }
        try:
            corpo = resp.json()
        except ValueError:
            corpo = {"error": resp.text[:300]}
        if resp.status_code == 429:
            espera = resp.headers.get("Retry-After") or corpo.get("retry_after")
            raise LimiteDaApi(caminho, str(corpo.get("error") or corpo), int(float(espera)) if espera else None)
        if not resp.ok or (isinstance(corpo, dict) and corpo.get("status") is False):
            detalhe = corpo.get("error") or corpo.get("response") or corpo if isinstance(corpo, dict) else corpo
            raise RuntimeError(f"SmartOLT HTTP {resp.status_code} em {caminho}: {detalhe}")
        return corpo

    def olts(self) -> list[dict]:
        return [
            {"id": str(r.get("id")), "nome": str(r.get("name") or f"OLT {r.get('id')}")}
            for r in registros(self._chamar("GET", "/system/get_olts")) if r.get("id")
        ]

    def zonas(self) -> list[dict]:
        return [
            {"id": str(r.get("id")), "nome": str(r.get("name"))}
            for r in registros(self._chamar("GET", "/system/get_zones")) if r.get("name")
        ]

    def status_onus(self, olt_id: str) -> list[dict]:
        return registros(self._chamar("GET", "/onu/get_onus_statuses", {"olt_id": olt_id}))

    def excluir(self, external_id: str) -> None:
        self._chamar("POST", f"/onu/delete/{external_id}")
