# JARVIS IA

Agente pessoal construído por Bruno Coelho Moraes, em fases.
Fase 3: ferramentas — hash, senha vazada (HIBP), gerar senha, data/hora.

## Como rodar

1. Pegue uma chave gratuita em https://aistudio.google.com/apikey
2. Crie um arquivo `.env` nesta pasta com:
   ```
   GEMINI_API_KEY=sua_chave_aqui
   ```
3. Instale a dependência e rode:
   ```bash
   pip install requests
   python3 jarvis.py
   ```

⚠️ Nunca suba o `.env` pro GitHub nem cole a chave em chat/print.

## Roadmap

- [x] Fase 1 — cérebro + personalidade (chat no terminal)
- [x] Fase 2 — memória das conversas entre sessões
- [x] Fase 3 — ferramentas (web, hash, vazamento de senha)
- [ ] Fase 4 — interface web
- [ ] Fase 5 — app mobile
