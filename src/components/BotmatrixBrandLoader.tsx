import React, { useEffect, useState } from 'react';

type Size = 'sm' | 'md' | 'lg' | 'xl';

const SIZE_MAP: Record<Size, number> = {
  sm: 72,
  md: 120,
  lg: 180,
  xl: 266,
};

/**
 * BOTMATRIX brand animated loader.
 * Background is transparent — adapts to the page (light/dark).
 * Logo mark uses brand red on a clear plate so it sits on any surface.
 */
export function BotmatrixBrandLoader({
  size = 'md',
  label = 'Loading…',
  className = '',
  fullscreen = false,
}: {
  size?: Size;
  label?: string;
  className?: string;
  fullscreen?: boolean;
}) {
  const w = SIZE_MAP[size] ?? 120;
  const h = Math.round(w * (560 / 640));
  const [dark, setDark] = useState(false);

  useEffect(() => {
    const read = () =>
      setDark(
        typeof document !== 'undefined' &&
          document.documentElement.classList.contains('dark')
      );
    read();
    const obs = new MutationObserver(read);
    obs.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['class'],
    });
    return () => obs.disconnect();
  }, []);

  const mark = (
    <img
      src="/botmatrix-loader.svg"
      width={w}
      height={h}
      alt=""
      className="bm-brand-loader-svg select-none"
      draggable={false}
      style={{ background: 'transparent' }}
    />
  );

  if (fullscreen) {
    return (
      <div
        className={`fixed inset-0 z-[9998] flex flex-col items-center justify-center gap-4 backdrop-blur-sm ${
          dark ? 'bg-[#0e1621]/85' : 'bg-white/85'
        } ${className}`}
        role="status"
        aria-live="polite"
        aria-label={label}
      >
        {mark}
        {label ? (
          <p
            className={`text-sm font-semibold tracking-wide ${
              dark ? 'text-slate-300' : 'text-slate-600'
            }`}
          >
            {label}
          </p>
        ) : null}
      </div>
    );
  }

  return (
    <div
      className={`flex flex-col items-center justify-center gap-3 py-10 bg-transparent ${className}`}
      role="status"
      aria-live="polite"
      aria-label={label}
    >
      {mark}
      {label ? (
        <p
          className={`text-xs font-semibold tracking-wide ${
            dark ? 'text-slate-400' : 'text-slate-500'
          }`}
        >
          {label}
        </p>
      ) : null}
    </div>
  );
}

/** Small spinner for action buttons — color follows parent text/bg */
export function BmButtonSpinner({ className = '' }: { className?: string }) {
  return <span className={`bm-spin inline-block shrink-0 ${className}`} aria-hidden="true" />;
}

export function BmLoadingButton({
  children,
  loadingText = 'Please wait…',
  onClick,
  className = '',
  disabled,
  type = 'button',
  ...rest
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  loadingText?: string;
  onClick?: (e: React.MouseEvent<HTMLButtonElement>) => void | Promise<void>;
}) {
  const [busy, setBusy] = React.useState(false);
  const handle = async (e: React.MouseEvent<HTMLButtonElement>) => {
    if (busy || !onClick) return;
    setBusy(true);
    try {
      await onClick(e);
    } finally {
      setBusy(false);
    }
  };
  return (
    <button
      type={type}
      className={`bm-btn ${className}`}
      disabled={disabled || busy}
      aria-busy={busy}
      onClick={handle}
      {...rest}
    >
      {busy ? (
        <>
          <BmButtonSpinner />
          <span>{loadingText}</span>
        </>
      ) : (
        children
      )}
    </button>
  );
}
