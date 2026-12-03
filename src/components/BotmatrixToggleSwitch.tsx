import React from 'react';

/** BOTMATRIX power toggle — exact HTML design, size = old switch (~46×24) */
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
.bm-toggle{position:relative;display:block;width:46px;height:24px;padding:2px;border-radius:6px;border:1px solid #d1d5db;background:#e5e7eb;cursor:pointer;transition:background .25s ease,border-color .25s ease,box-shadow .25s ease;-webkit-tap-highlight-color:transparent;flex-shrink:0}
.bm-toggle:hover{box-shadow:0 0 0 3px rgba(148,163,184,.18)}
.bm-toggle:focus-visible{outline:none;box-shadow:0 0 0 2px #0a0d11,0 0 0 4px #E4223A}
.bm-toggle.is-on{border-color:#E4223A;background:#E4223A}
.bm-toggle.is-on:hover{box-shadow:0 0 0 3px rgba(228,34,58,.25)}
.bm-toggle-label{position:absolute;top:50%;right:5px;transform:translateY(-50%);font-family:system-ui,sans-serif;font-size:8px;font-weight:700;letter-spacing:.04em;color:#4b5563;pointer-events:none;user-select:none;line-height:1}
.bm-toggle.is-on .bm-toggle-label{right:auto;left:5px;color:#fff}
.bm-toggle-knob{display:flex;align-items:center;justify-content:center;width:19px;height:19px;border-radius:4px;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.18);transition:transform .3s cubic-bezier(0.16,1,0.3,1)}
.bm-toggle.is-on .bm-toggle-knob{transform:translateX(22px)}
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
            width={17}
            height={17}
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
