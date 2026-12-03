import React from 'react';

function BotmatrixPowerShape({ active }: { active: boolean }) {
  const stroke = active ? '#E4223A' : '#6B7280';
  return (
    <svg viewBox="0 0 40 40" width={34} height={34} fill="none" aria-hidden="true">
      <path
        d="M13.5 6.8 C8.5 9.2 5 14.3 5 20.2 C5 28.4 11.7 35 20 35 C28.3 35 35 28.4 35 20.2 C35 14.3 31.5 9.2 26.5 6.8"
        stroke={stroke}
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      <path d="M20 3.5 V10" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
      <circle cx="20" cy="22" r="3.2" fill={active ? '#E4223A' : '#9CA3AF'} />
    </svg>
  );
}

/** Bot Matrix power-style toggle — MTProto / Auto-Translate in bot Settings */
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
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      title={title}
      onClick={() => onChange?.(!checked)}
      className={`relative h-12 w-[92px] rounded-xl border p-1 transition-colors shrink-0 cursor-pointer ${
        checked
          ? 'border-[#E4223A] bg-[#E4223A]'
          : 'border-neutral-300 bg-neutral-200 dark:border-slate-600 dark:bg-slate-700'
      }`}
    >
      <span
        className={`flex h-9 w-9 items-center justify-center rounded-lg bg-white shadow-sm transition-transform ${
          checked ? 'translate-x-[44px]' : 'translate-x-0'
        }`}
      >
        <BotmatrixPowerShape active={checked} />
      </span>
    </button>
  );
}

export default BotmatrixToggleSwitch;
