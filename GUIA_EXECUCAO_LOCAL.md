# Guia rápido: rodar o Respostas de Nimb na sua máquina

Passo a passo simplificado para subir o sistema localmente. Detalhes completos no [README](README.md).

> **Sem login, só no seu computador?** Use o modo local (`LOCAL_MODE=true`): veja [MODO_OFFLINE.md](MODO_OFFLINE.md).

---

## 1. Requisitos mínimos

| O quê | Versão | Para quê |
|---|---|---|
| Python | 3.14 (mínimo 3.12) | API (FastAPI) e construtor do banco vetorial |
| Node.js | 24 (`>=24.20 <25`) | tela (React + Vite) |
| Ollama | 0.40.10 | gera os embeddings `bge-m3` (busca nos livros) |
| Git | qualquer | clonar o repositório |
| Conta Google Cloud | — | **Client ID** do login com Google (único jeito de entrar) |
| Conta DeepSeek com saldo | — | **API key** da LLM que responde |
| PDF do *Tormenta20 — Livro Básico* | — | montar o banco vetorial e liberar o livro na tela |

Máquina: ~4 GB de RAM livres e ~3 GB de disco (modelo `bge-m3` ~1,2 GB + dependências).

> Sem o PDF do livro o sistema sobe e o login funciona, mas o chat recusa as perguntas: toda resposta precisa de um livro liberado.

---

## 2. Instalação e execução

### 2.1 Instalar os requisitos

**Windows (PowerShell):**

```powershell
winget install -e --id Git.Git
winget install -e --id Python.Python.3.14
winget install -e --id OpenJS.NodeJS.LTS
winget install -e --id Ollama.Ollama
```

**Linux / macOS:**

```bash
# Python 3.14 e Node 24 pelo gerenciador do sistema (apt, brew, pyenv, nvm...)
curl -fsSL https://ollama.com/install.sh | sh     # Linux
brew install ollama                               # macOS
```

Feche e abra o terminal depois de instalar, para o `PATH` atualizar.

### 2.2 Clonar e instalar o projeto

```bash
git clone https://github.com/radsrei/PAC-Resposta-de-Nimb.git
cd PAC-Resposta-de-Nimb
```

O script de setup cria o `.venv`, instala backend, construtor e front, baixa o `bge-m3` no Ollama e cria o `backend/.env`:

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

```bash
# Linux / macOS
bash scripts/setup.sh
```

<details>
<summary>Prefere fazer à mão?</summary>

```bash
python -m venv .venv
.venv\Scripts\activate                                   # Linux/macOS: source .venv/bin/activate
pip install -U pip
pip install -r backend/requirements.txt
pip install -r backend/vector_builder/requirements.txt
ollama pull bge-m3
copy backend\.env.example backend\.env                   # Linux/macOS: cp backend/.env.example backend/.env
cd "frontend/V2 - front Studio" && npm ci && cd ../..
```
</details>

### 2.3 Configurar o `backend/.env`

Preencha estas quatro linhas (o resto já vem com valores padrão):

```ini
GOOGLE_CLIENT_ID=xxxx.apps.googleusercontent.com
LLM_DEEPSEEK_API=sk-...
ADMIN_EMAILS=seu.email@gmail.com
ENABLE_DOCS=true          # Swagger em http://localhost:8000/docs (só na sua máquina)
```

- **`ADMIN_EMAILS` é essencial:** a lista de acesso vem ligada (`ALLOWLIST_ENABLED=true`) e a primeira conta *não* vira admin. Sem o seu e-mail aqui, você não entra.
- **Como obter o `GOOGLE_CLIENT_ID`:**
  1. [console.cloud.google.com](https://console.cloud.google.com) → **APIs e serviços** → **Credenciais**.
  2. Se pedir, configure a **Tela de consentimento OAuth** (tipo *Externo*, escopos `email`, `profile`, `openid`).
  3. **Criar credenciais** → **ID do cliente OAuth** → **Aplicativo da Web**.
  4. Em **Origens JavaScript autorizadas**, adicione `http://localhost:3000` (não precisa de URI de redirecionamento).
  5. Copie o Client ID para o `.env`.
- **API key do DeepSeek:** [platform.deepseek.com](https://platform.deepseek.com) → *API keys*. Com ela no `.env`, a conexão com a LLM é criada sozinha na primeira subida.

### 2.4 Construir o banco vetorial do livro (uma vez)

Com o `.venv` ativo, dentro de `backend/`:

```bash
cd backend
python -m vector_builder build "C:\Livros\T20 Basico.pdf" --id t20-basico --title "Tormenta20 - Livro Básico" --dry-run   # revisa os trechos
python -m vector_builder build "C:\Livros\T20 Basico.pdf" --id t20-basico --title "Tormenta20 - Livro Básico"             # constrói
python -m vector_builder list                                                                                              # confere
```

O resultado vai para `vector_store/` na raiz (fora do Git).

### 2.5 Subir o sistema

O Ollama precisa estar rodando (no Windows o aplicativo já sobe o servidor; no Linux/macOS rode `ollama serve`).

**Terminal 1 — API (porta 8000):**

```bash
.venv\Scripts\activate                 # Linux/macOS: source .venv/bin/activate
cd backend
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — tela (porta 3000):**

```bash
cd "frontend/V2 - front Studio"
npm run dev
```

Abra **http://localhost:3000**.

Para encerrar: `Ctrl + C` nos dois terminais e `deactivate` para sair do `.venv`.

### 2.6 Primeiro uso

1. **Fazer login com o Google** usando o e-mail de `ADMIN_EMAILS`.
2. **Subir PDF** → escolha o PDF do livro. Ele é comparado com o catálogo, lido em memória e descartado. O livro aparece em **Livros Liberados**.
3. Pergunte no chat, por exemplo: *"Quanto de dano causa a Bola de Fogo?"*. A resposta cita livro e página.
4. Para liberar outras pessoas: **Minha conta → E-mails com acesso**.

### 2.7 Problemas comuns

| Sintoma | Solução |
|---|---|
| Botão do Google desativado | `GOOGLE_CLIENT_ID` vazio no `.env`; preencha e reinicie a API |
| "Seu e-mail ainda não tem acesso" no login | seu e-mail não está em `ADMIN_EMAILS` nem na lista de acesso |
| "Ollama não respondeu" / "Modelo não encontrado" | `ollama serve` e `ollama pull bge-m3` |
| Chat pede para liberar um livro | faça o passo 2.4 e depois **Subir PDF** na tela |
| Porta 8000 ocupada (Windows) | `Get-NetTCPConnection -LocalPort 8000` → `Stop-Process -Id <PID>` |
| `pip` falha com caminho longo (Windows) | PowerShell como admin: `New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name LongPathsEnabled -Value 1 -PropertyType DWORD -Force` |
| Quer só ver a tela, sem backend | crie `frontend/V2 - front Studio/.env.local` com `VITE_USE_MOCK=true` |

### 2.8 Rodar os testes

```bash
.venv\Scripts\activate
pip install -r backend/requirements-dev.txt
cd backend && pytest                                   # backend
cd "../frontend/V2 - front Studio" && npm run lint && npm run build   # front: tipos + build
```

---

## 3. Informações de uso e ferramentas

### Endereços locais

| Endereço | O quê |
|---|---|
| http://localhost:3000 | tela (o Vite encaminha `/api/*` para a API) |
| http://localhost:8000/api/health | saúde da API (`rag_engine`, `books_ready`, `llm_connected`) |
| http://localhost:8000/docs | Swagger, só com `ENABLE_DOCS=true` |
| http://localhost:11434 | Ollama |

### Funcionalidades da tela

- **Chat** com histórico em *Perguntas Anteriores*; respostas com fonte (livro, página, trecho).
- **Medidor de Caos** (Baixo, Médio, Alto, Louco): Nimb, deus do caos, pode "alucinar" de propósito em volta da resposta correta. O botão **Regra** troca o sorteio por uma fórmula.
- **Sorteio de tesouro** por ND e criatura, a partir das tabelas do livro.
- **Rolador de dados** e tela de agradecimentos.
- **Minha conta:** nome, sessões, e-mails com acesso e usuários (admins).
- **Limite diário:** `DAILY_MESSAGE_LIMIT` perguntas por usuário por dia (padrão 10; admins sem limite).

### Ferramentas usadas

| Camada | Ferramentas |
|---|---|
| Tela | React 19, TypeScript, Vite, Tailwind CSS 4, Motion, Lucide |
| API | Python 3.14, FastAPI, Uvicorn, Pydantic, httpx, google-auth, cryptography, pypdf |
| Dados | SQLite (usuários, conversas, tabelas, tesouro) e ChromaDB (vetores dos livros) |
| Busca | embeddings `bge-m3` (Ollama) + palavras-chave BM25, combinados por RRF |
| LLM | DeepSeek (`deepseek-chat` ou `deepseek-reasoner`) |
| Construtor do banco | PyMuPDF, pypdf, ChromaDB (`backend/vector_builder`) |
| Testes / CI | pytest, GitHub Actions |
| Produção | Docker Compose, Caddy, Cloudflare Tunnel, AWS EC2 |

### Arquivos gerados (fora do Git)

| Caminho | Conteúdo |
|---|---|
| `.venv/` | ambiente Python |
| `backend/.env` | suas chaves; **nunca versione** |
| `backend/data/nimb.db` | banco SQLite, criado na primeira subida |
| `backend/data/secret.key` | chave que criptografa a API key do DeepSeek. Se apagar, cadastre a key de novo |
| `vector_store/` | catálogo e bancos vetoriais dos livros |

---

## 4. O que é o projeto e como funciona

**Respostas de Nimb** é um assistente de regras do RPG **Tormenta20**. O jogador faz uma pergunta em linguagem natural e o Nimb responde com base nos livros oficiais, sempre citando **livro e página**. Projeto de portfólio do curso de Engenharia de Software (Católica SC).

Ele usa **RAG** (*Retrieval-Augmented Generation*): em vez de a LLM responder "de memória", o sistema primeiro busca os trechos certos do livro e manda só esses trechos para a LLM.

```text
                       ┌───────────── 1 vez por livro ─────────────┐
PDF do livro ──► vector_builder ──► trechos + embeddings ──► vector_store/ (ChromaDB)
                                                                 │
Usuário ──► tela (React) ──► API (FastAPI) ──► busca híbrida ────┘
                                  │              (Ollama bge-m3 + BM25)
                                  │
                                  └──► DeepSeek (pergunta + trechos) ──► resposta com fonte
```

1. **Preparação (uma vez):** o `vector_builder` lê o PDF, divide o texto em trechos, gera um vetor para cada trecho (`bge-m3`) e grava tudo no ChromaDB. Também guarda uma "impressão digital" do PDF no catálogo e extrai as tabelas do livro para SQLite.
2. **Login:** o usuário entra com o Google; a API confere se o e-mail tem acesso.
3. **Liberar o livro:** o usuário prova que tem o livro enviando o PDF. A API compara com a impressão digital, descarta o arquivo e libera aquele livro para ele.
4. **Pergunta:** a API transforma a pergunta em vetor, busca os trechos mais parecidos (vetores + palavras-chave) e, se nenhum for relevante, recusa como fora do tema.
5. **Resposta:** os trechos vão para o DeepSeek com o prompt da persona Nimb. Os números e regras são copiados do livro; o Medidor de Caos muda só o tom e as "alucinações" em volta. A resposta volta com as fontes e fica salva no histórico.

Mais documentação:

| Documento | Conteúdo |
|---|---|
| [README.md](README.md) | visão geral, configuração completa e rotas |
| [RFC-PAC-Respostas_De_Nimb.md](RFC-PAC-Respostas_De_Nimb.md) | problema, requisitos, arquitetura e fluxos |
| [backend/vector_builder/README.md](backend/vector_builder/README.md) | construtor do banco vetorial |
| [manuais To Do/banco_vetorial_livros.md](manuais%20To%20Do/banco_vetorial_livros.md) | como o banco vetorial foi construído |
| [manuais To Do/tabelas_e_tesouro.md](manuais%20To%20Do/tabelas_e_tesouro.md) | tabelas do livro e sorteio de tesouro |
| [manuais To Do/deploy_ec2_compilado.md](manuais%20To%20Do/deploy_ec2_compilado.md) | deploy na AWS EC2 |
| [manuais To Do/ci_cd_github_actions.md](manuais%20To%20Do/ci_cd_github_actions.md) | CI/CD |
