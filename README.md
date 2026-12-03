# Limpeza de ONUs na SmartOLT

![Capa do projeto](docs/capa.png)

Ferramenta de linha de comando para encontrar e remover da **SmartOLT** as ONUs que estão há muito tempo em **LOS**, **Power Fail** ou **Offline**: clientes cancelados que nunca foram desprovisionados e ocupam porta PON.

**Segura por padrão:** sem `--excluir` ela só simula e gera o relatório.

## Como usar

```bash
pip install -r requirements.txt

# Experimente sem SmartOLT nenhuma
python -m limpeza --demo --listar-olts
python -m limpeza --demo --olt 1 --status los,powerfail --dias 60

# Com a sua SmartOLT (preencha o .env)
python -m limpeza --listar-olts
python -m limpeza --olt 3 --zona "SETOR NORTE" --status los --dias 50
python -m limpeza --olt 3 --status los --dias 50 --excluir   # pede para digitar a quantidade
```

| Opção | Padrão | |
|---|---|---|
| `--status` | `los` | `los`, `powerfail`, `offline` (vírgula) |
| `--dias` | `50` | tempo mínimo no status |
| `--zona` | todas | filtra por zona da SmartOLT |
| `--incluir-sem-data` | não | inclui ONUs sem data de mudança de status |
| `--saida` | `relatorios/` | pasta do Excel |

## Proteções

- **Nunca** seleciona ONU online ou em processo de autorização, mesmo se pedirem
- Exclusão real só com `--excluir` **e** digitando o número de ONUs a remover
- Para na primeira falha e mostra o que já foi feito
- Respeita o limite da API (≈15 chamadas/s) e o `Retry-After` do HTTP 429
- Gera um Excel com tudo o que foi selecionado e o resultado de cada exclusão

## Estrutura

```
limpeza/
  smartolt.py   cliente da API com limite de taxa
  regras.py     seleção das ONUs (função pura, testada)
  demo.py       SmartOLT fictícia
  relatorio.py  Excel com openpyxl
  __main__.py   CLI
```

`pytest` roda os testes de regras.

## Autor

Paulo Vinicius Santana · Gerente de Suporte, NOC e N2 · MTCNA / MTCRE
[LinkedIn](https://www.linkedin.com/in/paulo-vinicius-santana)
