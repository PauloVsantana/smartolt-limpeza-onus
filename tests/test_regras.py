from datetime import datetime

from limpeza.__main__ import main
from limpeza.regras import chave_status, selecionar

AGORA = datetime(2026, 12, 1, 12, 0, 0)


def onu(status, mudou, zona="10", ext="x"):
    return {"sn": "SN", "status": status, "zone_id": zona, "unique_external_id": ext, "last_status_change": mudou}


def test_chave_status_normaliza_variacoes():
    assert chave_status("Power fail") == chave_status("power_fail") == "powerfail"
    assert chave_status("Loss of signal") == "los"


def test_nunca_seleciona_online_mesmo_sem_data():
    linhas = [onu("Online", ""), onu("Online", "2026-01-01 00:00:00")]
    assert selecionar(linhas, perfis={"los", "online"}, dias_minimos=1, zona_ids=set(),
                      incluir_sem_data=True, agora=AGORA) == []


def test_respeita_dias_minimos_e_zona():
    linhas = [
        onu("LOS", "2026-09-01 12:00:00", ext="velha"),   # 91 dias
        onu("LOS", "2026-11-20 12:00:00", ext="nova"),    # 11 dias
        onu("LOS", "2026-09-01 12:00:00", zona="99", ext="outra-zona"),
    ]
    achadas = selecionar(linhas, perfis={"los"}, dias_minimos=60, zona_ids={"10"}, agora=AGORA)
    assert [c.external_id for c in achadas] == ["velha"]
    assert achadas[0].dias == 91.0


def test_sem_data_so_entra_quando_pedido_e_vem_primeiro():
    linhas = [onu("Offline", "", ext="sem-data"), onu("Offline", "2026-01-01 00:00:00", ext="antiga")]
    assert [c.external_id for c in selecionar(linhas, perfis={"offline"}, dias_minimos=30, zona_ids=set(), agora=AGORA)] == ["antiga"]
    ordem = selecionar(linhas, perfis={"offline"}, dias_minimos=30, zona_ids=set(), incluir_sem_data=True, agora=AGORA)
    assert [c.external_id for c in ordem] == ["sem-data", "antiga"]


def test_cli_demo_simula_sem_excluir(tmp_path, capsys):
    assert main(["--demo", "--olt", "1", "--zona", "CENTRO", "--status", "los,powerfail",
                 "--dias", "60", "--saida", str(tmp_path)]) == 0
    saida = capsys.readouterr().out
    assert "Simulação: nada foi excluído" in saida
    assert list(tmp_path.glob("simulacao_*.xlsx"))
