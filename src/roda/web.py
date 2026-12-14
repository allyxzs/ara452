"""Interface web do ARA 452 Roda: uma roda-gigante de parque à noite.

Objeto único, sem CDN e sem fontes externas: céu azul-marinho com
estrelas fixas, roda de aro creme com cabines coloridas que giram devagar
(contra-girando para ficarem de pé), eixo de latão com a nota no centro,
suportes em A, e a bilheteria embaixo — guichê com grade, placa de preços
e os controles. Cada cabine é um endpoint/arquivo auditado; a cor é a pior
severidade dela. Respeita ``prefers-reduced-motion``.
"""

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 452 · Roda — auditor de paginação</title>
<style>
  :root{
    --ceu:#1b2440; --ceu2:#232f52; --creme:#f4ead2; --papel:#efe3c8;
    --tinta:#2b2118; --latao:#c9a227; --vermelho:#b3402e; --verde:#3e7d5b;
    --laranja:#d97b2f; --amarelo:#c9a227; --azul:#8fa0c4; --grade:#7a6a4f;
  }
  *{box-sizing:border-box}
  body{margin:0;background:linear-gradient(var(--ceu),var(--ceu2) 70%,#2e3a5f);
       color:var(--creme);font-family:Georgia,'Times New Roman',serif}
  .estrelas{position:fixed;inset:0;pointer-events:none;opacity:.8;
    background-image:radial-gradient(1.5px 1.5px at 40px 60px,#fff8,transparent),
      radial-gradient(1px 1px at 180px 30px,#fff6,transparent),
      radial-gradient(1.5px 1.5px at 320px 110px,#fff7,transparent),
      radial-gradient(1px 1px at 520px 50px,#fff5,transparent),
      radial-gradient(1.5px 1.5px at 700px 90px,#fff8,transparent),
      radial-gradient(1px 1px at 900px 40px,#fff6,transparent),
      radial-gradient(1.5px 1.5px at 1080px 120px,#fff7,transparent),
      radial-gradient(1px 1px at 1240px 60px,#fff5,transparent)}
  header{text-align:center;padding:26px 16px 4px;position:relative}
  header .placa{display:inline-block;border:3px double var(--latao);border-radius:10px;
    padding:10px 34px;background:#141b31;box-shadow:0 0 0 4px #141b31,0 6px 24px #0008}
  header h1{margin:0;font-size:34px;letter-spacing:2px}
  header h1 .num{color:var(--latao)}
  header p{margin:4px 0 0;font-style:italic;color:#c9bfa5}
  main{max-width:1180px;margin:0 auto;padding:10px 18px 40px;position:relative;
       display:grid;grid-template-columns:minmax(340px,560px) 1fr;gap:26px}
  @media(max-width:900px){main{grid-template-columns:1fr}}
  /* ---------- a roda ---------- */
  .parque{position:relative;text-align:center}
  .roda-palco{position:relative;width:min(520px,92vw);aspect-ratio:1;margin:6px auto 0}
  .aro{position:absolute;inset:4%;border:7px solid var(--creme);border-radius:50%;
       box-shadow:inset 0 0 0 3px #0003,0 0 34px #f4ead233}
  .aro-interno{position:absolute;inset:16%;border:3px solid var(--azul);border-radius:50%;opacity:.75}
  .girando{position:absolute;inset:0;animation:gira 90s linear infinite}
  @keyframes gira{to{transform:rotate(360deg)}}
  .raio{position:absolute;left:50%;top:50%;width:46%;height:3px;background:var(--azul);
        transform-origin:0 50%;opacity:.85}
  .cabine{position:absolute;width:64px;margin-left:-32px;margin-top:-8px;text-align:center;
          cursor:pointer;background:none;border:none;padding:0;font-family:inherit}
  .cabine .pendurada{animation:contra 90s linear infinite;transform-origin:50% 0}
  @keyframes contra{to{transform:rotate(-360deg)}}
  .cabine .haste{width:3px;height:16px;background:var(--creme);margin:0 auto}
  .cabine .corpo{border:2px solid #141b31;border-radius:7px 7px 12px 12px;color:#fff;
    padding:5px 2px 6px;font-size:11px;line-height:1.25;box-shadow:0 4px 10px #0007}
  .cabine .corpo b{display:block;font-size:13px}
  .cabine:focus-visible .corpo,.cabine.selecionada .corpo{outline:3px solid var(--latao)}
  .eixo{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);
    width:118px;height:118px;border-radius:50%;background:radial-gradient(circle at 38% 34%,#e6c85c,var(--latao) 62%,#8a6d14);
    border:5px solid #6e560f;color:#2b2118;display:flex;flex-direction:column;
    align-items:center;justify-content:center;box-shadow:0 6px 22px #0009;z-index:3}
  .eixo .nota{font-size:30px;font-weight:bold;line-height:1}
  .eixo .conceito{font-size:11.5px;font-style:italic;padding:0 8px}
  .suportes{width:min(520px,92vw);margin:-34px auto 0;display:block}
  .chao{height:14px;background:repeating-linear-gradient(90deg,#3a2f22 0 46px,#463827 46px 92px);
        border-top:3px solid #241b12;border-radius:3px;margin-top:-6px}
  .legenda{display:flex;gap:14px;justify-content:center;flex-wrap:wrap;font-size:13px;color:#c9bfa5;margin-top:10px}
  .legenda i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px}
  /* ---------- bilheteria e papéis ---------- */
  .bilheteria{background:var(--papel);color:var(--tinta);border-radius:12px;
    border:3px solid #6e560f;box-shadow:0 10px 30px #0008;overflow:hidden}
  .bilheteria .telhado{background:repeating-linear-gradient(90deg,var(--vermelho) 0 34px,var(--creme) 34px 68px);
    height:26px;border-bottom:3px solid #6e560f}
  .bilheteria .corpo{padding:16px 20px 20px}
  .bilheteria h2{margin:0 0 2px;font-size:21px;letter-spacing:3px;text-align:center}
  .bilheteria .sub{text-align:center;font-style:italic;color:#6b5d43;margin:0 0 14px;font-size:14px}
  .guiche{border:2px solid var(--grade);border-radius:8px;padding:12px 14px;background:#f7efdb;
    background-image:repeating-linear-gradient(90deg,transparent 0 26px,#7a6a4f22 26px 28px)}
  .guiche label{font-size:13px;letter-spacing:1px;text-transform:uppercase;color:#6b5d43}
  textarea{width:100%;min-height:104px;margin-top:6px;border:1.5px solid var(--grade);border-radius:6px;
    background:#fffdf4;color:var(--tinta);font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12.5px;padding:8px}
  .botoes{display:flex;gap:9px;flex-wrap:wrap;margin-top:12px}
  button.acao{font-family:inherit;font-size:15px;cursor:pointer;border-radius:999px;
    border:2px solid #6e560f;background:var(--latao);color:#2b2118;padding:7px 18px;font-weight:bold}
  button.acao.secundario{background:transparent}
  button.acao:hover{filter:brightness(1.07)}
  button.acao:focus-visible{outline:3px solid var(--vermelho)}
  .placa-precos{margin-top:16px;border:2px dashed var(--grade);border-radius:8px;padding:10px 14px;font-size:14px}
  .placa-precos h3{margin:0 0 8px;font-size:14px;letter-spacing:2px;text-transform:uppercase;color:#6b5d43}
  .placa-precos .linha{display:flex;justify-content:space-between;gap:12px;padding:2px 0}
  .simulador{margin-top:16px}
  .simulador h3{margin:0 0 8px;font-size:14px;letter-spacing:2px;text-transform:uppercase;color:#6b5d43}
  .simulador .campos{display:flex;gap:10px;flex-wrap:wrap}
  .simulador label{font-size:13px;display:flex;flex-direction:column;gap:3px}
  .simulador input{width:104px;font-family:ui-monospace,monospace;font-size:14px;padding:5px 7px;
    border:1.5px solid var(--grade);border-radius:6px;background:#fffdf4;color:var(--tinta)}
  .simulador output{display:block;margin-top:9px;font-size:14.5px;line-height:1.5}
  /* ---------- ingressos (achados) ---------- */
  .ingressos{grid-column:1/-1}
  .ingressos h2{font-size:22px;margin:8px 0 4px}
  .filtros{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 14px}
  .filtros button{font-family:inherit;cursor:pointer;border-radius:999px;padding:5px 15px;
    border:2px solid var(--azul);background:transparent;color:var(--creme);font-size:14px}
  .filtros button[aria-pressed="true"]{background:var(--creme);color:#141b31;border-color:var(--creme)}
  .lista{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:14px}
  .ingresso{background:var(--papel);color:var(--tinta);border-radius:9px;display:flex;overflow:hidden;
    box-shadow:0 5px 16px #0007}
  .ingresso .canhoto{width:52px;flex:none;display:flex;align-items:center;justify-content:center;
    writing-mode:vertical-rl;letter-spacing:3px;font-size:12px;font-weight:bold;color:#fff;
    border-right:2px dashed #00000033;text-transform:uppercase}
  .ingresso.alta .canhoto{background:var(--vermelho)}
  .ingresso.media .canhoto{background:var(--laranja)}
  .ingresso.baixa .canhoto{background:var(--amarelo);color:#2b2118}
  .ingresso .miolo{padding:11px 14px 13px;min-width:0}
  .ingresso h3{margin:0;font-size:16px}
  .ingresso .cabine-nome{font-family:ui-monospace,monospace;font-size:12.5px;color:#6b5d43;word-break:break-all}
  .ingresso p{margin:6px 0 0;font-size:14px;line-height:1.45}
  .ingresso .evidencia{font-family:ui-monospace,monospace;font-size:12px;background:#00000010;
    border-radius:5px;padding:5px 7px;word-break:break-word}
  .ingresso .conserto{font-style:italic;color:#4c3f2a}
  .vazio{font-style:italic;color:#c9bfa5}
  .erro{background:#5c2318;border:2px solid var(--vermelho);border-radius:9px;padding:12px 16px;margin-top:14px}
  footer{text-align:center;color:#8fa0c4;font-size:13.5px;padding:0 16px 30px;position:relative}
  @media(prefers-reduced-motion:reduce){
    .girando,.cabine .pendurada{animation:none}
  }
</style>
</head>
<body>
<div class="estrelas" aria-hidden="true"></div>
<header>
  <div class="placa">
    <h1><span class="num">ARA 452</span> · RODA</h1>
    <p>Gira sem perder ninguém — auditor de paginação, cursores e limites</p>
  </div>
</header>
<main>
  <section class="parque" aria-label="Roda-gigante das cabines auditadas">
    <div class="roda-palco" id="palco">
      <div class="aro"></div><div class="aro-interno"></div>
      <div class="girando" id="girando"></div>
      <div class="eixo"><span class="nota" id="nota">–</span><span class="conceito" id="conceito">carregando…</span></div>
    </div>
    <svg class="suportes" viewBox="0 0 520 120" aria-hidden="true">
      <line x1="260" y1="6" x2="120" y2="116" stroke="#8fa0c4" stroke-width="11" stroke-linecap="round"/>
      <line x1="260" y1="6" x2="400" y2="116" stroke="#8fa0c4" stroke-width="11" stroke-linecap="round"/>
      <line x1="178" y1="70" x2="342" y2="70" stroke="#8fa0c4" stroke-width="6"/>
    </svg>
    <div class="chao" aria-hidden="true"></div>
    <p class="legenda">
      <span><i style="background:#3e7d5b"></i>gira liso</span>
      <span><i style="background:#c9a227"></i>baixa</span>
      <span><i style="background:#d97b2f"></i>média</span>
      <span><i style="background:#b3402e"></i>alta</span>
      <span id="resumo-roda"></span>
    </p>
  </section>

  <section class="bilheteria" aria-label="Bilheteria">
    <div class="telhado" aria-hidden="true"></div>
    <div class="corpo">
      <h2>BILHETERIA</h2>
      <p class="sub">cole uma spec JSON ou um trecho de código — a auditoria roda só nesta máquina</p>
      <div class="guiche">
        <label for="entrada">Spec ou código</label>
        <textarea id="entrada" spellcheck="false" placeholder='{"endpoints":[{"metodo":"GET","caminho":"/itens","parametros":[{"nome":"offset"}]}]}'></textarea>
        <div class="botoes">
          <button class="acao" id="auditar" type="button">Auditar o colado</button>
          <button class="acao secundario" id="demo" type="button">Voltar à demo</button>
          <button class="acao secundario" id="baixar" type="button">Baixar JSON</button>
        </div>
        <div id="erro" class="erro" hidden></div>
      </div>
      <div class="placa-precos" aria-label="Tabela de descontos">
        <h3>Tabela da roda</h3>
        <div class="linha"><span>achado alto (sem limit, offset sem teto, cursor instável)</span><b>−25</b></div>
        <div class="linha"><span>achado médio (limit sem teto, padrão alto, ordenação que empata)</span><b>−12</b></div>
        <div class="linha"><span>achado baixo (minimum &lt; 1, sem sinal de fim)</span><b>−5</b></div>
        <div class="linha"><span>nota da roda</span><b>média das cabines</b></div>
      </div>
      <div class="simulador" aria-label="Simulador de volta">
        <h3>Simulador de volta — offset × cursor</h3>
        <div class="campos">
          <label>registros <input id="sim-total" type="number" value="100000" min="0"></label>
          <label>por página <input id="sim-tamanho" type="number" value="50" min="1"></label>
          <label>página <input id="sim-pagina" type="number" value="1000" min="1"></label>
        </div>
        <output id="sim-saida"></output>
      </div>
    </div>
  </section>

  <section class="ingressos" aria-label="Achados">
    <h2>Ingressos cortados <span id="contagem"></span></h2>
    <div class="filtros" role="group" aria-label="Filtrar por severidade">
      <button type="button" data-filtro="todas" aria-pressed="true">todas</button>
      <button type="button" data-filtro="alta" aria-pressed="false">alta</button>
      <button type="button" data-filtro="media" aria-pressed="false">média</button>
      <button type="button" data-filtro="baixa" aria-pressed="false">baixa</button>
    </div>
    <div class="lista" id="lista"></div>
  </section>
</main>
<footer>ARA 452 Roda · 100% local em 127.0.0.1 · nenhum código ou spec sai desta máquina ·
  heurística textual: confira cada ingresso antes de corrigir.</footer>
<script>
"use strict";
const CORES = {null:"#3e7d5b", baixa:"#c9a227", media:"#d97b2f", alta:"#b3402e"};
let relatorio = null, filtro = "todas", cabineSel = null;
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmtNota = n => n.toFixed(1).replace(".", ",");

function desenharRoda(){
  const girando = $("girando");
  girando.innerHTML = "";
  const cabines = relatorio.cabines;
  cabines.forEach((cab, i) => {
    const ang = (i / Math.max(cabines.length,1)) * Math.PI * 2 - Math.PI/2;
    const raio = document.createElement("div");
    raio.className = "raio";
    raio.style.transform = "rotate(" + (ang*180/Math.PI) + "deg)";
    girando.appendChild(raio);
    const x = 50 + 46*Math.cos(ang), y = 50 + 46*Math.sin(ang);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "cabine" + (cabineSel === cab.rotulo ? " selecionada" : "");
    btn.style.left = x + "%"; btn.style.top = y + "%";
    btn.setAttribute("aria-label", "Cabine " + cab.rotulo + ", nota " + fmtNota(cab.nota));
    const nomeCurto = cab.rotulo.replace(/^GET /, "").slice(0, 14);
    btn.innerHTML = '<span class="pendurada"><span class="haste"></span>' +
      '<span class="corpo" style="background:' + CORES[cab.pior] + '"><b>' +
      esc(nomeCurto) + "</b>" + fmtNota(cab.nota) + "</span></span>";
    btn.addEventListener("click", () => {
      cabineSel = cabineSel === cab.rotulo ? null : cab.rotulo;
      desenharRoda(); desenharIngressos();
    });
    girando.appendChild(btn);
  });
  $("nota").textContent = fmtNota(relatorio.nota);
  $("conceito").textContent = relatorio.conceito;
  $("resumo-roda").textContent = relatorio.total_cabines + " cabines · " +
    relatorio.total_achados + " achados (" + relatorio.por_severidade.alta + " alta, " +
    relatorio.por_severidade.media + " média, " + relatorio.por_severidade.baixa + " baixa)";
}

function desenharIngressos(){
  const lista = $("lista");
  const visiveis = relatorio.achados.filter(a =>
    (filtro === "todas" || a.severidade === filtro) &&
    (!cabineSel || a.cabine === cabineSel));
  $("contagem").textContent = "— " + visiveis.length + " de " + relatorio.total_achados +
    (cabineSel ? " · cabine " + cabineSel : "");
  if (!visiveis.length){
    lista.innerHTML = '<p class="vazio">Nenhum ingresso aqui: esta volta gira lisa.</p>';
    return;
  }
  lista.innerHTML = visiveis.map(a =>
    '<article class="ingresso ' + a.severidade + '">' +
    '<div class="canhoto">' + esc(a.severidade) + "</div>" +
    '<div class="miolo"><h3>' + esc(a.titulo) + "</h3>" +
    '<div class="cabine-nome">' + esc(a.cabine) + (a.fonte ? " · " + esc(a.fonte) : "") + "</div>" +
    '<p class="evidencia">' + esc(a.evidencia) + "</p>" +
    '<p class="conserto">' + esc(a.recomendacao) + "</p></div></article>"
  ).join("");
}

function mostrar(rel){ relatorio = rel; cabineSel = null; desenharRoda(); desenharIngressos(); }
function mostrarErro(msg){ const e = $("erro"); e.hidden = !msg; e.textContent = msg || ""; }

async function carregarDemo(){
  mostrarErro("");
  const r = await fetch("/api/demo");
  mostrar(await r.json());
}
$("demo").addEventListener("click", carregarDemo);
$("auditar").addEventListener("click", async () => {
  mostrarErro("");
  const texto = $("entrada").value;
  const r = await fetch("/api/auditar", {method:"POST",
    headers:{"Content-Type":"application/json"},
    body: JSON.stringify({texto: texto, nome:"colado"})});
  const dados = await r.json();
  if (!r.ok){ mostrarErro(dados.erro || ("erro " + r.status)); return; }
  mostrar(dados);
});
$("baixar").addEventListener("click", () => {
  if (!relatorio) return;
  const blob = new Blob([JSON.stringify(relatorio, null, 2)], {type:"application/json"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "ara452-relatorio.json"; a.click();
  URL.revokeObjectURL(a.href);
});
document.querySelectorAll(".filtros button").forEach(b => {
  b.addEventListener("click", () => {
    filtro = b.dataset.filtro;
    document.querySelectorAll(".filtros button").forEach(x =>
      x.setAttribute("aria-pressed", x === b ? "true" : "false"));
    desenharIngressos();
  });
});

function simular(){
  const total = Math.max(0, parseInt($("sim-total").value || "0", 10));
  const tamanho = Math.max(1, parseInt($("sim-tamanho").value || "1", 10));
  const pagina = Math.max(1, parseInt($("sim-pagina").value || "1", 10));
  const paginas = total ? Math.ceil(total/tamanho) : 0;
  const offset = (pagina-1)*tamanho;
  const naPagina = Math.max(0, Math.min(tamanho, total-offset));
  const nf = n => n.toLocaleString("pt-BR");
  $("sim-saida").innerHTML =
    nf(paginas) + " páginas no total · offset da página " + nf(pagina) + " = " + nf(offset) + "<br>" +
    "via <b>offset</b>, o banco lê e descarta até chegar: <b>" + nf(offset+naPagina) + " linhas</b><br>" +
    "via <b>cursor</b>, salta pelo índice e lê só a página: <b>" + nf(naPagina) + " linhas</b>";
}
["sim-total","sim-tamanho","sim-pagina"].forEach(id => $(id).addEventListener("input", simular));
simular();
carregarDemo();
</script>
</body>
</html>
"""
