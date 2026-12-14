#!/usr/bin/env python3
"""JARVIS IA v0.9 — interface web melhorada.

Uso:
    python3 web.py
Depois abra http://localhost:5000 no navegador.

Reaproveita o cérebro do jarvis.py (personalidade, memória e ferramentas).
Novidades: reator pulsante, "digitando...", links clicáveis, negrito,
botão de voz (o navegador fala a resposta), microfone (falar com o JARVIS),
atalhos rápidos e baixar imagem gerada.
"""
from flask import Flask, abort, jsonify, request, send_from_directory

import jarvis

app = Flask(__name__)
CHAVE = jarvis.carregar_chave()
historico = jarvis.carregar_memoria()

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JARVIS IA</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: radial-gradient(1200px 600px at 50% -10%, #0a2038 0%, #050a12 60%);
         color: #d7e6f5; font-family: 'Segoe UI', system-ui, sans-serif;
         display: flex; flex-direction: column; height: 100vh; }
  header { display: flex; align-items: center; gap: 14px; padding: 14px 20px;
           border-bottom: 1px solid #12314d; background: rgba(7,17,32,.85);
           backdrop-filter: blur(6px); }
  .reator { width: 46px; height: 46px; border-radius: 50%; flex: none;
            border: 3px solid #37c8f5;
            box-shadow: 0 0 18px #37c8f5, inset 0 0 12px #37c8f5;
            background: radial-gradient(circle, #e8fbff 0 20%, #37c8f5 38%, transparent 62%);
            animation: pulsar 2.6s ease-in-out infinite; }
  .reator.pensando { animation-duration: .7s; }
  @keyframes pulsar {
    0%,100% { box-shadow: 0 0 12px #37c8f5, inset 0 0 8px #37c8f5; transform: scale(1); }
    50% { box-shadow: 0 0 30px #37c8f5, inset 0 0 16px #37c8f5; transform: scale(1.06); }
  }
  header h1 { font-size: 21px; letter-spacing: 5px; color: #9fdcff; }
  header span { font-size: 12px; color: #5f86a3; letter-spacing: 1px; }
  .online { color: #3ddc84; }
  .botoes { margin-left: auto; display: flex; gap: 8px; }
  .botoes button { background: none; border: 1px solid #12314d; color: #5f86a3;
              padding: 7px 12px; border-radius: 8px; cursor: pointer; font-size: 13px; }
  .botoes button:hover, .botoes button.ativo { color: #9fdcff; border-color: #37c8f5; }
  #chat { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 12px;
          max-width: 860px; width: 100%; margin: 0 auto; }
  .bolha { max-width: 80%; padding: 13px 17px; border-radius: 16px; line-height: 1.55;
           white-space: pre-wrap; word-wrap: break-word; font-size: 15.5px;
           animation: surgir .25s ease-out; }
  @keyframes surgir { from { opacity: 0; transform: translateY(6px); } }
  .eu { align-self: flex-end; background: linear-gradient(135deg, #0d4a73, #0d3a5c);
        border-bottom-right-radius: 4px; }
  .jarvis { align-self: flex-start; background: rgba(10,26,44,.9); border: 1px solid #12314d;
            border-bottom-left-radius: 4px; }
  .jarvis b.titulo { color: #37c8f5; display: block; font-size: 11px; letter-spacing: 2px; margin-bottom: 4px; }
  .bolha a { color: #6fd3ff; }
  .bolha img { max-width: 100%; border-radius: 12px; margin-top: 8px; display: block;
               border: 1px solid #12314d; }
  .baixar { display: inline-block; margin-top: 6px; font-size: 13px; }
  .pontos span { display: inline-block; width: 7px; height: 7px; margin-right: 4px;
                 border-radius: 50%; background: #37c8f5; animation: pular 1s infinite; }
  .pontos span:nth-child(2) { animation-delay: .15s; }
  .pontos span:nth-child(3) { animation-delay: .3s; }
  @keyframes pular { 0%,100% { transform: translateY(0); opacity:.4; } 50% { transform: translateY(-5px); opacity:1; } }
  #atalhos { display: flex; gap: 8px; flex-wrap: wrap; padding: 0 20px 10px;
             max-width: 860px; width: 100%; margin: 0 auto; }
  #atalhos button { background: rgba(10,26,44,.9); border: 1px solid #12314d; color: #9fdcff;
                    padding: 7px 13px; border-radius: 999px; cursor: pointer; font-size: 13px; }
  #atalhos button:hover { border-color: #37c8f5; }
  form { display: flex; gap: 10px; padding: 14px 20px 18px; border-top: 1px solid #12314d;
         background: rgba(7,17,32,.85); max-width: 860px; width: 100%; margin: 0 auto; }
  input { flex: 1; background: #0a1a2c; border: 1px solid #12314d; color: #d7e6f5;
          padding: 14px 16px; border-radius: 12px; font-size: 16px; outline: none; }
  input:focus { border-color: #37c8f5; box-shadow: 0 0 0 3px rgba(55,200,245,.15); }
  button.enviar { background: #37c8f5; color: #04222f; border: none; font-weight: 700;
                  padding: 0 24px; border-radius: 12px; cursor: pointer; font-size: 15px; }
  button.enviar:disabled { opacity: .5; cursor: wait; }
  #mic { background: #0a1a2c; border: 1px solid #12314d; color: #9fdcff; font-size: 18px;
         padding: 0 16px; border-radius: 12px; cursor: pointer; }
  #mic.gravando { border-color: #ff5252; color: #ff5252; animation: pulsar 1s infinite; }
</style>
</head>
<body>
<header>
  <div class="reator" id="reator"></div>
  <div><h1>JARVIS</h1><span><span class="online">●</span> online · assistente pessoal · v0.9</span></div>
  <div class="botoes">
    <button id="voz" title="Ligar/desligar a voz do JARVIS">🔇 voz</button>
    <button id="esquecer" title="Apagar a memória">esquecer</button>
  </div>
</header>
<div id="chat"></div>
<div id="atalhos">
  <button data-msg="Quais as notícias de última hora sobre ataques cibernéticos?">📰 notícias cyber</button>
  <button data-msg="Gera uma imagem de um símbolo maçônico no estilo dourado, vertical">✨ imagem dourada</button>
  <button data-msg="Gera uma imagem de um hacker no estilo vermelho, vertical">🔴 imagem vermelha</button>
  <button data-msg="Gera uma senha forte de 20 caracteres">🔐 gerar senha</button>
</div>
<form id="form">
  <button type="button" id="mic" title="Falar com o JARVIS">🎤</button>
  <input id="texto" placeholder="Fale com o JARVIS, senhor..." autocomplete="off" autofocus>
  <button class="enviar" id="enviar">Enviar</button>
</form>
<script>
const chat = document.getElementById('chat');
const form = document.getElementById('form');
const texto = document.getElementById('texto');
const enviar = document.getElementById('enviar');
const reator = document.getElementById('reator');
let vozLigada = false;

function escapar(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}
function formatar(s) {
  // links markdown [texto](url), urls soltas e **negrito**
  s = escapar(s);
  s = s.replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g,
                '<a href="$2" target="_blank" rel="noopener">$1</a>');
  s = s.replace(/(^|\s)(https?:\/\/[^\s<]+)/g,
                '$1<a href="$2" target="_blank" rel="noopener">$2</a>');
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  return s;
}
function preencher(d, msg) {
  const partes = msg.split(/(\[imagem:[^\]]+\])/);
  partes.forEach(p => {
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
function bolha(quem, msg) {
  const d = document.createElement('div');
  d.className = 'bolha ' + quem;
  if (quem === 'jarvis') {
    const b = document.createElement('b');
    b.className = 'titulo'; b.textContent = 'JARVIS';
    d.appendChild(b);
  }
  preencher(d, msg);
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
  bolha('eu', msg);
  enviar.disabled = true;
  reator.classList.add('pensando');
  const pensando = bolha('jarvis', '');
  const pontos = document.createElement('span');
  pontos.className = 'pontos';
  pontos.innerHTML = '<span></span><span></span><span></span>';
  pensando.appendChild(pontos);
  try {
    const r = await fetch('/api/chat', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({mensagem: msg})
    });
    const d = await r.json();
    pontos.remove();
    preencher(pensando, d.resposta);
    falar(d.resposta);
  } catch (err) {
    pontos.remove();
    preencher(pensando, '[erro de conexão com o servidor]');
  }
  reator.classList.remove('pensando');
  enviar.disabled = false;
  texto.focus();
  chat.scrollTop = chat.scrollHeight;
}
fetch('/api/historico').then(r => r.json()).then(h => {
  if (!h.length) bolha('jarvis', 'Boa noite, senhor. Sistemas online. Como posso ser útil?');
  h.forEach(m => bolha(m.role === 'user' ? 'eu' : 'jarvis', m.texto));
});
form.addEventListener('submit', e => {
  e.preventDefault();
  const msg = texto.value.trim();
  if (!msg) return;
  texto.value = '';
  mandar(msg);
});
document.querySelectorAll('#atalhos button').forEach(b =>
  b.addEventListener('click', () => mandar(b.dataset.msg)));
document.getElementById('voz').addEventListener('click', function() {
  vozLigada = !vozLigada;
  this.textContent = vozLigada ? '🔊 voz' : '🔇 voz';
  this.classList.toggle('ativo', vozLigada);
  if (vozLigada) falar('Voz ligada, senhor. A seu dispor.');
  else speechSynthesis.cancel();
});
const mic = document.getElementById('mic');
const Reconhecimento = window.SpeechRecognition || window.webkitSpeechRecognition;
if (!Reconhecimento) {
  mic.style.display = 'none';
} else {
  const rec = new Reconhecimento();
  rec.lang = 'pt-BR';
  rec.onresult = e => {
    const dito = e.results[0][0].transcript;
    texto.value = dito;
    mic.classList.remove('gravando');
    mandar(dito);
    texto.value = '';
  };
  rec.onend = () => mic.classList.remove('gravando');
  mic.addEventListener('click', () => {
    mic.classList.add('gravando');
    rec.start();
  });
}
document.getElementById('esquecer').addEventListener('click', async () => {
  await fetch('/api/esquecer', {method: 'POST'});
  chat.innerHTML = '';
  bolha('jarvis', 'Memória apagada, senhor. Começamos do zero.');
});
</script>
</body>
</html>"""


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
    mensagem = (request.get_json(silent=True) or {}).get("mensagem", "").strip()
    if not mensagem:
        return jsonify({"resposta": "[mensagem vazia]"})
    try:
        resposta = jarvis.conversar(CHAVE, historico, mensagem)
    except RuntimeError as erro:
        resposta = str(erro)
    historico.append({"role": "user", "parts": [{"text": mensagem}]})
    historico.append({"role": "model", "parts": [{"text": resposta}]})
    jarvis.salvar_memoria(historico)
    return jsonify({"resposta": resposta})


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


if __name__ == "__main__":
    if not CHAVE or CHAVE == "cole_sua_chave_aqui":
        raise SystemExit("Falta a chave da API no arquivo .env")
    print("JARVIS web em http://localhost:5000  (Ctrl+C para parar)")
    app.run(host="127.0.0.1", port=5000)
