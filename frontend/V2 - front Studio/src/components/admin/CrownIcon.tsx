import React from 'react';

/** Coroa dos ajustes especiais (somente administradores). Usa a cor do texto (currentColor). */
export const CrownIcon: React.FC<{ className?: string }> = ({ className = 'w-4 h-4' }) => (
  <svg viewBox="0 0 24 24" className={className} fill="currentColor" aria-hidden="true">
    <path d="M3 7.5 7.5 11 12 4l4.5 7L21 7.5 19.2 17H4.8L3 7.5Zm1.9 11h14.2a.9.9 0 0 1 0 1.8H4.9a.9.9 0 0 1 0-1.8Z" />
  </svg>
);
