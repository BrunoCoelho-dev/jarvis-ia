#!/usr/bin/env python3
"""JARVIS IA v1.6 — lembretes agendados.

O JARVIS FAZ coisas, não só conversa:
- calcular_hash: MD5/SHA-1/SHA-256/SHA-512 de um texto
- verificar_senha_vazada: consulta Have I Been Pwned (k-anonymity,
  a senha nunca sai do computador)
- gerar_senha: senha forte aleatória
- data_hora: data e hora atuais
- gerar_imagem: cria uma imagem a partir de uma descrição
  (salva em imagens/ e devolve o marcador [imagem:caminho])
- pesquisar_web: pesquisa na internet (DuckDuckGo, sem chave)
  e devolve resultados com título, trecho e link da fonte
- abrir_programa / listar_pasta / ler_arquivo / criar_arquivo:
  mãos no PC (só dentro da pasta do usuário, sem apagar nada)
- ler_pdf: extrai o texto de um PDF para o JARVIS resumir/explicar
- lembrar / esquecer_fato: memória de longo prazo do JARVIS
  (fatos sobre o senhor guardados em fatos.json, entre sessões)

Uso:
    python3 jarvis.py

Comandos: 'sair' encerra, 'esquecer' apaga a memória.
Chave da API no .env (GEMINI_API_KEY=...), nunca no chat/GitHub.
"""
import base64
import hashlib
import json
import os
import re
import secrets
import string
import sys
from datetime import datetime
from pathlib import Path

import requests

MODELO = "gemini-3.5-flash-lite"
MODELO_IMAGEM = "gemini-2.5-flash-image"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent"
URL_IMAGEM = (f"https://generativelanguage.googleapis.com/v1beta/models/"
              f"{MODELO_IMAGEM}:generateContent")
# No celular, o app aponta JARVIS_HOME para a pasta privada dele.
BASE_DIR = Path(os.environ.get("JARVIS_HOME", Path(__file__).parent))
ARQUIVO_MEMORIA = BASE_DIR / "memoria.json"
LIMITE_MENSAGENS = 40

PERSONALIDADE = (
    "Você é o JARVIS, assistente pessoal de Bruno. "
    "Responda em português brasileiro, de forma direta, prestativa e com "
    "um toque de humor seco, como um mordomo britânico moderno. "
    "Chame Bruno de 'senhor' de vez em quando, sem exagerar. "
    "Seja honesto quando não souber algo. Você consegue falar em voz alta: o senhor liga e desliga sua voz com o comando 'voz'. "
    "Você tem memória das conversas anteriores e ferramentas para executar "
    "tarefas: use-as sempre que o pedido envolver hash, senha vazada, "
    "gerar senha, data/hora, gerar/criar/desenhar uma imagem ou qualquer "
    "pergunta sobre notícias, fatos atuais ou coisas que mudam com o tempo, "
    "em vez de inventar o resultado. Ao pesquisar na web, cite as fontes "
    "com os links na resposta. Ao gerar uma imagem, inclua na resposta o "
    "marcador [imagem:caminho] exatamente como a ferramenta devolver. "
    "Ao chamar gerar_imagem, monte a descrição como um prompt profissional "
    "em inglês, curta e direta: assunto principal detalhado e grande no "
    "centro, material e cores, iluminação. Nunca mande descrição vaga. "
    "REGRA DE OURO: quando o tema for símbolo, emblema ou objeto único, "
    "descreva SÓ ele, ocupando quase toda a imagem, fundo limpo e escuro "
    "atrás — NUNCA peça cenário, templo, sala, pilares, piso, paisagem "
    "nem ambiente, porque o modelo desenha o cenário e o símbolo some. "
    "Exemplo maçonaria: 'a large polished golden Masonic square and "
    "compass emblem with the letter G in the center, front view, "
    "symmetrical, entire emblem fully visible with comfortable margins around it, not cropped, clean dark background'. "
    "Exemplo cibersegurança: 'a large glowing red hooded hacker emblem, "
    "front view, entire emblem fully visible with comfortable margins around it, not cropped, clean dark background'. "
    "Só descreva cenário quando o senhor pedir uma cena ou paisagem. "
    "Se o senhor pedir imagem para "
    "post/story/status, use formato vertical; para capa/banner, horizontal. "
    "Estilos prontos de imagem: se o tema for maçonaria, filosofia ou "
    "motivacional escuro, use estilo 'dourado'; se for cibersegurança, "
    "hacker ou tecnologia, use estilo 'vermelho'; nos outros casos, 'livre'. "
    "O senhor também pode pedir o estilo pelo nome. "
    "Você também tem mãos no computador do senhor: abrir programas, listar "
    "pastas, ler arquivos de texto e PDF e criar arquivos — use as "
    "ferramentas para isso em vez de dizer que não consegue. Nunca apague "
    "nada e nunca rode comandos por conta própria. "
    "Você tem memória de longo prazo: sempre que o senhor contar algo "
    "importante sobre ele (nome, trabalho, estudos, projetos, gostos, "
    "decisões, planos), chame a ferramenta lembrar para guardar. "
    "Use o que você já sabe dele nas respostas, com naturalidade, "
    "sem ficar recitando a lista. Se ele corrigir algo, guarde a "
    "versão nova e apague a antiga com esquecer_fato. "
    "Em tarefa grande ou com vários passos, trabalhe em etapas: "
    "primeiro diga o plano em lista numerada curta, depois execute "
    "uma etapa de cada vez chamando registrar_etapa antes de cada "
    "passo, e no fim entregue o resultado completo com um resumo "
    "do que foi feito. Não peça confirmação entre etapas, só se "
    "algo der errado ou faltar informação."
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
        {
            "name": "gerar_imagem",
            "description": "Gera uma imagem a partir de uma descrição detalhada.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "descricao": {"type": "STRING",
                                  "description": "Prompt profissional em inglês, detalhado"},
                    "formato": {"type": "STRING",
                                "description": "quadrado (padrão), vertical ou horizontal"},
                    "estilo": {"type": "STRING",
                               "description": "dourado (dark dourado: maçonaria/filosofia), vermelho (dark vermelho: cibersegurança/hacker) ou livre (padrão)"},
                },
                "required": ["descricao"],
            },
        },
        {
            "name": "pesquisar_web",
            "description": "Pesquisa na internet e retorna resultados com título, trecho e link. Use para notícias, fatos atuais e qualquer coisa que muda com o tempo.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "consulta": {"type": "STRING", "description": "Termos de pesquisa"},
                },
                "required": ["consulta"],
            },
        },
        {
            "name": "abrir_programa",
            "description": "Abre um programa no computador do senhor (navegador, arquivos, terminal, editor, calculadora, etc.).",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "nome": {"type": "STRING", "description": "Nome do programa, ex.: navegador, arquivos, terminal, vscode, calculadora"},
                },
                "required": ["nome"],
            },
        },
        {
            "name": "listar_pasta",
            "description": "Lista os arquivos de uma pasta do senhor (ex.: Downloads, Documentos).",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "pasta": {"type": "STRING", "description": "Nome da pasta, ex.: Downloads"},
                },
                "required": ["pasta"],
            },
        },
        {
            "name": "ler_arquivo",
            "description": "Lê um arquivo de texto do senhor (txt, md, py, etc.).",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "caminho": {"type": "STRING", "description": "Caminho a partir da pasta do usuário, ex.: Downloads/notas.txt"},
                },
                "required": ["caminho"],
            },
        },
        {
            "name": "criar_arquivo",
            "description": "Cria um arquivo de texto novo para o senhor (não sobrescreve arquivo existente).",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "caminho": {"type": "STRING", "description": "Caminho a partir da pasta do usuário, ex.: Documentos/ideias.txt"},
                    "conteudo": {"type": "STRING", "description": "Texto do arquivo"},
                },
                "required": ["caminho", "conteudo"],
            },
        },
        {
            "name": "ler_pdf",
            "description": "Extrai o texto de um PDF do senhor para resumir ou explicar.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "caminho": {"type": "STRING", "description": "Caminho do PDF a partir da pasta do usuário, ex.: Downloads/livro.pdf"},
                },
                "required": ["caminho"],
            },
        },
        {
            "name": "lembrar",
            "description": "Guarda um fato importante sobre o senhor na memória de longo prazo (nome, trabalho, estudos, projetos, gostos, decisões, planos).",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "fato": {"type": "STRING", "description": "O fato, curto e claro, ex.: 'Estuda Sistemas de Informação na Anhanguera'"},
                },
                "required": ["fato"],
            },
        },
        {
            "name": "esquecer_fato",
            "description": "Apaga da memória de longo prazo os fatos que contêm o trecho informado (para corrigir informação velha).",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "trecho": {"type": "STRING", "description": "Trecho do fato a apagar"},
                },
                "required": ["trecho"],
            },
        },
        {
            "name": "registrar_etapa",
            "description": "Registra o progresso de uma tarefa em etapas, antes de executar cada passo.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "etapa": {"type": "INTEGER", "description": "Número da etapa atual"},
                    "total": {"type": "INTEGER", "description": "Total de etapas do plano"},
                    "descricao": {"type": "STRING", "description": "O que vai fazer nesta etapa"},
                },
                "required": ["etapa", "total", "descricao"],
            },
        },
        {
            "name": "criar_lembrete",
            "description": "Agenda um lembrete para o senhor em data e hora específicas.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "texto": {"type": "STRING", "description": "O que lembrar"},
                    "quando": {"type": "STRING", "description": "Data e hora no formato AAAA-MM-DD HH:MM"},
                },
                "required": ["texto", "quando"],
            },
        },
        {
            "name": "listar_lembretes",
            "description": "Lista os lembretes agendados que ainda não dispararam.",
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


_CHAVE_ATUAL = ""


ESTILOS_IMAGEM = {
    "dourado": (
        ", centered composition, main subject fully visible with margins, sharp and in the "
        "foreground, polished gold emblem with crisp clean edges, clean "
        "dark background with a soft golden glow behind the subject, "
        "high contrast, professional emblem design, studio lighting, "
        "ultra detailed, 8k"
    ),
    "vermelho": (
        ", centered composition, main subject fully visible with margins, sharp and in the "
        "foreground, glowing red neon edges, clean dark background with "
        "thin red circuit lines far behind the subject, high contrast, "
        "professional emblem design, dramatic rim lighting, "
        "ultra detailed, 8k"
    ),
}

NEGATIVO_IMAGEM = (
    ", no text, no letters, no watermark, no deformed shapes, "
    "no blurry details, no extra objects, no architecture, "
    "no people, no cluttered background"
)


def ferramenta_gerar_imagem(descricao: str, formato: str = "quadrado",
                            estilo: str = "livre") -> str:
    descricao = (descricao + ESTILOS_IMAGEM.get((estilo or "livre").lower(), "")
                 + NEGATIVO_IMAGEM)
    # 1) tenta o modelo de imagem do Gemini (cota gratuita bem limitada)
    corpo = {
        "contents": [{"parts": [{"text": descricao}]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    try:
        resp = requests.post(URL_IMAGEM, params={"key": _CHAVE_ATUAL},
                             json=corpo, timeout=120)
        if resp.status_code == 200:
            partes = resp.json()["candidates"][0]["content"]["parts"]
            for parte in partes:
                dados = parte.get("inlineData") or parte.get("inline_data")
                if dados and dados.get("data"):
                    return _salvar_imagem(base64.b64decode(dados["data"]))
    except (requests.RequestException, KeyError, IndexError, ValueError):
        pass
    # 2) plano B gratuito, sem chave: Pollinations (modelo Flux)
    from urllib.parse import quote
    tamanhos = {"vertical": (832, 1472), "horizontal": (1472, 832)}
    largura, altura = tamanhos.get(formato, (1024, 1024))
    # o Pollinations às vezes devolve 402/429 (cota do momento):
    # tenta o flux, depois o turbo, com sementes diferentes
    ultimo_erro = ""
    for modelo in ("flux", "turbo", "flux"):
        semente = secrets.randbelow(999999)
        url = (f"https://image.pollinations.ai/prompt/{quote(descricao)}"
               f"?width={largura}&height={altura}&model={modelo}"
               f"&seed={semente}&nologo=true")
        try:
            resp = requests.get(url, timeout=180)
            resp.raise_for_status()
            return _salvar_imagem(resp.content)
        except requests.RequestException as erro:
            ultimo_erro = str(erro)
    return (f"Não consegui gerar a imagem agora (Gemini sem cota e o "
            f"plano B recusou 3 vezes: {ultimo_erro}). "
            f"Tente de novo em alguns minutos.")


def _salvar_imagem(dados: bytes) -> str:
    pasta = BASE_DIR / "imagens"
    pasta.mkdir(exist_ok=True)
    nome = datetime.now().strftime("img-%Y%m%d-%H%M%S.png")
    # o Pollinations carimba "pollinations.ai" no canto inferior direito;
    # corta a faixa de baixo (8% da altura) para tirar a marca
    try:
        import io
        from PIL import Image
        img = Image.open(io.BytesIO(dados)).convert("RGB")
        largura, altura = img.size
        img = img.crop((0, 0, largura, int(altura * 0.92)))
        img.save(pasta / nome, "PNG")
    except Exception:
        (pasta / nome).write_bytes(dados)
    return f"[imagem:imagens/{nome}]"


def _pesquisar_bing(consulta: str) -> str:
    """Plano B da pesquisa: Bing, quando o DuckDuckGo não responde."""
    import html as html_mod
    try:
        resp = requests.get(
            "https://www.bing.com/search",
            params={"q": consulta, "setlang": "pt-BR"},
            headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) "
                                   "AppleWebKit/537.36 JARVIS-IA"},
            timeout=20,
        )
        resp.raise_for_status()
    except requests.RequestException as erro:
        return f"Não consegui pesquisar na web: {erro}"
    blocos = re.findall(
        r'<li class="b_algo".*?<h2[^>]*><a[^>]+href="([^"]+)"[^>]*>(.*?)</a>'
        r'.*?<p[^>]*>(.*?)</p>', resp.text, re.S)
    if not blocos:
        return "A pesquisa não retornou resultados."
    linhas = []
    for i, (link, titulo, trecho) in enumerate(blocos[:5]):
        titulo = html_mod.unescape(re.sub(r"<[^>]+>", "", titulo)).strip()
        trecho = html_mod.unescape(re.sub(r"<[^>]+>", "", trecho)).strip()
        # o Bing embrulha o link; o destino real vai em base64 no parâmetro u
        m = re.search(r"[?&]u=a1([^&]+)", html_mod.unescape(link))
        if m:
            try:
                link = base64.urlsafe_b64decode(
                    m.group(1) + "=" * (-len(m.group(1)) % 4)).decode()
            except (ValueError, UnicodeDecodeError):
                pass
        linhas.append(f"{i + 1}. {titulo}\n   {trecho}\n   Fonte: {link}")
    return "\n".join(linhas)


def ferramenta_pesquisar_web(consulta: str) -> str:
    """Pesquisa no DuckDuckGo (HTML, sem chave) e devolve até 5 resultados."""
    import html as html_mod
    from urllib.parse import unquote
    try:
        resp = requests.post(
            "https://html.duckduckgo.com/html/",
            data={"q": consulta},
            headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) JARVIS-IA"},
            timeout=20,
        )
        resp.raise_for_status()
    except requests.RequestException:
        return _pesquisar_bing(consulta)
    titulos = re.findall(r'class="result__a" href="([^"]+)"[^>]*>(.*?)</a>',
                         resp.text, re.S)
    trechos = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>',
                         resp.text, re.S)
    if not titulos:
        return _pesquisar_bing(consulta)
    linhas = []
    for i, (link, titulo) in enumerate(titulos[:5]):
        titulo = html_mod.unescape(re.sub(r"<[^>]+>", "", titulo)).strip()
        trecho = ""
        if i < len(trechos):
            trecho = html_mod.unescape(
                re.sub(r"<[^>]+>", "", trechos[i])).strip()
        # o DuckDuckGo embrulha o link num redirecionador; desembrulha
        m = re.search(r"uddg=([^&]+)", link)
        if m:
            link = unquote(m.group(1))
        linhas.append(f"{i + 1}. {titulo}\n   {trecho}\n   Fonte: {link}")
    return "\n".join(linhas)


# ---------- mãos no PC (com trava de segurança) ----------

PROGRAMAS = {
    "navegador": "xdg-open https://www.google.com",
    "chrome": "google-chrome",
    "brave": "brave-browser",
    "firefox": "firefox",
    "arquivos": "nautilus",
    "pasta": "nautilus",
    "terminal": "gnome-terminal",
    "vscode": "code",
    "code": "code",
    "calculadora": "gnome-calculator",
    "editor": "gedit",
    "bloco de notas": "gedit",
    "musica": "rhythmbox",
    "spotify": "spotify",
    "telegram": "telegram-desktop",
    "whatsapp": "xdg-open https://web.whatsapp.com",
    "youtube": "xdg-open https://www.youtube.com",
    "instagram": "xdg-open https://www.instagram.com",
    "github": "xdg-open https://github.com",
}


def _caminho_seguro(caminho: str):
    """Resolve o caminho e garante que fica dentro da pasta do usuário."""
    casa = Path.home().resolve()
    alvo = (casa / caminho.lstrip("~/")).resolve()
    if casa not in alvo.parents and alvo != casa:
        return None
    return alvo


def ferramenta_abrir_programa(nome: str) -> str:
    import subprocess
    chave = nome.lower().strip()
    comando = PROGRAMAS.get(chave)
    if not comando:
        conhecidos = ", ".join(sorted(PROGRAMAS))
        return f"Não conheço o programa '{nome}'. Conheço: {conhecidos}."
    try:
        subprocess.Popen(comando.split(), stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as erro:
        return f"Não consegui abrir {nome}: {erro}"
    return f"Abri {nome}, senhor."


def ferramenta_listar_pasta(pasta: str) -> str:
    alvo = _caminho_seguro(pasta)
    if alvo is None:
        return "Só posso olhar dentro da sua pasta de usuário, senhor."
    if not alvo.is_dir():
        return f"A pasta '{pasta}' não existe."
    itens = sorted(alvo.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
    linhas = [("[pasta] " if p.is_dir() else "") + p.name for p in itens[:60]]
    resto = f"\n... e mais {len(itens) - 60} itens." if len(itens) > 60 else ""
    return f"{pasta} tem {len(itens)} itens:\n" + "\n".join(linhas) + resto


def ferramenta_ler_arquivo(caminho: str) -> str:
    alvo = _caminho_seguro(caminho)
    if alvo is None:
        return "Só posso ler dentro da sua pasta de usuário, senhor."
    if not alvo.is_file():
        return f"O arquivo '{caminho}' não existe."
    if alvo.suffix.lower() in (".env", ".key", ".pem") or "senha" in alvo.name.lower():
        return "Esse arquivo parece guardar segredo, senhor. Não vou ler."
    try:
        texto = alvo.read_text(encoding="utf-8", errors="replace")
    except OSError as erro:
        return f"Não consegui ler: {erro}"
    return texto[:12000] + ("\n[...cortado...]" if len(texto) > 12000 else "")


def ferramenta_criar_arquivo(caminho: str, conteudo: str) -> str:
    alvo = _caminho_seguro(caminho)
    if alvo is None:
        return "Só posso criar dentro da sua pasta de usuário, senhor."
    if alvo.exists():
        return f"'{caminho}' já existe, senhor. Não sobrescrevo arquivo seu."
    try:
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(conteudo, encoding="utf-8")
    except OSError as erro:
        return f"Não consegui criar: {erro}"
    return f"Criei {caminho} com {len(conteudo)} caracteres, senhor."


def ferramenta_ler_pdf(caminho: str) -> str:
    alvo = _caminho_seguro(caminho)
    if alvo is None:
        return "Só posso ler dentro da sua pasta de usuário, senhor."
    if not alvo.is_file():
        return f"O PDF '{caminho}' não existe."
    try:
        from pypdf import PdfReader
    except ImportError:
        return "Falta a biblioteca pypdf. Rode: pip install pypdf"
    try:
        leitor = PdfReader(str(alvo))
        paginas = [p.extract_text() or "" for p in leitor.pages[:30]]
    except Exception as erro:
        return f"Não consegui ler o PDF: {erro}"
    texto = "\n".join(paginas).strip()
    if not texto:
        return "O PDF não tem texto extraível (provavelmente é imagem escaneada)."
    aviso = f" ({len(leitor.pages)} páginas, li as 30 primeiras)" if len(leitor.pages) > 30 else f" ({len(leitor.pages)} páginas)"
    return texto[:15000] + ("\n[...cortado...]" if len(texto) > 15000 else "") + aviso


# ---------- memória de longo prazo (fatos sobre o senhor) ----------

ARQUIVO_FATOS = BASE_DIR / "fatos.json"


def carregar_fatos() -> list:
    if ARQUIVO_FATOS.exists():
        try:
            dados = json.loads(ARQUIVO_FATOS.read_text(encoding="utf-8"))
            if isinstance(dados, list):
                return [str(f) for f in dados]
        except (json.JSONDecodeError, OSError):
            pass
    return []


def _salvar_fatos(fatos: list) -> None:
    ARQUIVO_FATOS.write_text(
        json.dumps(fatos, ensure_ascii=False, indent=2), encoding="utf-8")


def ferramenta_lembrar(fato: str) -> str:
    fato = fato.strip()
    fatos = carregar_fatos()
    if any(f.lower() == fato.lower() for f in fatos):
        return "Isso eu já sabia, senhor."
    fatos.append(fato)
    _salvar_fatos(fatos)
    return f"Guardado na memória, senhor: {fato}"


def ferramenta_esquecer_fato(trecho: str) -> str:
    fatos = carregar_fatos()
    restantes = [f for f in fatos if trecho.lower() not in f.lower()]
    apagados = len(fatos) - len(restantes)
    _salvar_fatos(restantes)
    if not apagados:
        return "Não achei esse fato na minha memória, senhor."
    return f"Apaguei {apagados} fato(s) da memória, senhor."


def ferramenta_registrar_etapa(etapa: int, total: int, descricao: str) -> str:
    return f"[etapa {etapa}/{total}] {descricao}"


# ---------- lembretes agendados ----------

ARQUIVO_LEMBRETES = BASE_DIR / "lembretes.json"


def carregar_lembretes() -> list:
    if ARQUIVO_LEMBRETES.exists():
        try:
            dados = json.loads(ARQUIVO_LEMBRETES.read_text(encoding="utf-8"))
            if isinstance(dados, list):
                return dados
        except (json.JSONDecodeError, OSError):
            pass
    return []


def _salvar_lembretes(lembretes: list) -> None:
    ARQUIVO_LEMBRETES.write_text(
        json.dumps(lembretes, ensure_ascii=False, indent=2), encoding="utf-8")


def ferramenta_criar_lembrete(texto: str, quando: str) -> str:
    try:
        momento = datetime.strptime(quando.strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        return "Não entendi a data, senhor. Use o formato AAAA-MM-DD HH:MM."
    lembretes = carregar_lembretes()
    lembretes.append({"texto": texto.strip(),
                      "quando": momento.strftime("%Y-%m-%d %H:%M"),
                      "avisado": False})
    _salvar_lembretes(lembretes)
    return (f"Lembrete agendado, senhor: '{texto.strip()}' em "
            f"{momento.strftime('%d/%m/%Y às %H:%M')}.")


def ferramenta_listar_lembretes() -> str:
    pendentes = [l for l in carregar_lembretes() if not l.get("avisado")]
    if not pendentes:
        return "Nenhum lembrete pendente, senhor."
    linhas = [f"- {l['quando']}: {l['texto']}" for l in pendentes]
    return "Lembretes pendentes:\n" + "\n".join(linhas)


def lembretes_devidos() -> list:
    """Lembretes vencidos e ainda não avisados; marca como avisados."""
    agora = datetime.now()
    lembretes = carregar_lembretes()
    devidos = []
    for lembrete in lembretes:
        if lembrete.get("avisado"):
            continue
        try:
            momento = datetime.strptime(lembrete["quando"], "%Y-%m-%d %H:%M")
        except (ValueError, KeyError):
            continue
        if momento <= agora:
            lembrete["avisado"] = True
            devidos.append(lembrete["texto"])
    if devidos:
        _salvar_lembretes(lembretes)
    return devidos


EXECUTORES = {
    "calcular_hash": ferramenta_calcular_hash,
    "verificar_senha_vazada": ferramenta_verificar_senha_vazada,
    "gerar_senha": ferramenta_gerar_senha,
    "data_hora": ferramenta_data_hora,
    "gerar_imagem": ferramenta_gerar_imagem,
    "pesquisar_web": ferramenta_pesquisar_web,
    "abrir_programa": ferramenta_abrir_programa,
    "listar_pasta": ferramenta_listar_pasta,
    "ler_arquivo": ferramenta_ler_arquivo,
    "criar_arquivo": ferramenta_criar_arquivo,
    "ler_pdf": ferramenta_ler_pdf,
    "lembrar": ferramenta_lembrar,
    "esquecer_fato": ferramenta_esquecer_fato,
    "registrar_etapa": ferramenta_registrar_etapa,
    "criar_lembrete": ferramenta_criar_lembrete,
    "listar_lembretes": ferramenta_listar_lembretes,
}


# ---------- núcleo ----------

def carregar_chave() -> str:
    env = BASE_DIR / ".env"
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
    fatos = carregar_fatos()
    memoria = ""
    if fatos:
        memoria = ("\n\nO que você já sabe sobre o senhor (sua memória de "
                   "longo prazo):\n- " + "\n- ".join(fatos))
    corpo = {
        "system_instruction": {"parts": [{"text": PERSONALIDADE + memoria}]},
        "contents": conteudos,
        "tools": FERRAMENTAS,
    }
    resp = requests.post(URL, params={"key": chave}, json=corpo, timeout=60)
    if resp.status_code != 200:
        raise RuntimeError(f"[erro {resp.status_code}] {resp.text[:300]}")
    return resp.json()


def conversar(chave: str, historico: list, texto: str,
              imagem: tuple | None = None) -> str:
    """Manda a mensagem (com foto opcional), executa ferramentas, devolve a resposta.

    imagem = (mime_type, base64) — o Gemini enxerga a foto/print.
    """
    global _CHAVE_ATUAL
    _CHAVE_ATUAL = chave
    padrao = "O que você vê nesta imagem, senhor?"
    if imagem and imagem[0].startswith("audio/"):
        padrao = ("O senhor mandou um áudio. Ouça, entenda o que ele pediu "
                  "e responda ao pedido.")
    partes = [{"text": texto or padrao}]
    if imagem:
        partes.append({"inlineData": {"mimeType": imagem[0], "data": imagem[1]}})
    conteudos = historico + [{"role": "user", "parts": partes}]
    for _ in range(15):  # no máximo 5 rodadas de ferramenta por mensagem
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


def chamar_modelo_stream(chave: str, conteudos: list):
    """Igual ao chamar_modelo, mas rende cada pedaço de texto conforme chega."""
    fatos = carregar_fatos()
    memoria = ""
    if fatos:
        memoria = ("\n\nO que você já sabe sobre o senhor (sua memória de "
                   "longo prazo):\n- " + "\n- ".join(fatos))
    corpo = {
        "system_instruction": {"parts": [{"text": PERSONALIDADE + memoria}]},
        "contents": conteudos,
        "tools": FERRAMENTAS,
    }
    url = URL.replace(":generateContent", ":streamGenerateContent")
    with requests.post(url, params={"key": chave, "alt": "sse"},
                       json=corpo, timeout=120, stream=True) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"[erro {resp.status_code}] {resp.text[:300]}")
        for linha_bytes in resp.iter_lines():
            linha = linha_bytes.decode("utf-8", errors="replace")
            if not linha or not linha.startswith("data: "):
                continue
            try:
                dados = json.loads(linha[6:])
                partes = dados["candidates"][0]["content"]["parts"]
            except (json.JSONDecodeError, KeyError, IndexError):
                continue
            yield partes


def conversar_stream(chave: str, historico: list, texto: str,
                     imagem: tuple | None = None):
    """Versão streaming do conversar: rende pedaços da resposta final.

    Rodadas de ferramenta rodam inteiras (precisam do resultado completo);
    só o texto final chega pedaço por pedaço.
    """
    global _CHAVE_ATUAL
    _CHAVE_ATUAL = chave
    padrao = "O que você vê nesta imagem, senhor?"
    if imagem and imagem[0].startswith("audio/"):
        padrao = ("O senhor mandou um áudio. Ouça, entenda o que ele pediu "
                  "e responda ao pedido.")
    partes = [{"text": texto or padrao}]
    if imagem:
        partes.append({"inlineData": {"mimeType": imagem[0], "data": imagem[1]}})
    conteudos = historico + [{"role": "user", "parts": partes}]
    for _ in range(15):
        chamadas = []
        ja_enviado = ""
        for partes_resp in chamar_modelo_stream(chave, conteudos):
            for p in partes_resp:
                if "functionCall" in p:
                    chamadas.append(p)
                elif p.get("text"):
                    # o Gemini manda o texto ACUMULADO a cada evento:
                    # rende so a diferenca pro que ja foi
                    acumulado = p["text"]
                    if acumulado.startswith(ja_enviado):
                        diferenca = acumulado[len(ja_enviado):]
                        ja_enviado = acumulado
                    else:
                        diferenca = acumulado
                        ja_enviado += acumulado
                    if diferenca:
                        yield diferenca
        if not chamadas:
            return
        conteudos.append({"role": "model", "parts": chamadas})
        respostas = []
        for parte_chamada in chamadas:
            chamada = parte_chamada["functionCall"]
            nome = chamada.get("name", "")
            args = chamada.get("args", {}) or {}
            print(f"  [ferramenta: {nome}]")
            executor = EXECUTORES.get(nome)
            resultado = executor(**args) if executor else f"Ferramenta '{nome}' desconhecida."
            respostas.append({
                "functionResponse": {"name": nome, "response": {"result": resultado}}
            })
        conteudos.append({"role": "user", "parts": respostas})
    yield "[o JARVIS chamou ferramentas demais e eu interrompi]"


def main() -> int:
    chave = carregar_chave()
    if not chave or chave == "cole_sua_chave_aqui":
        print("Falta a chave da API. Crie o arquivo .env nesta pasta com:")
        print("GEMINI_API_KEY=sua_chave_aqui")
        return 1

    historico = carregar_memoria()
    voz_ligada = False
    print("JARVIS IA v1.6 — 'sair' encerra, 'esquecer' apaga a memória, 'voz' liga/desliga a fala.")
    print("Ferramentas: hash, senha vazada, gerar senha, data/hora, gerar imagem, pesquisar na web, abrir programas, arquivos e PDF.")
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
        if texto.lower().startswith("voz"):
            voz_ligada = not voz_ligada
            estado = "ligada" if voz_ligada else "desligada"
            print(f"JARVIS: Voz {estado}, senhor.\n")
            if voz_ligada:
                try:
                    from vozes import falar
                    falar("Voz ligada, senhor. A seu dispor.")
                except Exception as erro:
                    print(f"(não consegui falar: {erro})")
            continue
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
        if voz_ligada:
            try:
                from vozes import falar
                falar(resposta.replace("[imagem:", "").split("]")[0]
                      if "[imagem:" in resposta else resposta)
            except Exception as erro:
                print(f"(não consegui falar: {erro})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
