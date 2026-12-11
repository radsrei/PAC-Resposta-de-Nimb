import React, { useEffect, useRef, useState } from 'react';
import { authApiService } from '../../services/authApi';

interface SignupModalProps {
  isOpen: boolean;
  onClose: () => void;
}

// Mesma regra do backend (auth_controller.is_google_email): só contas Google pessoais
const GOOGLE_EMAIL = /^[a-z0-9](?:[a-z0-9.+_-]*[a-z0-9])?@(gmail\.com|googlemail\.com)$/;

const validate = (name: string, email: string): { name?: string; email?: string } => {
  const errors: { name?: string; email?: string } = {};
  if (!name.trim()) errors.name = 'Informe seu nome.';
  const normalized = email.trim().toLowerCase();
  if (!normalized) errors.email = 'Informe seu e-mail Google.';
  else if (!GOOGLE_EMAIL.test(normalized)) errors.email = 'Use um e-mail Google válido (@gmail.com).';
  return errors;
};

const inputClass =
  'w-full bg-[#13131F] border rounded-lg px-3 py-2.5 text-sm text-[#F0EEF8] placeholder:text-[#5C5878] focus:outline-none focus:ring-2 focus:ring-[#43e090]/40';

/** Pop-up de inscrição: nome + e-mail Google. A conta fica pendente até um admin aprovar. */
export const SignupModal: React.FC<SignupModalProps> = ({ isOpen, onClose }) => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [touched, setTouched] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const nameRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!isOpen) return;
    setName('');
    setEmail('');
    setTouched(false);
    setError(null);
    setSuccess(null);
    setTimeout(() => nameRef.current?.focus(), 0);
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const errors = touched ? validate(name, email) : {};

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (Object.keys(validate(name, email)).length) return;
    setBusy(true);
    setError(null);
    try {
      const { message } = await authApiService.signup(name.trim(), email.trim().toLowerCase());
      setSuccess(message);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 bg-[#0A0A10]/80 backdrop-blur-md z-50 flex items-center justify-center p-4 animate-fadeIn"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="signup-title"
        className="relative w-full max-w-md bg-[#1B1B22] border border-[rgba(162,89,255,0.3)] rounded-2xl shadow-2xl overflow-hidden"
      >
        <div className="absolute -top-24 -right-24 w-64 h-64 bg-[#43e090]/10 rounded-full blur-3xl pointer-events-none"></div>

        <div className="flex items-center justify-between gap-3 p-6 border-b border-[#34344E]/70 relative z-10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-[#1F1F26] border border-[#43e090]/30 flex items-center justify-center">
              <span className="material-symbols-outlined text-[#43e090] text-2xl">person_add</span>
            </div>
            <div>
              <h2 id="signup-title" className="text-lg font-bold text-[#F0EEF8] tracking-tight uppercase">
                Inscreva-se
              </h2>
              <span className="font-mono text-[11px] text-[#8B87A8]">Sua inscrição passa pela aprovação de um admin</span>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-8 h-8 rounded-lg bg-[#181827] hover:bg-[#222236] border border-[#34344E] flex items-center justify-center text-[#8B87A8] hover:text-[#F0EEF8] transition-colors cursor-pointer"
            title="Fechar"
            aria-label="Fechar"
          >
            <span className="material-symbols-outlined text-[18px]">close</span>
          </button>
        </div>

        {success ? (
          <div className="p-6 relative z-10 flex flex-col items-center text-center gap-4">
            <span className="material-symbols-outlined text-[#43e090] text-5xl">mark_email_read</span>
            <p className="text-sm text-[#F0EEF8] leading-relaxed">{success}</p>
            <button
              type="button"
              onClick={onClose}
              className="px-5 py-2 rounded-lg bg-[#43e090] text-[#0E0E15] font-bold text-sm hover:brightness-110 cursor-pointer"
            >
              Fechar
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} noValidate className="p-6 relative z-10 flex flex-col gap-4">
            {error && (
              <div role="alert" className="px-4 py-2.5 rounded-lg bg-red-500/10 border border-red-500/40 text-red-300 text-xs flex items-start gap-2">
                <span className="material-symbols-outlined text-[16px]">error</span>
                <span>{error}</span>
              </div>
            )}

            <label className="flex flex-col gap-1.5">
              <span className="font-mono text-[11px] uppercase tracking-wider text-[#cec2d7]">
                Nome <span className="text-red-300">*</span>
              </span>
              <input
                ref={nameRef}
                type="text"
                value={name}
                maxLength={80}
                required
                autoComplete="name"
                onChange={(e) => setName(e.target.value)}
                aria-invalid={!!errors.name}
                className={`${inputClass} ${errors.name ? 'border-red-500/60' : 'border-[#34344E]'}`}
                placeholder="Seu nome"
              />
              {errors.name && <span className="text-[11px] text-red-300">{errors.name}</span>}
            </label>

            <label className="flex flex-col gap-1.5">
              <span className="font-mono text-[11px] uppercase tracking-wider text-[#cec2d7]">
                E-mail Google <span className="text-red-300">*</span>
              </span>
              <input
                type="email"
                value={email}
                maxLength={254}
                required
                autoComplete="email"
                onChange={(e) => setEmail(e.target.value)}
                aria-invalid={!!errors.email}
                className={`${inputClass} ${errors.email ? 'border-red-500/60' : 'border-[#34344E]'}`}
                placeholder="voce@gmail.com"
              />
              {errors.email && <span className="text-[11px] text-red-300">{errors.email}</span>}
            </label>

            <button
              type="submit"
              disabled={busy}
              className="mt-2 w-full py-2.5 rounded-lg bg-[#43e090] text-[#0E0E15] font-bold text-sm hover:brightness-110 cursor-pointer disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {busy && <span className="material-symbols-outlined text-[16px] animate-spin">sync</span>}
              Enviar inscrição
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
