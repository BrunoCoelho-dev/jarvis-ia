#!/usr/bin/env python3
"""JARVIS IA — módulo de voz (fase 7, parte 1: testar vozes).

Usa o edge-tts (grátis, vozes neurais da Microsoft) para o JARVIS falar.
Testar todas as vozes em português:
    python3 vozes.py testar
Falar um texto com uma voz:
    python3 vozes.py falar "Boa noite, senhor." pt-BR-AntonioNeural
Gravar a própria voz (amostra para clonagem na parte 2):
    python3 vozes.py gravar
"""
import asyncio
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).parent
PASTA_AMOSTRAS = BASE / "amostras-voz"
FRASE_TESTE = ("Boa noite, senhor. Sou o JARVIS, seu assistente pessoal. "
               "Todos os sistemas funcionando perfeitamente.")

# Vozes neurais em português disponíveis no edge-tts
VOZES = [
    ("pt-BR-AntonioNeural", "masculina, séria — cara de mordomo"),
    ("pt-BR-FranciscaNeural", "feminina, clara e amigável"),
    ("pt-BR-ThalitaMultilingualNeural", "feminina, natural"),
    ("pt-PT-DuarteNeural", "masculina de Portugal"),
    ("pt-PT-RaquelNeural", "feminina de Portugal"),
]


async def _gerar(texto: str, voz: str, destino: Path) -> None:
    import edge_tts
    comunicador = edge_tts.Communicate(texto, voz)
    await comunicador.save(str(destino))


def gerar_audio(texto: str, voz: str, destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_gerar(texto, voz, destino))
    return destino


def tocar(arquivo: Path) -> None:
    for tocador in ("mpv", "ffplay", "mpg123", "xdg-open"):
        if shutil.which(tocador):
            cmd = [tocador, str(arquivo)]
            if tocador == "ffplay":
                cmd += ["-nodisp", "-autoexit"]
            subprocess.run(cmd, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
            return
    print(f"Áudio salvo em {arquivo} (nenhum tocador encontrado).")


def falar(texto: str, voz: str = "pt-BR-AntonioNeural") -> None:
    arquivo = gerar_audio(texto, voz, PASTA_AMOSTRAS / "fala.mp3")
    tocar(arquivo)


def testar_vozes() -> None:
    print("Gerando amostras de todas as vozes em português...\n")
    for voz, descricao in VOZES:
        arquivo = gerar_audio(FRASE_TESTE, voz,
                              PASTA_AMOSTRAS / f"{voz}.mp3")
        print(f"▶ {voz} — {descricao}")
        tocar(arquivo)
    print("\nAmostras salvas em amostras-voz/. "
          "Escolha a voz do JARVIS, senhor.")


def gravar_voz_propria(segundos: int = 30) -> None:
    """Grava uma amostra da voz do usuário para clonagem futura."""
    destino = PASTA_AMOSTRAS / "minha-voz.wav"
    destino.parent.mkdir(parents=True, exist_ok=True)
    print("Leia em voz alta, com calma, por uns 30 segundos:")
    print('"Olá, eu sou o Bruno. Esta é a minha voz, gravada para o '
          'JARVIS aprender a falar como eu. Um, dois, três, testando."')
    input("Aperte ENTER e comece a falar...")
    if shutil.which("arecord"):
        subprocess.run(["arecord", "-D", "plughw:0,0", "-d", str(segundos), "-f", "cd",
                        str(destino)])
    elif shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-y", "-f", "alsa", "-i", "default",
                        "-t", str(segundos), str(destino)])
    else:
        print("Nenhum gravador encontrado. Instale: sudo apt install alsa-utils")
        return
    print(f"Voz gravada em {destino}. Na parte 2 a gente clona ela.")


if __name__ == "__main__":
    comando = sys.argv[1] if len(sys.argv) > 1 else "testar"
    if comando == "testar":
        testar_vozes()
    elif comando == "falar":
        texto = sys.argv[2] if len(sys.argv) > 2 else FRASE_TESTE
        voz = sys.argv[3] if len(sys.argv) > 3 else "pt-BR-AntonioNeural"
        falar(texto, voz)
    elif comando == "gravar":
        gravar_voz_propria()
    else:
        print(__doc__)
