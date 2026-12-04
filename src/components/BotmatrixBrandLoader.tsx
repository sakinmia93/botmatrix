import React from 'react';

type Size = 'sm' | 'md' | 'lg' | 'xl';

const SIZE_MAP: Record<Size, number> = {
  sm: 72,
  md: 120,
  lg: 180,
  xl: 266,
};

/**
 * BOTMATRIX brand animated loader.
 * Use when skeleton is not suitable (editor long load, skeleton ended but data still empty).
 * Animation lives inside /botmatrix-loader.svg (exact design from brand kit).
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

  const mark = (
    <img
      src="/botmatrix-loader.svg"
      width={w}
      height={h}
      alt=""
      className="bm-brand-loader-svg select-none"
      draggable={false}
    />
  );

  if (fullscreen) {
    return (
      <div
        className={`fixed inset-0 z-[9998] flex flex-col items-center justify-center gap-4 bg-white/80 dark:bg-[#0e1621]/90 backdrop-blur-sm ${className}`}
        role="status"
        aria-live="polite"
        aria-label={label}
      >
        {mark}
        {label ? (
          <p className="text-sm font-semibold tracking-wide text-slate-600 dark:text-slate-300">
            {label}
          </p>
        ) : null}
      </div>
    );
  }

  return (
    <div
      className={`flex flex-col items-center justify-center gap-3 py-10 ${className}`}
      role="status"
      aria-live="polite"
      aria-label={label}
    >
      {mark}
      {label ? (
        <p className="text-xs font-semibold tracking-wide text-slate-500 dark:text-slate-400">
          {label}
        </p>
      ) : null}
    </div>
  );
}

/** Small white spinner for action buttons */
export function BmButtonSpinner({ className = '' }: { className?: string }) {
  return <span className={`bm-spin inline-block shrink-0 ${className}`} aria-hidden="true" />;
}

/**
 * Button that shows spinner + loadingText while async task runs.
 * For Save / Connect / Deploy / Create / OTP / Billing.
 */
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
