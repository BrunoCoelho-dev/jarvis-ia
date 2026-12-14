#!/usr/bin/env python3
"""JARVIS IA v0.1 — Fase 1: chat no terminal com o cérebro (API Gemini).

Uso:
    python3 jarvis.py

A chave da API fica no arquivo .env, na mesma pasta:
    GEMINI_API_KEY=sua_chave_aqui
Nunca cole a chave no chat nem suba o .env pro GitHub.
"""
import os
import sys
from pathlib import Path

import requests

MODELO = "gemini-3.5-flash-lite"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent"

PERSONALIDADE = (
    "Você é o JARVIS, assistente pessoal de Bruno. "
    "Responda em português brasileiro, de forma direta, prestativa e com "
    "um toque de humor seco, como um mordomo britânico moderno. "
    "Chame Bruno de 'senhor' de vez em quando, sem exagerar. "
    "Seja honesto quando não souber algo."
)


def carregar_chave() -> str:
    env = Path(__file__).parent / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha.startswith("GEMINI_API_KEY="):
                return linha.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("GEMINI_API_KEY", "")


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

    print("JARVIS IA v0.1 — digite 'sair' para encerrar.\n")
    historico = []
    while True:
        try:
            texto = input("Você: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not texto:
            continue
        if texto.lower() in ("sair", "exit", "quit"):
            print("JARVIS: Até logo, senhor.")
            break
        historico.append({"role": "user", "parts": [{"text": texto}]})
        resposta = perguntar(chave, historico)
        historico.append({"role": "model", "parts": [{"text": resposta}]})
        print(f"\nJARVIS: {resposta}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
