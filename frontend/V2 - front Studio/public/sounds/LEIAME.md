# Sons da alucinação de Nimb

Os sons são mantidos pelo admin na tela **Ajustes especiais** (ícone de coroa em Minha conta),
separados em duas categorias:

- **Espera** (`hallucinationThinking`): toca em loop quando o dado do caos cai (início do "pensamento" laranja).
- **Resposta** (`hallucinationReveal`): toca quando a resposta alucinada aparece (giro + confetes).

A cada vez, um som da categoria é sorteado, sem repetir o último que tocou.

Os arquivos desta pasta são os sons **de fábrica** (lista em `backend/app/services/sound_library.py`).
Na tela de admin eles podem ser tirados da lista e restaurados depois; os sons **enviados** pelo
admin (MP3, OGG ou WAV, até 2 MB) ficam em `backend/data/sounds/` e podem ser excluídos.
Na mesma tela o admin define o padrão de uso: se o som começa ligado para quem ainda não
escolheu em Minha conta, e o volume.

Sem a API (modo simulado ou servidor fora do ar), o front usa a lista `DEFAULT_SOUNDS` de
`src/services/chaosSound.ts` ou as variáveis `VITE_SOUND_HALLUCINATION_THINKING` e
`VITE_SOUND_HALLUCINATION_REVEAL` do `.env.local` (caminhos separados por vírgula).
