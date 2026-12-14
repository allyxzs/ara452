"""Handlers de exemplo, de propósito com problemas clássicos de paginação.

A Roda nunca executa este arquivo: ele existe para o `scan exemplo`
mostrar os sinais que a varredura textual reconhece.
"""


def listar_clientes(request, db):
    # limit e offset vêm da requisição sem nenhum teto.
    limit = int(request.args.get("limit", 50))
    offset = int(request.args.get("offset", 0))
    return db.execute(
        "SELECT id, nome FROM clientes ORDER BY nome LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()


def listar_produtos(db):
    # Coleção inteira, sem limite: cresce junto com a tabela.
    return db.execute("SELECT * FROM produtos").fetchall()


def listar_eventos(request, db):
    # Cursor só de timestamp: eventos no mesmo instante empatam.
    cursor = request.args.get("cursor")
    proximo_cursor = eventos[-1].created_at if (eventos := []) else cursor
    return db.execute(
        "SELECT id, created_at FROM eventos WHERE created_at > ? LIMIT 5000",
        (cursor,),
    ).fetchall()


def listar_notas(request, db):
    # Do jeito certo: teto com min(), cursor por id, ordenação única.
    limit = min(int(request.args.get("limit", 25)), 100)
    cursor = request.args.get("cursor")
    return db.execute(
        "SELECT id, titulo FROM notas WHERE id > ? ORDER BY id LIMIT ?",
        (cursor or 0, limit),
    ).fetchall()
