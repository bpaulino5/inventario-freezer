"""Interface de terminal. Toda a lógica fica em banco.py e regras.py."""
import argparse
from datetime import date
import banco, regras


def descrever(dias):
    if dias < 0:
        return f"VENCIDO há {-dias} dia(s)"
    return "vence HOJE" if dias == 0 else f"faltam {dias} dia(s)"


def mostrar(itens):
    grupos = {}
    for i in itens:  # lotes iguais viram uma linha só
        k = (i["nome_exibido"], i["categoria"], i["data_congelamento"], i["data_limite"], i["localizacao"])
        grupos.setdefault(k, []).append(i)
    for (nome, cat, cong, lim, local), g in grupos.items():
        ids = ",".join(str(i["id"]) for i in g)
        total = sum(i["quantidade"] for i in g)
        dias = regras.dias_restantes(date.fromisoformat(lim), regras.hoje())
        print(f"[{ids}] {total}x {nome} ({cat}) | congelado {cong} | {descrever(dias)} | {local}")
    if not grupos:
        print("Nada encontrado.")


def adicionar(con, a):
    cong = date.fromisoformat(a.data) if a.data else regras.hoje()
    if cong > regras.hoje() or a.qtd < 1:
        raise ValueError("Data no futuro ou quantidade menor que 1.")
    cat = banco.achar_catalogo(con, a.nome)
    if cat:
        categoria, limite = cat["categoria"], regras.data_limite(cong, cat["dias_validade_padrao"])
    else:
        print("Não está no banco de dados.", "Parecidos:", ", ".join(banco.parecidos(con, a.nome)) or "nenhum")
        categoria = input("Categoria (carnes, peixes, massas, grãos, molhos...): ").strip() or "outros"
        limite = date.fromisoformat(input("Data limite (AAAA-MM-DD): ").strip())
        if limite <= cong:
            raise ValueError("A data limite precisa ser depois do congelamento.")
        if input("Salvar no seu catálogo? (s/n): ").lower() == "s":
            banco.salvar_catalogo(con, a.nome, categoria, (limite - cong).days)
    item = banco.adicionar(con, a.nome, categoria, cong, limite, a.qtd, a.local,
                           cat["id"] if cat else None)
    print(f"Item {item} salvo. Consumir até {limite}.")


def main():
    p = argparse.ArgumentParser(description="Inventário do freezer")
    s = p.add_subparsers(dest="cmd", required=True)
    n = s.add_parser("add"); n.add_argument("nome"); n.add_argument("--data")
    n.add_argument("--qtd", type=int, default=1); n.add_argument("--local", default="")
    l = s.add_parser("listar"); l.add_argument("--categoria"); l.add_argument("--busca")
    l.add_argument("--fifo", action="store_true")
    s.add_parser("alertas"); s.add_parser("planejar")
    for nome in ("usar", "consumido", "descartar"):
        s.add_parser(nome).add_argument("id", type=int)
    v = s.add_parser("validade"); v.add_argument("id", type=int); v.add_argument("data", type=date.fromisoformat)
    a = p.parse_args()
    con, ref = banco.conectar(), regras.hoje()
    try:
        if a.cmd == "add": adicionar(con, a)
        elif a.cmd == "listar": mostrar(banco.listar(con, a.categoria, a.busca, a.fifo))
        elif a.cmd == "planejar":
            print("Use nas próximas refeições:")
            mostrar([i for i in banco.listar(con)
                     if 0 <= regras.dias_restantes(date.fromisoformat(i["data_limite"]), ref) <= 30])
        elif a.cmd == "alertas":
            for item, marco, dias in banco.alertas_pendentes(con, ref):
                print(f"AVISO: [{item['id']}] {item['nome_exibido']}: {descrever(dias)}")
                banco.registrar_alerta(con, item["id"], marco, ref)
        elif a.cmd == "usar": banco.usar(con, a.id)
        elif a.cmd == "consumido": banco.encerrar(con, a.id, "consumido")
        elif a.cmd == "descartar": banco.encerrar(con, a.id, "descartado")
        elif a.cmd == "validade": banco.editar_validade(con, a.id, a.data)
    except ValueError as erro:
        raise SystemExit(f"Erro: {erro}")


if __name__ == "__main__":
    main()
