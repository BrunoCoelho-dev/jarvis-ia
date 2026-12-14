#!/usr/bin/env python3
"""JARVIS IA v0.2 — Fase 2: memória entre sessões.

Uso:
    python3 jarvis.py

Comandos dentro do chat:
    sair      encerra (a conversa fica salva)
    esquecer  apaga toda a memória salva

A chave da API fica no arquivo .env, na mesma pasta:
    GEMINI_API_KEY=sua_chave_aqui
Nunca cole a chave no chat nem suba o .env pro GitHub.
A memória fica em memoria.json (também fora do GitHub).
"""
import json
import os
import sys
from pathlib import Path

import requests

MODELO = "gemini-3.5-flash-lite"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent"
ARQUIVO_MEMORIA = Path(__file__).parent / "memoria.json"
LIMITE_MENSAGENS = 40  # guarda só as últimas 40 trocas na memória

PERSONALIDADE = (
    "Você é o JARVIS, assistente pessoal de Bruno. "
    "Responda em português brasileiro, de forma direta, prestativa e com "
    "um toque de humor seco, como um mordomo britânico moderno. "
    "Chame Bruno de 'senhor' de vez em quando, sem exagerar. "
    "Seja honesto quando não souber algo. "
    "Você tem memória das conversas anteriores com Bruno; use-a naturalmente."
)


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
    recorte = historico[-LIMITE_MENSAGENS:]
    ARQUIVO_MEMORIA.write_text(
        json.dumps(recorte, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def perguntar(chave: str, historico: list) -> str:
    corpo = {
        "system_instruction": {"parts": [{"text": PERSONALIDADE}]},
        "contents": historico,
    }
    resp = requests.post(URL, params={"key": chave}, json=corpo, timeout=60)
    if resp.status_code != 200:
        return f"[erro {resp.status_code}] {resp.text[:300]}"
    dados = resp.json()
    try:
        return dados["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError):
        return "[resposta vazia do modelo]"


def main() -> int:
    chave = carregar_chave()
    if not chave or chave == "cole_sua_chave_aqui":
        print("Falta a chave da API. Crie o arquivo .env nesta pasta com:")
        print("GEMINI_API_KEY=sua_chave_aqui")
        return 1

    historico = carregar_memoria()
    print("JARVIS IA v0.2 — digite 'sair' para encerrar, 'esquecer' para apagar a memória.")
    if historico:
        print(f"(memória carregada: {len(historico)} mensagens de conversas anteriores)")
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
        historico.append({"role": "user", "parts": [{"text": texto}]})
        resposta = perguntar(chave, historico)
        historico.append({"role": "model", "parts": [{"text": resposta}]})
        salvar_memoria(historico)
        print(f"\nJARVIS: {resposta}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
