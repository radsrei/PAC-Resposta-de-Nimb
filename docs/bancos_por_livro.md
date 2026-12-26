# Novos livros: um banco por livro ou novas linhas num banco único?

**Decisão:** manter **um banco Chroma por livro** (`vector_store/books/<id>/`) e fazer a **classificação dos trechos global** na busca (todos os livros consultados juntos).

Medido em 24/12/2026 com os 4 livros construídos (Livro Básico, Ameaças, Deuses e Heróis de Arton): 8.629 trechos, `bge-m3` via Ollama, 105 perguntas dos conjuntos `vector_builder/eval/*.json`. "Coleção única" é uma única coleção Chroma com todos os trechos, filtrada por `book_id` (o "novas linhas").

## Latência e precisão da busca vetorial (20 candidatos)

Recall@20 comparado com a busca exata (força bruta), que é o teto.

| Livros que o usuário tem | Banco por livro: p50 | Coleção única: p50 | Banco por livro: recall | Coleção única: recall |
|---|---|---|---|---|
| Todos os 4 | 4,0 ms | **1,1 ms** | **99,1%** | 97,1% |
| 2 livros | **1,9 ms** | 12,5 ms | **98,6%** | 98,1% |
| Só o Básico | **0,9 ms** | 8,3 ms | **98,3%** | 98,0% |
| Só 1 livro pequeno | **0,9 ms** | 5,3 ms | 99,3% | 99,6% |

- A coleção única só ganha quando o usuário tem **todos** os livros, porque aí não há filtro. Com qualquer subconjunto, o filtro por `book_id` deixa a busca de 5 a 9 vezes mais lenta.
- Na prática a diferença é irrelevante: tudo fica abaixo de 15 ms, e a pergunta gasta segundos na LLM.
- O recall do banco por livro é igual ou melhor: cada índice HNSW é menor, e o filtro do Chroma degrada a busca aproximada.

## Recursos

| | Banco por livro | Coleção única |
|---|---|---|
| Abertura a frio (aquecimento da API) | 0,75 s | 0,14 s |
| Memória dos índices carregados | 91 MB | 38 MB |
| Disco | 92 MB | 87 MB |
| Incluir um livro | constrói só a pasta dele | reinsere ou mexe na coleção de todos |

A coleção única economiza cerca de 50 MB de RAM e 0,6 s na subida. Com 4 livros, isso não pesa; passaria a pesar com dezenas de livros.

## O que decide: operação e segurança

1. **Reconstrução atômica por livro.** Cada `build` grava uma pasta `chroma-<data>` nova e troca o `manifest.json` no fim. A API continua lendo a versão anterior durante a construção, e uma construção interrompida não deixa banco pela metade. Numa coleção única, refazer um livro é "apagar as linhas dele e inserir de novo", sem troca atômica e com a coleção dos outros livros aberta e alterada.
2. **Modelo de embeddings por livro.** Cada manifesto guarda provedor, modelo e prefixos. Dá para testar outro modelo em um livro sem refazer os outros. Na coleção única, todos os livros precisam do mesmo modelo, para sempre.
3. **Acesso por livro.** O usuário só consulta o que liberou com o PDF (`book_access`). Com pastas separadas, um livro não liberado nem é aberto. Na coleção única, o acesso depende de um filtro `where` correto em toda consulta.
4. **Distribuição.** Uma instalação pode ter só alguns livros: basta copiar as pastas deles e as linhas do `catalog.json`.
5. **Tabelas e índice de palavras** (`tables-*.sqlite`, `chunks.jsonl`) já são por livro e seguem a mesma versão do banco.

## O que precisou mudar na busca

O ponto fraco do banco por livro estava na **fusão**: o RRF era calculado dentro de cada livro, então o 1º lugar de cada livro tinha a mesma nota. Com 4 livros e `RAG_TOP_K=5`, a resposta vinha com cerca de um trecho de cada livro, mesmo quando só um tinha o assunto. Agora (`app/services/retrieval.py`):

- **vetorial**: os candidatos de todos os livros são reordenados pela similaridade cosseno (mesmo modelo, então comparáveis);
- **palavras (BM25)**: o IDF e o tamanho médio vêm da soma das estatísticas dos livros consultados (`lexical.search_many`), o que dá as mesmas notas de um índice único sem montar um índice por combinação de livros;
- **RRF** sobre essas posições globais. Com um livro só, o resultado é idêntico ao anterior (coberto em `tests/test_multi_book_search.py`).

## Qualidade, buscando em todos os livros (`evaluate --all-books`, busca híbrida)

| Gabarito | r@1 sozinho | r@1 com os 4 | r@5 com os 4 | 1º trecho do livro certo |
|---|---|---|---|---|
| Livro Básico (63 perguntas) | 89% | 73% | 97% | 79% |
| Ameaças de Arton (13) | 92% | 92% | 100% | 100% |
| Deuses de Arton (14) | 93% | 93% | 100% | 100% |
| Heróis de Arton (15) | 80% | 80% | 93% | 100% |

A queda do Básico com os 4 livros é, em geral, o suplemento trazendo a resposta mais completa sobre o mesmo assunto. Exemplos: "Quais ataques o glop tem?" encontra as fichas de Glop em Ameaças de Arton; "Quem é a deusa Valkaria?" encontra o capítulo dela em Deuses de Arton. O gabarito do Básico só aceita a página do Básico, então esses casos contam como erro. Para o usuário, a fonte citada continua correta.

**Similaridade mínima:** com mais livros, aumenta a chance de uma pergunta fora do tema achar algum trecho parecido. Com `RAG_MIN_SIMILARITY=0,45`, as perguntas fora do tema bloqueadas na busca caíram de 43% para 36%, e as do livro continuam 100% respondidas. O valor 0,48 bloquearia 57%, mas perde cerca de 2% das perguntas do Básico. O padrão foi mantido em 0,45: a instrução de escopo do prompt continua recusando o que sobra. Recalibre com `python -m vector_builder evaluate --id <livro> --all-books` ao incluir livros.

## Quando rever a decisão

Se o catálogo passar de algumas dezenas de livros, ou se a maioria dos usuários tiver todos os livros liberados, a memória e o tempo de abertura passam a pesar mais que a operação. Nesse caso, o caminho é agrupar (por exemplo, um banco por editora ou por linha) ou migrar para um servidor vetorial com filtro nativo eficiente. A busca global já está pronta para isso: só muda de onde vêm os candidatos.
