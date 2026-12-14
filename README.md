<p align="center">
  <img src="assets/demo.gif" alt="ARA 452 Roda em ação: roda-gigante noturna com seis cabines coloridas girando ao lado da bilheteria" width="820">
</p>

<p align="center">
  <img src="assets/logo.svg" alt="Logo do ARA 452 Roda" width="180">
</p>

<h1 align="center">ARA 452 · Roda</h1>

<p align="center"><em>Gira sem perder ninguém.</em></p>

A **Roda** é um auditor **local e privado** de **paginação, cursores e
limites de API**. Ela lê specs e código da sua máquina — OpenAPI em JSON,
YAML em leitura parcial e código-fonte em Python, JS/TS, Go, Ruby, Java,
PHP, C#, SQL, Kotlin e Rust — e aponta os problemas clássicos que fazem
uma API pular registros, repetir páginas ou devolver a tabela inteira:
coleção sem `limit`, `limit` sem teto, `offset` profundo sem limite,
cursor instável em `created_at`, ordenação que empata.

Cada endpoint (ou arquivo) é uma **cabine** da roda-gigante: verde gira
liso, vermelha range alto. A nota da roda é a média das cabines.

Sem rede, sem conta, sem nuvem: specs e código nunca saem da máquina, e
o código auditado **nunca é executado** — a varredura é textual.

![Interface da Roda: roda-gigante, bilheteria e tabela de descontos](assets/print.png)

## O que ela faz

- **Audita specs locais**: OpenAPI 3 / Swagger 2 em JSON (`paths` →
  parâmetros de query, com `default`/`minimum`/`maximum`, descrição do
  cursor e campos da resposta), formato simples de endpoints e YAML de
  OpenAPI em leitura parcial (nome do parâmetro + tetos nas linhas
  seguintes).
- **Audita código local** por sinais textuais: `limit`/`offset` lidos da
  requisição sem `min()`/clamp por perto, `OFFSET` sem `LIMIT`,
  `SELECT *` / `.find()` / `.all()` sem limite, cursor só de timestamp
  ou offset codificado em base64, `LIMIT` literal alto.
- **Dá nota por cabine e da roda**: 100 − 25 por achado alto, − 12 por
  médio, − 5 por baixo; a roda é a média, com conceito (“Gira liso”,
  “Gira, mas range”, “Precisa de manutenção”, “Roda travada”) e a
  estimativa de páginas para atravessar 10 mil registros.
- **Explica cada achado** com evidência (arquivo:linha quando vem de
  código) e a correção recomendada, em português.
- **Simula offset × cursor**: quantas linhas o banco lê para chegar à
  página N de cada jeito (na demo da bilheteria: página 1.000 de 50 em
  50 lê 50.000 linhas via offset, 50 via cursor).
- **Interface de roda-gigante**: cabines que giram e ficam de pé
  (respeita `prefers-reduced-motion`), eixo de latão com a nota,
  bilheteria com guichê para colar spec ou código, tabela de descontos
  e achados como ingressos cortados, filtráveis por severidade e por
  cabine. Sem CDN, fontes do sistema.

## Regras

| Regra | Severidade | O que pega |
|---|---|---|
| `falta-limit` | alta | coleção GET sem `limit`/`per_page`/`page_size` |
| `offset-sem-teto` | alta | `offset` sem `maximum` (profundidade infinita) |
| `cursor-instavel` | alta | cursor em campo que empata sem desempate por id, ou offset disfarçado |
| `limit-sem-teto` | média | `limit` sem `maximum` |
| `limit-teto-alto` | média | teto acima de 1.000 por página |
| `limit-padrao-alto` | média | padrão acima de 100 por página |
| `pagina-sem-teto` | média | `page` sem `maximum` |
| `ordenacao-nao-unica` | média | ordenação por campo que empata, sem id ao fim |
| `sem-ordenacao` | média | paginação sem ordenação declarada |
| `limit-minimo-invalido` | baixa | `minimum` de `limit` menor que 1 |
| `sem-sinal-de-fim` | baixa | resposta conhecida sem `next`/`has_more`/`total` |
| `codigo-limit-sem-teto` | média | `limit` da requisição sem `min()`/clamp por perto |
| `codigo-offset-sem-teto` | alta | `offset`/`page` da requisição sem teto, ou `OFFSET` sem `LIMIT` |
| `codigo-sem-limit` | alta | coleção inteira sem limite no código |
| `codigo-cursor-instavel` | alta | cursor só de timestamp, ou offset em base64 |
| `codigo-limit-alto` | média | `LIMIT`/padrão literal alto no código |

## Como rodar

Requer apenas **Python 3.10+** (biblioteca padrão). Nada para instalar.

```bash
# demonstração determinística: 6 cabines, 12 achados, nota 68,5
./bin/ara452 demo

# auditar o exemplo que vem junto (spec + handlers)
./bin/ara452 scan exemplo

# auditar uma spec ou uma pasta do seu projeto
./bin/ara452 scan ~/meu-projeto/openapi.json
./bin/ara452 scan ~/meu-projeto --json

# interface web (somente 127.0.0.1)
./bin/ara452 serve            # http://127.0.0.1:4520

# gráfico SVG das cabines da demo
./bin/ara452 grafico          # assets/grafico.svg

./bin/ara452 help
```

Também há atalhos no `Makefile`: `make demo`, `make test`, `make serve`,
`make grafico`, `make assets`, `make check`.

### A demo, em números

Seis cabines sintéticas — uma exemplar e cinco com problemas clássicos:

| Cabine | Nota | Achados | Páginas p/ 10 mil |
|---|---:|---:|---:|
| `GET /pedidos` | 100 | 0 | 500 |
| `GET /clientes` | 51 | 3 | 200 |
| `GET /produtos` | 75 | 1 | 1 |
| `GET /eventos` | 51 | 3 | 20 |
| `GET /faturas` | 88 | 1 | 500 |
| `GET /relatorios` | 46 | 4 | 10 |

Total: **12 achados (4 alta, 7 média, 1 baixa)**, nota da roda
**68,5/100 — Gira, mas range**. O `scan exemplo` (spec + handlers em
`exemplo/`) dá 4 cabines, 10 achados (5 alta, 5 média), nota **53,8**.

![Gráfico das cabines da demo](assets/grafico.svg)

### API JSON (local)

| Rota | Método | O que devolve |
|---|---|---|
| `/` | GET | interface da roda-gigante |
| `/api/saude` | GET | `{"ok": true, ...}` |
| `/api/demo` | GET | relatório determinístico da demo |
| `/api/auditar` | POST | `{"texto": "..."}` (spec JSON ou código) ou `{"spec": {...}}` → relatório |
| `/api/simular` | POST | `{"total": N, "tamanho": N, "pagina": N}` → custo offset × cursor |

Erros em JSON: **400** (corpo inválido), **404** (rota desconhecida),
**405** (método errado). O servidor escuta **somente em 127.0.0.1** e a
web nunca lê caminhos do disco — auditar pasta é trabalho do CLI.

## Formato simples de endpoints

```json
{"endpoints": [
  {"metodo": "GET", "caminho": "/itens",
   "parametros": [{"nome": "limit", "padrao": 20, "minimo": 1, "maximo": 100},
                  {"nome": "cursor"}],
   "ordenacao": ["-created_at", "id"], "cursor_campo": "id",
   "resposta": ["dados", "next_cursor"]}
]}
```

## Privacidade

- **100% local**: nenhum comando abre rede; `serve` escuta só em
  `127.0.0.1:4520` (porta ajustável com `--porta`, sempre no loopback).
- **Somente leitura**: o `scan` lê os arquivos indicados e não escreve
  nada; `grafico` escreve só o SVG pedido.
- **Código nunca executado nem importado**: a auditoria de código é
  varredura textual linha a linha.
- **Tetos de varredura**: no máximo 2.000 arquivos de 1 MB, sem seguir
  links simbólicos de pasta, pulando `.git`, `node_modules`, `vendor`,
  `dist`, `build` e afins. JSON que não é spec é ignorado em silêncio.

## Limitações (honestas)

- É **heurística textual**, não análise semântica: um teto aplicado em
  outra função, middleware ou validador de schema pode não ser visto
  (falso positivo), e um `min()` por perto que não protege de verdade
  pode passar (falso negativo). Confira cada ingresso antes de corrigir.
- **YAML é parcial**: reconhece `name: limit` e `maximum`/`minimum`/
  `default` nas linhas seguintes, agrupando pelo caminho mais recente;
  não é um parser YAML completo nem resolve `$ref`.
- Em OpenAPI, o campo do cursor é inferido da **descrição** do
  parâmetro e a ordenação do exemplo de `sort`/`order_by`; specs que
  não declaram isso recebem só as regras de teto/padrão.
- A nota é uma **média simples das cabines**: ela mede proporção de
  problemas, não tráfego nem criticidade de cada endpoint.

## Estrutura

```
bin/ara452            lançador (Python, só biblioteca padrão)
src/roda/core.py      regras, nota, demo, simulador e gráfico SVG
src/roda/scan.py      leitura de specs JSON/YAML e varredura de código
src/roda/web.py       interface da roda-gigante (HTML embutido, sem CDN)
src/roda/server.py    servidor local 127.0.0.1:4520 e API JSON
src/roda/cli.py       demo / scan / serve / grafico / help
exemplo/              spec + handlers com problemas clássicos
tests/test_roda.py    âncoras, regras, scan, API e CLI
tools/make_assets.py  gera print.png e demo.gif (820×460, PIL)
assets/               logo.svg, grafico.svg, print.png, demo.gif
```

## Licença

MIT © 2026 allyxzs — ver [LICENSE](LICENSE).
