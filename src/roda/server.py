"""Servidor local do ARA 452 Roda — somente 127.0.0.1, só biblioteca padrão.

Rotas:
- ``GET  /``             interface da roda-gigante (HTML embutido, sem CDN)
- ``GET  /api/saude``    ``{"ok": true, ...}``
- ``GET  /api/demo``     relatório determinístico da demo
- ``POST /api/auditar``  ``{"texto": "...", "nome": "..."}`` (spec JSON ou
  código colado) ou ``{"spec": {...}}`` → relatório
- ``POST /api/simular``  ``{"total": N, "tamanho": N, "pagina": N}``

Erros em JSON: 400 (corpo inválido), 404 (rota desconhecida) e
405 (método errado na rota certa). A web nunca lê caminhos do disco:
auditar pasta é trabalho do CLI, na máquina de quem roda.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__
from .core import relatorio_demo, simular
from .scan import auditar_texto
from .web import PAGINA

PORTA_PADRAO = 4520
MAX_CORPO = 1_000_000
ROTAS_GET = {"/", "/api/saude", "/api/demo"}
ROTAS_POST = {"/api/auditar", "/api/simular"}


class Manipulador(BaseHTTPRequestHandler):
    server_version = f"ARA452Roda/{__version__}"

    # -- utilidades -----------------------------------------------------
    def _json(self, codigo: int, dados: dict) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _erro(self, codigo: int, mensagem: str) -> None:
        self._json(codigo, {"erro": mensagem})

    def log_message(self, formato, *args):  # silêncio: log é do terminal
        pass

    # -- rotas ----------------------------------------------------------
    def do_GET(self):
        rota = self.path.split("?", 1)[0]
        if rota == "/":
            corpo = PAGINA.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif rota == "/api/saude":
            self._json(200, {"ok": True, "servico": "ara452-roda",
                             "versao": __version__})
        elif rota == "/api/demo":
            self._json(200, relatorio_demo())
        elif rota in ROTAS_POST:
            self._erro(405, f"{rota} só aceita POST")
        else:
            self._erro(404, f"rota desconhecida: {rota}")

    def do_POST(self):
        rota = self.path.split("?", 1)[0]
        if rota in ROTAS_GET:
            self._erro(405, f"{rota} só aceita GET")
            return
        if rota not in ROTAS_POST:
            self._erro(404, f"rota desconhecida: {rota}")
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = 0
        if tamanho <= 0 or tamanho > MAX_CORPO:
            self._erro(400, "corpo JSON ausente ou maior que 1 MB")
            return
        try:
            dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._erro(400, "corpo não é JSON válido")
            return
        if not isinstance(dados, dict):
            self._erro(400, "corpo deve ser um objeto JSON")
            return
        if rota == "/api/auditar":
            self._auditar(dados)
        else:
            self._simular(dados)

    def _auditar(self, dados: dict) -> None:
        if isinstance(dados.get("spec"), (dict, list)):
            texto = json.dumps(dados["spec"])
            nome = str(dados.get("nome") or "spec")
        elif isinstance(dados.get("texto"), str):
            texto = dados["texto"]
            nome = str(dados.get("nome") or "colado")
        else:
            self._erro(400, 'envie {"texto": "..."} ou {"spec": {...}}')
            return
        try:
            self._json(200, auditar_texto(texto, nome))
        except ValueError as exc:
            self._erro(400, str(exc))

    def _simular(self, dados: dict) -> None:
        try:
            total = int(dados["total"])
            tamanho = int(dados["tamanho"])
            pagina = int(dados["pagina"])
            self._json(200, simular(total, tamanho, pagina))
        except (KeyError, TypeError, ValueError) as exc:
            self._erro(400, f"simulação inválida: {exc}")

    # Métodos restantes: 405 nas rotas conhecidas, 404 nas demais.
    def _outro_metodo(self):
        rota = self.path.split("?", 1)[0]
        if rota in ROTAS_GET | ROTAS_POST:
            self._erro(405, f"método {self.command} não aceito em {rota}")
        else:
            self._erro(404, f"rota desconhecida: {rota}")

    do_PUT = _outro_metodo
    do_PATCH = _outro_metodo
    do_DELETE = _outro_metodo


def criar_servidor(porta: int = PORTA_PADRAO) -> ThreadingHTTPServer:
    """Servidor preso ao loopback — nunca exposto à rede local."""
    return ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)


def servir(porta: int = PORTA_PADRAO) -> None:
    servidor = criar_servidor(porta)
    print(f"ARA 452 Roda girando em http://127.0.0.1:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nRoda parada. Até a próxima volta.")
    finally:
        servidor.server_close()
