export type SenderType = 'user' | 'nimb';

export interface RagMetadata {
  bookTitle: string;
  page?: number | string | null;
  similarity: string;
  chaosApplied: number;
  harnessRounds?: number;
  chaosRounds?: number; // volta do caos (Regra Nimb ligada e Nimb alucinou)
  answerRule?: number; // regra de resposta: 1 objetiva, 2 dúvida/cálculo, 3 cenário hipotético
  // Dados da LLM que gerou a resposta
  provider?: string;
  model?: string;
  connectionName?: string;
  latencyMs?: number;
}

export interface RollTableCard {
  title: string;
  diceRoll: string;
  description: string;
}

export interface ChatMessage {
  id: string;
  sender: SenderType;
  text: string;
  timestamp: string;
  syntaxTag?: string;
  ragMetadata?: RagMetadata;
  quote?: string;
  rollTable?: RollTableCard;
  isError?: boolean;
}

export interface IndexedBook {
  id: string;
  title: string;
  fileName: string;
  size: string;
  chunks: number;
  progress: number;
  status: 'indexed' | 'indexing' | 'queued';
  badgeColor?: 'green' | 'purple' | 'amber';
}

/** Livro do catálogo (backend: GET /api/rag/books). */
export interface CatalogBook {
  id: string;
  title: string;
  unlocked: boolean;
  unlockedAt: string | null;
  vectorReady: boolean;
  chunks: number;
  pageCount?: number | null;
}

/** Resultado da validação de um PDF (backend: POST /api/rag/upload). */
export interface BookValidationResult {
  accepted: boolean;
  message: string;
  score: number;
  checks: { name: string; label: string; passed: boolean }[];
  book: CatalogBook | null;
}

export interface HistoryItem {
  id: string;
  title: string;
  timestampDesc: string;
  refCount: number;
  conversation?: ChatMessage[];
}

export interface OperatorProfile {
  name: string;
  title: string;
  email: string;
  level: string;
  isAuthenticated: boolean;
  provider?: 'google' | 'manual';
  avatarUrl?: string;
}

export type ScreenView = 'terminal' | 'account' | 'admin-settings';

// ---------------------------------------------------------------------------
// Autenticação (backend: /api/auth e /api/admin)
// ---------------------------------------------------------------------------
export interface AuthUser {
  email: string;
  name: string;
  /** 'pending': inscrição aguardando aprovação de um administrador */
  role: 'pending' | 'user' | 'admin';
  isActive: boolean;
  googleLinked: boolean;
  /** Tem ao menos um livro liberado (PDF validado ou liberação do admin) */
  bookUnlocked: boolean;
  createdAt: string;
  lastLoginAt: string | null;
  /** Mensagens enviadas hoje (o dia vira à meia-noite no horário do servidor) */
  messagesToday: number;
  /** Mensagens enviadas desde a criação da conta */
  messagesTotal: number;
  /** Limite diário de mensagens; null = sem limite (administradores) */
  dailyMessageLimit: number | null;
}

/** E-mail da lista de acesso (backend: /api/admin/allowed-emails). */
export interface AllowedEmail {
  email: string;
  addedBy: string;
  createdAt: string;
  hasAccount: boolean;
}

export interface Allowlist {
  enabled: boolean;
  emails: AllowedEmail[];
}

export interface AuthConfig {
  googleClientId: string | null;
  /** Login local sem Google (DEV_LOGIN_ENABLED no backend; só funciona no próprio computador). */
  devLogin?: boolean;
  /** Modo local/offline (LOCAL_MODE no backend): sem login, abre direto o terminal. */
  localMode?: boolean;
}

// ---------------------------------------------------------------------------
// Conexões LLM (backend: /api/llm)
// ---------------------------------------------------------------------------
/** Único provedor de LLM do projeto. */
export type LlmProviderId = 'deepseek';

export interface LlmProvider {
  id: LlmProviderId;
  label: string;
  defaultModel: string;
  defaultBaseUrl: string;
  requiresApiKey: boolean;
}

export interface LlmConnection {
  id: string;
  name: string;
  /** string: conexões antigas de provedores desativados ainda podem aparecer. */
  provider: string;
  model: string;
  baseUrl: string | null;
  temperature: number | null;
  maxTokens: number | null;
  isActive: boolean;
  hasApiKey: boolean;
  apiKeyPreview: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface LlmConnectionInput {
  name: string;
  provider: LlmProviderId;
  model?: string | null;
  baseUrl?: string | null;
  apiKey?: string | null;
  temperature?: number | null;
  maxTokens?: number | null;
  isActive?: boolean;
}

export interface LlmTestResult {
  ok: boolean;
  provider: string;
  model: string;
  latencyMs?: number | null;
  sample?: string | null;
  error?: string | null;
}

// ---------------------------------------------------------------------------
// Sessões de conversa (backend: /api/sessions)
// ---------------------------------------------------------------------------
export interface ChatSession {
  id: string;
  title: string;
  messageCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface SessionMessage {
  id: string;
  sessionId: string;
  role: 'user' | 'assistant';
  content: string;
  metadata?: Record<string, unknown> | null;
  createdAt: string;
}

export interface ChatSessionDetail extends ChatSession {
  messages: SessionMessage[];
}

// ---------------------------------------------------------------------------
// Sorteio de tesouro (backend: /api/tesouro)
// ---------------------------------------------------------------------------
export type TreasureType = 'Nenhum' | 'Padrão' | 'Metade' | 'Dobro' | 'Triplo';

export interface TreasureCreature {
  name: string;
  nd: string;
  /** ND em número (1/4 = 0.25), para ordenar. */
  ndValue: number;
  treasure: TreasureType;
  treasureNote: string;
  page: string;
  /** Livro da ficha (Livro Básico, Ameaças de Arton, Deuses de Arton...). */
  bookId: string;
  bookTitle: string;
}

export interface TreasureReward {
  kind: string;
  name: string;
  details: string[];
  value?: number | null;
  options: TreasureReward[];
  sources: string[];
}

export interface TreasureColumnRoll {
  column: 'dinheiro' | 'itens';
  roll: number;
  result: string;
  rewards: TreasureReward[];
  source: string;
}

export interface TreasureRollResult {
  id: string;
  createdAt: string;
  bookId: string;
  nd: string;
  treasureType: TreasureType;
  creature: TreasureCreature | null;
  rolls: TreasureColumnRoll[];
  totalValue: number;
  notes: string[];
}

export interface TreasureGroupItem {
  creature: string;
  /** Livro da criatura: o mesmo nome pode existir em mais de um livro. */
  creatureBook?: string;
  quantity: number;
}

/** Rolagem pedida ao jogador: `count`d`sides` (informa a soma) e para que serve. */
export interface TreasureDiceRequest {
  dice: string;
  count: number;
  sides: number;
  purpose: string;
}

export interface TreasureDiceStep extends TreasureDiceRequest {
  value: number;
  /** O que o valor encontrou na tabela, ou por que foi descartado ("...: role de novo") */
  outcome: string;
}

/** Consulta com resultados rolados na mesa: falta `next` ou o tesouro está em `result`. */
export interface TreasureLookup {
  done: boolean;
  steps: TreasureDiceStep[];
  next: TreasureDiceRequest | null;
  result: TreasureRollResult | null;
}

export interface TreasureGroupResult {
  groups: {
    creature: TreasureCreature;
    quantity: number;
    totalValue: number;
    results: TreasureRollResult[];
  }[];
  totalValue: number;
}
