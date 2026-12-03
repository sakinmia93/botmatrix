import React, { useState } from 'react';

function BotmatrixPowerShape({ active }: { active: boolean }) {
  const stroke = active ? '#E4223A' : '#6B7280';
  return (
    <svg viewBox="0 0 40 40" width={17} height={17} fill="none" aria-hidden="true">
      <path
        d="M13.5 6.8 C8.5 9.2 5 14.3 5 20.2 C5 28.4 11.7 35 20 35 C28.3 35 35 28.4 35 20.2 C35 14.3 31.5 9.2 26.5 6.8"
        stroke={stroke}
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      <path d="M20 3.5 V10" stroke={stroke} strokeWidth="2.8" strokeLinecap="round" />
      <svg x={10.5} y={11} width={19} height={19} viewBox="0 0 360 360" fill="none">
        <g fill={stroke}>
          <path d="M 41.5 3.0 L 78.0 3.0 C 84.7 3.1 87.7 3.2 92.9 3.9 C 98.0 4.6 104.4 6.1 109.0 7.3 C 113.5 8.6 116.2 9.6 120.1 11.4 C 124.0 13.2 128.2 15.1 132.4 18.1 C 136.7 21.0 142.0 25.5 145.5 29.0 C 149.1 32.4 151.4 35.6 153.8 38.7 C 156.1 41.9 158.1 45.1 159.7 47.8 C 161.3 50.5 161.9 51.7 163.3 55.1 C 164.7 58.6 166.8 64.2 168.1 68.3 C 169.4 72.4 170.3 76.5 170.9 79.6 C 171.5 82.7 171.5 84.1 171.7 87.0 C 171.9 89.9 172.1 93.1 172.0 96.7 C 171.9 100.4 171.7 104.5 171.0 108.8 C 170.3 113.0 169.4 117.5 167.8 122.3 C 166.3 127.1 163.9 133.2 161.9 137.4 C 159.9 141.6 157.8 144.4 155.8 147.3 C 153.9 150.2 152.7 152.0 150.2 154.7 C 147.6 157.5 144.5 160.7 140.4 163.9 C 136.3 167.1 125.6 174.0 125.6 174.0 C 125.6 174.0 125.7 174.7 126.1 175.0 C 128.7 176.9 136.9 181.7 141.3 185.3 C 145.6 188.8 149.1 192.4 152.4 196.1 C 155.6 199.9 158.4 203.9 160.8 207.6 C 163.2 211.4 165.8 216.0 166.8 218.6 C 167.6 220.6 167.5 221.3 166.7 223.3 C 164.9 228.1 156.0 247.3 156.0 247.3 L 155.0 247.5 C 155.0 247.5 151.8 235.2 150.0 230.5 C 148.3 225.8 146.6 222.8 144.3 219.2 C 142.1 215.6 138.9 211.8 136.5 209.0 C 134.1 206.2 133.2 205.1 129.9 202.5 C 126.6 199.9 120.4 195.4 116.4 193.1 C 112.4 190.7 109.5 189.9 105.8 188.6 C 102.1 187.3 98.5 186.2 94.0 185.5 C 89.5 184.7 78.9 184.0 78.9 184.0 C 78.9 184.0 84.2 171.3 85.7 168.1 C 86.4 166.7 87.7 165.2 87.7 165.2 C 87.7 165.2 99.0 162.7 103.7 161.2 C 108.3 159.7 112.1 157.9 115.6 156.1 C 119.1 154.3 121.8 152.6 124.8 150.4 C 127.8 148.1 130.6 145.9 133.4 142.8 C 136.2 139.8 139.4 135.3 141.6 132.0 C 143.7 128.8 144.6 127.0 146.0 123.5 C 147.5 119.9 149.3 114.8 150.3 110.8 C 151.2 106.7 151.5 102.6 151.8 99.0 C 152.0 95.4 151.9 92.2 151.7 89.0 C 151.5 85.8 151.4 83.8 150.6 80.0 C 149.7 76.2 148.0 70.4 146.4 66.2 C 144.7 62.0 143.2 58.6 140.7 54.8 C 138.2 51.0 134.5 46.4 131.3 43.2 C 128.2 40.0 125.5 38.0 121.9 35.6 C 118.2 33.2 114.1 30.8 109.5 29.0 C 104.8 27.1 98.3 25.5 93.9 24.6 C 89.5 23.6 88.0 23.4 83.0 23.3 C 74.0 23.1 47.9 23.3 40.0 23.5 C 37.8 23.6 36.7 24.3 35.4 24.8 C 34.1 25.4 33.5 25.8 32.3 26.8 C 31.1 27.8 29.5 29.3 28.5 30.7 C 27.4 32.1 26.5 33.1 25.8 35.3 C 25.1 37.5 24.4 40.0 24.3 44.0 C 24.1 71.6 24.9 172.8 24.2 200.9 C 24.0 206.4 22.0 207.3 19.8 212.3 C 17.0 218.6 9.7 233.8 7.2 238.8 C 6.3 240.4 4.8 242.0 4.8 242.0 C 4.8 242.0 4.3 72.3 4.8 36.1 C 4.9 30.8 7.2 27.6 8.3 24.8 C 9.4 22.0 10.3 21.1 11.6 19.1 C 13.0 17.2 14.0 15.4 16.7 13.2 C 19.4 11.1 25.1 7.7 28.0 6.1 C 30.7 4.7 32.2 4.5 34.5 4.0 C 36.7 3.5 38.3 3.1 41.5 3.0 Z" />
        </g>
        <circle cx="180" cy="200" r="40" fill={active ? '#F38F9C' : '#D1D5DB'} />
      </svg>
    </svg>
  );
}

/** User design 100% — only size scaled to old switch (h-6 / 46px) */
export function BotmatrixToggleSwitch({
  checked: checkedProp,
  defaultChecked = true,
  onChange,
}: {
  checked?: boolean;
  defaultChecked?: boolean;
  onChange?: (checked: boolean) => void;
}) {
  const [internal, setInternal] = useState(defaultChecked);
  const checked = checkedProp !== undefined ? checkedProp : internal;
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => {
        const next = !checked;
        if (checkedProp === undefined) setInternal(next);
        onChange?.(next);
      }}
      className={`relative h-6 w-[46px] rounded-md border p-0.5 transition-colors shrink-0 cursor-pointer ${
        checked
          ? 'border-[#E4223A] bg-[#E4223A]'
          : 'border-neutral-300 bg-neutral-200 dark:border-slate-600 dark:bg-slate-700'
      }`}
    >
      <span
        className={`flex h-[18px] w-[18px] items-center justify-center rounded-sm bg-white transition-transform ${
          checked ? 'translate-x-[22px]' : 'translate-x-0'
        }`}
      >
        <BotmatrixPowerShape active={checked} />
      </span>
    </button>
  );
}

export default BotmatrixToggleSwitch;
