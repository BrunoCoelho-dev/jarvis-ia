# JARVIS IA

Agente pessoal construído por Bruno Coelho Moraes, em fases.
Personalidade de mordomo britânico moderno: direto, prestativo e com humor seco.
Cérebro: API gratuita do Gemini. Interface web (Flask), app mobile (Kivy)
e terminal — o mesmo núcleo nos três.

## O que ele faz

- **Conversa com memória** — lembra das conversas anteriores entre sessões
- **Ferramentas de segurança** — calcula hash (MD5/SHA-1/SHA-256/SHA-512),
  verifica se uma senha vazou (Have I Been Pwned, k-anonymity: a senha nunca
  sai do computador) e gera senhas fortes
- **Gera imagens** — a partir de uma descrição, com prompt profissional
  montado pelo próprio agente
- **Fala em voz alta** — voz masculina de mordomo (edge-tts), comando `voz`
  liga e desliga
- **Pesquisa na web** — notícias e fatos atuais com as fontes citadas
  (DuckDuckGo, sem chave; Bing como plano B)

## Como rodar

1. Pegue uma chave gratuita em https://aistudio.google.com/apikey
2. Crie um arquivo `.env` nesta pasta com:
   ```
   GEMINI_API_KEY=sua_chave_aqui
   ```
3. Instale as dependências e rode:
   ```bash
   pip install requests edge-tts
   python3 jarvis.py        # terminal
   python3 web.py           # interface web em http://localhost:5000
   ```

Comandos no terminal: `sair` encerra, `esquecer` apaga a memória,
`voz` liga/desliga a fala.

⚠️ Nunca suba o `.env` pro GitHub nem cole a chave em chat/print.

## Roadmap

- [x] Fase 1 — cérebro + personalidade (chat no terminal)
- [x] Fase 2 — memória das conversas entre sessões
- [x] Fase 3 — ferramentas (hash, senha vazada, gerar senha, data/hora)
- [x] Fase 4 — interface web
- [x] Fase 5 — app mobile
- [x] Fase 6 — gerar imagem
- [x] Fase 7 — voz de mordomo (edge-tts)
- [x] Fase 8 — pesquisa na web com fontes
- [ ] Clonagem de voz local (XTTS) — pausada, pesada pro hardware atual
- [ ] Entrada por voz (falar com o JARVIS)

---

Projeto pessoal e de portfólio, feito para estudar agentes de IA,
Python e segurança ofensiva.
