from typing import Literal

from pydantic import Field

from app.schemas.base import CamelModel


class ChaosTemperatureOut(CamelModel):
    value: float
    min: float
    max: float
    step: float
    default: float


class ChaosTemperaturePayload(CamelModel):
    value: float = Field(..., ge=0.5, le=1.5)


class BalanceInfoOut(CamelModel):
    currency: str
    total: str
    granted: str
    topped_up: str


class DeepseekBalanceOut(CamelModel):
    available: bool  # a conta tem saldo para chamadas à API
    connection_name: str
    model: str
    balances: list[BalanceInfoOut]
    checked_at: str


class SoundPreferences(CamelModel):
    default_enabled: bool  # som ligado para quem ainda não escolheu na tela Minha conta
    volume: int = Field(..., ge=0, le=100)


class SoundOut(CamelModel):
    id: str
    category: Literal["waiting", "answer"]
    name: str
    url: str
    builtin: bool  # som de fábrica (remover só tira da lista)
    active: bool
    size_bytes: int | None = None


class AdminSettingsOut(CamelModel):
    chaos_temperature: ChaosTemperatureOut
    sound_preferences: SoundPreferences
    sounds: list[SoundOut]
    sound_max_bytes: int


class PublicSoundOut(CamelModel):
    id: str
    name: str
    url: str


class SoundConfigOut(CamelModel):
    default_enabled: bool
    volume: int
    waiting: list[PublicSoundOut]  # tocam enquanto Nimb pensa (espera)
    answer: list[PublicSoundOut]   # tocam quando a resposta alucinada aparece
