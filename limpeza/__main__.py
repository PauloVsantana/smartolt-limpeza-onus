"""Limpeza controlada de ONUs paradas no SmartOLT.

Por padrão só LISTA as candidatas (simulação). Para excluir, use --excluir
e confirme digitando a quantidade. Toda exclusão vai para um relatório Excel.

Exemplos:
  python -m limpeza --demo --olt 1 --zona CENTRO --status los,powerfail --dias 60
  python -m limpeza --olt 3 --zona MINHA-ZONA --dias 90 --excluir
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from .regras import PERFIS, selecionar
from .relatorio import salvar_excel


def argumentos(argv=None):
    p = argparse.ArgumentParser(prog="limpeza", description="Limpeza controlada de ONUs paradas no SmartOLT")
    p.add_argument("--demo", action="store_true", help="usa um SmartOLT fictício")
    p.add_argument("--listar-olts", action="store_true", help="mostra OLTs e zonas e sai")
    p.add_argument("--olt", help="ID da OLT")
    p.add_argument("--zona", help="nome da zona (vazio = todas)")
    p.add_argument("--status", default="los", help="los, powerfail, offline (separados por vírgula)")
    p.add_argument("--dias", type=int, default=50, help="mínimo de dias no status (padrão 50)")
    p.add_argument("--incluir-sem-data", action="store_true", help="inclui ONUs sem data de status")
    p.add_argument("--excluir", action="store_true", help="exclui de verdade (pede confirmação)")
    p.add_argument("--saida", default="relatorios", help="pasta dos relatórios Excel")
    return p.parse_args(argv)


def criar_api(demo: bool):
    if demo:
        from .demo import SmartOLTDemo
        return SmartOLTDemo()
    from .smartolt import SmartOLT
    load_dotenv()
    return SmartOLT(os.getenv("SMARTOLT_SUBDOMAIN", ""), os.getenv("SMARTOLT_TOKEN", ""))


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # acentos no terminal do Windows
    a = argumentos(argv)
    api = criar_api(a.demo)

    if a.listar_olts or not a.olt:
        print("OLTs:", ", ".join(f"{o['id']}={o['nome']}" for o in api.olts()))
        print("Zonas:", ", ".join(z["nome"] for z in api.zonas()))
        if not a.olt:
            print("\nInforme --olt para buscar candidatas.")
        return 0

    perfis = {s.strip().lower().replace(" ", "").replace("_", "") for s in a.status.split(",")}
    invalidos = perfis - set(PERFIS)
    if invalidos:
        print(f"Status inválido: {', '.join(invalidos)}. Use: {', '.join(PERFIS)}")
        return 2
    if not 1 <= a.dias <= 365:
        print("--dias deve ficar entre 1 e 365")
        return 2

    zona_ids: set[str] = set()
    if a.zona:
        # SmartOLT pode ter zonas duplicadas (" CENTRO" e "CENTRO"): junta todos os IDs
        alvo = " ".join(a.zona.split()).casefold()
        zona_ids = {z["id"] for z in api.zonas() if " ".join(z["nome"].split()).casefold() == alvo}
        if not zona_ids:
            print(f"Zona '{a.zona}' não encontrada.")
            return 2

    candidatas = selecionar(
        api.status_onus(a.olt), perfis=perfis, dias_minimos=a.dias,
        zona_ids=zona_ids, incluir_sem_data=a.incluir_sem_data,
    )
    nome_olt = next((o["nome"] for o in api.olts() if o["id"] == a.olt), a.olt)
    print(f"\n{len(candidatas)} ONU(s) em {', '.join(PERFIS[p] for p in sorted(perfis))} há {a.dias}+ dias na {nome_olt}:\n")
    print(f"{'SERIAL':<16} {'STATUS':<11} {'DIAS':>6}  {'PON':<9} NOME")
    for c in candidatas:
        dias = "s/ data" if c.dias is None else f"{c.dias:.1f}"
        print(f"{c.sn:<16} {c.status:<11} {dias:>6}  {c.posicao:<9} {c.nome}")
    if not candidatas:
        return 0

    pasta = Path(a.saida)
    carimbo = datetime.now().strftime("%Y-%m-%d_%H%M")
    if not a.excluir:
        arq = salvar_excel(candidatas, pasta / f"simulacao_{nome_olt}_{carimbo}.xlsx", nome_olt, excluidas=False)
        print(f"\nSimulação: nada foi excluído. Lista salva em {arq}")
        return 0

    resposta = input(f"\nPara excluir {len(candidatas)} ONU(s), digite {len(candidatas)}: ").strip()
    if resposta != str(len(candidatas)):
        print("Cancelado. Nada foi excluído.")
        return 1
    excluidas = []
    for c in candidatas:
        try:
            api.excluir(c.external_id)
            excluidas.append(c)
            print(f"  excluída {c.sn}")
        except Exception as erro:  # para na primeira falha para não excluir às cegas
            print(f"  FALHOU {c.sn}: {erro}\nParando. {len(excluidas)} excluída(s) até aqui.")
            break
    arq = salvar_excel(excluidas, pasta / f"exclusoes_{nome_olt}_{carimbo}.xlsx", nome_olt, excluidas=True)
    print(f"\n{len(excluidas)} ONU(s) excluída(s). Histórico em {arq}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
