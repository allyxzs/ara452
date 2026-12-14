"""Leitura local de specs e código para o ARA 452 Roda.

Tudo somente leitura e com tetos: no máximo ``MAX_ARQUIVOS`` arquivos de
``MAX_BYTES`` cada, sem seguir links simbólicos de pasta, pulando
``.git``/``node_modules``/``vendor`` e afins. O código auditado nunca é
executado nem importado — a varredura é textual, linha a linha, com uma
janela curta de contexto para reconhecer tetos (``min(limit, 100)``).

Formatos de spec aceitos (JSON):
- OpenAPI 3 / Swagger 2 (``paths`` → métodos → ``parameters``);
- formato simples ``{"endpoints": [{metodo, caminho, parametros, ...}]}``;
- lista simples de endpoints no mesmo formato.

YAML de OpenAPI recebe uma leitura parcial e honesta: nomes de parâmetro
(``name: limit``) com ``maximum``/``default``/``minimum`` nas linhas
seguintes. Não é um parser YAML completo — ver limitações no README.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .core import Achado, Endpoint, Parametro, montar_relatorio

MAX_ARQUIVOS = 2000
MAX_BYTES = 1_000_000
EXT_CODIGO = {".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".go", ".rb",
              ".java", ".php", ".cs", ".sql", ".kt", ".rs"}
EXT_SPEC = {".json", ".yaml", ".yml"}
PASTAS_IGNORADAS = {".git", "node_modules", "vendor", "__pycache__",
                    "dist", "build", ".venv", "venv", "target", ".next"}


# ---------------------------------------------------------------------------
# Specs JSON
# ---------------------------------------------------------------------------

def _numero(valor) -> float | None:
    if isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    if isinstance(valor, str):
        try:
            return float(valor)
        except ValueError:
            return None
    return None


def _parametro_de_dict(bruto: dict) -> Parametro | None:
    nome = bruto.get("nome") or bruto.get("name")
    if not isinstance(nome, str) or not nome:
        return None
    schema = bruto.get("schema") if isinstance(bruto.get("schema"), dict) else {}
    return Parametro(
        nome=nome,
        padrao=_numero(bruto.get("padrao", bruto.get("default", schema.get("default")))),
        maximo=_numero(bruto.get("maximo", bruto.get("maximum", schema.get("maximum")))),
        minimo=_numero(bruto.get("minimo", bruto.get("minimum", schema.get("minimum")))),
    )


def _endpoint_simples(bruto: dict, fonte: str) -> Endpoint | None:
    caminho = bruto.get("caminho") or bruto.get("path") or bruto.get("rota")
    if not isinstance(caminho, str) or not caminho:
        return None
    parametros = []
    for p in bruto.get("parametros") or bruto.get("parameters") or []:
        if isinstance(p, dict):
            par = _parametro_de_dict(p)
            if par:
                parametros.append(par)
        elif isinstance(p, str):
            parametros.append(Parametro(p))
    ordenacao = bruto.get("ordenacao") or bruto.get("sort") or bruto.get("order_by") or []
    if isinstance(ordenacao, str):
        ordenacao = [c.strip() for c in ordenacao.split(",") if c.strip()]
    resposta = bruto.get("resposta") or bruto.get("response_fields")
    return Endpoint(
        metodo=str(bruto.get("metodo") or bruto.get("method") or "GET"),
        caminho=caminho,
        parametros=parametros,
        ordenacao=[str(c) for c in ordenacao] if isinstance(ordenacao, list) else [],
        cursor_campo=bruto.get("cursor_campo") or bruto.get("cursor_field"),
        resposta=[str(c) for c in resposta] if isinstance(resposta, list) else None,
        fonte=fonte,
    )


def _endpoints_openapi(spec: dict, fonte: str) -> list[Endpoint]:
    endpoints: list[Endpoint] = []
    paths = spec.get("paths")
    if not isinstance(paths, dict):
        return endpoints
    for caminho in sorted(paths):
        operacoes = paths[caminho]
        if not isinstance(operacoes, dict):
            continue
        comuns = operacoes.get("parameters") or []
        for metodo in sorted(operacoes):
            if metodo.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            op = operacoes[metodo] if isinstance(operacoes[metodo], dict) else {}
            parametros = []
            for bruto in list(comuns) + list(op.get("parameters") or []):
                if isinstance(bruto, dict) and bruto.get("$ref") is None:
                    if bruto.get("in") in (None, "query"):
                        par = _parametro_de_dict(bruto)
                        if par:
                            parametros.append(par)
            ordenacao: list[str] = []
            cursor_campo = None
            for bruto in op.get("parameters") or []:
                if not isinstance(bruto, dict):
                    continue
                nome = str(bruto.get("name", "")).lower()
                schema = bruto.get("schema") if isinstance(bruto.get("schema"), dict) else {}
                exemplo = schema.get("example") or schema.get("default") or bruto.get("example")
                if nome in {"sort", "order_by", "ordenacao", "order"} and isinstance(exemplo, str):
                    ordenacao = [c.strip() for c in exemplo.split(",") if c.strip()]
                if nome in {"cursor", "after", "next_cursor"}:
                    desc = str(bruto.get("description", "")).lower()
                    for campo in ("created_at", "updated_at", "timestamp", "offset", "id", "uuid", "nome"):
                        if campo in desc:
                            cursor_campo = campo
                            break
            resposta = _campos_resposta(op)
            endpoints.append(Endpoint(
                metodo=metodo.upper(), caminho=str(caminho),
                parametros=parametros, ordenacao=ordenacao,
                cursor_campo=cursor_campo, resposta=resposta, fonte=fonte))
    return endpoints


def _campos_resposta(op: dict) -> list[str] | None:
    """Campos declarados na resposta 200, se a spec os listar inline."""
    respostas = op.get("responses")
    if not isinstance(respostas, dict):
        return None
    ok = respostas.get("200") or respostas.get("201")
    if not isinstance(ok, dict):
        return None
    conteudo = ok.get("content")
    schema = None
    if isinstance(conteudo, dict):
        for tipo in conteudo.values():
            if isinstance(tipo, dict) and isinstance(tipo.get("schema"), dict):
                schema = tipo["schema"]
                break
    if schema is None and isinstance(ok.get("schema"), dict):
        schema = ok["schema"]
    if isinstance(schema, dict) and isinstance(schema.get("properties"), dict):
        return sorted(schema["properties"].keys())
    return None


def endpoints_de_json(texto: str, fonte: str) -> list[Endpoint]:
    """Interpreta JSON de spec. Levanta ValueError se não for spec conhecida."""
    dados = json.loads(texto)
    if isinstance(dados, dict) and isinstance(dados.get("paths"), dict):
        return _endpoints_openapi(dados, fonte)
    if isinstance(dados, dict) and isinstance(dados.get("endpoints"), list):
        dados = dados["endpoints"]
    if isinstance(dados, list):
        endpoints = [ep for bruto in dados if isinstance(bruto, dict)
                     for ep in [_endpoint_simples(bruto, fonte)] if ep]
        if endpoints:
            return endpoints
    raise ValueError("JSON não parece spec OpenAPI nem lista de endpoints")


# ---------------------------------------------------------------------------
# YAML parcial (só parâmetros de paginação, com janela de linhas)
# ---------------------------------------------------------------------------

_RE_NOME_YAML = re.compile(r"^\s*-?\s*name:\s*['\"]?([\w-]+)['\"]?\s*$")
_RE_CHAVE_YAML = re.compile(r"^\s*(maximum|minimum|default):\s*([\d.]+)\s*$")
_RE_CAMINHO_YAML = re.compile(r"^\s{2}(/[\w\-/{}.:]+):\s*$")


def endpoints_de_yaml(texto: str, fonte: str) -> list[Endpoint]:
    """Leitura parcial: agrupa parâmetros pelo caminho mais recente."""
    por_caminho: dict[str, list[Parametro]] = {}
    caminho_atual = "/(yaml)"
    linhas = texto.splitlines()
    for i, linha in enumerate(linhas):
        m_caminho = _RE_CAMINHO_YAML.match(linha)
        if m_caminho:
            caminho_atual = m_caminho.group(1)
            continue
        m_nome = _RE_NOME_YAML.match(linha)
        if not m_nome:
            continue
        par = Parametro(m_nome.group(1))
        for seguinte in linhas[i + 1:i + 9]:
            if _RE_NOME_YAML.match(seguinte):
                break
            m_chave = _RE_CHAVE_YAML.match(seguinte)
            if m_chave:
                valor = _numero(m_chave.group(2))
                if m_chave.group(1) == "maximum":
                    par.maximo = valor
                elif m_chave.group(1) == "minimum":
                    par.minimo = valor
                else:
                    par.padrao = valor
        por_caminho.setdefault(caminho_atual, []).append(par)
    return [Endpoint("GET", caminho, params, fonte=fonte)
            for caminho, params in sorted(por_caminho.items()) if params]


# ---------------------------------------------------------------------------
# Código-fonte (heurística textual, sem executar nada)
# ---------------------------------------------------------------------------

_RE_LEITURA = re.compile(
    r"""(?:request\.args\.get|request\.GET\.get|req\.query|request\.query|
         params\[|query\[|searchParams\.get|GetQuery|FormValue|param\()
        \s*\(?\s*['"](\w+)['"]\s*(?:,\s*(\d+))?""", re.VERBOSE)
_RE_TETO = re.compile(r"\b(?:min|Math\.min|clamp|Min|cap|teto)\s*\(")
_RE_SQL_OFFSET = re.compile(r"\bOFFSET\s+(?:\?|\d|%s|\$|:)", re.IGNORECASE)
_RE_SQL_LIMIT = re.compile(r"\bLIMIT\s+(?:\?|\d|%s|\$|:)", re.IGNORECASE)
_RE_SELECT_TUDO = re.compile(r"\bSELECT\s+\*\s+FROM\b", re.IGNORECASE)
_RE_COLECAO_TODA = re.compile(r"\.(?:find\(\s*\{\s*\}\)|find\(\s*\)|all\(\s*\)|fetchall\(\s*\))")
_RE_CURSOR = re.compile(r"cursor\w*\s*=\s*(.+)$", re.IGNORECASE)
_RE_SQL_LIMIT_ALTO = re.compile(r"\bLIMIT\s+(\d{4,})\b", re.IGNORECASE)
_RE_LITERAL = re.compile(r"\b(limit|per_page|page_size|take)\b\s*[:=]\s*(\d{3,})", re.IGNORECASE)
_NOMES_PAGINACAO = {"limit", "per_page", "page_size", "take", "offset",
                    "skip", "page", "pagina"}


def _janela(linhas: list[str], i: int, raio: int = 2) -> str:
    return "\n".join(linhas[max(0, i - raio):i + raio + 1])


def auditar_codigo(texto: str, arquivo: str) -> list[Achado]:
    """Sinais de paginação em um arquivo. Um achado por linha/regra."""
    achados: list[Achado] = []
    vistos: set[tuple[str, int]] = set()

    def add(regra: str, linha: int, evidencia: str) -> None:
        chave = (regra, linha)
        if chave not in vistos:
            vistos.add(chave)
            achados.append(Achado(regra, arquivo, evidencia,
                                  fonte=f"{arquivo}:{linha}"))

    linhas = texto.splitlines()
    for i, linha in enumerate(linhas):
        numero = i + 1
        janela = _janela(linhas, i)
        tem_teto = bool(_RE_TETO.search(janela))

        for m in _RE_LEITURA.finditer(linha):
            nome, padrao = m.group(1).lower(), m.group(2)
            if nome not in _NOMES_PAGINACAO:
                continue
            if nome in {"offset", "skip", "page", "pagina"}:
                if not tem_teto:
                    add("codigo-offset-sem-teto", numero,
                        f"{nome} lido da requisição sem teto por perto: {linha.strip()[:90]}")
            else:
                if padrao and int(padrao) > 100:
                    add("codigo-limit-alto", numero,
                        f"{nome} com padrão {padrao} lido da requisição")
                elif not tem_teto:
                    add("codigo-limit-sem-teto", numero,
                        f"{nome} lido da requisição sem min()/clamp por perto: {linha.strip()[:90]}")

        if _RE_SQL_OFFSET.search(linha) and not _RE_SQL_LIMIT.search(janela):
            add("codigo-offset-sem-teto", numero,
                f"OFFSET sem LIMIT na vizinhança: {linha.strip()[:90]}")
        if _RE_SELECT_TUDO.search(linha) and not _RE_SQL_LIMIT.search(_janela(linhas, i, 3)):
            if not re.search(r"\bWHERE\b[^)]*\bid\b", janela, re.IGNORECASE):
                add("codigo-sem-limit", numero,
                    f"SELECT * sem LIMIT na vizinhança: {linha.strip()[:90]}")
        if _RE_COLECAO_TODA.search(linha) and not _RE_SQL_LIMIT.search(janela) \
                and "limit" not in janela.lower():
            add("codigo-sem-limit", numero,
                f"coleção inteira sem limite por perto: {linha.strip()[:90]}")

        m_cursor = _RE_CURSOR.search(linha)
        if m_cursor:
            resto = m_cursor.group(1).lower()
            if ("offset" in resto and ("b64" in resto or "base64" in resto
                                       or "encode" in resto)):
                add("codigo-cursor-instavel", numero,
                    "cursor é offset codificado em base64")
            elif any(c in resto for c in ("created_at", "updated_at", "timestamp")) \
                    and "id" not in resto:
                add("codigo-cursor-instavel", numero,
                    f"cursor só de timestamp, sem id: {linha.strip()[:90]}")

        m_sql = _RE_SQL_LIMIT_ALTO.search(linha)
        if m_sql and int(m_sql.group(1)) > 1000:
            add("codigo-limit-alto", numero,
                f"LIMIT {m_sql.group(1)} literal no SQL")
        for m in _RE_LITERAL.finditer(linha):
            if int(m.group(2)) > 1000:
                add("codigo-limit-alto", numero,
                    f"{m.group(1)} = {m.group(2)} literal no código")
    return achados


# ---------------------------------------------------------------------------
# Varredura de arquivo/pasta
# ---------------------------------------------------------------------------

def _arquivos_de(raiz: Path) -> list[Path]:
    if raiz.is_file():
        return [raiz]
    encontrados: list[Path] = []
    pilha = [raiz]
    while pilha and len(encontrados) < MAX_ARQUIVOS:
        atual = pilha.pop()
        try:
            filhos = sorted(atual.iterdir(), key=lambda p: p.name)
        except OSError:
            continue
        for filho in filhos:
            if len(encontrados) >= MAX_ARQUIVOS:
                break
            if filho.is_symlink():
                continue
            if filho.is_dir():
                if filho.name not in PASTAS_IGNORADAS and not filho.name.startswith("."):
                    pilha.append(filho)
            elif filho.suffix.lower() in EXT_CODIGO | EXT_SPEC:
                encontrados.append(filho)
    return sorted(encontrados)


def escanear(caminho: str | Path) -> dict:
    """Audita um arquivo ou pasta local. Somente leitura, com tetos."""
    raiz = Path(caminho).expanduser()
    if not raiz.exists():
        raise FileNotFoundError(f"caminho não existe: {caminho}")
    endpoints: list[Endpoint] = []
    achados_codigo: list[Achado] = []
    arquivos = linhas = 0
    for arquivo in _arquivos_de(raiz):
        try:
            if arquivo.stat().st_size > MAX_BYTES:
                continue
            texto = arquivo.read_text(encoding="utf-8", errors="strict")
        except (OSError, UnicodeDecodeError):
            continue
        arquivos += 1
        linhas += texto.count("\n") + (1 if texto else 0)
        nome = arquivo.name if raiz.is_file() else str(arquivo.relative_to(raiz))
        sufixo = arquivo.suffix.lower()
        if sufixo == ".json":
            try:
                endpoints.extend(endpoints_de_json(texto, nome))
                continue
            except (ValueError, json.JSONDecodeError):
                continue  # JSON que não é spec: não é problema da roda
        elif sufixo in {".yaml", ".yml"}:
            eps = endpoints_de_yaml(texto, nome)
            if eps:
                endpoints.extend(eps)
                continue
        achados_codigo.extend(auditar_codigo(texto, nome))
    return montar_relatorio(endpoints, achados_codigo, arquivos=arquivos,
                            linhas=linhas, origem=f"scan:{caminho}")


def auditar_texto(texto: str, nome: str = "colado") -> dict:
    """Audita texto colado na web/CLI: spec JSON se parecer, senão código."""
    limpo = texto.strip()
    if not limpo:
        raise ValueError("texto vazio: cole uma spec JSON ou um trecho de código")
    if limpo.startswith(("{", "[")):
        endpoints = endpoints_de_json(limpo, nome)
        return montar_relatorio(endpoints, [], arquivos=1,
                                linhas=limpo.count("\n") + 1, origem="texto")
    achados = auditar_codigo(texto, nome)
    return montar_relatorio([], achados, arquivos=1,
                            linhas=texto.count("\n") + 1, origem="texto")
