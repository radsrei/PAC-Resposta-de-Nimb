"""
Biblioteca de efeitos sonoros da alucinação, mantida na tela de admin.

Duas categorias, que o front toca em momentos diferentes:
- `waiting` (espera):   enquanto Nimb "pensa" numa resposta que vai alucinar (repete em loop);
- `answer`  (resposta): quando a resposta alucinada aparece.

Sons de cada categoria:
- de fábrica (BUILTIN_SOUNDS): arquivos do front em `public/sounds/`. "Remover" só os tira da
  lista (ajuste `sounds.removed_builtins`), e dá para restaurar;
- enviados por admins: o arquivo fica em `data/sounds/` e é servido por GET /api/sounds/files/{id};
  remover apaga o arquivo.

Padrão de uso (`sounds.preferences`): se o som começa ligado para quem ainda não escolheu na
tela Minha conta, e o volume. A escolha de cada usuário continua valendo no navegador dele.
"""

import logging
import re
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.exceptions import AppError, NotFoundError
from app.repositories import settings_repository, sound_repository

logger = logging.getLogger("nimb.sounds")

CATEGORIES = ("waiting", "answer")
SOUND_MAX_BYTES = 2 * 1024 * 1024  # 2 MB por arquivo
SOUNDS_PER_CATEGORY = 20  # enviados por admins, em cada categoria

REMOVED_BUILTINS_KEY = "sounds.removed_builtins"
PREFERENCES_KEY = "sounds.preferences"
DEFAULT_PREFERENCES = {"default_enabled": False, "volume": 60}

# Sons de fábrica (arquivos em frontend/.../public/sounds/)
BUILTIN_SOUNDS: tuple[dict[str, str], ...] = tuple(
    {"id": f"builtin-{re.sub(r'[^a-z0-9]+', '-', file.lower().rsplit('.', 1)[0]).strip('-')}",
     "category": category, "name": file.rsplit(".", 1)[0], "url": f"/sounds/{file}"}
    for category, files in (
        ("waiting", ("Space cat.mp3", "dexter-meme.mp3", "indian-song.mp3")),
        ("answer", ("xaropinho-rapaz.mp3", "cosmo-ou-sera.mp3", "tomar cafe.mp3", "procure saber.mp3",
                    "deu-errado.mp3", "desculpe.mp3", "lata-bebida.mp3")),
    )
    for file in files
)
_BUILTIN_IDS = {s["id"] for s in BUILTIN_SOUNDS}


def sounds_dir() -> Path:
    return settings.database_path.parent / "sounds"


# --------------------------------------------------------------------------
# Padrão de uso
# --------------------------------------------------------------------------
def get_preferences() -> dict[str, Any]:
    saved = settings_repository.get(PREFERENCES_KEY, {}) or {}
    return {**DEFAULT_PREFERENCES, **{k: v for k, v in saved.items() if k in DEFAULT_PREFERENCES}}


def set_preferences(default_enabled: bool, volume: int, admin_email: str) -> dict[str, Any]:
    prefs = {"default_enabled": bool(default_enabled), "volume": int(volume)}
    settings_repository.set(PREFERENCES_KEY, prefs, admin_email)
    logger.info("Admin %s ajustou o padrão dos sons: %s", admin_email, prefs)
    return prefs


# --------------------------------------------------------------------------
# Biblioteca
# --------------------------------------------------------------------------
def _removed_builtins() -> set[str]:
    return set(settings_repository.get(REMOVED_BUILTINS_KEY, []) or [])


def _uploaded_out(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "category": row["category"],
        "name": row["name"],
        "url": f"/api/sounds/files/{row['id']}",
        "builtin": False,
        "active": True,
        "size_bytes": row["size_bytes"],
    }


def library() -> list[dict[str, Any]]:
    """Todos os sons, inclusive os de fábrica removidos (`active` False), para a tela de admin."""
    removed = _removed_builtins()
    builtins = [{**s, "builtin": True, "active": s["id"] not in removed, "size_bytes": None}
                for s in BUILTIN_SOUNDS]
    return builtins + [_uploaded_out(r) for r in sound_repository.list_all()]


def public_config() -> dict[str, Any]:
    """O que o front toca: padrão de uso e os sons ativos de cada categoria."""
    prefs = get_preferences()
    active = [s for s in library() if s["active"]]
    return {
        "default_enabled": prefs["default_enabled"],
        "volume": prefs["volume"],
        **{category: [{"id": s["id"], "name": s["name"], "url": s["url"]}
                      for s in active if s["category"] == category]
           for category in CATEGORIES},
    }


def _detect_audio(data: bytes) -> tuple[str, str] | None:
    """(extensão, tipo) pelo conteúdo do arquivo, não pelo nome."""
    if data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0):
        return ".mp3", "audio/mpeg"
    if data[:4] == b"OggS":
        return ".ogg", "audio/ogg"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return ".wav", "audio/wav"
    return None


def _clean_name(filename: str | None) -> str:
    stem = Path(filename or "").stem
    name = re.sub(r"[^\w\s\-().]", "", stem, flags=re.UNICODE).strip()
    return (name or "efeito sonoro")[:60]


def add_sound(category: str, filename: str | None, data: bytes, admin_email: str) -> dict[str, Any]:
    if category not in CATEGORIES:
        raise AppError("Categoria inválida: use 'waiting' (espera) ou 'answer' (resposta).")
    if not data:
        raise AppError("Arquivo vazio.")
    if len(data) > SOUND_MAX_BYTES:
        raise AppError(f"Arquivo maior que o limite de {SOUND_MAX_BYTES // (1024 * 1024)} MB.")
    detected = _detect_audio(data)
    if detected is None:
        raise AppError("Formato não reconhecido: envie um áudio MP3, OGG ou WAV.")
    if sound_repository.count(category) >= SOUNDS_PER_CATEGORY:
        raise AppError(f"Limite de {SOUNDS_PER_CATEGORY} sons enviados nesta categoria. Remova algum antes.")

    extension, media_type = detected
    row = sound_repository.create(category, _clean_name(filename), extension, media_type, len(data), admin_email)
    folder = sounds_dir()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        (folder / row["filename"]).write_bytes(data)
    except OSError:
        sound_repository.delete(row["id"])
        raise
    logger.info("Admin %s enviou o som %s (%s, %d bytes)", admin_email, row["name"], category, len(data))
    return _uploaded_out(row)


def remove_sound(sound_id: str, admin_email: str) -> None:
    if sound_id in _BUILTIN_IDS:
        settings_repository.set(REMOVED_BUILTINS_KEY, sorted(_removed_builtins() | {sound_id}), admin_email)
        return
    row = sound_repository.get(sound_id)
    if row is None:
        raise NotFoundError("Som não encontrado.")
    sound_repository.delete(sound_id)
    (sounds_dir() / row["filename"]).unlink(missing_ok=True)
    logger.info("Admin %s removeu o som %s", admin_email, row["name"])


def restore_builtin(sound_id: str, admin_email: str) -> None:
    if sound_id not in _BUILTIN_IDS:
        raise NotFoundError("Só sons de fábrica podem ser restaurados.")
    settings_repository.set(REMOVED_BUILTINS_KEY, sorted(_removed_builtins() - {sound_id}), admin_email)


def file_for(sound_id: str) -> tuple[Path, str]:
    row = sound_repository.get(sound_id)
    path = sounds_dir() / row["filename"] if row else None
    if row is None or not path.is_file():
        raise NotFoundError("Som não encontrado.")
    return path, row["media_type"]
