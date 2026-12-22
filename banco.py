"""Persistência em SQLite e operações do freezer."""
import json, sqlite3
from datetime import date
from difflib import SequenceMatcher, get_close_matches
from pathlib import Path
import regras

PASTA = Path(__file__).parent
ESQUEMA = """
CREATE TABLE IF NOT EXISTS alimentos_catalogo(
  id INTEGER PRIMARY KEY, nome_canonico TEXT NOT NULL, chave TEXT NOT NULL UNIQUE,
  apelidos TEXT NOT NULL DEFAULT '[]', categoria TEXT NOT NULL,
  dias_validade_padrao INTEGER NOT NULL CHECK(dias_validade_padrao > 0),
  observacao TEXT, origem TEXT NOT NULL CHECK(origem IN ('seed','usuario')));
CREATE TABLE IF NOT EXISTS itens_freezer(
  id INTEGER PRIMARY KEY, catalogo_id INTEGER REFERENCES alimentos_catalogo(id),
  nome_exibido TEXT NOT NULL, categoria TEXT NOT NULL,
  data_congelamento TEXT NOT NULL, data_limite TEXT NOT NULL,
  quantidade INTEGER NOT NULL CHECK(quantidade >= 0), unidade TEXT NOT NULL DEFAULT 'porção',
  localizacao TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'ativo' CHECK(status IN ('ativo','consumido','descartado')),
  criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS alertas_enviados(
  id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES itens_freezer(id),
  marco_dias INTEGER NOT NULL, data_envio TEXT NOT NULL, canal TEXT NOT NULL,
  UNIQUE(item_id, marco_dias, canal));
"""


def conectar(caminho=PASTA / "freezer.db"):
    con = sqlite3.connect(caminho)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(ESQUEMA)
    seed = json.loads((PASTA / "catalogo_seed.json").read_text(encoding="utf-8"))
    for nome, categoria, dias, apelidos, obs in seed:
        salvar_catalogo(con, nome, categoria, dias, apelidos, obs, "seed")
    return con


def salvar_catalogo(con, nome, categoria, dias, apelidos=(), obs="", origem="usuario"):
    with con:
        con.execute(
            "INSERT OR IGNORE INTO alimentos_catalogo(nome_canonico,chave,apelidos,categoria,"
            "dias_validade_padrao,observacao,origem) VALUES(?,?,?,?,?,?,?)",
            (nome, regras.normalizar(nome), json.dumps([regras.normalizar(a) for a in apelidos]),
             regras.normalizar(categoria), dias, obs, origem))


def achar_catalogo(con, nome):
    """Só nome ou apelido exato: chutar um prazo seria pior que perguntar."""
    chave = regras.normalizar(nome)
    for r in con.execute("SELECT * FROM alimentos_catalogo"):
        if chave == r["chave"] or chave in json.loads(r["apelidos"]):
            return r


def parecidos(con, nome):
    chaves = [r["chave"] for r in con.execute("SELECT chave FROM alimentos_catalogo")]
    return get_close_matches(regras.normalizar(nome), chaves, n=3, cutoff=0.5)


def adicionar(con, nome, categoria, congelamento: date, limite: date,
              quantidade=1, local="", catalogo_id=None):
    if limite < congelamento:
        raise ValueError("A data limite é anterior ao congelamento.")
    with con:
        return con.execute(
            "INSERT INTO itens_freezer(catalogo_id,nome_exibido,categoria,data_congelamento,"
            "data_limite,quantidade,localizacao) VALUES(?,?,?,?,?,?,?)",
            (catalogo_id, nome, regras.normalizar(categoria), congelamento.isoformat(),
             limite.isoformat(), quantidade, local)).lastrowid


def listar(con, categoria=None, busca=None, fifo=False):
    ordem = "categoria, data_congelamento" if fifo else "data_limite"
    itens = con.execute(f"SELECT * FROM itens_freezer WHERE status='ativo' ORDER BY {ordem}").fetchall()
    if categoria:
        itens = [i for i in itens if i["categoria"] == regras.normalizar(categoria)]
    if busca:
        termos = regras.normalizar(busca).split()
        def bate(item):
            palavras = regras.normalizar(item["nome_exibido"]).split()
            return all(any(t in p or SequenceMatcher(None, t, p).ratio() > 0.75
                           for p in palavras) for t in termos)
        itens = [i for i in itens if bate(i)]
    return itens


def _alterar(con, sql, params):
    with con:
        if con.execute(sql, params).rowcount == 0:
            raise ValueError("Item ativo não encontrado.")


def usar(con, item_id):
    _alterar(con, "UPDATE itens_freezer SET quantidade=quantidade-1, status=CASE WHEN quantidade<=1 "
             "THEN 'consumido' ELSE 'ativo' END WHERE id=? AND status='ativo'", (item_id,))


def encerrar(con, item_id, status):
    _alterar(con, "UPDATE itens_freezer SET status=? WHERE id=? AND status='ativo'", (status, item_id))


def editar_validade(con, item_id, limite: date):
    _alterar(con, "UPDATE itens_freezer SET data_limite=? WHERE id=? AND status='ativo'",
             (limite.isoformat(), item_id))
    with con:  # prazo novo, avisos recomeçam
        con.execute("DELETE FROM alertas_enviados WHERE item_id=?", (item_id,))


def alertas_pendentes(con, ref: date, canal="terminal"):
    pendentes = []
    for item in listar(con):
        restantes = regras.dias_restantes(date.fromisoformat(item["data_limite"]), ref)
        marco = regras.marco_atual(restantes)
        if marco is not None and not con.execute(
                "SELECT 1 FROM alertas_enviados WHERE item_id=? AND marco_dias=? AND canal=?",
                (item["id"], marco, canal)).fetchone():
            pendentes.append((item, marco, restantes))
    return pendentes


def registrar_alerta(con, item_id, marco, ref: date, canal="terminal"):
    """Chame só depois que o envio der certo."""
    with con:
        con.execute("INSERT OR IGNORE INTO alertas_enviados(item_id,marco_dias,data_envio,canal) "
                    "VALUES(?,?,?,?)", (item_id, marco, ref.isoformat(), canal))
