import React from 'react';
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react';

export default function ToastContainer({ toasts, onDismiss }) {
  if (!toasts.length) return null;
  return (
    <div
      style={{
        position: 'fixed',
        bottom: 20,
        right: 20,
        zIndex: 60,
        display: 'flex',
        flexDirection: 'column',
        gap: 10,
        maxWidth: 400,
      }}
    >
      {toasts.map((t) => {
        const isErr = t.type === 'error';
        const isOk = t.type === 'success';
        const bg = isErr ? '#fef2f2' : isOk ? '#ecfdf5' : '#eff6ff';
        const border = isErr ? '#fecaca' : isOk ? '#a7f3d0' : '#bfdbfe';
        const color = isErr ? '#991b1b' : isOk ? '#065f46' : '#1e40af';
        const Icon = isErr ? AlertCircle : isOk ? CheckCircle2 : Info;
        return (
          <div
            key={t.id}
            style={{
              background: bg,
              border: `1px solid ${border}`,
              color,
              padding: '12px 14px',
              borderRadius: 12,
              boxShadow: '0 8px 24px rgba(0,0,0,0.14)',
              display: 'flex',
              alignItems: 'flex-start',
              gap: 10,
              fontSize: '0.86rem',
            }}
          >
            <Icon size={18} style={{ flexShrink: 0, marginTop: 1 }} />
            <div style={{ flex: 1 }}>{t.message}</div>
            <button
              type="button"
              onClick={() => onDismiss(t.id)}
              style={{
                border: 'none',
                background: 'transparent',
                color,
                cursor: 'pointer',
                padding: 2,
              }}
            >
              <X size={15} />
            </button>
          </div>
        );
      })}
    </div>
  );
}
