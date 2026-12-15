import { Allowlist, AuthConfig, AuthUser } from '../types';
import { http } from './http';

/**
 * Autenticação (backend: /api/auth). O único método de login é o Google.
 *
 * A sessão fica num cookie HttpOnly definido pelo backend: o front nunca lê
 * nem armazena o token (nada em localStorage), o que protege contra roubo
 * de sessão via XSS.
 */
export const authApiService = {
  getConfig: () => http.get<AuthConfig>('/api/auth/config'),

  me: () => http.get<AuthUser>('/api/auth/me'),

  loginWithGoogle: (credential: string, remember: boolean) =>
    http.post<AuthUser>('/api/auth/google', { credential, remember }),

  /** Login local sem Google: só com DEV_LOGIN_ENABLED no backend e acessando por localhost. */
  devLogin: (email: string, remember: boolean) =>
    http.post<AuthUser>('/api/auth/dev-login', { email, remember }),

  /** Inscrição (nome + e-mail Google): a conta fica pendente até um admin aprovar. */
  signup: (name: string, email: string) =>
    http.post<{ message: string }>('/api/auth/signup', { name, email }),

  logout: () => http.post<{ message: string }>('/api/auth/logout'),

  logoutOtherSessions: () => http.post<{ message: string }>('/api/auth/logout-all'),

  updateProfile: (name: string) => http.patch<AuthUser>('/api/auth/me', { name }),

  deleteAccount: () => http.delete<{ message: string }>('/api/auth/me'),
};

/**
 * Administração de usuários (backend: /api/admin/users) — somente admins.
 */
export const adminApiService = {
  listUsers: () => http.get<AuthUser[]>('/api/admin/users'),

  updateUser: (email: string, data: { role?: 'user' | 'admin'; isActive?: boolean }) =>
    http.patch<AuthUser>(`/api/admin/users/${encodeURIComponent(email)}`, data),

  /** Liberar livro: true libera os livros sem envio do PDF; false exige novo envio. */
  setBookAccess: (email: string, unlocked: boolean) =>
    http.put<AuthUser>(`/api/admin/users/${encodeURIComponent(email)}/book-access`, { unlocked }),

  deleteUser: (email: string) =>
    http.delete<{ message: string }>(`/api/admin/users/${encodeURIComponent(email)}`),

  // Lista de acesso: só esses e-mails (e os administradores) conseguem entrar
  listAllowed: () => http.get<Allowlist>('/api/admin/allowed-emails'),

  addAllowed: (emails: string[]) => http.post<Allowlist>('/api/admin/allowed-emails', { emails }),

  removeAllowed: (email: string) =>
    http.delete<{ message: string }>(`/api/admin/allowed-emails/${encodeURIComponent(email)}`),
};
