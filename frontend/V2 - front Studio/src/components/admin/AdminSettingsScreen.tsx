import React, { useEffect, useRef, useState } from 'react';
import {
  AdminSettings,
  adminSettingsApi,
  DeepseekBalance,
  SoundCategory,
  SoundEffect,
  SoundPreferences,
} from '../../services/settingsApi';
import { API_BASE } from '../../services/http';
import { loadChaosSoundConfig } from '../../services/chaosSound';
import { ToggleSwitch } from '../layout/ToggleSwitch';
import { CrownIcon } from './CrownIcon';

// Tela "Ajustes especiais" (somente administradores; o backend também recusa os demais).

const cardClass = 'p-5 rounded-2xl bg-[#1B1B22] border border-[rgba(162,89,255,0.25)] flex flex-col gap-3';
const greenButton =
  'px-4 py-2 rounded-lg bg-[#39D98A]/15 border border-[#39D98A]/40 text-[#39D98A] text-xs font-semibold cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed';
const roundButton =
  'w-10 h-10 rounded-full bg-[#181827] hover:bg-[#222236] border border-[#39D98A]/30 text-[#39D98A] flex items-center justify-center cursor-pointer disabled:opacity-30 disabled:cursor-not-allowed transition-all active:scale-95';

type Feedback = { type: 'ok' | 'error'; text: string } | null;

const FeedbackLine: React.FC<{ feedback: Feedback }> = ({ feedback }) =>
  feedback ? (
    <p className={`text-xs font-mono ${feedback.type === 'ok' ? 'text-[#39D98A]' : 'text-red-300'}`}>
      {feedback.text}
    </p>
  ) : null;

const formatTemp = (value: number) => value.toFixed(1).replace('.', ',');

const formatMoney = (value: string, currency: string) => {
  const amount = Number(value);
  if (Number.isNaN(amount)) return `${value} ${currency}`;
  return amount.toLocaleString('pt-BR', { style: 'currency', currency });
};

const CATEGORY_INFO: Record<SoundCategory, { title: string; icon: string; hint: string }> = {
  waiting: {
    title: 'Espera',
    icon: 'hourglass_top',
    hint: 'Toca em loop enquanto Nimb "pensa" numa resposta que vai alucinar.',
  },
  answer: {
    title: 'Resposta',
    icon: 'celebration',
    hint: 'Toca quando a resposta alucinada aparece (giro + confetes).',
  },
};

// ---------------------------------------------------------------------------
// Temperatura da volta do caos
// ---------------------------------------------------------------------------
const TemperatureCard: React.FC<{ settings: AdminSettings; onChange: (s: AdminSettings) => void }> = ({
  settings,
  onChange,
}) => {
  const temp = settings.chaosTemperature;
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<Feedback>(null);

  const save = async (value: number) => {
    const next = Math.round(Math.min(temp.max, Math.max(temp.min, value)) * 10) / 10;
    if (next === temp.value) return;
    setBusy(true);
    setFeedback(null);
    try {
      const saved = await adminSettingsApi.setChaosTemperature(next);
      onChange({ ...settings, chaosTemperature: saved });
      setFeedback({ type: 'ok', text: `Temperatura salva: ${formatTemp(saved.value)}.` });
    } catch (err) {
      setFeedback({ type: 'error', text: (err as Error).message });
    } finally {
      setBusy(false);
    }
  };

  const percent = ((temp.value - temp.min) / (temp.max - temp.min)) * 100;

  return (
    <section className={cardClass}>
      <h3 className="font-bold text-[#F0EEF8] flex items-center gap-2">
        <span className="material-symbols-outlined text-[#39D98A]">device_thermostat</span>
        Temperatura da volta do caos
      </h3>
      <p className="text-xs text-[#8B87A8]">
        Vale só para a volta do caos (Regra Nimb ligada e Nimb alucinando), que embaralha o texto
        alucinado. Mais baixa: divagação mais coerente. Mais alta: mais aleatória. Acima de 1,3 o
        texto pode sair ilegível.
      </p>
      <div className="flex items-center gap-4 self-center">
        <button
          type="button"
          className={roundButton}
          disabled={busy || temp.value <= temp.min}
          onClick={() => save(temp.value - temp.step)}
          title="Diminuir temperatura"
          aria-label="Diminuir temperatura"
        >
          <span className="material-symbols-outlined">remove</span>
        </button>
        <div className="text-center min-w-[90px]">
          <div className="font-mono text-3xl font-bold text-[#39D98A]">{formatTemp(temp.value)}</div>
          <div className="font-mono text-[10px] text-[#8B87A8]">
            de {formatTemp(temp.min)} a {formatTemp(temp.max)}
          </div>
        </div>
        <button
          type="button"
          className={roundButton}
          disabled={busy || temp.value >= temp.max}
          onClick={() => save(temp.value + temp.step)}
          title="Aumentar temperatura"
          aria-label="Aumentar temperatura"
        >
          <span className="material-symbols-outlined">add</span>
        </button>
      </div>
      <div className="h-1.5 rounded-full bg-[#222236] overflow-hidden" aria-hidden="true">
        <div
          className="h-full bg-gradient-to-r from-[#39D98A] via-[#A259FF] to-red-400 transition-all"
          style={{ width: `${percent}%` }}
        />
      </div>
      <FeedbackLine feedback={feedback} />
      <button
        type="button"
        className={`${greenButton} self-start`}
        disabled={busy || temp.value === temp.default}
        onClick={() => save(temp.default)}
      >
        Voltar ao padrão ({formatTemp(temp.default)})
      </button>
    </section>
  );
};

// ---------------------------------------------------------------------------
// Saldo do DeepSeek
// ---------------------------------------------------------------------------
const BalanceCard: React.FC = () => {
  const [balance, setBalance] = useState<DeepseekBalance | null>(null);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<Feedback>(null);

  const check = async () => {
    setBusy(true);
    setFeedback(null);
    try {
      setBalance(await adminSettingsApi.deepseekBalance());
    } catch (err) {
      setBalance(null);
      setFeedback({ type: 'error', text: (err as Error).message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className={cardClass}>
      <h3 className="font-bold text-[#F0EEF8] flex items-center gap-2">
        <span className="material-symbols-outlined text-[#39D98A]">account_balance_wallet</span>
        Saldo do DeepSeek
      </h3>
      <p className="text-xs text-[#8B87A8]">
        Consulta o saldo da conta usada pela conexão LLM ativa. A chave não sai do servidor.
      </p>
      {balance && (
        <div className="rounded-xl bg-[#13131F] border border-[#34344E] p-4 flex flex-col gap-2">
          <div className="flex items-center gap-2">
            <span
              className={`w-2 h-2 rounded-full ${balance.available ? 'bg-[#39D98A] pulse-status' : 'bg-red-400'}`}
            />
            <span className={`font-mono text-xs ${balance.available ? 'text-[#39D98A]' : 'text-red-300'}`}>
              {balance.available ? 'Saldo disponível para uso da API' : 'Sem saldo: as perguntas vão falhar'}
            </span>
          </div>
          {balance.balances.length === 0 && (
            <p className="font-mono text-xs text-[#8B87A8]">O DeepSeek não informou valores.</p>
          )}
          {balance.balances.map((b) => (
            <div key={b.currency} className="grid grid-cols-3 gap-2 font-mono">
              <div>
                <div className="text-[10px] uppercase text-[#8B87A8]">Total</div>
                <div className="text-lg font-bold text-[#F0EEF8]">{formatMoney(b.total, b.currency)}</div>
              </div>
              <div>
                <div className="text-[10px] uppercase text-[#8B87A8]">Recarregado</div>
                <div className="text-sm text-[#d8b9ff]">{formatMoney(b.toppedUp, b.currency)}</div>
              </div>
              <div>
                <div className="text-[10px] uppercase text-[#8B87A8]">Bônus</div>
                <div className="text-sm text-[#d8b9ff]">{formatMoney(b.granted, b.currency)}</div>
              </div>
            </div>
          ))}
          <p className="font-mono text-[10px] text-[#8B87A8]">
            Conexão {balance.connectionName} ({balance.model}) • consultado às{' '}
            {new Date(balance.checkedAt).toLocaleTimeString('pt-BR')}
          </p>
        </div>
      )}
      <FeedbackLine feedback={feedback} />
      <button type="button" className={`${greenButton} self-start flex items-center gap-1.5`} disabled={busy} onClick={check}>
        <span className="material-symbols-outlined text-[16px]">{busy ? 'progress_activity' : 'refresh'}</span>
        {busy ? 'Consultando...' : balance ? 'Verificar de novo' : 'Verificar saldo'}
      </button>
    </section>
  );
};

// ---------------------------------------------------------------------------
// Efeitos sonoros
// ---------------------------------------------------------------------------
const SoundColumn: React.FC<{
  category: SoundCategory;
  sounds: SoundEffect[];
  maxBytes: number;
  busy: boolean;
  playingId: string | null;
  onPreview: (sound: SoundEffect) => void;
  onRemove: (sound: SoundEffect) => void;
  onRestore: (sound: SoundEffect) => void;
  onUpload: (category: SoundCategory, file: File) => void;
}> = ({ category, sounds, maxBytes, busy, playingId, onPreview, onRemove, onRestore, onUpload }) => {
  const info = CATEGORY_INFO[category];
  const inputRef = useRef<HTMLInputElement>(null);
  const active = sounds.filter((s) => s.active);
  const removed = sounds.filter((s) => !s.active);

  return (
    <div className="rounded-xl bg-[#13131F] border border-[#34344E] p-4 flex flex-col gap-3">
      <div>
        <h4 className="font-semibold text-[#F0EEF8] flex items-center gap-2">
          <span className="material-symbols-outlined text-[#39D98A] text-[18px]">{info.icon}</span>
          {info.title}
          <span className="font-mono text-[10px] text-[#8B87A8]">({active.length} ativos)</span>
        </h4>
        <p className="text-[11px] text-[#8B87A8]">{info.hint}</p>
      </div>

      <ul className="flex flex-col gap-1.5">
        {active.length === 0 && (
          <li className="font-mono text-[11px] text-amber-300">Nenhum som: este momento fica em silêncio.</li>
        )}
        {active.map((sound) => (
          <li key={sound.id} className="flex items-center gap-2 px-2 py-1.5 rounded-lg bg-[#181827] border border-[#34344E]/60">
            <button
              type="button"
              onClick={() => onPreview(sound)}
              className="text-[#39D98A] hover:scale-110 transition-transform cursor-pointer"
              title={playingId === sound.id ? 'Parar' : 'Ouvir'}
              aria-label={`${playingId === sound.id ? 'Parar' : 'Ouvir'} ${sound.name}`}
            >
              <span className="material-symbols-outlined text-[20px] block">
                {playingId === sound.id ? 'stop_circle' : 'play_circle'}
              </span>
            </button>
            <span className="flex-1 truncate text-xs text-[#F0EEF8]" title={sound.name}>
              {sound.name}
            </span>
            <span
              className={`font-mono text-[9px] uppercase px-1.5 py-0.5 rounded border ${
                sound.builtin
                  ? 'text-[#8B87A8] border-[#34344E]'
                  : 'text-[#d8b9ff] border-[#A259FF]/30 bg-[#A259FF]/10'
              }`}
            >
              {sound.builtin ? 'fábrica' : 'enviado'}
            </span>
            <button
              type="button"
              onClick={() => onRemove(sound)}
              disabled={busy}
              className="text-red-300/80 hover:text-red-300 cursor-pointer disabled:opacity-40"
              title={sound.builtin ? 'Remover da lista (pode restaurar)' : 'Excluir o som'}
              aria-label={`Remover ${sound.name}`}
            >
              <span className="material-symbols-outlined text-[18px] block">delete</span>
            </button>
          </li>
        ))}
      </ul>

      {removed.length > 0 && (
        <details className="text-xs">
          <summary className="cursor-pointer font-mono text-[11px] text-[#8B87A8]">
            Sons de fábrica removidos ({removed.length})
          </summary>
          <ul className="flex flex-col gap-1 mt-2">
            {removed.map((sound) => (
              <li key={sound.id} className="flex items-center gap-2 px-2 py-1 text-[#8B87A8]">
                <span className="flex-1 truncate">{sound.name}</span>
                <button
                  type="button"
                  onClick={() => onRestore(sound)}
                  disabled={busy}
                  className="font-mono text-[11px] text-[#39D98A] hover:underline cursor-pointer disabled:opacity-40"
                >
                  restaurar
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}

      <input
        ref={inputRef}
        type="file"
        accept=".mp3,.ogg,.wav,audio/mpeg,audio/ogg,audio/wav"
        className="hidden"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = '';
          if (file) onUpload(category, file);
        }}
      />
      <button
        type="button"
        disabled={busy}
        onClick={() => inputRef.current?.click()}
        className={`${greenButton} self-start flex items-center gap-1.5`}
      >
        <span className="material-symbols-outlined text-[16px]">upload</span>
        Carregar som de {info.title.toLowerCase()}
      </button>
      <p className="font-mono text-[10px] text-[#8B87A8]">
        MP3, OGG ou WAV, até {Math.round(maxBytes / (1024 * 1024))} MB.
      </p>
    </div>
  );
};

const SoundsCard: React.FC<{ settings: AdminSettings; onReload: () => Promise<void> }> = ({
  settings,
  onReload,
}) => {
  const [prefs, setPrefs] = useState<SoundPreferences>(settings.soundPreferences);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<Feedback>(null);
  const [playingId, setPlayingId] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => setPrefs(settings.soundPreferences), [settings.soundPreferences]);
  useEffect(() => () => audioRef.current?.pause(), []);

  const prefsChanged =
    prefs.defaultEnabled !== settings.soundPreferences.defaultEnabled ||
    prefs.volume !== settings.soundPreferences.volume;

  const run = async (action: () => Promise<string>) => {
    setBusy(true);
    setFeedback(null);
    try {
      const message = await action();
      await onReload();
      await loadChaosSoundConfig(); // a sessão atual já usa a nova lista
      setFeedback({ type: 'ok', text: message });
    } catch (err) {
      setFeedback({ type: 'error', text: (err as Error).message });
    } finally {
      setBusy(false);
    }
  };

  const preview = (sound: SoundEffect) => {
    audioRef.current?.pause();
    if (playingId === sound.id) {
      setPlayingId(null);
      return;
    }
    const audio = new Audio(sound.url.startsWith('/api/') ? `${API_BASE}${sound.url}` : sound.url);
    audio.volume = prefs.volume / 100;
    audio.addEventListener('ended', () => setPlayingId((id) => (id === sound.id ? null : id)), { once: true });
    audio.play().catch(() => setFeedback({ type: 'error', text: `Não foi possível tocar "${sound.name}".` }));
    audioRef.current = audio;
    setPlayingId(sound.id);
  };

  return (
    <section className={`${cardClass} lg:col-span-2`}>
      <h3 className="font-bold text-[#F0EEF8] flex items-center gap-2">
        <span className="material-symbols-outlined text-[#39D98A]">graphic_eq</span>
        Efeitos sonoros
      </h3>

      {/* Padrão de uso */}
      <div className="rounded-xl bg-[#13131F] border border-[#34344E] p-4 flex flex-col sm:flex-row sm:items-center gap-4">
        <div className="flex-1">
          <div className="font-semibold text-sm text-[#F0EEF8]">Padrão de uso</div>
          <p className="text-[11px] text-[#8B87A8]">
            Vale para quem ainda não escolheu em Minha conta; a escolha de cada usuário continua valendo no
            navegador dele.
          </p>
        </div>
        <ToggleSwitch
          checked={prefs.defaultEnabled}
          onToggle={() => setPrefs((p) => ({ ...p, defaultEnabled: !p.defaultEnabled }))}
          label={prefs.defaultEnabled ? 'Ligado por padrão' : 'Desligado por padrão'}
          disabled={busy}
        />
        <label className="flex items-center gap-2 font-mono text-xs text-[#8B87A8]">
          <span className="material-symbols-outlined text-[18px] text-[#39D98A]">volume_up</span>
          <input
            type="range"
            min={0}
            max={100}
            step={5}
            value={prefs.volume}
            disabled={busy}
            onChange={(e) => setPrefs((p) => ({ ...p, volume: Number(e.target.value) }))}
            className="chaos-slider w-28 h-1.5 bg-[#222236] rounded-lg appearance-none cursor-pointer"
            aria-label="Volume dos efeitos sonoros"
          />
          <span className="w-9 text-[#39D98A]">{prefs.volume}%</span>
        </label>
        <button
          type="button"
          className={greenButton}
          disabled={busy || !prefsChanged}
          onClick={() =>
            run(async () => {
              await adminSettingsApi.setSoundPreferences(prefs);
              return 'Padrão de uso salvo.';
            })
          }
        >
          Salvar padrão
        </button>
      </div>

      <FeedbackLine feedback={feedback} />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {(['waiting', 'answer'] as SoundCategory[]).map((category) => (
          <SoundColumn
            key={category}
            category={category}
            sounds={settings.sounds.filter((s) => s.category === category)}
            maxBytes={settings.soundMaxBytes}
            busy={busy}
            playingId={playingId}
            onPreview={preview}
            onRemove={(sound) => {
              const question = sound.builtin
                ? `Tirar "${sound.name}" da lista? Ele pode ser restaurado depois.`
                : `Excluir "${sound.name}"? O arquivo será apagado.`;
              if (!window.confirm(question)) return;
              if (playingId === sound.id) preview(sound);
              run(async () => (await adminSettingsApi.removeSound(sound.id)).message);
            }}
            onRestore={(sound) => run(async () => (await adminSettingsApi.restoreSound(sound.id)).message)}
            onUpload={(cat, file) => {
              if (file.size > settings.soundMaxBytes) {
                setFeedback({
                  type: 'error',
                  text: `"${file.name}" passa do limite de ${Math.round(settings.soundMaxBytes / (1024 * 1024))} MB.`,
                });
                return;
              }
              run(async () => {
                const sound = await adminSettingsApi.uploadSound(cat, file);
                return `"${sound.name}" adicionado em ${CATEGORY_INFO[cat].title}.`;
              });
            }}
          />
        ))}
      </div>
    </section>
  );
};

// ---------------------------------------------------------------------------
// Tela
// ---------------------------------------------------------------------------
export const AdminSettingsScreen: React.FC<{ onBack: () => void }> = ({ onBack }) => {
  const [settings, setSettings] = useState<AdminSettings | null>(null);
  const [error, setError] = useState<string | null>(null);

  const reload = async () => {
    try {
      setSettings(await adminSettingsApi.get());
      setError(null);
    } catch (err) {
      setError((err as Error).message);
    }
  };

  useEffect(() => {
    void reload();
  }, []);

  return (
    <div className="flex-1 overflow-y-auto custom-scrollbar p-4 md:p-8 select-text">
      <div className="max-w-5xl mx-auto flex flex-col gap-5">
        <div>
          <button
            onClick={onBack}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#181827] hover:bg-[#222236] border border-[#34344E] text-xs font-mono text-[#d8b9ff] cursor-pointer"
          >
            <span className="material-symbols-outlined text-[16px]">arrow_back</span>
            Voltar para Minha conta
          </button>
        </div>

        <div>
          <h2 className="text-2xl font-bold text-[#F0EEF8] flex items-center gap-2">
            <CrownIcon className="w-6 h-6 text-[#39D98A]" /> Ajustes especiais
          </h2>
          <p className="font-mono text-xs text-[#8B87A8]">Somente administradores. As mudanças valem para todos.</p>
        </div>

        {error && <p className="text-xs font-mono text-red-300">{error}</p>}
        {!settings && !error && <p className="text-xs font-mono text-[#8B87A8]">Carregando ajustes...</p>}

        {settings && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <TemperatureCard settings={settings} onChange={setSettings} />
            <BalanceCard />
            <SoundsCard settings={settings} onReload={reload} />
          </div>
        )}
      </div>
    </div>
  );
};
