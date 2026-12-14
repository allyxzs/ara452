"""Núcleo do ARA 452 Roda.

Audita paginação, cursores e limites de API a partir de descrições de
endpoints (specs locais) e de sinais encontrados em código-fonte local.
Nada aqui executa o código auditado, abre rede ou lê disco: são regras
determinísticas sobre estruturas já lidas por ``scan.py``.

Metáfora da casa: cada endpoint (ou arquivo) é uma *cabine* da roda-gigante.
Uma cabine bem paginada gira lisa; uma sem teto de ``limit`` range, e uma
sem limite nenhum pode travar a roda inteira devolvendo a coleção toda.
A nota final é a média das cabines, para o problema ficar proporcional:
uma cabine ruim numa roda grande pesa menos do que a mesma cabine sozinha.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Constantes das regras (documentadas no README; os testes prendem os valores)
# ---------------------------------------------------------------------------

#: Acima disto, o padrão de ``limit`` já é considerado alto (média).
LIMITE_PADRAO_ALTO = 100
#: Acima disto, o teto (``maximum``) é considerado alto demais (média).
LIMITE_TETO_ALTO = 1000
#: Universo de referência para estimar quantas páginas uma cabine rende.
REGISTROS_REFERENCIA = 10_000
#: Desconto por severidade na nota de cada cabine (piso zero).
DESCONTO = {"alta": 25, "media": 12, "baixa": 5}

NOMES_LIMIT = {"limit", "per_page", "page_size", "pagesize", "take", "count", "size", "limite", "tamanho"}
NOMES_OFFSET = {"offset", "skip", "deslocamento"}
NOMES_PAGINA = {"page", "pagina", "página", "page_number", "pagenumber"}
NOMES_CURSOR = {"cursor", "after", "before", "next_cursor", "cursor_after", "starting_after", "ending_before"}
#: Campos que NÃO identificam uma linha sozinhos: empatam, e cursor neles
#: pula ou repete registros quando duas linhas compartilham o valor.
CAMPOS_INSTAVEIS = {
    "created_at", "updated_at", "timestamp", "data", "date", "nome", "name",
    "titulo", "title", "preco", "price", "valor", "amount", "status",
}
#: Campos que desempatam uma ordenação (chave única).
CAMPOS_UNICOS = {"id", "uuid", "codigo", "code", "pk", "sequencial", "seq"}
#: Sinais de que a resposta avisa onde a coleção termina.
SINAIS_FIM = {
    "next", "next_cursor", "has_more", "hasmore", "total", "total_count",
    "count_total", "links", "next_page", "proxima", "total_paginas",
}

REGRAS = {
    "falta-limit": ("alta", "Coleção sem limite de página",
                    "Declare limit/per_page com padrão e teto; sem ele a resposta cresce com a tabela."),
    "limit-sem-teto": ("media", "limit sem teto (maximum)",
                       "Declare maximum (ex.: 100) e rejeite ou corte valores acima dele."),
    "limit-teto-alto": ("media", "Teto de limit alto demais",
                        "Um teto acima de 1000 vira varredura disfarçada; baixe para 100–200."),
    "limit-padrao-alto": ("media", "Padrão de limit alto",
                          "Padrão acima de 100 encarece toda chamada distraída; use 20–50."),
    "limit-minimo-invalido": ("baixa", "minimum de limit menor que 1",
                              "minimum 0 ou negativo aceita página vazia/erro; declare minimum: 1."),
    "offset-sem-teto": ("alta", "offset sem teto",
                        "Offset profundo varre e descarta linhas; limite o offset ou migre para cursor."),
    "pagina-sem-teto": ("media", "page sem teto",
                         "Página profunda é offset disfarçado; declare maximum ou migre para cursor."),
    "cursor-instavel": ("alta", "Cursor instável",
                        "Cursor em campo que empata (ou em offset) pula/repete linhas; use (campo, id) opaco."),
    "ordenacao-nao-unica": ("media", "Ordenação sem desempate único",
                            "Ordenar por campo que empata embaralha as páginas; acrescente o id ao fim."),
    "sem-ordenacao": ("media", "Paginação sem ordenação declarada",
                      "Sem ORDER BY fixo o banco devolve em qualquer ordem entre páginas."),
    "sem-sinal-de-fim": ("baixa", "Resposta sem sinal de fim",
                         "Inclua next_cursor/has_more/total para o cliente saber quando parar."),
    "codigo-limit-sem-teto": ("media", "limit lido da requisição sem teto no código",
                              "Corte com min(limit, 100) (ou clamp equivalente) antes de consultar."),
    "codigo-offset-sem-teto": ("alta", "offset/page sem teto no código (ou OFFSET sem LIMIT)",
                               "Limite a profundidade ou troque offset profundo por cursor."),
    "codigo-sem-limit": ("alta", "Consulta de coleção sem LIMIT no código",
                         "Acrescente LIMIT com teto; coleção sem limite cresce com a tabela."),
    "codigo-cursor-instavel": ("alta", "Cursor instável no código",
                               "Cursor só de timestamp/nome (ou offset codificado) pula/repete linhas."),
    "codigo-limit-alto": ("media", "limit literal alto no código",
                          "Literal acima de 1000 (ou padrão acima de 100) encarece cada chamada."),
}


@dataclass
class Parametro:
    nome: str
    padrao: float | None = None
    maximo: float | None = None
    minimo: float | None = None


@dataclass
class Endpoint:
    metodo: str
    caminho: str
    parametros: list[Parametro] = field(default_factory=list)
    ordenacao: list[str] = field(default_factory=list)
    cursor_campo: str | None = None
    resposta: list[str] | None = None  # None = desconhecida (não julga)
    fonte: str = ""

    @property
    def rotulo(self) -> str:
        return f"{self.metodo.upper()} {self.caminho}"

    def parametro(self, nomes: set[str]) -> Parametro | None:
        for p in self.parametros:
            if p.nome.lower() in nomes:
                return p
        return None

    @property
    def eh_colecao(self) -> bool:
        """GET cujo caminho não termina em identificador de um item só."""
        if self.metodo.upper() != "GET":
            return False
        ultimo = self.caminho.rstrip("/").rsplit("/", 1)[-1]
        return not (ultimo.startswith("{") or ultimo.startswith(":") or ultimo.isdigit())


@dataclass
class Achado:
    regra: str
    cabine: str  # rótulo do endpoint ou arquivo
    evidencia: str
    fonte: str = ""

    @property
    def severidade(self) -> str:
        return REGRAS[self.regra][0]

    @property
    def titulo(self) -> str:
        return REGRAS[self.regra][1]

    @property
    def recomendacao(self) -> str:
        return REGRAS[self.regra][2]

    def para_dict(self) -> dict:
        return {
            "regra": self.regra,
            "severidade": self.severidade,
            "titulo": self.titulo,
            "cabine": self.cabine,
            "evidencia": self.evidencia,
            "recomendacao": self.recomendacao,
            "fonte": self.fonte,
        }


def _limpo(campo: str) -> str:
    return campo.strip().lstrip("-+").lower()


def auditar_endpoint(ep: Endpoint) -> list[Achado]:
    """Aplica as regras de spec a um endpoint. Ordem estável das regras."""
    achados: list[Achado] = []

    def add(regra: str, evidencia: str) -> None:
        achados.append(Achado(regra, ep.rotulo, evidencia, ep.fonte))

    limit = ep.parametro(NOMES_LIMIT)
    offset = ep.parametro(NOMES_OFFSET)
    pagina = ep.parametro(NOMES_PAGINA)
    cursor = ep.parametro(NOMES_CURSOR)
    paginado = any((limit, offset, pagina, cursor))

    if ep.eh_colecao and limit is None:
        add("falta-limit",
            f"{ep.rotulo} não declara limit/per_page/page_size"
            + (" (há cursor, mas sem tamanho de página)" if cursor else ""))
    if limit is not None:
        if limit.maximo is None:
            add("limit-sem-teto", f"{limit.nome} sem maximum declarado")
        elif limit.maximo > LIMITE_TETO_ALTO:
            add("limit-teto-alto",
                f"{limit.nome} aceita até {_fmt(limit.maximo)} por página")
        if limit.padrao is not None and limit.padrao > LIMITE_PADRAO_ALTO:
            add("limit-padrao-alto",
                f"{limit.nome} tem padrão {_fmt(limit.padrao)}")
        if limit.minimo is not None and limit.minimo < 1:
            add("limit-minimo-invalido",
                f"{limit.nome} declara minimum {_fmt(limit.minimo)}")
    if offset is not None and offset.maximo is None:
        add("offset-sem-teto", f"{offset.nome} sem maximum declarado")
    if pagina is not None and pagina.maximo is None:
        add("pagina-sem-teto", f"{pagina.nome} sem maximum declarado")

    ordenacao = [_limpo(c) for c in ep.ordenacao]
    cursor_instavel = False
    campo_cursor = _limpo(ep.cursor_campo) if ep.cursor_campo else None
    if campo_cursor:
        if campo_cursor in NOMES_OFFSET or campo_cursor == "offset":
            cursor_instavel = True
            add("cursor-instavel", "cursor é um offset disfarçado")
        elif campo_cursor in CAMPOS_INSTAVEIS and not (set(ordenacao) & CAMPOS_UNICOS):
            cursor_instavel = True
            add("cursor-instavel",
                f"cursor em '{campo_cursor}' sem desempate por id na ordenação")
    if paginado and not ordenacao and not campo_cursor:
        add("sem-ordenacao", "paginação declarada sem ordenação (sort/order_by)")
    elif ordenacao and not (set(ordenacao) & CAMPOS_UNICOS) and not cursor_instavel:
        # Cursor estável em id já ordena de forma única; não cobra de novo.
        if not (campo_cursor in CAMPOS_UNICOS):
            add("ordenacao-nao-unica",
                "ordenação por " + ", ".join(ordenacao) + " sem campo único ao fim")
    if ep.resposta is not None and ep.eh_colecao:
        if not ({_limpo(c) for c in ep.resposta} & SINAIS_FIM):
            add("sem-sinal-de-fim",
                "resposta declara " + (", ".join(ep.resposta) or "nenhum campo")
                + ", sem next/has_more/total")
    return achados


def _fmt(valor: float) -> str:
    return str(int(valor)) if float(valor).is_integer() else str(valor)


def paginas_estimadas(ep: Endpoint, registros: int = REGISTROS_REFERENCIA) -> int:
    """Páginas para atravessar ``registros`` no tamanho padrão da cabine.

    Sem limit declarado, a coleção inteira vem numa página só: 1 — que é
    exatamente o risco que a regra ``falta-limit`` aponta.
    """
    limit = ep.parametro(NOMES_LIMIT)
    tamanho = limit.padrao if limit and limit.padrao else None
    if not tamanho or tamanho <= 0:
        return 1
    return math.ceil(registros / tamanho)


def nota_cabine(achados: list[Achado]) -> float:
    desconto = sum(DESCONTO[a.severidade] for a in achados)
    return float(max(0, 100 - desconto))


def conceito(nota: float) -> str:
    if nota >= 85:
        return "Gira liso"
    if nota >= 65:
        return "Gira, mas range"
    if nota >= 40:
        return "Precisa de manutenção"
    return "Roda travada"


def montar_relatorio(endpoints: list[Endpoint], achados_codigo: list[Achado],
                     arquivos: int = 0, linhas: int = 0,
                     origem: str = "spec") -> dict:
    """Junta cabines de spec e de código num relatório serializável."""
    cabines: list[dict] = []
    todos: list[Achado] = []
    for ep in endpoints:
        achados = auditar_endpoint(ep)
        todos.extend(achados)
        cabines.append({
            "rotulo": ep.rotulo,
            "tipo": "endpoint",
            "fonte": ep.fonte,
            "nota": nota_cabine(achados),
            "paginas_para_10k": paginas_estimadas(ep),
            "achados": len(achados),
            "pior": _pior(achados),
        })
    # Arquivos de código viram cabines próprias, agrupando por arquivo.
    por_arquivo: dict[str, list[Achado]] = {}
    for a in achados_codigo:
        por_arquivo.setdefault(a.cabine, []).append(a)
    for arquivo in sorted(por_arquivo):
        achados = por_arquivo[arquivo]
        todos.extend(achados)
        cabines.append({
            "rotulo": arquivo,
            "tipo": "arquivo",
            "fonte": arquivo,
            "nota": nota_cabine(achados),
            "paginas_para_10k": None,
            "achados": len(achados),
            "pior": _pior(achados),
        })

    if cabines:
        nota = round(sum(c["nota"] for c in cabines) / len(cabines), 1)
    else:
        nota = 100.0
    por_severidade = {s: sum(1 for a in todos if a.severidade == s)
                      for s in ("alta", "media", "baixa")}
    por_regra: dict[str, int] = {}
    for a in todos:
        por_regra[a.regra] = por_regra.get(a.regra, 0) + 1
    ordem = {"alta": 0, "media": 1, "baixa": 2}
    todos_ordenados = sorted(todos, key=lambda a: (ordem[a.severidade], a.cabine, a.regra))
    return {
        "origem": origem,
        "nota": nota,
        "conceito": conceito(nota),
        "cabines": cabines,
        "total_cabines": len(cabines),
        "total_achados": len(todos),
        "por_severidade": por_severidade,
        "por_regra": dict(sorted(por_regra.items())),
        "arquivos_analisados": arquivos,
        "linhas_analisadas": linhas,
        "achados": [a.para_dict() for a in todos_ordenados],
    }


def _pior(achados: list[Achado]) -> str | None:
    for sev in ("alta", "media", "baixa"):
        if any(a.severidade == sev for a in achados):
            return sev
    return None


# ---------------------------------------------------------------------------
# Exemplo determinístico (valores-âncora presos pelos testes e pelo README)
# ---------------------------------------------------------------------------

def endpoints_demo() -> list[Endpoint]:
    """Seis cabines sintéticas: uma exemplar e cinco com problemas clássicos.

    Âncoras: 6 cabines · 12 achados (4 alta, 7 média, 1 baixa) ·
    nota 68,5 — “Gira, mas range” · páginas p/ 10 mil: 500/200/1/20/500/10.
    """
    return [
        Endpoint("GET", "/pedidos",
                 [Parametro("limit", padrao=20, minimo=1, maximo=100),
                  Parametro("cursor")],
                 ordenacao=["id"], cursor_campo="id",
                 resposta=["dados", "next_cursor"], fonte="demo"),
        Endpoint("GET", "/clientes",
                 [Parametro("offset", minimo=0),
                  Parametro("limit", padrao=50, minimo=1)],
                 ordenacao=["nome"], fonte="demo"),
        Endpoint("GET", "/produtos", [], fonte="demo"),
        Endpoint("GET", "/eventos",
                 [Parametro("limit", padrao=500, minimo=1, maximo=5000),
                  Parametro("cursor")],
                 ordenacao=["created_at"], cursor_campo="created_at",
                 fonte="demo"),
        Endpoint("GET", "/faturas",
                 [Parametro("page", minimo=1),
                  Parametro("per_page", padrao=20, minimo=1, maximo=100)],
                 ordenacao=["-created_at", "id"],
                 resposta=["dados", "total"], fonte="demo"),
        Endpoint("GET", "/relatorios",
                 [Parametro("limit", padrao=1000, minimo=0),
                  Parametro("offset", minimo=0)],
                 ordenacao=["id"], fonte="demo"),
    ]


def relatorio_demo() -> dict:
    return montar_relatorio(endpoints_demo(), [], origem="demo")


# ---------------------------------------------------------------------------
# Simulador de volta (usado pela bilheteria na web e testável sem navegador)
# ---------------------------------------------------------------------------

def simular(total: int, tamanho: int, pagina: int) -> dict:
    """Compara o custo de chegar à página N via offset e via cursor.

    Offset varre e descarta ``offset`` linhas antes de devolver a página;
    cursor salta direto pelo índice e lê só a página. Números inteiros,
    sem arredondamento escondido.
    """
    if total < 0 or tamanho < 1 or pagina < 1:
        raise ValueError("total >= 0, tamanho >= 1 e pagina >= 1")
    paginas = math.ceil(total / tamanho) if total else 0
    offset = (pagina - 1) * tamanho
    na_pagina = max(0, min(tamanho, total - offset))
    return {
        "total": total,
        "tamanho": tamanho,
        "pagina": pagina,
        "paginas": paginas,
        "offset": offset,
        "registros_na_pagina": na_pagina,
        "linhas_lidas_offset": offset + na_pagina,
        "linhas_lidas_cursor": na_pagina,
    }


# ---------------------------------------------------------------------------
# Gráfico SVG gerado pelo código (byte a byte determinístico)
# ---------------------------------------------------------------------------

def grafico_svg(relatorio: dict | None = None) -> str:
    """Barras da nota de cada cabine da demo, com a roda ao fundo."""
    rel = relatorio or relatorio_demo()
    cores = {None: "#3e7d5b", "baixa": "#c9a227", "media": "#d97b2f", "alta": "#b3402e"}
    linhas = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="460" viewBox="0 0 820 460">',
        '<rect width="820" height="460" fill="#1b2440"/>',
        '<circle cx="688" cy="118" r="86" fill="none" stroke="#e8dcc0" stroke-width="5"/>',
        '<circle cx="688" cy="118" r="10" fill="#c9a227"/>',
    ]
    for i in range(8):
        ang = math.radians(i * 45)
        x = 688 + 86 * math.cos(ang)
        y = 118 + 86 * math.sin(ang)
        linhas.append(f'<line x1="688" y1="118" x2="{x:.1f}" y2="{y:.1f}" stroke="#8fa0c4" stroke-width="2"/>')
        linhas.append(f'<rect x="{x - 11:.1f}" y="{y - 2:.1f}" width="22" height="18" rx="4" fill="#b3402e"/>')
    linhas += [
        '<text x="48" y="58" font-family="Georgia, serif" font-size="30" fill="#f4ead2">ARA 452 · Roda</text>',
        '<text x="48" y="86" font-family="Georgia, serif" font-size="16" font-style="italic" fill="#c9bfa5">'
        'Gira sem perder ninguém — nota de cada cabine da demo</text>',
    ]
    y = 128
    for cabine in rel["cabines"]:
        largura = int(cabine["nota"] * 4.2)
        cor = cores[cabine["pior"]]
        nota = f'{cabine["nota"]:.0f}'.replace(".", ",")
        linhas.append(
            f'<text x="48" y="{y + 16}" font-family="monospace" font-size="15" fill="#f4ead2">{cabine["rotulo"]}</text>')
        linhas.append(f'<rect x="48" y="{y + 24}" width="420" height="14" rx="7" fill="#2c3757"/>')
        linhas.append(f'<rect x="48" y="{y + 24}" width="{largura}" height="14" rx="7" fill="{cor}"/>')
        linhas.append(
            f'<text x="480" y="{y + 37}" font-family="monospace" font-size="15" fill="#f4ead2">{nota}</text>')
        y += 52
    nota_txt = f'{rel["nota"]:.1f}'.replace(".", ",")
    linhas.append(
        f'<text x="48" y="{y + 8}" font-family="Georgia, serif" font-size="17" fill="#e8dcc0">'
        f'Nota da roda: {nota_txt}/100 — {rel["conceito"]} · {rel["total_achados"]} achados em '
        f'{rel["total_cabines"]} cabines</text>')
    linhas.append("</svg>")
    return "\n".join(linhas) + "\n"
