import React from 'react';
import { flushSync } from 'react-dom';

function BmMark({ fill, accent }: { fill: string; accent: string }) {
  return (
    <svg viewBox="0 0 360 360" width="100%" height="100%" fill="none" aria-hidden="true">
      <text x="180" y="220" textAnchor="middle" fontSize="200" fontWeight="900" fontFamily="system-ui,sans-serif" fill={fill}>
        BM
      </text>
      <circle cx="280" cy="80" r="28" fill={accent} />
    </svg>
  );
}

function BotmatrixSunMoonShape({ isNight }: { isNight: boolean }) {
  return (
    <svg viewBox="0 0 46 46" width={40} height={40} fill="none" aria-hidden="true">
      {isNight ? (
        <>
          <circle cx="23" cy="23" r="17" fill="#1E293B" stroke="#FDE68A" strokeWidth="1.8" />
          <path d="M32.5 9.5 L33.4 11.7 L35.6 12.6 L33.4 13.5 L32.5 15.7 L31.6 13.5 L29.4 12.6 L31.6 11.7 Z" fill="#FDE68A" />
          <g transform="translate(13 13)">
            <svg width={20} height={20} viewBox="0 0 360 360">
              <BmMark fill="#FDE68A" accent="#E4223A" />
            </svg>
          </g>
        </>
      ) : (
        <>
          <g stroke="#F59E0B" strokeWidth="2.4" strokeLinecap="round">
            <path d="M23 2.5 V6" />
            <path d="M23 40 V43.5" />
            <path d="M2.5 23 H6" />
            <path d="M40 23 H43.5" />
            <path d="M8.5 8.5 L11 11" />
            <path d="M35 35 L37.5 37.5" />
            <path d="M37.5 8.5 L35 11" />
            <path d="M11 35 L8.5 37.5" />
          </g>
          <circle cx="23" cy="23" r="14.5" fill="#F59E0B" />
          <g transform="translate(14 14)">
            <svg width={18} height={18} viewBox="0 0 360 360">
              <BmMark fill="#FFFFFF" accent="#F38F9C" />
            </svg>
          </g>
        </>
      )}
    </svg>
  );
}

export type ThemeMode = 'day' | 'dark' | 'night';

/** User updated animation: day / dark / night + circular reveal (Telegram-style) */
export function BotmatrixTelegramThemeSwitch({
  mode,
  onChange,
}: {
  mode: ThemeMode;
  onChange: (next: ThemeMode) => void;
}) {
  const isDark = mode !== 'day';
  const rank: Record<ThemeMode, number> = { day: 0, dark: 1, night: 2 };

  const switchMode = (next: ThemeMode, e: React.MouseEvent<HTMLElement>) => {
    if (next === mode) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX || rect.left + rect.width / 2;
    const y = e.clientY || rect.top + rect.height / 2;
    const endRadius = Math.hypot(
      Math.max(x, window.innerWidth - x),
      Math.max(y, window.innerHeight - y)
    );
    const doc = document as Document & {
      startViewTransition?: (cb: () => void) => {
        ready: Promise<void>;
        finished: Promise<void>;
      };
    };

    const applyDom = () => {
      document.documentElement.setAttribute('data-theme', next);
      document.documentElement.classList.toggle('dark', next !== 'day');
      try {
        localStorage.setItem('telebot_theme', next === 'day' ? 'light' : next);
      } catch {
        /* ignore */
      }
      onChange(next);
    };

    if (!doc.startViewTransition || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      applyDom();
      return;
    }

    const root = document.documentElement;
    const isReverse = rank[next] < rank[mode];
    root.classList.add('bm-vt-active');
    if (isReverse) root.classList.add('bm-vt-reverse');
    const transition = doc.startViewTransition(() => flushSync(applyDom));
    transition.ready
      .then(() => {
        const clipPath = [
          `circle(0px at ${x}px ${y}px)`,
          `circle(${endRadius}px at ${x}px ${y}px)`,
        ];
        root.animate(
          { clipPath: isReverse ? [...clipPath].reverse() : clipPath },
          {
            duration: 580,
            easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
            fill: 'both',
            // @ts-expect-error View Transition pseudo-element
            pseudoElement: isReverse
              ? '::view-transition-old(root)'
              : '::view-transition-new(root)',
          }
        );
      })
      .catch(() => {});
    transition.finished.finally(() =>
      root.classList.remove('bm-vt-active', 'bm-vt-reverse')
    );
  };

  return (
    <div className="flex items-center gap-2">
      {(['day', 'dark', 'night'] as ThemeMode[]).map((m) => (
        <button
          key={m}
          type="button"
          onClick={(e) => switchMode(m, e)}
          className={`rounded-full px-3 py-1.5 text-xs font-semibold capitalize ${
            mode === m
              ? 'bg-[#E4223A] text-white'
              : 'border border-neutral-300 dark:border-slate-700 text-slate-700 dark:text-slate-200'
          }`}
        >
          {m}
        </button>
      ))}
      <button
        type="button"
        onClick={(e) => switchMode(isDark ? 'day' : 'dark', e)}
        aria-label="Toggle Telegram dark mode"
        className="flex h-10 w-10 items-center justify-center rounded-full border border-neutral-200 dark:border-slate-700 bg-white dark:bg-[#17212b]"
      >
        <BotmatrixSunMoonShape isNight={isDark} />
      </button>
    </div>
  );
}

export default BotmatrixTelegramThemeSwitch;
