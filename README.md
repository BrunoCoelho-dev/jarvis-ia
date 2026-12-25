# JARVIS IA

Agente pessoal construído por Bruno Coelho Moraes, em fases.
Personalidade de mordomo britânico moderno: direto, prestativo e com humor seco.
Cérebro: API gratuita do Gemini. Interface web (Flask), app mobile (Kivy)
e terminal — o mesmo núcleo nos três.

## O que ele faz

- **Conversa com memória** — lembra das conversas anteriores entre sessões
- **Memória de longo prazo** — aprende fatos sobre o dono conversando
  (estudos, projetos, planos) e guarda em `fatos.json`, só no computador
  dele, fora do GitHub; se algo mudar, o fato velho é apagado e o novo entra
- **Ferramentas de segurança** — calcula hash (MD5/SHA-1/SHA-256/SHA-512),
  verifica se uma senha vazou (Have I Been Pwned, k-anonymity: a senha nunca
  sai do computador) e gera senhas fortes
- **Pesquisa na web** — notícias e fatos atuais com as fontes citadas
  (DuckDuckGo, sem chave; Bing como plano B)
- **Gera imagens** — a partir de uma descrição, com prompt profissional
  montado pelo próprio agente e estilos prontos: **dark dourado** e
  **dark vermelho**
- **Fala em voz alta** — voz masculina de mordomo (edge-tts), comando `voz`
  liga e desliga
- **Enxerga foto e print** — pelo botão 📎 da interface web: lê print de
  erro, foto e documento e responde sobre a imagem
- **Ouve pelo microfone** — grava a voz na interface web e manda o áudio
  pro Gemini entender e responder
- **Trabalha em etapas** — em tarefa grande, apresenta o plano numerado,
  executa um passo de cada vez registrando o progresso e entrega o
  resultado com resumo do que foi feito
- **Lembretes agendados** — "me lembra às 18h de postar o Reels": agenda
  em linguagem normal e avisa na hora na conversa (com notificação do
  navegador e voz, se estiverem ligadas) *(v1.6, em teste)*
- **Mãos no PC, com travas** — abre programas, lista pastas, lê arquivo de
  texto, cria arquivo novo e lê PDF (até 30 páginas). Só mexe dentro da
  pasta do usuário, não apaga nada, não lê `.env` nem arquivo com "senha"
  no nome e não sobrescreve arquivo que já existe
- **Interface painel** — barra lateral, atalhos de ferramentas e cartões
  na tela inicial, no estilo dos agentes modernos

## Como rodar

1. Pegue uma chave gratuita em https://aistudio.google.com/apikey
2. Crie um arquivo `.env` nesta pasta com:
   ```
   GEMINI_API_KEY=sua_chave_aqui
   ```
3. Instale as dependências e rode:
   ```bash
   pip install -r requirements.txt
   python3 jarvis.py        # terminal
   python3 web.py           # interface web em http://localhost:5000
   ```

Comandos no terminal: `sair` encerra, `esquecer` apaga a memória,
`voz` liga/desliga a fala.

⚠️ Nunca suba o `.env` pro GitHub nem cole a chave em chat/print.
A memória (`memoria.json` e `fatos.json`) também fica fora do repositório.

## Roadmap

- [x] Fase 1 — cérebro + personalidade (chat no terminal)
- [x] Fase 2 — memória das conversas entre sessões
- [x] Fase 3 — ferramentas (hash, senha vazada, gerar senha, data/hora)
- [x] Fase 4 — interface web
- [x] Fase 5 — app mobile
- [x] Fase 6 — gerar imagem
- [x] Fase 7 — voz de mordomo (edge-tts)
- [x] Fase 8 — pesquisa na web com fontes
- [x] Fase 9 — estilos prontos de imagem (dark dourado e dark vermelho)
- [x] Fase 10 — interface gráfica estilo painel
- [x] Fase 11 — mãos no PC + ler PDF
- [x] Fase 12 — memória de longo prazo (fatos sobre o dono)
- [x] Fase 13 — enxerga foto e print
- [x] Fase 14 — entrada por voz pelo microfone
- [x] Fase 15 — trabalhar em etapas (tarefa grande quebrada em passos)
- [ ] Fase 16 — lembretes agendados (em teste)
- [x] Fase 17 — interface v1.7: caixa de digitar que cresce (Enter envia, Shift+Enter quebra linha), reator central na tela inicial e histórico de conversas na barra lateral
- [x] Fase 18 — interface v1.7.3: excluir conversa do histórico, botão de copiar resposta (com plano B) e parar geração
- [x] Fase 19 — v1.8: tela limpa estilo ChatGPT e prompt de imagem sem cenário (símbolo protagonista, negativo universal)
- [x] Fase 20 — v1.9: streaming palavra por palavra (resposta nasce na tela, acentos certos, sem repetir)
- [ ] Clonagem de voz local (XTTS) — pausada, pesada pro hardware atual

---

Projeto pessoal e de portfólio, feito para estudar agentes de IA,
Python e segurança ofensiva.
