# ❄️ Inventário do Freezer

![Testes](https://github.com/bpaulino5/inventario-freezer/actions/workflows/testes.yml/badge.svg)

CLI em Python para saber o que está no freezer e o que precisa ser consumido primeiro.

## O problema
Em casa congelamos muita comida para facilitar o dia a dia, mas esquecemos o que está guardado.
Os potes antigos vão para o fundo e só reaparecem um ou dois anos depois.

## Funcionalidades
- Cadastro de lotes com data, quantidade e localização
- Prazo calculado por um catálogo; itens novos podem ser salvos nele
- Busca sem acento e tolerante a erros de digitação, filtro por categoria e ordem FIFO
- Avisos a 30, 15, 7 e 1 dia e no vencimento, sem repetição

## Tecnologias
Python 3.9+, SQLite, argparse, unittest e GitHub Actions.

## Instalação
```bash
git clone https://github.com/bpaulino5/inventario-freezer.git
cd inventario-freezer
python3 cli.py --help
```
No Windows, use `python` e rode antes `python -m pip install -r requirements.txt`.

## Exemplos
```console
$ python3 cli.py add "feijão" --qtd 4 --local "gaveta 1"
Item 1 salvo. Consumir até 2027-03-22.

$ python3 cli.py listar --busca fejao
[1] 4x feijão (graos) | congelado 2026-12-22 | faltam 90 dia(s) | gaveta 1
```

| Comando | O que faz |
|---|---|
| `listar [--categoria X] [--busca Y] [--fifo]` | Lista os itens ativos |
| `alertas` | Mostra avisos ainda não enviados |
| `planejar` | Itens que vencem em até 30 dias |
| `usar ID` / `consumido ID` / `descartar ID` | Baixa de 1 porção ou do lote |
| `validade ID AAAA-MM-DD` | Corrige a data limite |

## Estrutura
| Arquivo | Responsabilidade |
|---|---|
| `regras.py` | Datas e normalização de texto, sem banco nem interface |
| `banco.py` | SQLite e operações do freezer |
| `cli.py` | Interface de terminal |
| `catalogo_seed.json` | Prazos iniciais |
| `test_freezer.py` | Testes (`python3 -m unittest`) |

## Sobre os prazos
São recomendações de qualidade para -18 °C contínuos. A base é a tabela do
[FoodSafety.gov](https://www.foodsafety.gov/food-safety-charts/cold-food-storage-charts);
itens marcados como "Estimativa" no catálogo não vieram dela.

## O que aprendi
- Separar as regras da interface facilita testar e trocar o front-end.
- Comparar "faltam até N dias" evita perder avisos quando o computador fica desligado.
- Guardar os avisos enviados no banco evita notificações repetidas.

## Próximos passos
- [ ] Confirmar ações no terminal e permitir desfazer
- [ ] Bot de notificações
- [ ] Interface web
