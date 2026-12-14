#!/usr/bin/env python3
"""JARVIS IA v0.3 — Fase 3: ferramentas.

O JARVIS agora FAZ coisas, não só conversa:
- calcular_hash: MD5/SHA-1/SHA-256/SHA-512 de um texto
- verificar_senha_vazada: consulta Have I Been Pwned (k-anonymity,
  a senha nunca sai do computador)
- gerar_senha: senha forte aleatória
- data_hora: data e hora atuais

Uso:
    python3 jarvis.py

Comandos: 'sair' encerra, 'esquecer' apaga a memória.
Chave da API no .env (GEMINI_API_KEY=...), nunca no chat/GitHub.
"""
import hashlib
import json
import os
import secrets
import string
import sys
from datetime import datetime
from pathlib import Path

import requests

MODELO = "gemini-3.5-flash-lite"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent"
ARQUIVO_MEMORIA = Path(__file__).parent / "memoria.json"
LIMITE_MENSAGENS = 40

PERSONALIDADE = (
    "Você é o JARVIS, assistente pessoal de Bruno. "
    "Responda em português brasileiro, de forma direta, prestativa e com "
    "um toque de humor seco, como um mordomo britânico moderno. "
    "Chame Bruno de 'senhor' de vez em quando, sem exagerar. "
    "Seja honesto quando não souber algo. "
    "Você tem memória das conversas anteriores e ferramentas para executar "
    "tarefas: use-as sempre que o pedido envolver hash, senha vazada, "
    "gerar senha ou data/hora, em vez de inventar o resultado."
)

FERRAMENTAS = [{
    "function_declarations": [
        {
            "name": "calcular_hash",
            "description": "Calcula o hash (MD5, SHA-1, SHA-256 ou SHA-512) de um texto.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "texto": {"type": "STRING", "description": "Texto para calcular o hash"},
                    "algoritmo": {"type": "STRING",
                                  "description": "md5, sha1, sha256 ou sha512 (padrão sha256)"},
                },
                "required": ["texto"],
            },
        },
        {
            "name": "verificar_senha_vazada",
            "description": "Verifica se uma senha já apareceu em vazamentos (Have I Been Pwned).",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "senha": {"type": "STRING", "description": "Senha a verificar"},
                },
                "required": ["senha"],
            },
        },
        {
            "name": "gerar_senha",
            "description": "Gera uma senha forte e aleatória.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "tamanho": {"type": "INTEGER",
                                "description": "Tamanho da senha (padrão 16)"},
                },
            },
        },
        {
            "name": "data_hora",
            "description": "Retorna a data e a hora atuais do computador.",
            "parameters": {"type": "OBJECT", "properties": {}},
        },
    ]
}]


# ---------- ferramentas (rodam no computador do Bruno) ----------

def ferramenta_calcular_hash(texto: str, algoritmo: str = "sha256") -> str:
    algoritmo = algoritmo.lower().replace("-", "")
    if algoritmo not in ("md5", "sha1", "sha256", "sha512"):
        return f"Algoritmo '{algoritmo}' não suportado. Use md5, sha1, sha256 ou sha512."
    return hashlib.new(algoritmo, texto.encode("utf-8")).hexdigest()


def ferramenta_verificar_senha_vazada(senha: str) -> str:
    sha1 = hashlib.sha1(senha.encode("utf-8")).hexdigest().upper()
    prefixo, sufixo = sha1[:5], sha1[5:]
    try:
        resp = requests.get(
            f"https://api.pwnedpasswords.com/range/{prefixo}", timeout=15
        )
        resp.raise_for_status()
    except requests.RequestException as erro:
        return f"Não consegui consultar o Have I Been Pwned: {erro}"
    for linha in resp.text.splitlines():
        parte, _, vezes = linha.partition(":")
        if parte.strip() == sufixo:
            return f"Senha VAZADA: apareceu {int(vezes):,} vezes em vazamentos.".replace(",", ".")
    return "Senha não encontrada em vazamentos conhecidos."


def ferramenta_gerar_senha(tamanho: int = 16) -> str:
    tamanho = max(8, min(int(tamanho or 16), 64))
    alfabeto = string.ascii_letters + string.digits + "!@#$%&*+-_=?"
    return "".join(secrets.choice(alfabeto) for _ in range(tamanho))


def ferramenta_data_hora() -> str:
    return datetime.now().strftime("%d/%m/%Y %H:%M:%S")


EXECUTORES = {
    "calcular_hash": ferramenta_calcular_hash,
    "verificar_senha_vazada": ferramenta_verificar_senha_vazada,
    "gerar_senha": ferramenta_gerar_senha,
    "data_hora": ferramenta_data_hora,
}


# ---------- núcleo ----------

def carregar_chave() -> str:
    env = Path(__file__).parent / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha.startswith("GEMINI_API_KEY="):
                return linha.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("GEMINI_API_KEY", "")


def carregar_memoria() -> list:
    if ARQUIVO_MEMORIA.exists():
        try:
            dados = json.loads(ARQUIVO_MEMORIA.read_text(encoding="utf-8"))
            if isinstance(dados, list):
                return dados[-LIMITE_MENSAGENS:]
        except (json.JSONDecodeError, OSError):
            pass
    return []


def salvar_memoria(historico: list) -> None:
    ARQUIVO_MEMORIA.write_text(
        json.dumps(historico[-LIMITE_MENSAGENS:], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def chamar_modelo(chave: str, conteudos: list) -> dict:
    corpo = {
        "system_instruction": {"parts": [{"text": PERSONALIDADE}]},
        "contents": conteudos,
        "tools": FERRAMENTAS,
    }
    resp = requests.post(URL, params={"key": chave}, json=corpo, timeout=60)
    if resp.status_code != 200:
        raise RuntimeError(f"[erro {resp.status_code}] {resp.text[:300]}")
    return resp.json()


def conversar(chave: str, historico: list, texto: str) -> str:
    """Manda a mensagem, executa ferramentas se o JARVIS pedir, devolve a resposta."""
    conteudos = historico + [{"role": "user", "parts": [{"text": texto}]}]
    for _ in range(5):  # no máximo 5 rodadas de ferramenta por mensagem
        dados = chamar_modelo(chave, conteudos)
        try:
            partes = dados["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError):
            return "[resposta vazia do modelo]"
        chamadas = [p["functionCall"] for p in partes if "functionCall" in p]
        if not chamadas:
            return "".join(p.get("text", "") for p in partes).strip()
        conteudos.append({"role": "model", "parts": partes})
        respostas = []
        for chamada in chamadas:
            nome = chamada.get("name", "")
            args = chamada.get("args", {}) or {}
            print(f"  [ferramenta: {nome}]")
            executor = EXECUTORES.get(nome)
            resultado = executor(**args) if executor else f"Ferramenta '{nome}' desconhecida."
            respostas.append({
                "functionResponse": {"name": nome, "response": {"result": resultado}}
            })
        conteudos.append({"role": "user", "parts": respostas})
    return "[o JARVIS chamou ferramentas demais e eu interrompi]"


def main() -> int:
    chave = carregar_chave()
    if not chave or chave == "cole_sua_chave_aqui":
        print("Falta a chave da API. Crie o arquivo .env nesta pasta com:")
        print("GEMINI_API_KEY=sua_chave_aqui")
        return 1

    historico = carregar_memoria()
    print("JARVIS IA v0.3 — 'sair' encerra, 'esquecer' apaga a memória.")
    print("Ferramentas: hash, senha vazada, gerar senha, data/hora.")
    if historico:
        print(f"(memória carregada: {len(historico)} mensagens anteriores)")
    print()

    while True:
        try:
            texto = input("Você: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not texto:
            continue
        if texto.lower() in ("sair", "exit", "quit"):
            print("JARVIS: Até logo, senhor. Guardarei nossa conversa na memória.")
            break
        if texto.lower() == "esquecer":
            historico = []
            if ARQUIVO_MEMORIA.exists():
                ARQUIVO_MEMORIA.unlink()
            print("JARVIS: Memória apagada, senhor. Começamos do zero.\n")
            continue
        try:
            resposta = conversar(chave, historico, texto)
        except RuntimeError as erro:
            resposta = str(erro)
        historico.append({"role": "user", "parts": [{"text": texto}]})
        historico.append({"role": "model", "parts": [{"text": resposta}]})
        salvar_memoria(historico)
        print(f"\nJARVIS: {resposta}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
