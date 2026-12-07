# RFC: Request for Comments — Projeto de Portfólio

**Engenharia de Software – Católica SC**

---

# Identificação

![Nimb](/docs/Icon%20-%20Nimb.png "Símbolo de Nimb")

- **Título do Projeto:**  
  Respostas de Nimb.

  ![Nimb-](/docs/Nimb%20-%20Imagem.jpeg "Arte Oficial do Personagem")


- **Linha de Projeto (Direction):**  
  RAG (*Retrieval-Augmented Generation*) usando IA e Processamento de Linguagem Natural para fornecer respostas rápidas e precisas sobre regras, cenários e mecânicas do jogo de RPG Tormenta20, sempre citando livro e página.

- **Autor:**  
  Rafael dos Santos Pereira

- **Data da Proposta:**  
  19/02/2026

- **Data desta revisão:**  
  06/12/2026

- **Versão:**  
  2.0 (alinhada à implementação; ver [Seção 10 — Histórico de Revisões](#10-histórico-de-revisões))

---

# 1. Visão do Produto e Impacto (O Problema)

**Este projeto resolve um problema real ou é apenas um exercício técnico?**

Esse projeto em primeiro momento é um exercício técnico, mas tem potencial para atender um problema real, considerando a necessidade de respostas e discussões que acontecem dentro do universo de RPG (Tormenta20).
Com essa situação em mente, o projeto tem potencial para ser utilizado por jogadores e mestres, que buscam respostas rápidas e precisas para suas dúvidas sobre regras, cenários e mecânicas do jogo.

## 1.1 Contexto e Problema

- **Quem sofre com esse problema:** jogadores e mestres que jogam Tormenta20.
- **Em que contexto ele ocorre:** durante sessões de RPG, onde, por conta da narrativa e do contexto, surgem dúvidas sobre regras, cenários e mecânicas do jogo.
- **Como esse problema é resolvido atualmente:** entre os jogadores, presencialmente, e em alguns casos no cenário online, através de fóruns, grupos de discussão e debates em comunidades, onde os jogadores buscam respostas para suas dúvidas.
- **Quais são as limitações das soluções atuais:** o processo hoje se dá de forma manual: os jogadores conversam e discutem as regras entre si, trazendo o viés de cada um dos envolvidos, o que pode levar a interpretações divergentes e discussões prolongadas. Encontrar a regra exata no livro durante a sessão também interrompe o jogo.

---

## 1.2 Origem da Demanda e Evidências

### Demanda Externa

Projeto solicitado pelo grupo de RPG do aluno:

- Campeões de Svallas (grupo de RPG do aluno)
- Dúvidas e discussões sobre as regras do jogo

---

### Pesquisa com Usuários

- Entrevistas
  >[Reddit](https://www.reddit.com/r/Tormenta/comments/1skhv02/projeto_de_tcc_respostas_de_nimb/)

- Questionários
  >[Formulário](https://forms.cloud.microsoft/r/DxYnjK8A9F)

>### Resultados Encontrados
>Número de pessoas entrevistadas:
>26 respostas obtidas até a data de 23/05/2026
>- Principais dores identificadas
>![Resposta4](/docs/Formulario%20Reddit/Resposta%204%20-%20Forms.png)

>- Padrões observados
>As respostas em sua maioria foram de aprovação ao projeto/ideia, onde foi demonstrado com as respostas coletadas que parte dos usuários utilizaria e mesmo pagaria para utilizar um sistema de IA para tirar dúvidas.
>![Resposta5](/docs/Formulario%20Reddit/Resposta%205%20-%20Forms%20Reddit.png)

>![Resposta8](/docs/Formulario%20Reddit/Resposta%208%20-%20Forms%20Reddit.png)

---

### Evidência de Interesse

Post de divulgação e coleta de feedback na comunidade de Tormenta20 no Reddit:

![Reddit](/docs/Formulario%20Reddit/Post%20Reddit.png)

---

## 1.3 Análise de Soluções Existentes (Benchmark)

**DeepRPG**
- Link: https://www.deeprpg.com/
- Público-alvo: jogadores de RPG
- Funcionalidades principais: gera a história; o mestre não precisa planejar completamente a missão.
- Limitações: não traz a aplicação das regras nem tira dúvidas de como a regra deve ser aplicada.

**Yollo**
- Link: https://www.yollo.ai/pt-BR/free-unlimited-ai-chat
- Público-alvo: jogadores de RPG
- Funcionalidades principais: faz a função de mestre, acompanhando a narração e a história.
- Limitações: não se aplica a tirar dúvidas ou questionamentos sobre as regras.

---

### Comparação

| Solução | Pontos Fortes | Limitações |
| ------- | ------------- | ---------- |
| **DeepRPG** | Criação e geração de histórias com narrativa | Não trata os conflitos de regras apresentados |
| **Yollo** | Narração e condução da aventura | Limitação visual e apenas texto fixo |
| **Respostas de Nimb** | Responde só com base nos livros oficiais, citando livro e página | Depende de o usuário possuir o livro (validação por PDF) e de uma LLM externa |

---

### Diferencial do Projeto

- A ideia de fóruns e debates em comunidade para as regras já existentes é uma prática comum dentro do contexto do RPG. A ideia é trazer uma ferramenta que, ao ser alimentada e trabalhada, consiga trazer um entendimento mais objetivo e direto da regra.
- As lacunas existentes hoje são comparáveis às discussões jurídicas na interpretação de leis: o que acaba ocorrendo é o viés de cada um dos envolvidos no debate. A ideia da IA é reduzir justamente esse viés, respondendo **somente com o texto oficial** e mostrando a **fonte (livro e página)** para que a mesa possa conferir.
- O sistema respeita os direitos dos livros: o usuário só consulta um livro depois de provar que o possui, enviando o PDF, que é comparado com o catálogo e descartado.
- O nicho atendido em primeira instância é o do grupo de RPG de que o aluno participa.

---

## 1.4 Público-Alvo

Defina quem usará o sistema.

Exemplos:

- jogadores novatos
- jogadores veteranos
- mestres de RPG

Descreva:

### Jogadores e Mestres de Tormenta20

- **Perfil do usuário:** jogadores e mestres de RPG que utilizam o sistema de regras de Tormenta20 (novatos, veteranos e mestres).
- **Contexto de uso:** durante sessões de RPG, onde surgem dúvidas sobre regras, cenários e mecânicas do jogo.
- **Nível de conhecimento técnico esperado:** qualquer nível. O objetivo é justamente trazer uma solução acessível para todos os níveis de jogadores e mestres: basta um navegador e uma conta Google.

---

## 1.5 Objetivos do Projeto

### Objetivo Geral

O projeto tem como objetivo criar um sistema de perguntas e respostas para o universo de Tormenta20 (RPG), utilizando técnicas de IA e Processamento de Linguagem Natural para fornecer respostas rápidas e precisas sobre regras, cenários e mecânicas do jogo, atendendo às necessidades de jogadores e mestres.

---

### Objetivos Específicos

- Agilizar a busca por regras e informações do jogo.
- Permitir gerar contexto de aplicação das regras.
- Fornecer respostas precisas e contextualizadas, com citação de livro e página.
- Criar uma base de conhecimento estruturada sobre o universo de Tormenta20 (banco vetorial e tabelas dos livros).

---

## 1.6 Métricas de Sucesso (KPIs)

| KPI | Meta | Situação atual |
| --- | --- | --- |
| Acerto da busca: trecho correto entre os 5 primeiros | ≥ 95% | ✅ 100% (48 perguntas do Livro Básico, busca híbrida) |
| Acerto da busca: trecho correto em 1º lugar | ≥ 85% | ✅ 88% (MRR 0,93) |
| Acurácia da resposta final avaliada por especialistas | ≥ 85% | ⏳ ainda não medida (ver RNF04) |
| Tempo até a resposta | ver RNF01 e RNF02 | ⏳ busca medida; resposta completa a medir |
| Satisfação do usuário (escala de 1 a 5) | > 4 | ⏳ a coletar (formulário com os usuários de teste) |

> **Alteração em relação à v1.0:** a meta "respostas com menos de 1 segundo de latência" foi retirada: a resposta é gerada por uma LLM externa (DeepSeek), que leva alguns segundos por si só. As metas de tempo realistas estão nos RNF01 e RNF02.

---

# 2. Engenharia de Requisitos

Esta seção define **o que o sistema faz**.

---

## 2.1 Personas

### Persona - Mestre
>- Nome: Cleber "Alface"
>- Contexto: Cleber é um mestre de Tormenta20, com anos de experiência e conhecimento dos livros e das regras. Sabe como balancear conflitos e conhece as regras com grande maestria.
>- Objetivos: consultar rapidamente valores e regras pontuais durante a sessão, sem interromper o jogo, e sortear tesouros dos encontros.
>- Principais dificuldades: lembrar de valores específicos de magias/itens, características de condições e características de habilidades pontuais.


### Persona - Jogador Veterano
>- Nome: Vanderlei
>- Contexto: Vanderlei é um jogador veterano de Tormenta20, com anos de experiência, conhece as regras e tem uma boa compreensão do jogo. Ele gosta de explorar as mecânicas e criar estratégias complexas durante as sessões.
>- Objetivos: pesquisar regras e mecânicas específicas para otimizar suas jogadas e criar estratégias mais eficazes durante as sessões de RPG.
>- Principais dificuldades: lembrar de detalhes específicos de regras, como interações entre habilidades, efeitos de magias e condições, o que pode impactar suas decisões durante o jogo.

### Persona - Jogador Novato
>- Nome: Robson
>- Contexto: Robson é um jogador novato de Tormenta20, com pouco conhecimento das regras e mecânicas do jogo. Ele está começando a aprender sobre o universo de RPG e tem dificuldades para entender as regras complexas.
>- Objetivos: aprender as regras e mecânicas do jogo de forma rápida e fácil, para poder participar das sessões de RPG sem se sentir perdido ou confuso.
>- Principais dificuldades: entender as regras complexas, lembrar de detalhes específicos e encontrar informações relevantes durante as sessões de RPG, o que pode levar a frustração e desmotivação para jogar.

---

## 2.2 Casos de Uso Principais

| Ator | Caso de uso |
| --- | --- |
| Usuário | Entrar com a conta Google |
| Usuário | Validar um livro enviando o PDF (libera a busca naquele livro) |
| Usuário | Fazer uma pergunta e receber a resposta com as fontes |
| Usuário | Escolher o nível de caos de Nimb |
| Usuário | Consultar, renomear e apagar conversas anteriores |
| Usuário | Sortear tesouro por ND e criatura; rolar dados |
| Usuário | Editar o nome, encerrar sessões e excluir a própria conta |
| Administrador | Gerenciar a lista de e-mails com acesso e os papéis dos usuários |
| Administrador | Cadastrar, testar e ativar a conexão com a LLM (DeepSeek) |
| Administrador (fora da tela) | Construir o banco vetorial de um livro (`python -m vector_builder`) |

```mermaid
flowchart LR
    U([Usuário]) --- L(Entrar com Google)
    U --- V(Validar livro por PDF)
    U --- P(Perguntar e ver fontes)
    U --- C(Escolher nível de caos)
    U --- H(Conversas anteriores)
    U --- T(Sortear tesouro / rolar dados)
    U --- A(Minha conta / excluir conta)
    ADM([Administrador]) --- E(Lista de acesso e papéis)
    ADM --- M(Conexão com a LLM)
    ADM --- B(Construir banco vetorial do livro)
    ADM -.->|também é usuário| U
```

---

## 2.3 Requisitos Funcionais (RF)

**RF01** — O sistema deve permitir que o usuário acesse uma interface de perguntas e respostas.

**RF02** — O sistema deve permitir que o usuário envie perguntas sobre regras do jogo.

**RF03** — O sistema deve permitir que o usuário visualize respostas geradas.

**RF04** — O sistema deve permitir que o usuário acesse a interface sem necessidade de instalação local, via navegador web.

**RF05** — O sistema deve permitir que o usuário envie perguntas em linguagem natural sobre regras, mecânicas e cenários do Tormenta20.

**RF06** — O sistema deve permitir que o usuário visualize a resposta gerada pela IA com indicação da(s) fonte(s) consultada(s): livro, página, trecho e similaridade.

**RF07** — O sistema deve permitir que o usuário visualize, renomeie e apague o histórico de conversas ("Perguntas Anteriores"), mantido entre os acessos. *(v1.0: histórico apenas da sessão atual.)*

**RF08** — O sistema deve exibir uma mensagem clara quando não houver informação suficiente nos livros liberados para responder à pergunta.

**RF09** — O sistema deve permitir que o usuário entre com a conta Google; só entram os e-mails da lista de acesso mantida pelos administradores.

**RF10** — O sistema deve permitir que o usuário libere um livro enviando o PDF, que é comparado com a impressão digital do catálogo, lido em memória e descartado. Só livros liberados entram na busca do usuário.

**RF11** — O sistema deve permitir que o usuário escolha o nível de caos de Nimb (Baixo, Médio, Alto, Louco), que define o tom da resposta, as voltas de revisão (harness) e a chance de Nimb "alucinar" de propósito, sinalizando na tela quando isso acontece.

**RF12** — O sistema deve permitir que o usuário sorteie tesouros por ND e criatura, a partir das tabelas do livro, e consulte o histórico de sorteios.

**RF13** — O sistema deve permitir que o administrador gerencie a lista de acesso, os papéis dos usuários e a conexão com a LLM.

**RF14** — O sistema deve permitir que o usuário exclua a própria conta e todos os dados associados.

**RF15** — O sistema deve oferecer um rolador de dados.

---

## 2.4 Requisitos Não Funcionais (RNF)

**RNF01** — A busca nos livros (embedding da pergunta + busca híbrida) deve terminar em até 5 segundos. *Medido: 3 a 5 s na primeira pergunta após o aquecimento da busca.*

**RNF02** — O tempo total entre o envio da pergunta e a resposta deve ficar abaixo de 85 segundos em qualquer nível de caos (orçamento `ANSWER_TIME_BUDGET`, abaixo do limite de ~100 s do Cloudflare). No nível Baixo, sem voltas de revisão, a meta é de até 15 segundos.


**RNF03** — O sistema deve ter campos de fácil entendimento e boa legibilidade nas respostas (Markdown, destaque da fonte, layout responsivo).

**RNF04** — As respostas devem ser avaliadas como corretas em ao menos 85% dos casos, em testes com questões validadas por especialistas em Tormenta20. *Situação: a busca já é medida (`python -m vector_builder evaluate`); a avaliação da resposta final ainda precisa ser feita.*

**RNF05** — A arquitetura deve permitir a troca de componentes sem refatoração: provedor de embeddings (Ollama ou sentence-transformers), modelo de LLM e novos livros (um banco vetorial por livro). A API roda em uma única instância.

> **Alteração em relação à v1.0:** o RNF05 pedia escalonamento horizontal do backend. A implementação usa SQLite, limite de requisições em memória e um único processo, adequados ao volume do projeto. Escalar horizontalmente exigiria trocar o SQLite por um banco de servidor (ex.: PostgreSQL) e mover o limite de requisições para um armazenamento compartilhado (ex.: Redis). Isso fica registrado como evolução futura.

**RNF06** — Segurança: autenticação somente pelo Google, sessão em cookie HttpOnly, proteção CSRF, limites de requisição e de tamanho, chaves de API criptografadas e varredura de segredos no CI (detalhes na Seção 6).

**RNF07** — Qualidade: todo PR para `develop`/`main` passa no CI (testes da API, checagem de tipos e build do front, build Docker com verificação de portas expostas e varredura de segredos) antes de qualquer deploy.

---

## 2.5 Regras de Negócio

**RN01** — Somente conteúdo oficial de Tormenta20

O sistema deve responder exclusivamente com base em materiais oficiais de Tormenta20 (livros, suplementos e erratas publicados pela Jambô Editora). Conteúdos fanmade, regras da casa ou de outros sistemas de RPG não são indexados. Só entram no catálogo livros construídos pelo administrador com o `vector_builder`.

**RN02** — Obrigatoriedade de citação de fonte

Toda resposta deve se basear em ao menos um trecho dos livros liberados. Se a busca não encontra nenhum trecho com similaridade mínima (`RAG_MIN_SIMILARITY` = 0,45), a pergunta é recusada **sem chamar a LLM**. Se a LLM considerar a pergunta fora do escopo, a resposta também é recusada e não é gravada.

**RN03** — Tamanho da pergunta

Perguntas devem ter entre 1 e 4.000 caracteres. Perguntas vazias não são enviadas; perguntas fora do tema de Tormenta20 são barradas pela RN02.


**RN04** — Não substituição de consulta ao mestre

O sistema deve exibir um aviso padrão indicando que as respostas são baseadas na interpretação dos textos oficiais e que o mestre da sessão tem autoridade final sobre a aplicação das regras na mesa.

> **Pendente na implementação:** o aviso ainda não aparece na tela.

**RN05** — Posse do livro

O usuário só pode consultar um livro depois de enviar um PDF reconhecido como aquele livro. O arquivo não é armazenado: só o resultado da validação (hash e pontuação) fica registrado. Validações são limitadas a 5 por minuto por IP e a 95 MB por arquivo.

**RN06** — Acesso restrito

Só entram e-mails da lista de acesso (administradores entram sempre). Remover um e-mail da lista encerra as sessões abertas dele.

**RN07** — Caos sem mudar a regra

O nível de caos muda só o tom da resposta; regras, números e fontes devem ficar como nos trechos. A exceção é a "alucinação" intencional de Nimb, que é sorteada, sinalizada na tela e registrada nos metadados da resposta.

---

## 2.6 Fora do Escopo

Os itens abaixo estão explicitamente excluídos do escopo deste projeto para garantir foco e evitar crescimento descontrolado (*scope creep*):

- Suporte a outros sistemas de RPG (D&D 5e, Pathfinder, Vampiro: A Máscara, etc.).
- Geração de fichas de personagem ou calculadora de atributos.
- Funcionalidade de chat em tempo real entre jogadores.
- Criação de aventuras ou encontros de forma automatizada. *(O sorteio de tesouro usa as tabelas do livro para um encontro que o mestre já definiu; ele não cria o encontro.)*
- Suporte a áudio ou imagem como entrada de pergunta.
- Aplicativo mobile nativo (iOS/Android): o sistema é acessível via navegador responsivo.
- Integração com plataformas de VTT (Virtual Tabletop) como Foundry VTT ou Roll20.
- Distribuição dos livros: o sistema não fornece os PDFs, apenas consulta livros que o usuário comprovou possuir.

> **Alteração em relação à v1.0:** a "funcionalidade de rolagem de dados" saiu desta lista. O rolador de dados (RF15) e o sorteio de tesouro (RF12) foram incluídos como funcionalidades complementares de apoio à mesa.

---

# 3. Fluxos e Comportamento do Sistema

---

## 3.1 Fluxo Principal do Usuário

O fluxo abaixo descreve o caminho feliz (*happy path*) de um usuário realizando uma consulta ao sistema:

>1. Usuário acessa a interface web pelo navegador e entra com a conta Google.
>2. Sistema confere se o e-mail está na lista de acesso e abre a tela do chat.
>3. Na primeira vez, o usuário envia o PDF do livro; o sistema reconhece o livro e o libera para ele.
>4. Usuário escolhe o nível de caos e digita uma pergunta em linguagem natural sobre as regras de Tormenta20.
>5. Sistema valida a pergunta (tamanho, login, livro liberado).
>6. Sistema gera o embedding da pergunta (`bge-m3` via Ollama) e faz a busca híbrida nos livros liberados: vetores (ChromaDB) + palavras-chave (BM25), combinados por RRF.
>7. Sistema envia os trechos recuperados, o histórico recente da conversa e a pergunta à LLM (DeepSeek), com o prompt de Nimb.
>8. Conforme o nível de caos, a resposta passa por 0 a 3 voltas de revisão contra os trechos; se o dado do caos mandar, Nimb "alucina" de propósito e a tela sinaliza.
>9. Sistema exibe a resposta com as fontes (livro, página, trecho e similaridade).
>10. Sistema grava pergunta, resposta e metadados (fontes, modelo, latência, caos) na conversa do usuário.

![Fluxo1](/RFC_arquivos/fluxo_happy_path.svg)


```mermaid
sequenceDiagram
    actor U as Usuário
    participant F as Front (React)
    participant A as API (FastAPI)
    participant O as Ollama (bge-m3)
    participant C as ChromaDB + BM25
    participant D as DeepSeek
    U->>F: pergunta + nível de caos
    F->>A: POST /api/rag/query
    A->>A: login, lista de acesso, livros liberados
    A->>O: embedding da pergunta
    O-->>A: vetor
    A->>C: busca híbrida (RRF)
    C-->>A: trechos com livro e página
    alt nenhum trecho acima do mínimo
        A-->>F: "Nimb só responde sobre Tormenta20..."
    else trechos encontrados
        A->>D: prompt de Nimb + trechos + histórico
        D-->>A: resposta
        loop 0 a 3 voltas (nível de caos)
            A->>D: revisar contra os trechos
            D-->>A: resposta corrigida
        end
        A->>A: grava na conversa
        A-->>F: resposta + fontes
    end
    F-->>U: resposta, fontes e indicação de caos
```

---

## 3.2 Fluxos Alternativos

- **FA01 — Pergunta inválida (vazia ou longa demais)**

>1. Usuário tenta enviar uma pergunta vazia ou com mais de 4.000 caracteres.
>2. O front não envia a pergunta vazia; acima do limite, a API recusa a requisição (HTTP 422) e a tela mostra o erro.
>3. Usuário corrige e reenvia a pergunta.

![FA1](/RFC_arquivos/fluxo_FA01_pergunta_invalida.svg)


- **FA02 — Nenhum trecho relevante encontrado nos livros**

>1. A busca não encontra trechos com similaridade acima do mínimo, ou a LLM identifica que a pergunta está fora do escopo.
>2. Sistema exibe: "Nimb só responde sobre o sistema Tormenta20, com base nos livros liberados, e não encontrou nada sobre isso neles. Reformule a pergunta sobre regras, magias, classes, raças, ameaças, itens ou o mundo de Arton."
>3. A pergunta não é gravada na conversa. A tela de boas-vindas oferece sugestões de perguntas para começar.

![FA2](/RFC_arquivos/fluxo_FA02_sem_resultado.svg)

- **FA03 — Tempo esgotado ou falha no modelo de linguagem**

>1. A chamada à LLM excede o tempo que resta do orçamento da pergunta (85 s no total) ou retorna erro.
>2. Sistema exibe uma mensagem de erro e o usuário pode tentar novamente; nada é gravado na conversa.
>3. O erro é registrado no log do servidor, sem expor detalhes internos ao usuário.

![FA3](/RFC_arquivos/fluxo_FA03_timeout.svg)

- **FA04 — Nenhum livro liberado**

>1. Usuário pergunta sem ter validado nenhum livro.
>2. Sistema exibe: "Adicione um livro antes de perguntar: use o botão 'Subir PDF' para liberar o Tormenta20."

- **FA05 — PDF não reconhecido**

>1. Usuário envia um PDF que não corresponde a nenhum livro do catálogo, ou maior que 95 MB.
>2. Sistema recusa a validação, mostra o motivo e registra a tentativa; o livro continua bloqueado.

- **FA06 — E-mail fora da lista de acesso**

>1. Usuário entra com uma conta Google que não está na lista de acesso.
>2. Sistema recusa o login e informa que o acesso precisa ser liberado por um administrador.

---

# 4. Mockups e Experiência do Usuário (UX)

---

## 4.1 Fluxo de Navegação

O sistema possui navegação linear e direta:

Login (Google) → Chat (tela principal) → janelas de apoio (Subir PDF, Tesouro, Dados, Minha conta, Conectar LLM [admin], Agradecimentos)

![Figma](/docs/Figma/Untitled.png)

![Mapeamento](/docs/Figma/Mockup.png)

---

## 4.2 Wireframes ou Mockups das Telas

[Protótipo navegável no Figma](https://www.figma.com/proto/mmPWrpSNUGNXV1SqOTu29b/Untitled?node-id=2-347&t=d1ss7nh4lTcwzYzZ-1&scaling=scale-down&content-scaling=fixed&page-id=0%3A1&starting-point-node-id=1%3A213)

**Tela 1 — Login**

Descrição: apresenta o nome do sistema e o botão de entrada com a conta Google.

Ações principais do usuário: entrar no sistema com a conta Google.

![Login](/docs/Figma/Desktop%20-%202.png)


**Tela 2 — Inicial / Chat**

Descrição: apresenta o nome do sistema, uma breve instrução de uso, sugestões de perguntas e o campo de entrada de pergunta. À esquerda, as "Perguntas Anteriores"; no topo, o medidor de caos e os atalhos para as janelas de apoio.

Ações principais do usuário: digitar a pergunta ou escolher uma sugestão; escolher o nível de caos; clicar em "Perguntar".

Elemento de destaque: campo de texto amplo com placeholder "Qual é a sua dúvida sobre Tormenta20?".

![Pesquisa](/docs/Figma/Frame%203.png)


**Tela 3 — Resultado da Pergunta**

Descrição: exibe a pergunta original, a resposta gerada pelo sistema e as fontes consultadas (livro, página, trecho e similaridade), além da indicação de caos e alucinação.

Ações principais do usuário: ler a resposta; visualizar as fontes citadas; continuar a conversa com uma nova pergunta.

Elemento de destaque: card de resposta com destaque visual para o trecho do livro referenciado.

![Resposta](/docs/Figma/Frame%202.png)

---

## 4.3 Fluxo de Interação do Usuário

1. Usuário acessa o sistema pelo navegador durante a sessão de RPG e entra com a conta Google.
2. Visualiza o campo de pergunta e digita: "Magias de ilusão afetam criaturas cegas?"
3. Clica em "Perguntar" e acompanha o "pensamento" de Nimb enquanto a resposta é gerada (alguns segundos, mais nos níveis de caos com voltas de revisão).
4. Lê a resposta com referência ao Livro Básico de Tormenta20, com a página e o trecho de onde veio a regra.

---

## 4.4 Feedback Inicial de Usuários (Opcional)

---

# 5. Arquitetura do Sistema

---

## 5.1 Diagrama C4

### 1. Nível 1: Diagrama de Contexto

| Elemento | Tipo | Descrição |
| :--- | :--- | :--- |
| Usuário (Jogador/Mestre) | Ator | Acessa o sistema pelo navegador para fazer perguntas sobre as regras de Tormenta20. |
| Administrador | Ator | Gerencia a lista de acesso, a conexão com a LLM e constrói o banco vetorial dos livros. |
| Google Identity Services | Sistema Externo | Autentica o usuário (login com Google). |
| DeepSeek API | Sistema Externo | LLM que gera as respostas com base nos trechos recuperados. |
| Cloudflare Tunnel | Sistema Externo | Expõe o sistema na internet com HTTPS sem abrir portas no servidor. |

```mermaid
flowchart LR
    U([Usuário]) -->|HTTPS| N[Respostas de Nimb]
    ADM([Administrador]) -->|HTTPS| N
    N -->|login| G[Google Identity Services]
    N -->|pergunta + trechos| D[DeepSeek API]
    CF[Cloudflare Tunnel] -.->|entrega o tráfego| N
```

---

### 2. Nível 2: Diagrama de Containers

| Container | Tecnologia | Função | Protocolo |
| :--- | :--- | :--- | :--- |
| Frontend (SPA) | React + TypeScript + Vite, servido pelo Caddy | Interface: login, chat, fontes, histórico, caos, livros, tesouro e conta. | HTTPS |
| Proxy reverso | Caddy | Serve o front, encaminha `/api/*` para a API e aplica limites de tamanho. | HTTP (rede interna Docker) |
| API | FastAPI (Python) | Autenticação, regras de negócio e orquestração da busca e da LLM (RAG próprio, sem LangChain). | JSON/HTTP |
| Banco da aplicação | SQLite | Usuários, sessões de login, conversas, livros liberados, lista de acesso, conexão LLM e sorteios. | Arquivo local |
| Banco vetorial | ChromaDB (embarcado) | Um banco por livro com os trechos e embeddings, mais o `catalog.json` com a impressão digital dos livros. | Arquivo local |
| Tabelas do livro | SQLite (um arquivo por livro) | Tabelas de tesouro e criaturas usadas no sorteio. | Arquivo local |
| Embeddings | Ollama (`bge-m3`) | Gera o vetor da pergunta. | HTTP |
| Construtor do banco vetorial | `vector_builder` (CLI Python, PyMuPDF) | Roda à parte: extrai o PDF, divide em trechos e gera os embeddings. | Linha de comando |

```mermaid
flowchart LR
    B([Navegador]) -->|HTTPS| CF[Cloudflare Tunnel]
    CF --> CD[Caddy]
    CD -->|/| FE[Front React compilado]
    CD -->|/api/*| API[FastAPI :8000]
    API --> SQL[(SQLite<br/>aplicação)]
    API --> VS[(ChromaDB<br/>um banco por livro)]
    API --> TS[(SQLite<br/>tabelas do livro)]
    API -->|embedding da pergunta| OL[Ollama bge-m3]
    API -->|gera a resposta| DS[DeepSeek API]
    API -->|valida o login| GG[Google]
    VB[vector_builder<br/>CLI à parte] -->|constrói| VS
```

---

### 3. Nível 3: Diagrama de Componentes

A API segue camadas: **routers** (rotas HTTP) → **controllers** (regras de negócio) → **services** (busca, LLM, caos, tesouro) e **repositories** (acesso ao SQLite), com contratos Pydantic em **schemas** e segurança em **core**.

| Componente | Responsabilidade |
| --- | --- |
| `core` (config, security, deps, middleware, rate_limit, crypto) | Configuração via `.env`, sessão por cookie, CSRF, limite de corpo e de requisições, criptografia das chaves de API. |
| `routers` | Rotas `/api/auth`, `/api/admin`, `/api/llm`, `/api/sessions`, `/api/rag`, `/api/tesouro`, `/api/health`. |
| `query_controller` | Fluxo da pergunta: livros liberados → conexão LLM → histórico → busca → caos/LLM → gravação. |
| `book_controller` + `book_validator` / `book_fingerprint` | Validação do PDF contra o catálogo e liberação do livro. |
| `retrieval` + `embeddings` + `lexical` | Busca híbrida: vetores (Chroma) + BM25, combinados por RRF. |
| `chaos` + `llm_client` + `prompts` | Níveis de caos, voltas de revisão (harness), alucinação intencional e chamada ao DeepSeek. |
| `treasure` + `treasure_store` | Sorteio de tesouro a partir das tabelas de cada livro. |
| `repositories` | Acesso ao SQLite com consultas parametrizadas. |

```mermaid
flowchart TB
    R[routers] --> DEP[core/deps<br/>login, admin]
    R --> CT[controllers]
    CT --> SV[services]
    CT --> RP[repositories]
    SV --> RP
    RP --> DB[(SQLite)]
    SV --> RET[retrieval / embeddings / lexical]
    RET --> VS[(ChromaDB)]
    SV --> CH[chaos / prompts / llm_client]
    CH --> DS[DeepSeek]
    SV --> TR[treasure / treasure_store]
```

---

## 5.2 Modelo de Dados

### 5.2.1 Esquema Relacional (SQLite)

| Tabela | Finalidade |
| :--- | :--- |
| `users` | Contas criadas no primeiro login com Google (e-mail, nome, papel `user`/`admin`, ativo). |
| `auth_sessions` | Sessões de login. Guarda só o SHA-256 do token, com expiração, IP e navegador. |
| `allowed_emails` | Lista de acesso mantida pelos administradores. |
| `llm_connections` | Conexões com a LLM (provedor, modelo, API key criptografada, conexão ativa). |
| `chat_sessions` | Conversas de cada usuário ("Perguntas Anteriores"). |
| `chat_messages` | Mensagens de cada conversa; a resposta guarda nos metadados as fontes, o modelo, a latência e o resultado do caos (RN02). |
| `book_access` | Livros liberados para cada usuário (hash do PDF e pontuação da validação). |
| `book_validation_log` | Histórico de tentativas de validação de livro. |
| `treasure_rolls` | Sorteios de tesouro de cada usuário. |

```sql
CREATE TABLE users (
    email          TEXT PRIMARY KEY,
    name           TEXT NOT NULL,
    google_sub     TEXT UNIQUE,
    role           TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    is_active      INTEGER NOT NULL DEFAULT 1,
    last_login_at  TEXT,
    created_at     TEXT NOT NULL,
    updated_at     TEXT NOT NULL
);

CREATE TABLE auth_sessions (
    token_hash  TEXT PRIMARY KEY,               -- SHA-256 do token; o token em si nunca é salvo
    user_email  TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE,
    created_at  TEXT NOT NULL,
    expires_at  TEXT NOT NULL,
    ip          TEXT,
    user_agent  TEXT
);

CREATE TABLE allowed_emails (
    email       TEXT PRIMARY KEY,
    added_by    TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE llm_connections (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    provider    TEXT NOT NULL,                  -- deepseek
    model       TEXT NOT NULL,                  -- deepseek-chat | deepseek-reasoner
    base_url    TEXT,
    api_key     TEXT,                           -- criptografada
    temperature REAL,
    max_tokens  INTEGER,
    is_active   INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE chat_sessions (
    id          TEXT PRIMARY KEY,
    user_email  TEXT REFERENCES users(email) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE chat_messages (
    id          TEXT PRIMARY KEY,
    session_id  TEXT NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role        TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content     TEXT NOT NULL,
    metadata    TEXT,                           -- JSON: fontes, modelo, latência, caos
    created_at  TEXT NOT NULL
);

CREATE TABLE book_access (
    user_email  TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE,
    book_id     TEXT NOT NULL,                  -- id do livro no catalog.json
    granted_at  TEXT NOT NULL,
    file_sha256 TEXT NOT NULL,
    score       REAL NOT NULL,
    PRIMARY KEY (user_email, book_id)
);

CREATE TABLE book_validation_log (
    id          TEXT PRIMARY KEY,
    user_email  TEXT REFERENCES users(email) ON DELETE CASCADE,
    book_id     TEXT,
    accepted    INTEGER NOT NULL,
    score       REAL NOT NULL,
    file_name   TEXT,
    file_sha256 TEXT,
    size_bytes  INTEGER,
    page_count  INTEGER,
    created_at  TEXT NOT NULL
);

CREATE TABLE treasure_rolls (
    id             TEXT PRIMARY KEY,
    user_email     TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE,
    book_id        TEXT NOT NULL,
    creature       TEXT,
    nd             TEXT NOT NULL,
    treasure_type  TEXT NOT NULL,
    total_value    REAL NOT NULL,
    result         TEXT NOT NULL,               -- JSON do sorteio
    created_at     TEXT NOT NULL
);
```

> **Alteração em relação à v1.0:** o esquema PostgreSQL proposto (`fonte_oficial`, `documento_indexado`, `categoria`, `interacao`, `avaliacao`, `administrador`) foi substituído. O catálogo dos livros e os trechos passaram a viver no `vector_store` (Seção 5.2.3), e não no banco relacional; as interações viraram conversas por usuário (`chat_sessions`/`chat_messages`); o administrador virou um papel em `users`. A avaliação de 1 a 5 estrelas não foi implementada.

### 5.2.2 Diagrama Entidade-Relacionamento (DER)

```mermaid
erDiagram
    USERS ||--o{ AUTH_SESSIONS : possui
    USERS ||--o{ CHAT_SESSIONS : possui
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contem
    USERS ||--o{ BOOK_ACCESS : libera
    USERS ||--o{ BOOK_VALIDATION_LOG : tenta
    USERS ||--o{ TREASURE_ROLLS : sorteia

    USERS {
        text email PK
        text name
        text google_sub UK
        text role
        int is_active
    }
    AUTH_SESSIONS {
        text token_hash PK
        text user_email FK
        text expires_at
    }
    CHAT_SESSIONS {
        text id PK
        text user_email FK
        text title
    }
    CHAT_MESSAGES {
        text id PK
        text session_id FK
        text role
        text content
        text metadata
    }
    BOOK_ACCESS {
        text user_email PK
        text book_id PK
        text file_sha256
        real score
    }
    BOOK_VALIDATION_LOG {
        text id PK
        text user_email FK
        text book_id
        int accepted
        real score
    }
    TREASURE_ROLLS {
        text id PK
        text user_email FK
        text book_id
        text nd
        real total_value
    }
    ALLOWED_EMAILS {
        text email PK
        text added_by
    }
    LLM_CONNECTIONS {
        text id PK
        text provider
        text model
        text api_key
        int is_active
    }
```

`ALLOWED_EMAILS` e `LLM_CONNECTIONS` não têm chave estrangeira: são configurações mantidas pelos administradores. `book_id` aponta para o livro no `catalog.json` do banco vetorial, fora do SQLite.

### 5.2.3 Modelo de Documentos (NoSQL — Banco Vetorial)

Cada livro tem o seu próprio banco ChromaDB em `vector_store/books/<id>/`, com uma coleção `chunks` (distância de cosseno) e um `manifest.json` que grava o provedor, o modelo e a dimensão dos embeddings usados na construção. A consulta usa exatamente esses valores. O `vector_store/catalog.json` guarda a impressão digital de cada livro, usada para validar o PDF do usuário.

```json
{
  "id": "t20-basico:000231",
  "embedding": [0.0123, -0.0451, 0.0872, "... (1024 dimensões, bge-m3)"],
  "document": "Invisibilidade ... (texto do trecho, até ~2.400 caracteres)",
  "metadata": {
    "book_id": "t20-basico",
    "chunk_index": 231,
    "title": "Invisibilidade",
    "path": "Magias > Descrição das Magias > Invisibilidade",
    "chapter": "Magias",
    "kind": "magia",
    "page_start": 197,
    "page_end": 197,
    "printed_start": "195",
    "printed_end": "195",
    "table": "",
    "row": ""
  }
}
```

- Os trechos são montados pela estrutura do livro (capítulo, seção, entrada), com até ~2.400 caracteres e sobreposição de ~300. Tabelas e quadros viram trechos próprios, e cada linha de tabela vira um trecho `linha_tabela`.
- `printed_start`/`printed_end` é a página impressa no livro, usada na citação (RN02).
- `kind` classifica o trecho (magia, personagem, ameaça, perícia/poder, regra, tabela etc.). Na construção do Livro Básico: 1.313 trechos, gerados em 104 s (Ollama, CPU).
- A busca combina estes vetores com um índice de palavras-chave (BM25) sobre os mesmos trechos.

---

## 5.3 Principais Componentes

- **Front (React + Vite):** interface responsiva de chat, fontes, histórico, medidor de caos e janelas de apoio. Comunica-se com a API por REST, com cookie de sessão.
- **API (FastAPI):** ponto de entrada do backend. Valida as requisições, aplica autenticação e regras de negócio, orquestra a busca e a LLM e devolve as respostas.
- **Busca (RAG próprio):** gera o embedding da pergunta, faz a busca híbrida (vetores + BM25, RRF) nos livros liberados e filtra pela similaridade mínima.
- **Caos e harness:** define o tom, as voltas de revisão da resposta contra os trechos e a alucinação intencional de Nimb.
- **LLM (DeepSeek, API externa):** gera a resposta final com base nos trechos recuperados.
- **Construtor do banco vetorial (`vector_builder`):** CLI que extrai o PDF com perfil de fontes do livro, divide em trechos, gera os embeddings, registra a impressão digital e avalia a qualidade da busca (`evaluate`).
- **Banco da aplicação (SQLite):** persiste usuários, sessões, conversas, livros liberados e sorteios.

---

## 5.4 Stack Tecnológica

| Tecnologia | Camada | Justificativa |
| :--- | :--- | :--- |
| **Python 3.14** | Backend / construtor | Amplo ecossistema de IA/ML e bibliotecas de PDF e NLP. |
| **FastAPI + Pydantic** | API | Tipagem forte, validação automática das requisições e documentação OpenAPI (ligada só localmente). |
| **RAG próprio (sem LangChain)** | Busca | O pipeline é pequeno (embedding → busca híbrida → prompt); implementá-lo direto deu controle sobre a busca híbrida, o filtro de similaridade, as voltas de revisão e o tempo de cada chamada, com menos dependências. |
| **ChromaDB** | Banco vetorial | Leve, open-source e embarcável, sem infraestrutura externa. Um banco por livro permite liberar livros por usuário. |
| **BM25 + RRF** | Busca | Palavras-chave complementam os vetores em nomes próprios e termos de regra; a busca híbrida subiu o acerto em 1º lugar de 85% para 88%. |
| **Ollama + `bge-m3`** | Embeddings | Modelo multilíngue que funciona bem em português, roda localmente sem PyTorch. Alternativa: sentence-transformers. |
| **DeepSeek** (`deepseek-chat` / `deepseek-reasoner`) | LLM | Boa qualidade em português com custo baixo por token. |
| **SQLite** | Banco da aplicação | Sem servidor de banco a manter; suficiente para o volume do projeto. Backup simples de um arquivo. |
| **PyMuPDF + pypdf** | Construtor / validação | Extração do texto com fonte e tamanho (para identificar títulos, tabelas e páginas) e leitura do PDF do usuário. |
| **React 19 + TypeScript + Vite** | Front | Biblioteca moderna para SPAs, com ecossistema maduro e build rápido. |
| **Tailwind CSS + Motion** | Front | Estilo e animações (medidor de caos, confete, transições). |
| **Google Identity Services** | Autenticação | Login sem senha própria a guardar. |
| **Docker Compose + Caddy** | Implantação | Mesma configuração local e no servidor; Caddy serve o front e faz o proxy da API. |
| **AWS EC2 + Cloudflare Tunnel** | Hospedagem | Servidor único; o túnel dá HTTPS sem abrir portas de entrada. |
| **GitHub Actions + gitleaks** | CI/CD | Testes, build e varredura de segredos antes de cada deploy. |
| **Figma / Stitch** | Prototipação | Construção da base das telas e de como as informações são apresentadas. |

Versões exatas: `backend/requirements.txt`, `backend/requirements.lock` e `frontend/V2 - front Studio/package.json`.

> Ferramentas de prototipação: [Stitch](https://stitch.withgoogle.com/projects/4150170280574443902?pli=1) · [Figma — telas iniciais](https://www.figma.com/design/mmPWrpSNUGNXV1SqOTu29b/Untitled?node-id=0-1&t=kaWKhMeVjtSd9fSj-1)

### Tecnologias avaliadas na proposta

| Tecnologia | Decisão |
| --- | --- |
| LangChain | Não usado: RAG implementado direto (ver acima). |
| Gemini | Não usado: substituído pelo DeepSeek. |
| PostgreSQL | Não usado: substituído pelo SQLite (ver RNF05 para a evolução). |
| Pinecone | Não usado: ChromaDB embarcado. |
| Amazon EC2 | Usado: servidor da aplicação. |
| Amazon S3 | Opcional: destino do backup diário (`deploy/backup.sh s3://...`). |
| Amazon IAM | Usado na conta AWS do servidor. |
| Google Cloud | Usado: cliente OAuth do login com Google. |
| OpenRouter | Não usado: a conexão com a LLM é cadastrada direto na tela de administração. |


---

# 6. Segurança e Privacidade

| Tema | Medida implementada |
| --- | --- |
| Autenticação | Somente login com Google. Não há senhas no sistema. |
| Autorização | Lista de e-mails com acesso; papel de administrador para as rotas de gestão. |
| Sessão | Token aleatório de 256 bits em cookie HttpOnly, SameSite=Strict e Secure (produção). O banco guarda só o SHA-256 do token. Expira em 8 h (7 dias com "lembrar de mim"). |
| CSRF | Requisições que alteram dados só são aceitas da origem permitida. |
| Abuso | Limite de 20 logins e 5 validações de livro por minuto por IP; corpo das requisições limitado (128 KB; 95 MB no upload) antes de ser lido. |
| Injeção (OWASP A03) | Consultas SQL sempre parametrizadas; entradas validadas pelo Pydantic. |
| Dados sensíveis | API key da LLM criptografada no banco; erros não devolvem valores enviados nem detalhes internos. |
| Cabeçalhos HTTP | CSP, X-Frame-Options, nosniff, Referrer-Policy, COOP e HSTS. |
| Infraestrutura | Sem acesso direto ao banco; a API não fica exposta na internet (só pelo Caddy, via túnel); CI confere as portas expostas. |
| Segredos | `.env` e chaves fora do Git; gitleaks no CI varre o histórico. |
| Escopo da IA | A LLM só recebe trechos dos livros liberados e é instruída a recusar perguntas fora de Tormenta20. |

---

## 6.1 Privacidade e LGPD

- **Quais dados são coletados**
  - Da conta Google: e-mail, nome e identificador da conta.
  - Conversas: perguntas e respostas, para o histórico "Perguntas Anteriores".
  - Sessões de login: IP e navegador (para segurança e para o usuário encerrar sessões).
  - Validação de livros: nome, hash e tamanho do PDF e o resultado. **O PDF não é guardado**: é lido em memória e descartado.
  - Sorteios de tesouro.

- **Como são armazenados**
  - Em SQLite no servidor da aplicação (AWS EC2), sem acesso direto do usuário final, com backup pelo `deploy/backup.sh` (agendável diariamente).
  - A API key da LLM é criptografada; o token de sessão é guardado só como hash.
  - **Compartilhamento com terceiros:** a pergunta, o histórico recente da conversa e os trechos dos livros são enviados ao DeepSeek para gerar a resposta. O e-mail e o nome do usuário não são enviados.

- **Como o usuário pode solicitar remoção de dados**
  - Em **Perguntas Anteriores**, o usuário pode apagar uma conversa ou todas.
  - Em **Minha conta**, pode **excluir a própria conta**, o que remove em cascata conversas, sessões, livros liberados, histórico de validações e sorteios.
  - Também pode encerrar todas as sessões de login abertas.

> **Alteração em relação à v1.0:** a v1.0 afirmava que "não será feita coleta de dados" e que não haveria "persistência de perguntas entre as sessões". Com o histórico de conversas (RF07) e o login, o sistema passou a guardar os dados listados acima.

---

# 7. Planejamento do Projeto

| Marco | Descrição | Situação |
| ----- | --------- | -------- |
| M1 | Fragmentar livros e construir regras de chunks | ✅ Concluído |
| M2 | Estruturar metadados para pesquisa e validação | ✅ Concluído |
| M3 | Estruturar banco de dados | ✅ Concluído |
| M4 | Gerar estrutura e banco vetorial | ✅ Concluído |
| M5 | Desenvolver lógica para recuperar chunks (busca híbrida) | ✅ Concluído |
| M6 | Gerar regras de segurança contra alucinação (harness / caos) | ✅ Concluído |
| M7 | Estruturar o front | ✅ Concluído |
| M8 | Login com Google, lista de acesso e validação do livro por PDF | ✅ Concluído |
| M9 | Implantação (Docker, EC2, Cloudflare) e CI/CD | ✅ Concluído |
| M10 | Avaliar a acurácia das respostas com especialistas (RNF04) | ⏳ Pendente |
| M11 | Aviso de autoridade do mestre na tela (RN04) | ⏳ Pendente |

---

# 8. Referências

- **Ferramentas de IA**
  >Validação encaminhada pelo Professor Diogo
  >[Validação RFC](https://chatgpt.com/g/g-6a277857474081919777d857496ce513-avaliador-de-app-gdd-portfolio-catolica-sc)

- **Documentação técnica**
  - FastAPI — https://fastapi.tiangolo.com/
  - ChromaDB — https://docs.trychroma.com/
  - Ollama — https://ollama.com/
  - BGE-M3 — https://huggingface.co/BAAI/bge-m3
  - DeepSeek API — https://api-docs.deepseek.com/
  - Google Identity Services — https://developers.google.com/identity/gsi/web
  - Lei Geral de Proteção de Dados (Lei nº 13.709/2018)

- **Repositório e guias do projeto**
  - `README.md` — visão geral, arquitetura e execução.
  - `manuais To Do/` — execução, deploy, banco vetorial, CI/CD e problemas conhecidos.
  - `backend/vector_builder/README.md` — construção e avaliação do banco vetorial.

---

# 9. Apêndices

- Protótipos iniciais: `docs/Telas de protótipo/` e `docs/nimb_prototipo/`.
- Mockups do Figma: `docs/Figma/`.
- Pesquisa com usuários: `docs/Formulario Reddit/`.
- Diagramas de fluxo: `RFC_arquivos/`.

---

# 10. Histórico de Revisões

| Versão | Data | Alterações |
| --- | --- | --- |
| 1.0 | 19/02/2026 | Proposta inicial. |
| 2.0 | 06/12/2026 | RFC alinhado à implementação: stack (sem LangChain, DeepSeek, SQLite), modelo de dados real, C4 com diagramas, novos RF09–RF15 e RN05–RN07, RNFs de tempo e escala revistos, KPIs com resultados medidos, fluxos FA04–FA06, LGPD corrigida, segurança detalhada, rolagem de dados retirada do "fora do escopo", planejamento com situação dos marcos, texto de instrução do modelo removido e caminho de imagem corrigido (`/Front/Figma` → `/docs/Figma`). |
