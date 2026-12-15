import { http } from './http';

/** Categoria dos efeitos sonoros: espera (Nimb pensando) ou resposta (alucinação aparece). */
export type SoundCategory = 'waiting' | 'answer';

export interface ChaosTemperature {
  value: number;
  min: number;
  max: number;
  step: number;
  default: number;
}

export interface SoundPreferences {
  defaultEnabled: boolean;
  volume: number; // 0 a 100
}

export interface SoundEffect {
  id: string;
  category: SoundCategory;
  name: string;
  url: string;
  builtin: boolean;
  active: boolean;
  sizeBytes?: number | null;
}

export interface AdminSettings {
  chaosTemperature: ChaosTemperature;
  soundPreferences: SoundPreferences;
  sounds: SoundEffect[];
  soundMaxBytes: number;
}

export interface DeepseekBalance {
  available: boolean;
  connectionName: string;
  model: string;
  balances: { currency: string; total: string; granted: string; toppedUp: string }[];
  checkedAt: string;
}

export interface SoundConfig extends SoundPreferences {
  waiting: { id: string; name: string; url: string }[];
  answer: { id: string; name: string; url: string }[];
}

/** Ajustes especiais (somente administradores). */
export const adminSettingsApi = {
  get: () => http.get<AdminSettings>('/api/admin/settings'),

  setChaosTemperature: (value: number) =>
    http.put<ChaosTemperature>('/api/admin/settings/chaos-temperature', { value }),

  deepseekBalance: () => http.get<DeepseekBalance>('/api/admin/settings/deepseek-balance'),

  setSoundPreferences: (prefs: SoundPreferences) =>
    http.put<SoundPreferences>('/api/admin/settings/sounds/preferences', prefs),

  uploadSound: (category: SoundCategory, file: File) => {
    const form = new FormData();
    form.append('category', category);
    form.append('file', file);
    return http.post<SoundEffect>('/api/admin/settings/sounds/files', form);
  },

  removeSound: (id: string) =>
    http.delete<{ message: string }>(`/api/admin/settings/sounds/files/${encodeURIComponent(id)}`),

  restoreSound: (id: string) =>
    http.post<{ message: string }>(`/api/admin/settings/sounds/files/${encodeURIComponent(id)}/restore`),
};

/** Sons e padrão de uso definidos pelo admin (qualquer usuário logado). */
export const soundConfigApi = {
  get: () => http.get<SoundConfig>('/api/sounds'),
};
