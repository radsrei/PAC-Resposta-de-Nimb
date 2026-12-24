"""
Modo local/offline (LOCAL_MODE=true): o sistema roda sem login, só no próprio computador.

- Não há tela de login nem cookie de sessão: toda requisição vem do "usuário local"
  (LOCAL_USER_EMAIL), administrador, criado no banco na primeira requisição.
- Só são aceitas requisições do próprio computador (127.0.0.1 / ::1). Mesmo que a API
  seja iniciada com --host 0.0.0.0 por engano, outro aparelho da rede recebe 403.
- Todos os livros do catálogo (vector_store/catalog.json) ficam liberados, sem envio do PDF.

Para voltar ao login com Google: LOCAL_MODE=false (ver MODO_OFFLINE.md).

As configurações são lidas de `config.settings` a cada chamada (e não importadas por
nome) para que os testes possam trocá-las.
"""

from typing import Any

from fastapi import Request

from app.core import config
from app.core.exceptions import ForbiddenError, NotFoundError
from app.repositories import user_repository

LOOPBACK = {"127.0.0.1", "::1", "localhost"}
# Marca gravada em book_access.granted_at para livros liberados pelo modo local
LOCAL_GRANT = "local-mode"


def enabled() -> bool:
    return config.settings.local_mode


def is_local_client(request: Request) -> bool:
    return request.client is not None and request.client.host in LOOPBACK


def local_user(request: Request) -> dict[str, Any]:
    """Usuário local (admin, ativo). Cria ou corrige a conta no banco quando preciso."""
    if not is_local_client(request):
        raise ForbiddenError("Modo local: acesso permitido somente pelo próprio computador.")

    email = config.settings.local_user_email.strip().lower()
    user = user_repository.get(email)
    if user is None:
        user = user_repository.create(email, config.settings.local_user_name, "admin")
    elif user["role"] != "admin" or not user["is_active"]:
        user = user_repository.update(email, {"role": "admin", "is_active": True})
    user["token_hash"] = ""
    return user


def block_in_local_mode() -> None:
    """Dependência das rotas de login/sessão: no modo local respondem como se não existissem."""
    if enabled():
        raise NotFoundError("Not Found")
