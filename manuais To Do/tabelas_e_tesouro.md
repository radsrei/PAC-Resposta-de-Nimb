# Tabelas do livro em SQL e sorteio de tesouro

Este documento descreve como as tabelas do livro passaram a ser guardadas em estrutura (SQLite), como a busca do chat usa essas tabelas e como funciona o sorteio de tesouro. Ao final está a lista do que falta revisar.

## 1. Visão geral

Antes, cada tabela do livro virava um trecho de texto com as células separadas por `|`. A busca achava a tabela, mas a LLM recebia um pedaço sem cabeçalho nem grupo, às vezes cortado no meio.

Agora o construtor (`python -m vector_builder build`) gera, junto com o banco vetorial:

| O quê | Onde | Para quê |
|---|---|---|
| Trecho da tabela (como antes) | Chroma + `chunks.jsonl` | a busca achar a tabela pelo assunto |
| **Um trecho por linha da tabela** (`kind = linha_tabela`) | Chroma + `chunks.jsonl` | a busca achar o item exato ("adaga", "anel do sustento") |
| **Tabelas em estrutura** | `vector_store/books/<livro>/tables-<data>.sqlite` | entregar à LLM a tabela organizada, com cabeçalho, grupo e página |

A API cria, a partir desse SQLite, o **espaço do tesouro**: `backend/data/tesouro/<livro>.sqlite`. É uma cópia só com as tabelas do sorteio e as criaturas, refeita sozinha quando o livro é reconstruído.

```
PDF ──► extract.py ──► chunking.py ──► trechos de texto ─┐
                    └► tables.py ───► tabelas ──┬────────┼► Chroma (embeddings) + chunks.jsonl
                                                ├► trechos por linha
                                                └► tables-<data>.sqlite
                                                        │
API: busca ──► trecho de tabela ou de linha ──► tabela organizada no prompt
API: tesouro ──► data/tesouro/<livro>.sqlite ──► sorteio ──► histórico (nimb.db)
```

## 2. Correções na extração das tabelas

| Problema | Causa | Correção |
|---|---|---|
| Tabelas 8-7 a 8-15 (itens mágicos), 3-8 e 6-7 não existiam no banco | o cabeçalho (`d% Encanto Efeito`) usa a fonte do texto corrido e encerrava a tabela | a tabela só termina com texto corrido que não seja linha de tabela (`chunking.py`) |
| Tabelas pequenas sumiam dentro do trecho anterior (3-4 Munições, 4-1) | regra das entradas pequenas | tabelas nunca são juntadas a outros trechos |
| Colunas coladas (`CríticoAlcance`, `01-05 Ameaçadora`, `MaiorValor`) | o espaço largo (tab) entre colunas era descartado; colunas estreitas ficam a menos de 12 pt | o tab separa células; na fonte de tabela o limite é 5 pt; distância medida do último caractere visível |
| Cabeçalho da 8-1 colado no título | a regra que junta "ND X" ao nome das criaturas | só junta quando a linha tem uma célula |
| Palavras coladas no texto corrido (`CorpoAdaga`, `Símbolodo`, `Tormenta20é`) | o espaço entre duas partes de texto era descartado | o espaço é mantido |
| Partes de uma linha fora de ordem (nota antes de `91-100` na 8-5) | ordem do PDF | as partes de cada linha são ordenadas da esquerda para a direita |

Para conferir que o texto corrido não piorou, os trechos foram comparados com os da construção anterior: nenhuma palavra nova partida; as diferenças são linhas de tabela que mudaram de lugar e colagens corrigidas.

## 3. Montagem das tabelas (`vector_builder/tables.py`)

Cada célula guarda o início e o fim da sua posição na página. A partir das linhas de cada tabela:

- **Cabeçalho**: as linhas em negrito antes do primeiro dado. Partes empilhadas na mesma coluna são juntadas ("Nível de" + "personagem"). Um cabeçalho colado que cobre duas colunas de dados é separado (`d% Arma`).
- **Alinhamento**: cada célula vai para a coluna mais próxima pelo início, pelo centro ou pelo fim (as colunas do livro são centralizadas, à esquerda ou à direita).
- **Subtabelas lado a lado**: quando o primeiro nome do cabeçalho se repete (`d% | Arma | d% | Arma`), cada metade vira uma subtabela. Se os nomes diferem (`Armas`, `Armaduras/Escudos`, `Esotéricos` na 8-5), cada uma vira um grupo.
- **Grupos**: linha em negrito com uma célula (`Corpo a Corpo — Leves`), ou uma por subtabela (`Equipamento de Aventura | Vestuário`). Cabeçalhos que mudam só a primeira coluna (`Armas Simples`, `Armas Marciais`) também viram grupo, e a coluna passa a se chamar `Nome`.
- **Células em várias linhas**: a continuação alinhada a uma coluna é somada à célula da linha anterior (`Juncos (Sobrevivência)`, preços das poções).
- **Primeira coluna em branco** herda o valor de cima (o ND na Tabela 8-1).
- **Notas**: linhas longas ou com marcador colado (`1Conta como duas melhorias`, `+%Na rolagem...`) viram notas da tabela; o marcador do item (`Atroz1`) é retirado e a nota fica ligada à linha.
- **Continuação**: as partes "(Continuação)" entram na mesma tabela.
- **Nome em duas linhas** (Heróis de Arton, 3-9 e 3-11: "Ampulheta da" / "harmonia temporal", com categoria e preço centralizados numa linha à parte): a continuação em minúscula, na mesma coluna, entra na célula do nome (`extract.py`), e a linha que só tem o nome é completada pela linha seguinte que só tem as outras colunas, em vez de virar duas linhas truncadas.
- **Cabeçalho numa célula só** ("Armadura/Escudo Categoria Preço", 3-9 do Heróis): não encerra a tabela logo após o título (`chunking.py`); as linhas até a primeira com todas as colunas esperam, e o cabeçalho é dividido pelas colunas dessa linha.
- **Texto longo numa coluna de dentro** ("Exemplos" da 8-2 em várias linhas): continua a linha aberta; rodapés com marcador (`1Apenas escudos...`) seguem como nota.

### Estrutura do SQLite (`tables-<data>.sqlite`)

```sql
book_tables (key PK, number, title, label, chapter, page_start, page_end,
             printed_start, printed_end, columns JSON, notes JSON, chunks JSON)
table_rows  (id PK, table_key → book_tables, position, grp, name, cells JSON,
             notes JSON, page, printed, chunk_index, text)
table_rows_fts  -- busca por texto (FTS5, sem acentos) em name + text
entries     (chunk_index PK, title, path, chapter, kind, printed_start, table_key)
```

- `key` é o número da tabela (`8-1`) ou o título sem acento, para as tabelas sem número (`poderes-concedidos`).
- `cells` é um objeto `{coluna: valor}`; em tabelas com subtabelas, cada linha tem as colunas da sua subtabela.
- `chunk_index` liga a linha ao trecho dela no Chroma; `book_tables.chunks` liga a tabela aos trechos de tabela.
- `entries` é o índice de todas as entradas do livro (magias, ameaças, poderes…) com o trecho de cada uma, para ligar uma linha de tabela à descrição completa.
- O arquivo é versionado como a pasta do Chroma (`tables_db` no `manifest.json`), com troca atômica.

## 4. A tabela na resposta do chat (etapa A)

Em `app/services/retrieval.py`:

1. A busca híbrida devolve trechos de texto, de tabela e de linha.
2. Trechos da mesma tabela viram **uma passagem só**: as linhas encontradas se somam; se veio o trecho da tabela inteira, vale a tabela toda.
3. O texto da passagem é trocado pela tabela organizada do SQLite (`app/services/book_tables.py`): título, página, grupos, cabeçalho e as notas.
   - Linhas encontradas → só essas linhas, com o cabeçalho (`Tabela 3-3: Armas (p. 144-145) — 2 de 47 linhas`).
   - Tabela inteira → a tabela toda, se couber em 6.000 caracteres; senão fica o trecho original.

A LLM continua sem escrever SQL: recebe as linhas certas e completas. A página citada é a da linha.

## 5. Sorteio de tesouro

### Espaço próprio

`backend/data/tesouro/<livro>.sqlite` (pasta configurável em `TREASURE_DIR`), fora do Git, como o `nimb.db`. No Docker fica no volume `nimb_data`.

| Tabela | Conteúdo |
|---|---|
| `treasure_nd` | Tabela 8-1: ND, coluna (dinheiro/itens), faixa de d% e resultado |
| `roll_tables` | 8-2 a 8-15 por papel: riqueza (menor/média/maior), diverso, equipamento (arma/armadura/esotérico), superior, encantos, específicos, poções, acessórios (menor/médio/maior); com efeito, preço e notas. Também as **tabelas d% geradas dos suplementos** (ver abaixo). Cada linha tem `book_id`/`book_title` e `tier` (categoria do item específico de suplemento: `menor`, `media`, `maior`; vazio no Básico) |
| `creatures` | criaturas de todos os livros construídos (Capítulo 7 do Básico, Ameaças de Arton, Deuses de Arton...): nome, ND, tipo de tesouro da ficha (Nenhum/Padrão/Metade/Dobro/Triplo + extras), `book_id` e `book_title` |
| `meta` | livro, assinatura dos bancos de origem (`built_at` de cada livro) e fonte (tabela e página) de cada papel |

É montado pela API a partir do banco do livro, na subida (`treasure_store.prepare_all`) ou no primeiro sorteio, e refeito quando o `built_at` de qualquer livro de origem muda (o das tabelas ou o de um suplemento com criaturas). O mapa "papel → tabela" de cada livro fica em `SOURCES` (`app/services/treasure_store.py`).

### Itens dos suplementos nas tabelas do sorteio

Os suplementos não têm d% para os seus itens, só nome, categoria e preço. Para que entrem no sorteio, cada tabela listada em `SUPPLEMENT_TABLES` (`treasure_store.py`) vira, no banco de tesouro, uma tabela d% no formato das do Básico, com faixas iguais por item (2 itens: 01-50 e 51-100):

| Livro | Tabela do livro | Papel no sorteio (amplia) |
|---|---|---|
| Heróis de Arton | 3-1 Armas, 3-3 Armaduras & Escudos | equipamento (8-4), coluna arma / armadura |
| Heróis de Arton | 3-8 Armas Específicas, 3-9 Armaduras & Escudos Específicos | arma/armadura específica (8-9 / 8-11), pela categoria do item |
| Heróis de Arton | 3-11 Acessórios Específicos | acessório menor/médio/maior (8-13 a 8-15), pela categoria |
| Ameaças de Arton | 3-1 Novas Armas, 3-2 Novas Armaduras e Escudos | equipamento (8-4) |

Linhas sem preço ou sem categoria (resto de cabeçalho, nota) ficam fora. O grupo da linha ("Escudos", "Armas Marciais > ...") vai no detalhe do item: a regra "apenas escudos" reconhece broquel e sagna por ele. O Deuses de Arton não tem itens dessas categorias (só itens gerais e melhorias).

**Regra da casa no sorteio**: quando mais de um livro liberado tem itens para a rolagem, um d% escolhe o livro, com faixas proporcionais ao número de itens de cada um (acessório menor: Básico 21 itens e Heróis 23 → 01-48 Básico, 49-100 Heróis; armadura base: Básico 11, Ameaças 4, Heróis 14 → 01-38, 39-52, 53-100); depois rola-se o d% na tabela desse livro, como no Básico. Um item específico de suplemento só sai para um item mágico da mesma categoria (uma arma específica "Maior" do Heróis só num item mágico maior); o Básico não separa os seus por categoria. Livro não liberado fica fora, sem rolagem a mais. O resultado cita o livro e a tabela do item e traz uma nota avisando da regra da casa.

### Regras aplicadas (`app/services/treasure.py`, Capítulo 8 do livro)

- **Tipo de tesouro**: o da ficha da criatura, ou o informado. Nenhum = sem sorteio; Metade = dinheiro pela metade; Dobro = duas rolagens em cada coluna; Triplo (Deuses de Arton) = três.
- **Tabela 8-1**: d% na linha do ND, uma vez na coluna Dinheiro e outra na coluna Itens. ND acima da tabela usa a última linha (com aviso).
- **Moedas**: `2d6+1x100 T$` → (2d6+1) × 100. TC = 0,1 T$, TO = 10 T$.
- **Riquezas**: quantidade, d% na coluna da categoria da 8-2, valor pelos dados da tabela e exemplos.
- **Diverso**: 8-3.
- **Equipamento**: 1d6 para o tipo (1–3 arma, 4–5 armadura/escudo, 6 esotérico) e 8-4.
- **Superior (N melhorias)**: item da 8-4 e uma rolagem na 8-5 por melhoria, sem repetir; "conta como duas" ocupa duas; material especial rola 1d6 para o material.
- **Poções**: quantidade e d% na 8-12.
- **Mágico (menor/médio/maior)**: 1d6 para o tipo (1–2 arma, 3 armadura/escudo, 4–6 acessório). Arma e armadura: item da 8-4 e 1, 2 ou 3 encantos (8-8 / 8-10); "conta como dois" vale dois e é rolado de novo em item menor; "apenas escudos" é rolado de novo em armadura; "item específico" troca tudo por um da 8-9 / 8-11. Acessório: 8-13, 8-14 ou 8-15.
- **`+%`**: +20 no d% de riqueza ou poção (máximo 100). **`2D`**: rola 2d6 para o tipo e devolve as duas opções para o jogador escolher.
- Cada resultado traz a rolagem, os detalhes e a fonte (tabela e página). Os dados usam `secrets.SystemRandom`.

### API (login obrigatório; o usuário precisa ter liberado o livro)

| Rota | Uso |
|---|---|
| `POST /api/tesouro/sortear` | `{"creature": "necromante"}` ou `{"nd": "7", "treasureType": "dobro"}` (`bookId` opcional). Devolve as rolagens, as recompensas, o total em T$ e as fontes, e grava no histórico |
| `POST /api/tesouro/sortear-grupo` | `{"creatures": [{"creature": "Necromante", "quantity": 2}]}`: uma rolagem automática por unidade (até 10 criaturas e 20 de cada). Devolve os resultados por criatura e o total |
| `POST /api/tesouro/consultar` | Resultados rolados na mesa: `{"creature": "Necromante", "values": [45, 9]}`, na ordem em que foram pedidos. O sorteio é refeito com esses valores e para na primeira rolagem que falta: devolve `done: false`, os passos já informados (`steps`) e o próximo dado (`next`: `dice` como `2d8`, `count`, `sides` e `purpose` com a tabela e o motivo). Com todos os dados, devolve `done: true` e o tesouro em `result`, gravado no histórico. Valor fora do intervalo do dado: **400** |
| `GET /api/tesouro/criaturas?q=dragao` | criaturas dos livros liberados, com ND (`nd` e `ndValue`), tipo de tesouro, `bookId` e `bookTitle` (para autocompletar; `limit` até 1000) |
| `GET /api/tesouro/nds` | NDs da Tabela 8-1 |
| `GET /api/tesouro/historico?limit=20` | últimos sorteios do usuário (tabela `treasure_rolls` do `nimb.db`) |

Nas rotas com criatura, `creatureBook` (opcional) escolhe o livro quando o mesmo nome existe em mais de um; sem ele vale o primeiro livro liberado (o das tabelas antes dos suplementos). Criatura de livro não liberado: **404**.

Sem livro liberado a resposta é **428**, como nas perguntas; criatura ou ND inexistente, **404**/**400**.

### Tela (`frontend/V2 - front Studio/src/components/modals/TreasureModal.tsx`)

- Aberta pelo botão **Sorteio de Tesouro** na barra lateral esquerda (abaixo de "Nova Sinapse Neural").
- **Separadores**: filtros de **livro** e de **ND** acima da busca (com "Limpar filtros" e a contagem "N de M criaturas"); a lista suspensa sai em ordem de ND, com um cabeçalho fixo por ND.
- **Criaturas**: campo de busca com lista suspensa (nome, livro, ND e tipo de tesouro; a busca aceita o nome ou o livro; setas e Enter funcionam). Escolher a mesma criatura de novo soma 1 na quantidade; a quantidade também muda pelos botões − / + ou digitando (1 a 20).
- **Rolagem automática**: um botão sorteia tudo (`sortear-grupo`).
- **Informar resultados** (consulta nas tabelas com os dados rolados na mesa, `consultar`):
  - um quadro "Dados a rolar" mostra, por criatura, quantos 1d100 rolar na Tabela 8-1 (Dinheiro e Itens, dois de cada no Dobro) e avisa que cada resultado pede os seus dados (moedas como 2d8, 1d6 para o tipo do item, 1d100 nas tabelas 8-2 a 8-15);
  - as unidades são consultadas uma por vez: o sistema mostra "Role 2d8 e informe a soma" com a tabela e o motivo, o jogador digita o valor (Enter ou "Consultar tabela") e vem o próximo dado, até o tesouro sair; "Desfazer" volta o último valor;
  - o valor é conferido no intervalo do dado (2d8: 2 a 16; no d%, 00 = 100); cada passo mostra o que o valor encontrou na tabela (`outcome`, com a faixa de d%) ou por que foi descartado (melhoria/encanto já escolhido, conta como dois e só resta 1, apenas escudos), e o novo pedido lista o que já foi escolhido. Ex.: na Tabela 8-5 (armadura), 01-15 é Ajustada: depois dela, qualquer valor de 01 a 15 pede nova rolagem;
  - criaturas com tesouro Nenhum ou especial terminam sem pedir dados.
- **Resultado**: total geral e por criatura, e para cada unidade o d% da Tabela 8-1, o resultado, as recompensas com detalhes, as opções 2D e as fontes. No modo informado o resultado aparece conforme cada unidade termina.
- **Saída**: Esc ou X abrem a confirmação "Sair do sorteio?" (Esc de novo volta ao sorteio). Clicar fora não fecha. Os sorteios feitos já estão gravados no histórico.

## 6. Como rodar

```bash
cd backend
python -m vector_builder build ../Livros/T20_teste.pdf --id t20-basico --skip-register --dry-run   # revisar: preview/t20-basico.tables.sqlite
python -m vector_builder build ../Livros/T20_teste.pdf --id t20-basico --skip-register             # construir
python -m vector_builder evaluate                                                                  # medir a busca
```

Depois de reconstruir, reinicie a API: ela refaz o espaço do tesouro sozinha. No servidor, basta enviar a pasta `vector_store` como antes.

## 7. Resultado no Tormenta20

Construção de 30/10/2026 (`Livros/T20_teste.pdf`, 407 páginas, 265 s com Ollama/bge-m3):

| Item | Antes | Agora |
|---|---|---|
| Tabelas no banco | 56 trechos, sem estrutura; 8-7 a 8-15, 3-4, 3-8, 4-1 e 6-7 ausentes ou escondidas | **65 tabelas, 1.496 linhas**, todas com cabeçalho reconhecido |
| Trechos | 1.313 | 1.322 de texto + 1.496 de linha de tabela |
| Faixas de d% das tabelas de tesouro (8-1 a 8-15) | — | todas cobrem de 01 a 100, sem buraco |

**Busca** (`python -m vector_builder evaluate`, 63 perguntas: as 48 anteriores + 15 sobre tabelas):

| Busca híbrida | r@1 | r@5 | MRR |
|---|---|---|---|
| estrito (página e título) | 87% | 100% | 0,93 |
| só as 15 de tabela | 13/15 | 15/15 | — |

O mínimo de similaridade 0,45 continua respondendo 100% das perguntas do livro. No gabarito, a pergunta do custo em PM passou a aceitar a `Tabela 4-1`, que antes ficava escondida no trecho "Lançando Magias".

**Sorteio de tesouro**:

- Espaço do tesouro: 180 faixas da Tabela 8-1 (22 NDs × dinheiro/itens), 366 faixas das tabelas 8-2 a 8-15, 82 entradas com ND (78 criaturas e 4 perigos).
- Tipo de tesouro de todas as criaturas lido da ficha: Padrão 32, Nenhum 29 (11 delas com tesouro especial, como venenos e couro), Metade 12, Dobro 9. Os 4 perigos (Avalanche, Jornada pelos ermos, Sala Esmagadora, Tempestade em Alto Mar) não têm ficha de tesouro e usam Padrão.
- 9.900 sorteios automáticos (todos os NDs, Padrão/Metade/Dobro): nenhum erro e nenhum resultado sem regra.
- Com os suplementos (construção de 26/12/2026): 554 criaturas (Básico 82, Ameaças 405, Deuses 67; Triplo: Avatar de Kallyadranoch) e 170 itens de suplemento em tabelas d% (Heróis 150: 59 de equipamento, 17 armas e 10 armaduras específicas, 64 acessórios; Ameaças 20 de equipamento). 5.280 sorteios automáticos com os quatro livros liberados (todos os NDs, Padrão/Metade/Dobro/Triplo): nenhum erro e nenhum resultado sem regra; das fontes citadas, 15.352 do Básico, 2.184 do Heróis e 464 do Ameaças. Com só o Básico liberado, nenhum item de suplemento.
- Rotas testadas com uma cópia do `nimb.db`: sorteio por criatura (Necromante, ND 7, Dobro) e por ND; 400 para ND inválido, 422 sem criatura nem ND, 404 para criatura inexistente, 428 para usuário sem o livro; histórico gravado.

## 8. To Do — revisar e ajustar

- [x] **Interface do sorteio**: pop-up com criaturas, quantidade, d% informados ou automáticos e resultado (ver seção 5, "Tela").
- [ ] **Tela do sorteio, próximos passos**: mostrar o histórico (`GET /api/tesouro/historico`), sorteio só pelo ND e troca do tipo de tesouro; mostrar no resultado os dados informados de cada unidade.
- [ ] **Etapa B (comparações)**: dar à LLM uma ferramenta `consultar_tabela(tabela, filtros, ordenar_por)` com SQL parametrizado e somente leitura, para perguntas como "a arma de duas mãos mais barata com dano 1d10". As tabelas e o índice FTS já estão prontos para isso.
- [ ] **Tabelas com estrutura mais simples**: 6-1 (rótulo abaixo dos valores) e 5-2/8-7 (cabeçalho em duas linhas) saem certas no texto, mas conferir a coluna de cada valor.
- [ ] **Ligar linha de tabela à entrada completa**: usar `entries` para trazer, junto da linha da Tabela 1-5 ("Caminho do arcanista"), a descrição da habilidade.
- [ ] **Extras do tesouro da ficha** ("Padrão mais adaga da Tormenta", "1d4 doses de veneno…") aparecem como nota no sorteio, sem rolagem automática.
- [ ] **Pré-requisitos de encantos** (Magnífica exige Formidável) não são verificados no sorteio.
- [x] **Outro livro**: as tabelas de sorteio continuam as do `t20-basico` (`SOURCES`); as criaturas de todos os livros entram no sorteio, e os itens com categoria/preço dos suplementos viram tabelas d% (regra da casa, ver "Itens dos suplementos").
- [ ] **Itens dos suplementos ainda fora**: esotéricos específicos (Heróis 3-10: o Básico não sorteia esotérico mágico), encantos novos de esotéricos e acessórios (Heróis, sem tabela), itens gerais (Heróis 3-4, Ameaças 3-3, Deuses 1-3: a 8-3 é uma lista fechada), materiais especiais (Ameaças 3-4) e as tabelas de encontros aleatórios (Ameaças, Apêndice D), que não são tesouro.
