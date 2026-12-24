# Modo offline/local (sem login)

O **modo local** roda o Respostas de Nimb inteiro no seu computador, **sem login** e **sem deploy**. A única chamada para fora é a da LLM (API do DeepSeek), que gera as respostas e passa pelas revisões do harness (Medidor de Caos). A busca nos livros (Ollama + banco vetorial) roda na sua máquina.

Ele é ligado por uma variável (`LOCAL_MODE=true`) e pode ser desligado a qualquer momento, voltando ao login com Google. Nenhum código de login foi apagado.

---

## 1. Resumo: como usar

**Pré-requisitos:** Python 3.14, Node 24, Ollama e uma API key do DeepSeek. Detalhes de instalação em [GUIA_EXECUCAO_LOCAL.md](GUIA_EXECUCAO_LOCAL.md).

1. **Instale** (uma vez), na raiz do projeto:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1      # Windows
   bash scripts/setup.sh                                           # Linux / macOS
   ```

2. **Configure o `backend/.env`** (o setup cria o arquivo a partir do `backend/.env.example`):

   ```ini
   API_HOST=127.0.0.1
   LOCAL_MODE=true
   LOCAL_USER_EMAIL=local@nimb.local     # só identifica suas conversas no banco
   LOCAL_USER_NAME=Jogador local
   LLM_DEEPSEEK_API=sk-...               # sua chave do DeepSeek
   ```

   No modo local, `GOOGLE_CLIENT_ID`, `ADMIN_EMAILS`, `ALLOWLIST_ENABLED`, `REGISTRATION_ENABLED` e `DEV_LOGIN_ENABLED` são ignorados.

3. **Gere o banco vetorial do livro** (uma vez). Veja a seção 3.

4. **Suba o sistema**, em dois terminais com o `.venv` ativo:

   ```powershell
   cd backend; uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   cd "frontend\V2 - front Studio"; npm run dev
   ```

   Se você usa o script `Iniciar-Nimb.bat` / `.claude\skills\iniciar-nimb\iniciar.ps1`, ele faz os dois passos e abre o navegador.

5. **Abra http://localhost:3000.** O terminal abre direto, sem tela de login. Na primeira vez, cadastre a conexão com a LLM em **Conectar LLM**, a menos que `LLM_DEEPSEEK_API` já esteja no `.env`.

Ao subir, o log da API mostra:

```text
WARNING:  [nimb] LOCAL_MODE: sem login, usuário local local@nimb.local (admin), só para 127.0.0.1. Não use em servidor.
```

---

## 2. Como o modo local se comporta

| Item | Com login (`LOCAL_MODE=false`) | Modo local (`LOCAL_MODE=true`) |
|---|---|---|
| Entrada | Tela de login com Google | Abre direto o terminal |
| Usuário | Conta Google de cada pessoa | Um usuário local fixo (`LOCAL_USER_EMAIL`), criado no banco na primeira requisição |
| Papel | `user` ou `admin` | Sempre `admin`: sem limite diário de mensagens e com acesso a Ajustes especiais e Conectar LLM |
| Livros | Liberados após enviar o PDF ou pela liberação de um admin | Todos os livros do `vector_store/catalog.json` liberados, sem enviar o PDF |
| Quem acessa | Qualquer pessoa autorizada que alcance o servidor | Só o próprio computador (`127.0.0.1` / `::1`). Outro aparelho recebe **403** |
| Rotas `/api/auth/google`, `dev-login`, `signup`, `logout`, `logout-all`, `DELETE /api/auth/me` | Funcionam | Respondem **404** |
| Minha conta | Sair, Sessões, Excluir conta, Lista de acesso, Usuários | Esses botões e painéis ficam ocultos. Perfil, sons, agradecimentos e Ajustes especiais continuam |
| Chamadas externas | Google Identity, Google Fonts, DeepSeek | DeepSeek e Google Fonts (só as fontes da tela; não envia dados do projeto) |

### Proteções de "só localhost"

O acesso de outros aparelhos é bloqueado em três camadas:

1. **API (uvicorn):** sobe com `--host 127.0.0.1`. Outro aparelho da rede nem consegue abrir conexão.
2. **Front (Vite):** `npm run dev` agora usa `--host=127.0.0.1`. Antes usava `0.0.0.0`, que expunha a porta 3000 na rede.
3. **Código:** mesmo se a API for iniciada com `--host 0.0.0.0` por engano, no modo local qualquer requisição de IP fora do loopback recebe **403** (`app/core/local_mode.py`).

> **Não ligue `LOCAL_MODE` num servidor.** Quem alcança a API no modo local é administrador. Atrás de um proxy (Caddy, Docker), a requisição chega com o IP do proxy e é recusada com 403, mas o modo local foi feito só para uso no próprio computador.

### Sem deploy

- **O deploy automático foi removido:** o `.github/workflows/cd.yml` não existe mais. O GitHub Actions só roda o CI (testes, lint, build e auditoria) em PRs e em push para `develop` e `main`, e nada é publicado na AWS. Para reativar o deploy, recupere o arquivo do histórico (`git checkout <commit-anterior> -- .github/workflows/cd.yml`) e volte o `workflow_call` no `ci.yml`.
- A pasta `deploy/` (Docker, Caddy, EC2) não é usada no modo local.
- O `backend/.env`, o banco (`backend/data/`) e o `vector_store/` estão no `.gitignore`: chaves, conversas e livros nunca vão para o Git.

---

## 3. Banco vetorial: o repositório traz só a estrutura

Quem baixa o projeto **não recebe nenhum livro**. O `vector_store/` está no `.gitignore`, porque o conteúdo dos livros tem direitos autorais. O repositório traz só o construtor (`backend/vector_builder/`), que gera o banco a partir do **seu** PDF.

No modo local, todo livro que você construir entra no catálogo e fica liberado na hora, sem enviar o PDF pela tela.

Com o `.venv` ativo e o Ollama aberto (`ollama pull bge-m3` na primeira vez), dentro de `backend/`:

```powershell
python -m vector_builder build "C:\Livros\T20 Basico.pdf" --id t20-basico --title "Tormenta20 - Livro Básico" --dry-run   # revisa os trechos
python -m vector_builder build "C:\Livros\T20 Basico.pdf" --id t20-basico --title "Tormenta20 - Livro Básico"             # constrói
python -m vector_builder list                                                                                              # confere
```

Estrutura gerada (fora do Git):

```text
vector_store/
├── catalog.json              # livros do catálogo (no modo local, todos liberados)
└── books/<id>/               # banco Chroma + manifest.json do livro
backend/data/
├── nimb.db                   # SQLite: usuário local, conversas, conexão LLM (chave criptografada)
├── secret.key                # chave de criptografia gerada na 1ª subida
└── tesouro/<id>.sqlite       # tabelas de tesouro, refeitas pela API a partir do livro
```

Para usar a API já rodando, reinicie-a ou espere alguns segundos: o catálogo é relido quando o `catalog.json` muda. Mais opções (perfil tipográfico, avaliação, embeddings sem Ollama) estão em [backend/vector_builder/README.md](backend/vector_builder/README.md).

---

## 4. O que foi alterado (branch `feat/modo-offline`)

### Backend

| Arquivo | Mudança |
|---|---|
| `backend/app/core/local_mode.py` | **Novo.** `enabled()`, `is_local_client()`, `local_user()` (cria ou corrige o usuário local como admin e recusa IP fora do loopback com 403) e `block_in_local_mode()` (404 nas rotas de login) |
| `backend/app/core/config.py` | Novas variáveis `LOCAL_MODE` (padrão `false`), `LOCAL_USER_EMAIL`, `LOCAL_USER_NAME` |
| `backend/app/core/deps.py` | `get_current_user` devolve o usuário local quando `LOCAL_MODE=true`. Sem cookie, sem sessão, sem lista de acesso |
| `backend/app/core/middleware.py` | Upload de livro e de som: no modo local, troca a exigência de sessão válida pela regra "só o próprio computador" |
| `backend/app/repositories/book_repository.py` | `list_access`, `has_access` e `has_any_access` consideram todos os livros do catálogo liberados. Nada é gravado em `book_access` |
| `backend/app/routers/auth.py` | Rotas de login, inscrição, logout e exclusão de conta respondem 404 no modo local |
| `backend/app/controllers/auth_controller.py`, `backend/app/schemas/auth.py` | `GET /api/auth/config` passa a devolver `localMode` |
| `backend/app/main.py` | Aviso no log ao subir no modo local. Os avisos de login com Google só aparecem fora dele |
| `backend/.env.example` | Seção "Modo local/offline" e `API_HOST=127.0.0.1` |
| `backend/tests/test_local_mode.py` | **Novo.** Testes do modo local: sem login, admin, 403 de outro IP, 404 nas rotas de login, livros liberados, padrão desligado |
| `backend/tests/conftest.py` | Fixa `LOCAL_MODE=false` e `DEV_LOGIN_ENABLED=false` nos testes, para o `backend/.env` da máquina não interferir |
| `backend/tests/test_auth_google.py` | A resposta de `/api/auth/config` agora inclui `localMode` |

### Front-end (`frontend/V2 - front Studio`)

| Arquivo | Mudança |
|---|---|
| `src/types/index.ts` | `AuthConfig.localMode` |
| `src/App.tsx` | No modo local, abre direto o terminal (sem `LoginScreen`) e ignora o evento de sessão expirada (401) |
| `src/Terminal.tsx` | Repassa `localMode` para Minha conta |
| `src/components/auth/AccountScreen.tsx` | No modo local, oculta Sair, Sessões, Excluir conta, Lista de acesso e Usuários |
| `package.json` | `npm run dev` com `--host=127.0.0.1` (antes `0.0.0.0`) |
| `vite.config.ts`, `.env.example` | Proxy padrão para `http://127.0.0.1:8000` (antes `localhost`, que pode resolver para IPv6 `::1`) |

### Scripts

| Arquivo | Mudança |
|---|---|
| `scripts/setup.ps1`, `scripts/setup.sh` | Não avisam sobre `GOOGLE_CLIENT_ID` vazio quando `LOCAL_MODE=true`. O passo "Suba a API" mostra `--host 127.0.0.1` |
| `.claude/skills/iniciar-nimb/iniciar.ps1` (**fora do Git**, só na máquina) | Não avisa mais sobre `GOOGLE_CLIENT_ID`. Sobe a API com `--host 127.0.0.1` (antes `0.0.0.0`) e informa quando o modo local está ligado |

---

## 5. Como reverter

### Opção A: desligar o modo local (mantém o código)

1. No `backend/.env`:

   ```ini
   LOCAL_MODE=false
   GOOGLE_CLIENT_ID=<seu client id>     # obrigatório para entrar
   ADMIN_EMAILS=<seu e-mail>
   ```

2. Reinicie a API. A tela de login com Google volta, e todas as regras de antes (lista de acesso, limite diário, liberação de livros por usuário) passam a valer de novo.

O que fica do modo local no banco:

- **Usuário local:** fica na tabela `users` como admin. Se `LOCAL_USER_EMAIL` for o e-mail da sua conta Google, você continua com ela normalmente. Se for outro (ex.: `local@nimb.local`), exclua-o em **Minha conta → Usuários**.
- **Livros:** não ficam liberados. O modo local não grava nada em `book_access`, então cada usuário volta a precisar enviar o PDF ou receber a liberação de um admin.

### Opção B: remover as mudanças do código

- **Branch ainda não mesclada:** basta não mesclar ou apagar a branch:

  ```bash
  git checkout develop
  git branch -D feat/modo-offline
  ```

- **Branch já mesclada:** reverta o commit do merge:

  ```bash
  git revert -m 1 <hash-do-merge>
  ```

Depois:

- Volte `API_HOST` no `backend/.env` ao valor que você usava e apague as linhas `LOCAL_MODE`, `LOCAL_USER_EMAIL` e `LOCAL_USER_NAME`.
- No `.claude/skills/iniciar-nimb/iniciar.ps1` (fora do Git), troque `--host 127.0.0.1` por `--host 0.0.0.0` e volte o aviso para `foreach ($chave in 'GOOGLE_CLIENT_ID', 'LLM_DEEPSEEK_API')`.

### Voltar a permitir acesso pela rede (celular, outro PC)

Não recomendado no modo local, porque qualquer um na rede seria admin. Com `LOCAL_MODE=false`:

- **API:** `uvicorn ... --host 0.0.0.0`
- **Front:** `npm run dev -- --host=0.0.0.0`, ou volte o script `dev` do `package.json`

---

## 6. Testes

```powershell
cd backend
python -m pytest -m "not live_deepseek and not live_ollama"     # inclui tests/test_local_mode.py
cd "..\frontend\V2 - front Studio"; npm run lint; npm run build
```
