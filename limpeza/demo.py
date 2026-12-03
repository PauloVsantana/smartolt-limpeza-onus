"""SmartOLT de mentira para testar a ferramenta sem acesso a uma OLT real."""
from __future__ import annotations

import random
from datetime import datetime, timedelta


class SmartOLTDemo:
    def __init__(self, semente: int = 42):
        r = random.Random(semente)
        agora = datetime.now()
        self.orcamento = {"restante": "demo", "limite": "demo"}
        self._olts = [{"id": "1", "nome": "OLT-CENTRO"}, {"id": "2", "nome": "OLT-NORTE"}]
        self._zonas = [{"id": "10", "nome": "CENTRO"}, {"id": "20", "nome": "NORTE"}]
        self._onus: dict[str, list[dict]] = {}
        for olt in self._olts:
            lista = []
            for i in range(120):
                status = r.choices(["Online", "LOS", "Power fail", "Offline"], weights=[70, 12, 10, 8])[0]
                sem_data = status != "Online" and r.random() < 0.05
                mudou = agora - timedelta(days=r.uniform(0, 160), hours=r.uniform(0, 23))
                lista.append({
                    "sn": f"DEMO{olt['id']}{i:06X}",
                    "name": f"CLIENTE FICTICIO {olt['id']}-{i:03d}",
                    "status": status,
                    "zone_id": r.choice(["10", "20"]),
                    "board": "0", "port": str(r.randint(1, 16)), "onu": str(r.randint(1, 64)),
                    "unique_external_id": f"demo-{olt['id']}-{i}",
                    "last_status_change": "" if sem_data else mudou.strftime("%Y-%m-%d %H:%M:%S"),
                })
            self._onus[olt["id"]] = lista

    def olts(self):
        return self._olts

    def zonas(self):
        return self._zonas

    def status_onus(self, olt_id: str):
        return self._onus.get(olt_id, [])

    def excluir(self, external_id: str) -> None:
        for lista in self._onus.values():
            lista[:] = [o for o in lista if o["unique_external_id"] != external_id]
