#!/usr/bin/env python3
"""JARVIS IA v0.4 — Fase 4: interface web.

Uso:
    python3 web.py
Depois abra http://localhost:5000 no navegador.

Reaproveita o cérebro do jarvis.py (personalidade, memória e ferramentas).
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
  body { background: #050a12; color: #d7e6f5; font-family: 'Segoe UI', system-ui, sans-serif;
         display: flex; flex-direction: column; height: 100vh; }
  header { display: flex; align-items: center; gap: 14px; padding: 14px 20px;
           border-bottom: 1px solid #12314d; background: #071120; }
  .reator { width: 44px; height: 44px; border-radius: 50%; flex: none;
            border: 3px solid #37c8f5; box-shadow: 0 0 18px #37c8f5, inset 0 0 12px #37c8f5;
            background: radial-gradient(circle, #bdf1ff 0 22%, #37c8f5 38%, transparent 62%); }
  header h1 { font-size: 20px; letter-spacing: 4px; color: #9fdcff; }
  header span { font-size: 12px; color: #5f86a3; letter-spacing: 1px; }
  #esquecer { margin-left: auto; background: none; border: 1px solid #12314d; color: #5f86a3;
              padding: 7px 12px; border-radius: 8px; cursor: pointer; }
  #esquecer:hover { color: #9fdcff; border-color: #37c8f5; }
  #chat { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 12px;
          max-width: 820px; width: 100%; margin: 0 auto; }
  .bolha { max-width: 78%; padding: 12px 16px; border-radius: 16px; line-height: 1.5;
           white-space: pre-wrap; word-wrap: break-word; }
  .eu { align-self: flex-end; background: #0d3a5c; border-bottom-right-radius: 4px; }
  .jarvis { align-self: flex-start; background: #0a1a2c; border: 1px solid #12314d;
            border-bottom-left-radius: 4px; }
  .jarvis b { color: #37c8f5; display: block; font-size: 11px; letter-spacing: 2px; margin-bottom: 4px; }
  form { display: flex; gap: 10px; padding: 16px 20px; border-top: 1px solid #12314d;
         background: #071120; max-width: 820px; width: 100%; margin: 0 auto; }
  input { flex: 1; background: #0a1a2c; border: 1px solid #12314d; color: #d7e6f5;
          padding: 13px 16px; border-radius: 12px; font-size: 15px; outline: none; }
  input:focus { border-color: #37c8f5; }
  button.enviar { background: #37c8f5; color: #04222f; border: none; font-weight: 700;
                  padding: 0 22px; border-radius: 12px; cursor: pointer; font-size: 15px; }
  button.enviar:disabled { opacity: .5; cursor: wait; }
</style>
</head>
<body>
<header>
  <div class="reator"></div>
  <div><h1>JARVIS</h1><span>assistente pessoal · v0.4</span></div>
  <button id="esquecer" title="Apagar a memória">esquecer</button>
</header>
<div id="chat"></div>
<form id="form">
  <input id="texto" placeholder="Fale com o JARVIS, senhor..." autocomplete="off" autofocus>
  <button class="enviar" id="enviar">Enviar</button>
</form>
<script>
const chat = document.getElementById('chat');
const form = document.getElementById('form');
const texto = document.getElementById('texto');
const enviar = document.getElementById('enviar');

function preencher(d, msg) {
  // troca o marcador [imagem:imagens/x.png] pela imagem de verdade
  const partes = msg.split(/(\[imagem:[^\]]+\])/);
  partes.forEach(p => {
    const m = p.match(/^\[imagem:(imagens\/[\w.\-]+)\]$/);
    if (m) {
      const img = document.createElement('img');
      img.src = '/' + m[1];
      img.style.cssText = 'max-width:100%;border-radius:12px;margin-top:8px;display:block';
      d.appendChild(img);
    } else if (p) {
      d.appendChild(document.createTextNode(p));
    }
  });
}

function bolha(quem, msg) {
  const d = document.createElement('div');
  d.className = 'bolha ' + quem;
  if (quem === 'jarvis') d.innerHTML = '<b>JARVIS</b>';
  preencher(d, msg);
  chat.appendChild(d);
  chat.scrollTop = chat.scrollHeight;
  return d;
}

fetch('/api/historico').then(r => r.json()).then(h => {
  if (!h.length) bolha('jarvis', 'Boa noite, senhor. Sistemas online. Como posso ser útil?');
  h.forEach(m => bolha(m.role === 'user' ? 'eu' : 'jarvis', m.texto));
});

form.addEventListener('submit', async e => {
  e.preventDefault();
  const msg = texto.value.trim();
  if (!msg) return;
  bolha('eu', msg);
  texto.value = '';
  enviar.disabled = true;
  const pensando = bolha('jarvis', '...');
  try {
    const r = await fetch('/api/chat', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({mensagem: msg})
    });
    const d = await r.json();
    pensando.removeChild(pensando.childNodes[1]);
    preencher(pensando, d.resposta);
  } catch (err) {
    pensando.childNodes[1].textContent = '[erro de conexão com o servidor]';
  }
  enviar.disabled = false;
  texto.focus();
  chat.scrollTop = chat.scrollHeight;
});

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
