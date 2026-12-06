const pan = (
  <>
    <path d="M60 109L0 300M60 109L120 300M60 109V300" stroke="#C9955A" strokeWidth="2" fill="none" />
    <path d="M0 300h120q-8 54-60 54T0 300z" fill="url(#gd)" />
  </>
);

export default function Scales() {
  return (
    <svg className="scales" viewBox="0 0 500 560" aria-hidden="true">
      <defs>
        <linearGradient id="gd" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#F3DDAE" /><stop offset=".5" stopColor="#C9955A" /><stop offset="1" stopColor="#7A4E26" />
        </linearGradient>
        <linearGradient id="gv" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#8C5E2E" /><stop offset=".45" stopColor="#F0D9A8" /><stop offset="1" stopColor="#8C5E2E" />
        </linearGradient>
      </defs>
      <path d="M120 548h260l-26-36H146z" fill="url(#gv)" />
      <rect x="100" y="548" width="300" height="12" rx="4" fill="#7A4E26" />
      <rect x="241" y="124" width="18" height="388" fill="url(#gv)" />
      <path d="M226 512h48l8 22h-64z" fill="url(#gd)" />
      <path d="M250 52l12 22-12 22-12-22z" fill="url(#gd)" />
      <circle cx="250" cy="112" r="17" fill="url(#gd)" />
      <g className="beam">
        <rect x="56" y="104" width="388" height="11" rx="5.5" fill="url(#gd)" />
        <circle cx="60" cy="109" r="9" fill="url(#gd)" />
        <circle cx="440" cy="109" r="9" fill="url(#gd)" />
        <g className="pan-l">{pan}</g>
        <g className="pan-r"><g transform="translate(380 0)">{pan}</g></g>
      </g>
    </svg>
  );
}
