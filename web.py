#!/usr/bin/env python3
"""JARVIS IA v1.3 — interface painel + enxerga foto/print.

Uso:
    python3 web.py
Depois abra http://localhost:5000 no navegador.

Reaproveita o cérebro do jarvis.py (personalidade, memória e ferramentas).
Novidades: reator pulsante, "digitando...", links clicáveis, negrito,
botão de voz (o navegador fala a resposta), microfone (falar com o JARVIS),
atalhos rápidos e baixar imagem gerada.
"""
from flask import Flask, Response, abort, jsonify, request, send_from_directory

import jarvis

app = Flask(__name__)
CHAVE = jarvis.carregar_chave()
historico = jarvis.carregar_memoria()
import json
from datetime import datetime
from pathlib import Path

PASTA_CONVERSAS = Path(__file__).parent / "conversas"
PASTA_CONVERSAS.mkdir(exist_ok=True)
conversa_atual = None


titulo_atual = None


def salvar_conversa():
    global conversa_atual
    if not historico:
        return
    if conversa_atual is None:
        conversa_atual = "conversa-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json"
    dados = {"titulo": titulo_atual, "mensagens": historico}
    (PASTA_CONVERSAS / conversa_atual).write_text(
        json.dumps(dados, ensure_ascii=False), encoding="utf-8")


def listar_conversas():
    lista = []
    for arquivo in sorted(PASTA_CONVERSAS.glob("*.json"), reverse=True):
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            if isinstance(dados, dict):
                titulo = dados.get("titulo") or next(
                    (m["parts"][0].get("text", "") for m in dados["mensagens"]
                     if m["role"] == "user"), "Conversa")
            else:  # formato antigo: lista pura de mensagens
                titulo = next((m["parts"][0].get("text", "") for m in dados
                               if m["role"] == "user"), "Conversa")
        except Exception:
            titulo = "Conversa"
        lista.append({"arquivo": arquivo.name, "titulo": titulo[:42]})
    return lista


def gerar_titulo(mensagem: str, resposta: str) -> str | None:
    """Pede ao Gemini um titulo curto pra conversa. None se falhar."""
    try:
        dados = jarvis.chamar_modelo(CHAVE, [{
            "role": "user",
            "parts": [{"text": (
                "Crie um titulo de no maximo 5 palavras, em portugues, "
                "sem aspas e sem ponto final, para esta conversa:\n"
                f"Usuario: {mensagem[:300]}\nAssistente: {resposta[:300]}"
            )}],
        }])
        titulo = "".join(p.get("text", "") for p in
                         dados["candidates"][0]["content"]["parts"]).strip()
        titulo = titulo.strip('"').splitlines()[0][:60]
        return titulo or None
    except Exception:
        return None

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JARVIS IA</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #0b0e13; color: #e8ecf1; font-family: 'Segoe UI', system-ui, sans-serif;
         display: flex; height: 100vh; overflow: hidden; }
  /* ---------- barra lateral ---------- */
  aside { width: 250px; flex: none; background: #0e1219; border-right: 1px solid #1b2230;
          display: flex; flex-direction: column; padding: 18px 14px; gap: 4px; }
  .logo { display: flex; align-items: center; gap: 11px; padding: 2px 8px 16px; }
  .reator { width: 34px; height: 34px; border-radius: 50%; flex: none;
            border: 3px solid #37c8f5;
            box-shadow: 0 0 14px #37c8f5, inset 0 0 10px #37c8f5;
            background: radial-gradient(circle, #e8fbff 0 20%, #37c8f5 38%, transparent 62%);
            animation: pulsar 2.6s ease-in-out infinite; }
  .reator.pensando { animation-duration: .7s; }
  @keyframes pulsar {
    0%,100% { box-shadow: 0 0 10px #37c8f5, inset 0 0 7px #37c8f5; transform: scale(1); }
    50% { box-shadow: 0 0 24px #37c8f5, inset 0 0 14px #37c8f5; transform: scale(1.07); }
  }
  .logo h1 { font-size: 17px; letter-spacing: 3px; color: #e8ecf1; }
  .logo span { font-size: 11px; color: #7d8aa0; }
  .online { color: #3ddc84; }
  .menu button { display: flex; align-items: center; gap: 11px; width: 100%;
                 background: none; border: none; color: #c6d0de; text-align: left;
                 padding: 10px 12px; border-radius: 10px; cursor: pointer; font-size: 14.5px; }
  .menu button:hover { background: #161d2a; color: #fff; }
  .menu .rotulo { font-size: 11px; letter-spacing: 1.5px; color: #5d6b82;
                  padding: 16px 12px 6px; text-transform: uppercase; }
  .rodape { margin-top: auto; border-top: 1px solid #1b2230; padding-top: 14px;
            display: flex; align-items: center; gap: 10px; }
  .avatar { width: 34px; height: 34px; border-radius: 50%; background: #37c8f5;
            color: #04222f; font-weight: 800; display: flex; align-items: center;
            justify-content: center; font-size: 15px; }
  .rodape div b { display: block; font-size: 13.5px; }
  .rodape div span { font-size: 11.5px; color: #7d8aa0; }
  /* ---------- área principal ---------- */
  main { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  #chat { flex: 1; overflow-y: auto; padding: 26px 20px; display: flex;
          flex-direction: column; gap: 14px; max-width: 840px; width: 100%; margin: 0 auto; }
  .boasvindas { text-align: center; margin: auto 0; }
  .boasvindas h2 { font-size: 34px; font-weight: 600; margin-bottom: 8px; }
  .boasvindas p { color: #7d8aa0; margin-bottom: 30px; }
  .reator-grande { width: 84px; height: 84px; margin: 0 auto 22px; border-radius: 50%; background: radial-gradient(circle, #bdf3ff 0%, #37c8f5 45%, rgba(55,200,245,.15) 72%, transparent 75%); box-shadow: 0 0 42px rgba(55,200,245,.55), inset 0 0 18px rgba(255,255,255,.65); animation: pulsar 2.4s infinite; }
  .cartoes { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
             gap: 12px; text-align: left; }
  .cartao { background: #121926; border: 1px solid #1f2939; border-radius: 16px;
            padding: 18px 16px; cursor: pointer; min-height: 118px;
            display: flex; flex-direction: column; justify-content: space-between;
            transition: border-color .15s, transform .15s; }
  .cartao:hover { border-color: #37c8f5; transform: translateY(-2px); }
  .cartao .icone { font-size: 24px; }
  .cartao b { font-size: 14.5px; font-weight: 600; }
  .bolha { max-width: 80%; padding: 13px 17px; border-radius: 16px; line-height: 1.55;
           white-space: pre-wrap; word-wrap: break-word; font-size: 15.5px;
           animation: surgir .25s ease-out; }
  @keyframes surgir { from { opacity: 0; transform: translateY(6px); } }
  .eu { align-self: flex-end; background: #1d2a3f; border-bottom-right-radius: 4px; }
  .jarvis { align-self: flex-start; background: #121926; border: 1px solid #1f2939;
            border-bottom-left-radius: 4px; }
  .jarvis b.titulo { color: #37c8f5; display: block; font-size: 11px;
                     letter-spacing: 2px; margin-bottom: 4px; }
  .bolha a { color: #6fd3ff; }
  .bolha img { max-width: 100%; border-radius: 12px; margin-top: 8px; display: block;
               border: 1px solid #1f2939; }
  .baixar { display: inline-block; margin-top: 6px; font-size: 13px; }
  .pontos span { display: inline-block; width: 7px; height: 7px; margin-right: 4px;
                 border-radius: 50%; background: #37c8f5; animation: pular 1s infinite; }
  .pontos span:nth-child(2) { animation-delay: .15s; }
  .pontos span:nth-child(3) { animation-delay: .3s; }
  @keyframes pular { 0%,100% { transform: translateY(0); opacity:.4; }
                     50% { transform: translateY(-5px); opacity:1; } }
  .caixa { max-width: 840px; width: 100%; margin: 0 auto; padding: 0 20px 22px; }
  form { display: flex; gap: 10px; align-items: center; background: #121926;
         border: 1px solid #263248; border-radius: 18px; padding: 8px 8px 8px 18px; }
  form:focus-within { border-color: #37c8f5; box-shadow: 0 0 0 3px rgba(55,200,245,.14); }
  #texto { flex: 1; resize: none; max-height: 160px; overflow-y: auto; font-family: inherit; background: none; border: none; color: #e8ecf1;
          font-size: 16px; outline: none; padding: 10px 0; }
  button.enviar { background: #37c8f5; color: #04222f; border: none; font-weight: 700;
                  width: 42px; height: 42px; border-radius: 50%; cursor: pointer; font-size: 18px; }
  button.enviar:disabled { opacity: .5; cursor: wait; }
  #anexar { background: none; border: none; color: #9fdcff; font-size: 19px;
         cursor: pointer; padding: 6px; }
  #anexar.com-foto { color: #3ddc84; }
  #mic { background: none; border: none; color: #9fdcff; font-size: 19px;
         cursor: pointer; padding: 6px; }
  #mic.gravando { color: #ff5252; animation: pulsar 1s infinite; }
  @media (max-width: 720px) { aside { display: none; } .boasvindas h2 { font-size: 26px; } }
  .copiar { background: none; border: 1px solid #26314a; color: #8fa3c0; border-radius: 8px; padding: 3px 10px; font-size: 12px; cursor: pointer; margin-top: 8px; }
  .copiar:hover { color: #fff; border-color: #3d5a80; }
</style>
</head>
<body>
<aside>
  <div class="logo">
    <div class="reator" id="reator"></div>
    <div><h1>JARVIS</h1><span><span class="online">●</span> online · v1.6</span></div>
  </div>
  <nav class="menu">
    <button id="nova">✏️ Nova conversa</button>
    <button id="voz">🔇 Voz desligada</button>
    <div class="rotulo">Conversas</div>
    <div id="lista-conversas"></div>
    <div class="rotulo">Memória</div>
    <button id="esquecer">🧹 Esquecer tudo</button>
  </nav>
  <div class="rodape">
    <div class="avatar">B</div>
    <div><b>Bruno Moraes</b><span>criador do JARVIS</span></div>
  </div>
</aside>
<main>
  <div id="chat"></div>
  <div class="caixa">
    <form id="form">
      <button type="button" id="anexar" title="Mandar foto ou print">📎</button>
      <input type="file" id="arquivo" accept="image/*" hidden>
      <textarea id="texto" placeholder="Atribua uma tarefa ao JARVIS, senhor..." rows="1" autofocus></textarea>
      <button type="button" id="mic" title="Falar com o JARVIS">🎤</button>
      <button class="enviar" id="enviar" title="Enviar">↑</button>
    </form>
  </div>
</main>
<script>
const chat = document.getElementById('chat');
const form = document.getElementById('form');
const texto = document.getElementById('texto');
texto.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } });
texto.addEventListener("input", () => { texto.style.height = "auto"; texto.style.height = texto.scrollHeight + "px"; });
const enviar = document.getElementById('enviar');
const reator = document.getElementById('reator');
let vozLigada = false;
let comecou = false;
let fotoPendente = null;  // {mime, dados, url}
let controleAtual = null;  // AbortController da geracao atual

function escapar(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}
function formatar(s) {
  s = escapar(s);
  s = s.replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g,
                '<a href="$2" target="_blank" rel="noopener">$1</a>');
  s = s.replace(/(^|\s)(https?:\/\/[^\s<]+)/g,
                '$1<a href="$2" target="_blank" rel="noopener">$2</a>');
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  return s;
}
function preencher(d, msg) {
  msg.split(/(\[imagem:[^\]]+\])/).forEach(p => {
    const m = p.match(/^\[imagem:(imagens\/[\w.\-]+)\]$/);
    if (m) {
      const img = document.createElement('img');
      img.src = '/' + m[1];
      d.appendChild(img);
      const a = document.createElement('a');
      a.href = '/' + m[1]; a.download = ''; a.className = 'baixar';
      a.textContent = '⬇ baixar imagem';
      d.appendChild(a);
    } else if (p) {
      const span = document.createElement('span');
      span.innerHTML = formatar(p);
      d.appendChild(span);
    }
  });
}
function boasVindas() {
  const d = document.createElement('div');
  d.className = 'boasvindas';
  d.id = 'boasvindas';
  d.innerHTML = '<div class="reator-grande"></div><h2>O que posso fazer por você, senhor?</h2>' +
    '<p>Pesquise, gere imagens, verifique senhas — ou só converse.</p>';
  chat.appendChild(d);
}
function bolha(quem, msg) {
  if (!comecou) {
    comecou = true;
    const bv = document.getElementById('boasvindas');
    if (bv) bv.remove();
  }
  const d = document.createElement('div');
  d.className = 'bolha ' + quem;
  if (quem === 'jarvis') {
    const b = document.createElement('b');
    b.className = 'titulo'; b.textContent = 'JARVIS';
    d.appendChild(b);
  }
  preencher(d, msg);
  if (quem === 'jarvis') {
    const copiar = document.createElement('button');
    copiar.textContent = '📋 Copiar';
    copiar.className = 'copiar';
    copiar.onclick = async () => {
      let ok = false;
      try {
        await navigator.clipboard.writeText(msg);
        ok = true;
      } catch (e) {
        const area = document.createElement('textarea');
        area.value = msg;
        document.body.appendChild(area);
        area.select();
        ok = document.execCommand('copy');
        area.remove();
      }
      copiar.textContent = ok ? '✅ Copiado' : '❌ Falhou';
      setTimeout(() => copiar.textContent = '📋 Copiar', 1500);
    };
    d.appendChild(copiar);
  }
  chat.appendChild(d);
  chat.scrollTop = chat.scrollHeight;
  return d;
}
function falar(msg) {
  if (!vozLigada || !('speechSynthesis' in window)) return;
  const limpo = msg.replace(/\[imagem:[^\]]+\]/g, '')
                   .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
                   .replace(/\*\*/g, '');
  const u = new SpeechSynthesisUtterance(limpo);
  u.lang = 'pt-BR';
  const voz = speechSynthesis.getVoices().find(v => v.lang.startsWith('pt'));
  if (voz) u.voice = voz;
  speechSynthesis.cancel();
  speechSynthesis.speak(u);
}
async function mandar(msg) {
  const foto = fotoPendente;
  fotoPendente = null;
  document.getElementById('anexar').classList.remove('com-foto');
  texto.placeholder = 'Atribua uma tarefa ao JARVIS, senhor...';
  const minha = bolha('eu', msg || '(foto enviada)');
  if (foto && foto.url) {
    const img = document.createElement('img');
    img.src = foto.url;
    minha.appendChild(img);
  }
  controleAtual = new AbortController();
  enviar.textContent = '⏹';
  enviar.title = 'Parar geração';
  reator.classList.add('pensando');
  const pensando = bolha('jarvis', '');
  const pontos = document.createElement('span');
  pontos.className = 'pontos';
  pontos.innerHTML = '<span></span><span></span><span></span>';
  pensando.appendChild(pontos);
  try {
    const r = await fetch('/api/chat', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      signal: controleAtual.signal,
      body: JSON.stringify({mensagem: msg, imagem: foto ? {mime: foto.mime, dados: foto.dados} : null})
    });
    pontos.remove();
    const leitor = r.body.getReader();
    const decodificador = new TextDecoder();
    let resposta = '';
    while (true) {
      const {done, value} = await leitor.read();
      if (done) break;
      resposta += decodificador.decode(value, {stream: true});
      preencher(pensando, resposta);
      chat.scrollTop = chat.scrollHeight;
    }
    falar(resposta);
  } catch (err) {
    pontos.remove();
    preencher(pensando, err.name === 'AbortError'
      ? '[geração interrompida, senhor]'
      : '[erro de conexão com o servidor]');
  }
  controleAtual = null;
  reator.classList.remove('pensando');
  enviar.textContent = '↑';
  enviar.title = 'Enviar';
  texto.focus();
  chat.scrollTop = chat.scrollHeight;
}
fetch('/api/historico').then(r => r.json()).then(h => {
  if (!h.length) boasVindas();
  h.forEach(m => bolha(m.role === 'user' ? 'eu' : 'jarvis', m.texto));
});
form.addEventListener('submit', e => {
  e.preventDefault();
  if (controleAtual) { controleAtual.abort(); return; }
  const msg = texto.value.trim();
  if (!msg && !fotoPendente) return;
  texto.value = '';
  mandar(msg);
});
document.getElementById('voz').addEventListener('click', function() {
  vozLigada = !vozLigada;
  this.textContent = vozLigada ? '🔊 Voz ligada' : '🔇 Voz desligada';
  if (vozLigada) falar('Voz ligada, senhor. A seu dispor.');
  else speechSynthesis.cancel();
});
async function novaConversa() {
  await fetch('/api/conversas/nova', {method: 'POST'});
  chat.innerHTML = '';
  comecou = false;
  boasVindas();
  carregarConversas();
}
async function abrirConversa(arquivo) {
  await fetch('/api/conversas/abrir', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({arquivo})});
  location.reload();
}
async function carregarConversas() {
  const lista = await (await fetch('/api/conversas')).json();
  const caixa = document.getElementById('lista-conversas');
  caixa.innerHTML = '';
  lista.forEach(c => {
    const linha = document.createElement('div');
    linha.style.display = 'flex';
    const b = document.createElement('button');
    b.textContent = '💬 ' + c.titulo;
    b.title = c.titulo;
    b.style.flex = '1';
    b.style.textAlign = 'left';
    b.onclick = () => abrirConversa(c.arquivo);
    const x = document.createElement('button');
    x.textContent = '✕';
    x.title = 'Excluir conversa';
    x.style.width = 'auto';
    x.onclick = async () => {
      if (!confirm('Excluir esta conversa, senhor?')) return;
      await fetch('/api/conversas/excluir', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({arquivo: c.arquivo})});
      carregarConversas();
    };
    linha.appendChild(b);
    linha.appendChild(x);
    caixa.appendChild(linha);
  });
}
carregarConversas();
async function limpar(msg) {
  await fetch('/api/esquecer', {method: 'POST'});
  chat.innerHTML = '';
  comecou = false;
  boasVindas();
  if (msg) bolha('jarvis', msg);
}
document.getElementById('nova').addEventListener('click', () => novaConversa());
document.getElementById('esquecer').addEventListener('click', () =>
  limpar('Memória apagada, senhor. Começamos do zero.'));
const arquivo = document.getElementById('arquivo');
document.getElementById('anexar').addEventListener('click', () => arquivo.click());
arquivo.addEventListener('change', () => {
  const f = arquivo.files[0];
  if (!f) return;
  const leitor = new FileReader();
  leitor.onload = () => {
    fotoPendente = {mime: f.type, dados: leitor.result.split(',')[1], url: leitor.result};
    document.getElementById('anexar').classList.add('com-foto');
    texto.placeholder = 'Foto anexada — pergunte algo sobre ela, senhor...';
    texto.focus();
  };
  leitor.readAsDataURL(f);
  arquivo.value = '';
});
const mic = document.getElementById('mic');
let gravador = null;
let pedacos = [];
mic.addEventListener('click', async () => {
  if (gravador && gravador.state === 'recording') {
    gravador.stop();
    return;
  }
  try {
    const fluxo = await navigator.mediaDevices.getUserMedia({audio: true});
    gravador = new MediaRecorder(fluxo);
    pedacos = [];
    gravador.ondataavailable = e => pedacos.push(e.data);
    gravador.onstop = () => {
      mic.classList.remove('gravando');
      mic.textContent = '🎤';
      fluxo.getTracks().forEach(t => t.stop());
      const blob = new Blob(pedacos, {type: gravador.mimeType || 'audio/webm'});
      const leitor = new FileReader();
      leitor.onload = () => {
        fotoPendente = {mime: blob.type.split(';')[0],
                        dados: leitor.result.split(',')[1], url: null};
        mandar('🎤 (áudio)');
      };
      leitor.readAsDataURL(blob);
    };
    gravador.start();
    mic.classList.add('gravando');
    mic.textContent = '⏹️';
    texto.placeholder = 'Gravando... clique de novo para enviar, senhor.';
  } catch (err) {
    texto.placeholder = 'Microfone bloqueado — permita o acesso no navegador.';
  }
});
document.getElementById('esquecer').addEventListener('click', () =>
  limpar('Memória apagada, senhor. Começamos do zero.'));
</script>
</body>
</html>
"""


@app.route("/")
def inicio():
    return PAGINA


@app.route("/api/historico")
def api_historico():
    return jsonify([
        {"role": m["role"], "texto": m["parts"][0].get("text", "")}
        for m in historico
    ])


@app.route("/api/chat", methods=["POST"])
def api_chat():
    dados = request.get_json(silent=True) or {}
    mensagem = dados.get("mensagem", "").strip()
    img = dados.get("imagem") or {}
    imagem = (img.get("mime", "image/png"), img["dados"]) if img.get("dados") else None
    if not mensagem and not imagem:
        return Response("[mensagem vazia]", mimetype="text/plain; charset=utf-8")

    def gerar():
        partes_resposta = []
        try:
            for pedaco in jarvis.conversar_stream(CHAVE, historico, mensagem, imagem):
                partes_resposta.append(pedaco)
                yield pedaco
        except RuntimeError as erro:
            partes_resposta.append(str(erro))
            yield str(erro)
        resposta = "".join(partes_resposta).strip()
        historico.append({"role": "user", "parts": [{"text": mensagem or "(foto enviada)"}]})
        historico.append({"role": "model", "parts": [{"text": resposta}]})
        if titulo_atual is None and len(historico) <= 2:
            globals()["titulo_atual"] = gerar_titulo(mensagem, resposta)
        salvar_conversa()

    return Response(gerar(), mimetype="text/plain; charset=utf-8",
                    headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"})


@app.route("/imagens/<nome>")
def imagem(nome):
    if "/" in nome or ".." in nome:
        abort(404)
    return send_from_directory(jarvis.BASE_DIR / "imagens", nome)


@app.route("/api/esquecer", methods=["POST"])
def api_esquecer():
    historico.clear()
    if jarvis.ARQUIVO_MEMORIA.exists():
        jarvis.ARQUIVO_MEMORIA.unlink()
    return jsonify({"ok": True})


@app.route("/api/conversas")
def api_conversas():
    return jsonify(listar_conversas())


@app.route("/api/conversas/nova", methods=["POST"])
def api_conversa_nova():
    global conversa_atual
    salvar_conversa()
    historico.clear()
    conversa_atual = None
    return jsonify({"ok": True})


@app.route("/api/conversas/abrir", methods=["POST"])
def api_conversa_abrir():
    global conversa_atual
    nome = (request.get_json(silent=True) or {}).get("arquivo", "")
    caminho = PASTA_CONVERSAS / nome
    if "/" in nome or ".." in nome or not caminho.exists():
        abort(404)
    salvar_conversa()
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    historico.clear()
    if isinstance(dados, dict):
        historico.extend(dados["mensagens"])
        globals()["titulo_atual"] = dados.get("titulo")
    else:
        historico.extend(dados)
        globals()["titulo_atual"] = None
    conversa_atual = nome
    return jsonify({"ok": True})
@app.route("/api/conversas/excluir", methods=["POST"])
def api_conversa_excluir():
    global conversa_atual
    nome = (request.get_json(silent=True) or {}).get("arquivo", "")
    caminho = PASTA_CONVERSAS / nome
    if "/" in nome or ".." in nome or not caminho.exists():
        abort(404)
    caminho.unlink()
    if conversa_atual == nome:
        conversa_atual = None
        historico.clear()
    return jsonify({"ok": True})


if __name__ == "__main__":
    if not CHAVE or CHAVE == "cole_sua_chave_aqui":
        raise SystemExit("Falta a chave da API no arquivo .env")
    print("JARVIS web em http://localhost:5000  (Ctrl+C para parar)")
    app.run(host="127.0.0.1", port=5000)
