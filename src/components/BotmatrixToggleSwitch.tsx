import React from 'react';

/** Exact Botmatrix power toggle from provided design — structure/CSS unchanged */
function PowerKnobIcon({ on }: { on: boolean }) {
  const stroke = on ? '#E4223A' : '#6B7280';
  const fill2 = on ? '#F38F9C' : '#D1D5DB';
  return (
    <svg
      viewBox="0 0 40 40"
      width={34}
      height={34}
      fill="none"
      style={{ pointerEvents: 'none', flexShrink: 0 }}
      aria-hidden="true"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        d="M13.5 6.8 C8.5 9.2 5 14.3 5 20.2 C5 28.4 11.7 35 20 35 C28.3 35 35 28.4 35 20.2 C35 14.3 31.5 9.2 26.5 6.8"
        stroke={stroke}
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      <path d="M20 3.5 V10" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
      {/* BM mark scaled into the knob (same viewBox geometry as design) */}
      <g transform="translate(10.5,11) scale(0.05278)">
        <path
          fill={stroke}
          d="M41.5 3 L78 3c6.7.1 9.7.2 14.9.9 5.1.7 11.5 2.2 16.1 3.4 4.5 1.3 7.2 2.3 11.1 4.1 3.9 1.8 8.1 3.7 12.3 6.7 4.3 2.9 9.6 7.4 13.1 10.9 3.6 3.4 5.9 6.6 8.3 9.7 2.3 3.2 4.3 6.4 5.9 9.1 1.6 2.7 2.2 3.9 3.6 7.3 1.4 3.5 3.5 9.1 4.8 13.2 1.3 4.1 2.2 8.2 2.8 11.3.6 3.1.6 4.5.8 7.4.2 2.9.4 6.1.3 9.7-.1 3.7-.3 7.8-1 12.1-.7 4.2-1.6 8.7-3.2 13.5-1.5 4.8-3.9 10.9-5.9 15.1-2 4.2-4.1 7-6.1 9.9-2 2.9-3.2 4.7-5.7 7.4-2.6 2.8-5.7 6-9.8 9.2-4.1 3.2-14.8 10.1-14.8 10.1s.1.7.5 1c2.6 1.9 10.8 6.7 15.2 10.3 4.3 3.5 7.8 7.1 11.1 10.8 3.2 3.8 6 7.8 8.4 11.5 2.4 3.8 5 8.4 6 11 .8 2 .7 2.7-.1 4.7-1.8 4.8-10.7 24-10.7 24l-1 .2s-3.2-12.3-5-17c-1.7-4.7-3.4-7.7-5.7-11.3-2.2-3.6-5.4-7.4-7.8-10.2-2.4-2.8-3.3-3.9-6.6-6.5-3.3-2.6-9.5-7.1-13.5-9.4-4-2.4-6.9-3.2-10.6-4.5-3.7-1.3-7.3-2.4-11.8-3.1-4.5-.8-15.1-1.5-15.1-1.5s5.3-12.7 6.8-15.9c.7-1.4 2-2.9 2-2.9s11.3-2.5 16-4c4.6-1.5 8.4-3.3 11.9-5.1 3.5-1.8 6.2-3.5 9.2-5.7 3-2.3 5.8-4.5 8.6-7.6 2.8-3 6-7.5 8.2-10.8 2.1-3.2 3-5 4.4-8.5 1.5-3.6 3.3-8.7 4.3-12.7.9-4.1 1.2-8.2 1.5-11.8.2-3.6.1-6.8-.1-10-.2-3.2-.3-5.2-1.1-9-.9-3.8-2.6-9.6-4.2-13.8-1.7-4.2-3.2-7.6-5.7-11.4-2.5-3.8-6.2-8.4-9.4-11.6-3.1-3.2-5.8-5.2-9.4-7.6-3.7-2.4-7.8-4.8-12.4-6.6C98.3 25.5 91.8 23.9 87.4 23 83 22.1 81.5 21.9 76.5 21.8 67.5 21.6 41.4 21.8 33.5 22c-2.2.1-3.3.8-4.6 1.3-1.3.6-1.9 1-3.1 2-1.2 1-2.8 2.5-3.8 3.9-1.1 1.4-2 2.4-2.7 4.6-.7 2.2-1.4 4.7-1.5 8.7C17.6 68.1 18.4 169.3 17.7 197.4c-.2 5.5-2.2 6.4-4.4 11.4C10.5 215 3.2 230.2.7 235.2.2 236.8-.9 238.4-.9 238.4S-1.4 68.7-.9 32.5C-.8 27.2 1.5 24 2.6 21.2 3.7 18.4 4.6 17.5 5.9 15.5 7.3 13.6 8.3 11.8 11 9.6 13.7 7.5 19.4 4.1 22.3 2.5 25 .1 26.5-.1 28.8-.6 31-.1 32.6-.5 35.8-.6z"
        />
        <circle cx="180" cy="180" r="8" fill={fill2} />
      </g>
    </svg>
  );
}

export function BotmatrixToggleSwitch({
  checked,
  onChange,
  title,
}: {
  checked: boolean;
  onChange?: (next: boolean) => void;
  title?: string;
}) {
  return (
    <>
      <style>{`
.bm-toggle{position:relative;width:92px;height:48px;padding:4px;border-radius:12px;border:1px solid #d1d5db;background:#e5e7eb;cursor:pointer;transition:background .25s,border-color .25s;flex-shrink:0}
.bm-toggle.is-on{border-color:#E4223A;background:#E4223A}
.bm-toggle-label{position:absolute;top:50%;transform:translateY(-50%);right:12px;font-family:system-ui,sans-serif;font-size:11px;font-weight:700;color:#4b5563;pointer-events:none;user-select:none}
.bm-toggle.is-on .bm-toggle-label{right:auto;left:12px;color:#fff}
.bm-toggle-knob{display:flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:8px;background:#fff;transition:transform .3s cubic-bezier(0.16,1,0.3,1)}
.bm-toggle.is-on .bm-toggle-knob{transform:translateX(44px)}
`}</style>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        title={title}
        className={checked ? 'bm-toggle is-on' : 'bm-toggle'}
        onClick={() => onChange?.(!checked)}
      >
        <span className="bm-toggle-label">{checked ? 'ON' : 'OFF'}</span>
        <span className="bm-toggle-knob">
          <PowerKnobIcon on={checked} />
        </span>
      </button>
    </>
  );
}

export default BotmatrixToggleSwitch;
