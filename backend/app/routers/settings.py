"""
Ajustes especiais (tela de admin, ícone de coroa em Minha conta) e sons para o front.

Somente administradores:
GET    /api/admin/settings                             -> todos os ajustes e a biblioteca de sons
PUT    /api/admin/settings/chaos-temperature           -> temperatura da volta do caos (0,5 a 1,5)
GET    /api/admin/settings/deepseek-balance            -> saldo da conta DeepSeek da conexão ativa
PUT    /api/admin/settings/sounds/preferences          -> padrão de uso dos sons (ligado e volume)
POST   /api/admin/settings/sounds/files                -> envia um som (multipart: category, file)
DELETE /api/admin/settings/sounds/files/{id}           -> remove um som (de fábrica: só da lista)
POST   /api/admin/settings/sounds/files/{id}/restore   -> devolve um som de fábrica à lista

Usuários logados:
GET    /api/sounds                                     -> padrão de uso e sons de espera e resposta
GET    /api/sounds/files/{id}                          -> arquivo de um som enviado por admin
"""

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse

from app.controllers import settings_controller
from app.core.deps import CurrentUser, require_admin, require_user
from app.core.exceptions import AppError
from app.schemas.auth import MessageOut
from app.schemas.settings import (
    AdminSettingsOut,
    ChaosTemperatureOut,
    ChaosTemperaturePayload,
    DeepseekBalanceOut,
    SoundConfigOut,
    SoundOut,
    SoundPreferences,
)
from app.services import sound_library

router = APIRouter(prefix="/api/admin/settings", tags=["admin"])
sounds_router = APIRouter(prefix="/api/sounds", tags=["sounds"])

_READ_CHUNK = 64 * 1024


@router.get("", response_model=AdminSettingsOut)
def get_settings(_: CurrentUser = Depends(require_admin)):
    return settings_controller.overview()


@router.put("/chaos-temperature", response_model=ChaosTemperatureOut)
def set_chaos_temperature(payload: ChaosTemperaturePayload, admin: CurrentUser = Depends(require_admin)):
    return settings_controller.set_chaos_temperature(payload.value, admin["email"])


@router.get("/deepseek-balance", response_model=DeepseekBalanceOut)
def deepseek_balance(_: CurrentUser = Depends(require_admin)):
    return settings_controller.deepseek_balance()


@router.put("/sounds/preferences", response_model=SoundPreferences)
def set_sound_preferences(payload: SoundPreferences, admin: CurrentUser = Depends(require_admin)):
    return sound_library.set_preferences(payload.default_enabled, payload.volume, admin["email"])


@router.post("/sounds/files", response_model=SoundOut, status_code=201)
def upload_sound(
    category: str = Form(...), file: UploadFile = File(...), admin: CurrentUser = Depends(require_admin),
):
    data = bytearray()
    while chunk := file.file.read(_READ_CHUNK):
        data.extend(chunk)
        if len(data) > sound_library.SOUND_MAX_BYTES:
            raise AppError(f"Arquivo maior que o limite de {sound_library.SOUND_MAX_BYTES // (1024 * 1024)} MB.")
    return sound_library.add_sound(category, file.filename, bytes(data), admin["email"])


@router.delete("/sounds/files/{sound_id}", response_model=MessageOut)
def remove_sound(sound_id: str, admin: CurrentUser = Depends(require_admin)):
    sound_library.remove_sound(sound_id, admin["email"])
    return {"message": "Som removido."}


@router.post("/sounds/files/{sound_id}/restore", response_model=MessageOut)
def restore_sound(sound_id: str, admin: CurrentUser = Depends(require_admin)):
    sound_library.restore_builtin(sound_id, admin["email"])
    return {"message": "Som restaurado."}


@sounds_router.get("", response_model=SoundConfigOut)
def sound_config(_: CurrentUser = Depends(require_user)):
    return sound_library.public_config()


@sounds_router.get("/files/{sound_id}")
def sound_file(sound_id: str, _: CurrentUser = Depends(require_user)):
    path, media_type = sound_library.file_for(sound_id)
    return FileResponse(path, media_type=media_type)
