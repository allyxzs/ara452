# Changelog — ARA 452 Roda

## 1.0.0 — 2026-12-14

- Nascimento do ARA 452, a roda-gigante da família 4xx: auditor local e
  privado de paginação, cursores e limites de API, em Python (só
  biblioteca padrão), slogan “Gira sem perder ninguém”.
- Regras de spec: coleção sem `limit`, `limit` sem teto / teto e padrão
  altos / `minimum` menor que 1, `offset` e `page` sem teto, cursor
  instável (campo que empata sem desempate por id, ou offset disfarçado),
  ordenação não única ou ausente e resposta sem sinal de fim.
- Regras de código (varredura textual, sem executar nada): `limit`/
  `offset` lidos da requisição sem `min()`/clamp por perto, `OFFSET` sem
  `LIMIT`, coleção sem limite (`SELECT *`, `.find()`, `.all()`), cursor
  só de timestamp ou offset em base64 e `LIMIT` literal alto.
- Nota por cabine (endpoint ou arquivo): 100 − 25/12/5 por achado
  alto/médio/baixo; nota da roda é a média das cabines, com conceito
  (“Gira liso”, “Gira, mas range”, “Precisa de manutenção”, “Roda
  travada”) e páginas estimadas para atravessar 10 mil registros.
- Demo determinística de 6 cabines: 12 achados (4 alta, 7 média,
  1 baixa), nota **68,5/100 — Gira, mas range**, páginas para 10 mil
  registros 500/200/1/20/500/10 — valores presos por testes.
- Entradas: spec OpenAPI 3/Swagger 2 em JSON, formato simples de
  endpoints, YAML de OpenAPI em leitura parcial, e código-fonte local
  (Python, JS/TS, Go, Ruby, Java, PHP, C#, SQL, Kotlin, Rust), com tetos
  de 2.000 arquivos / 1 MB e pastas ignoradas (`.git`, `node_modules`…).
- CLI `demo`/`scan <arquivo|pasta>`/`serve`/`grafico`/`help` com
  `--json`; API JSON com 200/400/404/405 em `127.0.0.1:4520`
  (`/api/demo`, `/api/auditar`, `/api/simular`, `/api/saude`).
- Interface de roda-gigante noturna: cabines coloridas que giram e
  ficam de pé (respeita `prefers-reduced-motion`), eixo de latão com a
  nota, bilheteria com guichê para colar spec/código, tabela de
  descontos, simulador offset × cursor e achados como ingressos
  cortados filtráveis. Sem CDN, fontes do sistema.
- Exemplo em `exemplo/` (spec + handlers com problemas clássicos):
  scan dá 4 cabines, 10 achados (5 alta, 5 média), nota 53,8.
- Testes de âncoras, regras, scan, API e CLI; CI em ubuntu-24.04;
  assets 820×460 e gráfico SVG gerado pelo código, byte a byte.
