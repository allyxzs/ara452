"""Testes do ARA 452 Roda — âncoras da demo, regras, scan, API e CLI."""

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from roda import cli  # noqa: E402
from roda.core import (Endpoint, Parametro, auditar_endpoint, conceito,  # noqa: E402
                       grafico_svg, paginas_estimadas, relatorio_demo, simular)
from roda.scan import (auditar_codigo, auditar_texto, endpoints_de_json,  # noqa: E402
                       endpoints_de_yaml, escanear)
from roda.server import criar_servidor  # noqa: E402


def regras(achados):
    return [a.regra for a in achados]


class TestDemo(unittest.TestCase):
    def test_ancoras(self):
        rel = relatorio_demo()
        self.assertEqual(rel["total_cabines"], 6)
        self.assertEqual(rel["total_achados"], 12)
        self.assertEqual(rel["por_severidade"], {"alta": 4, "media": 7, "baixa": 1})
        self.assertEqual(rel["nota"], 68.5)
        self.assertEqual(rel["conceito"], "Gira, mas range")

    def test_notas_das_cabines(self):
        rel = relatorio_demo()
        notas = {c["rotulo"]: c["nota"] for c in rel["cabines"]}
        self.assertEqual(notas, {
            "GET /pedidos": 100.0, "GET /clientes": 51.0,
            "GET /produtos": 75.0, "GET /eventos": 51.0,
            "GET /faturas": 88.0, "GET /relatorios": 46.0,
        })

    def test_paginas_para_10k(self):
        rel = relatorio_demo()
        paginas = [c["paginas_para_10k"] for c in rel["cabines"]]
        self.assertEqual(paginas, [500, 200, 1, 20, 500, 10])

    def test_deterministica(self):
        self.assertEqual(relatorio_demo(), relatorio_demo())
        self.assertEqual(grafico_svg(), grafico_svg())

    def test_grafico_confere_com_arquivo(self):
        arquivo = (RAIZ / "assets" / "grafico.svg").read_text(encoding="utf-8")
        self.assertEqual(grafico_svg(), arquivo)


class TestRegrasSpec(unittest.TestCase):
    def test_endpoint_exemplar_sem_achados(self):
        ep = Endpoint("GET", "/notas",
                      [Parametro("limit", padrao=25, minimo=1, maximo=100),
                       Parametro("cursor")],
                      ordenacao=["-created_at", "id"], cursor_campo="id",
                      resposta=["dados", "next_cursor"])
        self.assertEqual(auditar_endpoint(ep), [])

    def test_falta_limit_e_item_nao_e_colecao(self):
        self.assertIn("falta-limit", regras(auditar_endpoint(Endpoint("GET", "/tags"))))
        self.assertEqual(auditar_endpoint(Endpoint("GET", "/tags/{id}")), [])
        self.assertEqual(auditar_endpoint(Endpoint("POST", "/tags")), [])

    def test_cursor_sem_limit_ainda_falta_limit(self):
        ep = Endpoint("GET", "/feed", [Parametro("cursor")],
                      ordenacao=["id"], cursor_campo="id")
        self.assertIn("falta-limit", regras(auditar_endpoint(ep)))

    def test_tetos_e_padroes(self):
        ep = Endpoint("GET", "/x", [Parametro("limit", padrao=500, minimo=0, maximo=5000)],
                      ordenacao=["id"])
        self.assertEqual(set(regras(auditar_endpoint(ep))),
                         {"limit-teto-alto", "limit-padrao-alto", "limit-minimo-invalido"})

    def test_offset_e_pagina_sem_teto(self):
        ep = Endpoint("GET", "/x", [Parametro("limit", padrao=20, minimo=1, maximo=100),
                                    Parametro("offset"), Parametro("page")],
                      ordenacao=["id"])
        self.assertEqual(set(regras(auditar_endpoint(ep))),
                         {"offset-sem-teto", "pagina-sem-teto"})

    def test_cursor_instavel_e_com_desempate(self):
        ruim = Endpoint("GET", "/x", [Parametro("limit", padrao=20, minimo=1, maximo=100),
                                      Parametro("cursor")],
                        ordenacao=["created_at"], cursor_campo="created_at")
        self.assertIn("cursor-instavel", regras(auditar_endpoint(ruim)))
        bom = Endpoint("GET", "/x", [Parametro("limit", padrao=20, minimo=1, maximo=100),
                                     Parametro("cursor")],
                       ordenacao=["created_at", "id"], cursor_campo="created_at")
        self.assertEqual(auditar_endpoint(bom), [])

    def test_cursor_offset_disfarcado(self):
        ep = Endpoint("GET", "/x", [Parametro("limit", padrao=20, minimo=1, maximo=100),
                                    Parametro("cursor")],
                      ordenacao=["id"], cursor_campo="offset")
        self.assertIn("cursor-instavel", regras(auditar_endpoint(ep)))

    def test_sem_ordenacao_e_ordenacao_nao_unica(self):
        sem = Endpoint("GET", "/x", [Parametro("limit", padrao=20, minimo=1, maximo=100)])
        self.assertIn("sem-ordenacao", regras(auditar_endpoint(sem)))
        nome = Endpoint("GET", "/x", [Parametro("limit", padrao=20, minimo=1, maximo=100)],
                        ordenacao=["nome"])
        self.assertIn("ordenacao-nao-unica", regras(auditar_endpoint(nome)))

    def test_sem_sinal_de_fim_so_quando_resposta_conhecida(self):
        conhecida = Endpoint("GET", "/x",
                             [Parametro("limit", padrao=20, minimo=1, maximo=100)],
                             ordenacao=["id"], resposta=["dados"])
        self.assertIn("sem-sinal-de-fim", regras(auditar_endpoint(conhecida)))
        desconhecida = Endpoint("GET", "/x",
                                [Parametro("limit", padrao=20, minimo=1, maximo=100)],
                                ordenacao=["id"])
        self.assertEqual(auditar_endpoint(desconhecida), [])

    def test_conceitos_e_paginas(self):
        self.assertEqual(conceito(90), "Gira liso")
        self.assertEqual(conceito(68.5), "Gira, mas range")
        self.assertEqual(conceito(50), "Precisa de manutenção")
        self.assertEqual(conceito(10), "Roda travada")
        ep = Endpoint("GET", "/x", [Parametro("limit", padrao=30)])
        self.assertEqual(paginas_estimadas(ep, 100), 4)


class TestSimulador(unittest.TestCase):
    def test_offset_contra_cursor(self):
        s = simular(100_000, 50, 1000)
        self.assertEqual(s["paginas"], 2000)
        self.assertEqual(s["offset"], 49_950)
        self.assertEqual(s["linhas_lidas_offset"], 50_000)
        self.assertEqual(s["linhas_lidas_cursor"], 50)

    def test_pagina_alem_do_fim_e_invalidos(self):
        s = simular(10, 50, 3)
        self.assertEqual(s["registros_na_pagina"], 0)
        with self.assertRaises(ValueError):
            simular(10, 0, 1)


class TestScan(unittest.TestCase):
    def test_openapi(self):
        texto = (RAIZ / "exemplo" / "api.json").read_text(encoding="utf-8")
        eps = endpoints_de_json(texto, "api.json")
        self.assertEqual([e.caminho for e in eps], ["/arquivos", "/notas", "/tags"])
        notas = next(e for e in eps if e.caminho == "/notas")
        self.assertEqual(notas.cursor_campo, "id")
        self.assertEqual(auditar_endpoint(notas), [])

    def test_formato_simples_e_invalido(self):
        eps = endpoints_de_json(
            '{"endpoints":[{"metodo":"GET","caminho":"/itens",'
            '"parametros":[{"nome":"offset"}]}]}', "x")
        self.assertEqual(eps[0].caminho, "/itens")
        with self.assertRaises(ValueError):
            endpoints_de_json('{"foo": 1}', "x")

    def test_yaml_parcial(self):
        yaml = ("paths:\n  /itens:\n    get:\n      parameters:\n"
                "        - name: limit\n          schema:\n"
                "            default: 20\n            maximum: 100\n"
                "        - name: offset\n          schema:\n"
                "            minimum: 0\n")
        eps = endpoints_de_yaml(yaml, "api.yaml")
        self.assertEqual(len(eps), 1)
        limit = eps[0].parametro({"limit"})
        self.assertEqual((limit.padrao, limit.maximo), (20.0, 100.0))

    def test_codigo_sinais(self):
        codigo = (
            'limit = int(request.args.get("limit", 50))\n'
            'offset = int(request.args.get("offset", 0))\n'
            'rows = db.execute("SELECT * FROM produtos").fetchall()\n'
            'next_cursor = base64.b64encode(str(offset).encode())\n'
            'ok = min(int(request.args.get("limit", 25)), 100)\n'
        )
        achados = auditar_codigo(codigo, "h.py")
        self.assertEqual(set(regras(achados)),
                         {"codigo-limit-sem-teto", "codigo-offset-sem-teto",
                          "codigo-sem-limit", "codigo-cursor-instavel"})
        # a linha com min() não gera segundo achado de limit
        self.assertEqual(regras(achados).count("codigo-limit-sem-teto"), 1)

    def test_codigo_offset_sql_sem_limit(self):
        achados = auditar_codigo('q = "SELECT id FROM t ORDER BY id OFFSET ?"\n', "q.py")
        self.assertIn("codigo-offset-sem-teto", regras(achados))

    def test_exemplo_ancoras(self):
        rel = escanear(RAIZ / "exemplo")
        self.assertEqual(rel["total_cabines"], 4)
        self.assertEqual(rel["total_achados"], 10)
        self.assertEqual(rel["por_severidade"], {"alta": 5, "media": 5, "baixa": 0})
        self.assertEqual(rel["nota"], 53.8)

    def test_pasta_temporaria_e_inexistente(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.py").write_text(
                'limit = int(request.args.get("limit", 50))\n', encoding="utf-8")
            Path(tmp, "ignorado.json").write_text('{"foo": 1}', encoding="utf-8")
            rel = escanear(tmp)
            self.assertEqual(rel["arquivos_analisados"], 2)
            self.assertEqual(rel["total_achados"], 1)
        with self.assertRaises(FileNotFoundError):
            escanear("/caminho/que/nao/existe-ara452")

    def test_auditar_texto(self):
        rel = auditar_texto('{"endpoints":[{"caminho":"/itens","parametros":[]}]}')
        self.assertEqual(rel["total_achados"], 1)
        with self.assertRaises(ValueError):
            auditar_texto("   ")
        with self.assertRaises(ValueError):
            auditar_texto('{"foo": 1}')


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _pedir(self, caminho, metodo="GET", corpo=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{caminho}", data=dados, method=metodo,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8")

    def test_pagina_e_saude(self):
        status, html = self._pedir("/")
        self.assertEqual(status, 200)
        self.assertIn("BILHETERIA", html)
        self.assertNotIn("https://cdn", html)
        status, corpo = self._pedir("/api/saude")
        self.assertEqual((status, json.loads(corpo)["ok"]), (200, True))

    def test_demo_e_auditar(self):
        status, corpo = self._pedir("/api/demo")
        self.assertEqual(json.loads(corpo)["nota"], 68.5)
        status, corpo = self._pedir(
            "/api/auditar", "POST",
            {"texto": '{"endpoints":[{"caminho":"/itens","parametros":[]}]}'})
        self.assertEqual((status, json.loads(corpo)["total_achados"]), (200, 1))
        status, corpo = self._pedir(
            "/api/simular", "POST", {"total": 100000, "tamanho": 50, "pagina": 1000})
        self.assertEqual(json.loads(corpo)["linhas_lidas_offset"], 50000)

    def test_erros_400_404_405(self):
        self.assertEqual(self._pedir("/api/auditar", "POST", {"nada": 1})[0], 400)
        self.assertEqual(self._pedir("/api/auditar", "POST", {"texto": "{quebrado"})[0], 400)
        self.assertEqual(self._pedir("/api/simular", "POST", {"total": 1})[0], 400)
        self.assertEqual(self._pedir("/api/nao-existe")[0], 404)
        self.assertEqual(self._pedir("/api/demo", "POST", {})[0], 405)
        self.assertEqual(self._pedir("/api/auditar")[0], 405)
        self.assertEqual(self._pedir("/api/demo", "DELETE")[0], 405)


class TestCli(unittest.TestCase):
    def test_demo_help_e_desconhecido(self):
        self.assertEqual(cli.main(["demo"]), 0)
        self.assertEqual(cli.main(["demo", "--json"]), 0)
        self.assertEqual(cli.main(["help"]), 0)
        self.assertEqual(cli.main(["girar"]), 2)
        self.assertEqual(cli.main(["scan"]), 2)
        self.assertEqual(cli.main(["scan", "/nao/existe-ara452"]), 2)

    def test_scan_exemplo_e_grafico(self):
        self.assertEqual(cli.main(["scan", str(RAIZ / "exemplo")]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "g.svg"
            self.assertEqual(cli.main(["grafico", str(destino)]), 0)
            self.assertEqual(destino.read_bytes(),
                             (RAIZ / "assets" / "grafico.svg").read_bytes())


if __name__ == "__main__":
    unittest.main()
