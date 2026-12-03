import React from 'react';

/** BOTMATRIX power toggle — exact HTML design (CSS + ON/OFF + full BM SVG assets) */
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
.bm-toggle{position:relative;display:block;width:92px;height:48px;padding:4px;border-radius:12px;border:1px solid #d1d5db;background:#e5e7eb;cursor:pointer;transition:background .25s ease,border-color .25s ease,box-shadow .25s ease;-webkit-tap-highlight-color:transparent;flex-shrink:0}
.bm-toggle:hover{box-shadow:0 0 0 4px rgba(148,163,184,.18)}
.bm-toggle:focus-visible{outline:none;box-shadow:0 0 0 3px #0a0d11,0 0 0 6px #E4223A}
.bm-toggle.is-on{border-color:#E4223A;background:#E4223A}
.bm-toggle.is-on:hover{box-shadow:0 0 0 4px rgba(228,34,58,.25)}
.bm-toggle-label{position:absolute;top:50%;right:12px;transform:translateY(-50%);font-family:system-ui,sans-serif;font-size:11px;font-weight:700;letter-spacing:.04em;color:#4b5563;pointer-events:none;user-select:none}
.bm-toggle.is-on .bm-toggle-label{right:auto;left:12px;color:#fff}
.bm-toggle-knob{display:flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:8px;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.18);transition:transform .3s cubic-bezier(0.16,1,0.3,1)}
.bm-toggle.is-on .bm-toggle-knob{transform:translateX(44px)}
@media (prefers-reduced-motion:reduce){.bm-toggle,.bm-toggle-knob{transition-duration:.001ms}}
`}</style>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={title || 'Power'}
        title={title}
        className={checked ? 'bm-toggle is-on' : 'bm-toggle'}
        onClick={() => onChange?.(!checked)}
      >
        <span className="bm-toggle-label">{checked ? 'ON' : 'OFF'}</span>
        <span className="bm-toggle-knob">
          <img
            src={checked ? '/bm-knob-on.svg' : '/bm-knob-off.svg'}
            width={34}
            height={34}
            alt=""
            draggable={false}
            style={{ pointerEvents: 'none', flexShrink: 0, display: 'block' }}
          />
        </span>
      </button>
    </>
  );
}

export default BotmatrixToggleSwitch;
