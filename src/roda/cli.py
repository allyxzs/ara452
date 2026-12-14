"""CLI do ARA 452 Roda: demo / scan / serve / grafico / help.

Tudo local: ``scan`` lê o arquivo ou pasta indicados (somente leitura),
``serve`` escuta só em 127.0.0.1:4520 e nenhum comando abre rede,
executa o código auditado ou escreve fora do caminho pedido.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import __version__
from .core import grafico_svg, relatorio_demo
from .scan import escanear
from .server import PORTA_PADRAO, servir

AJUDA = """ARA 452 · Roda — auditor local de paginação, cursores e limites de API
Gira sem perder ninguém.

Uso:
  ./bin/ara452 demo [--json]            demonstração determinística (6 cabines)
  ./bin/ara452 scan <arquivo|pasta> [--json]
                                        audita spec JSON/YAML e código locais
  ./bin/ara452 serve [--porta N]        interface web em 127.0.0.1 (padrão 4520)
  ./bin/ara452 grafico [saida.svg]      gráfico SVG da demo (padrão assets/grafico.svg)
  ./bin/ara452 help                     esta ajuda

Exemplos:
  ./bin/ara452 scan exemplo
  ./bin/ara452 scan ~/meu-projeto/openapi.json --json
  ./bin/ara452 serve --porta 4520

Privacidade: 100% local. O código auditado nunca é executado e nada
sai desta máquina.
"""


def _fmt_nota(nota: float) -> str:
    return f"{nota:.1f}".replace(".", ",")


def imprimir_relatorio(rel: dict) -> None:
    print(f"ARA 452 · Roda — {rel['origem']}")
    print(f"Nota da roda: {_fmt_nota(rel['nota'])}/100 — {rel['conceito']}")
    sev = rel["por_severidade"]
    print(f"Cabines: {rel['total_cabines']} · Achados: {rel['total_achados']} "
          f"({sev['alta']} alta, {sev['media']} média, {sev['baixa']} baixa)")
    if rel["arquivos_analisados"]:
        print(f"Arquivos analisados: {rel['arquivos_analisados']} · "
              f"Linhas: {rel['linhas_analisadas']}")
    print()
    print("Cabines:")
    for cab in rel["cabines"]:
        paginas = cab["paginas_para_10k"]
        extra = f" · {paginas} páginas p/ 10 mil registros" if paginas else ""
        print(f"  {_fmt_nota(cab['nota']):>5}  {cab['rotulo']}"
              f"  ({cab['achados']} achados{extra})")
    if rel["achados"]:
        print()
        print("Achados (alta → baixa):")
        for a in rel["achados"]:
            fonte = f" [{a['fonte']}]" if a["fonte"] and a["fonte"] != a["cabine"] else ""
            print(f"  [{a['severidade']}] {a['cabine']} — {a['titulo']}{fonte}")
            print(f"         {a['evidencia']}")
            print(f"         → {a['recomendacao']}")
    else:
        print("\nNenhum achado: esta roda gira lisa.")


def _emitir(rel: dict, como_json: bool) -> int:
    if como_json:
        print(json.dumps(rel, ensure_ascii=False, indent=2))
    else:
        imprimir_relatorio(rel)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"help", "--help", "-h"}:
        print(AJUDA)
        return 0
    comando, resto = args[0], args[1:]
    como_json = "--json" in resto
    resto = [a for a in resto if a != "--json"]

    if comando in {"--version", "version"}:
        print(f"ara452-roda {__version__}")
        return 0
    if comando == "demo":
        if resto:
            print(f"demo não aceita argumentos: {' '.join(resto)}", file=sys.stderr)
            return 2
        return _emitir(relatorio_demo(), como_json)
    if comando == "scan":
        if len(resto) != 1:
            print("uso: ./bin/ara452 scan <arquivo|pasta> [--json]", file=sys.stderr)
            return 2
        try:
            rel = escanear(resto[0])
        except FileNotFoundError as exc:
            print(f"erro: {exc}", file=sys.stderr)
            return 2
        return _emitir(rel, como_json)
    if comando == "serve":
        porta = PORTA_PADRAO
        if resto:
            if len(resto) == 2 and resto[0] == "--porta" and resto[1].isdigit():
                porta = int(resto[1])
            else:
                print("uso: ./bin/ara452 serve [--porta N]", file=sys.stderr)
                return 2
        if not 1 <= porta <= 65535:
            print("erro: porta fora de 1–65535", file=sys.stderr)
            return 2
        servir(porta)
        return 0
    if comando == "grafico":
        if len(resto) > 1:
            print("uso: ./bin/ara452 grafico [saida.svg]", file=sys.stderr)
            return 2
        destino = Path(resto[0]) if resto else Path("assets/grafico.svg")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(grafico_svg(), encoding="utf-8")
        print(f"gráfico escrito em {destino}")
        return 0
    print(f"comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
