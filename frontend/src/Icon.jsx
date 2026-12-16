const PATHS = {
  q: ["M21 12a8 8 0 0 1-11.5 7.2L4 20l1-4.6A8 8 0 1 1 21 12z", "M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5M12 16.5h.01"],
  doc: ["M7 3h7l5 5v13H7z", "M14 3v5h5M10 13h6M10 17h6"],
  scale: ["M12 4v16M7 20h10M5 8h14M5 8l-3.5 7a3.5 2.5 0 0 0 7 0zM19 8l-3.5 7a3.5 2.5 0 0 0 7 0z"],
  pen: ["M4 3h9l4 4v3M4 3v18h6", "M12 21l.7-3.3 6.3-6.3 2.6 2.6-6.3 6.3z"],
  shield: ["M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z", "M8.5 12l2.5 2.5 4.5-5"],
  book: ["M5 4h12a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2z", "M5 18a2 2 0 0 1 2-2h12M9 9h6"],
  user: ["M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", "M4 21c0-4 3.5-6 8-6s8 2 8 6"],
  arrow: ["M19 12H5M11 6l-6 6 6 6"],
  check: ["M5 12l5 5 9-10"],
  cal: ["M6 5h12a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z", "M8 3v4M16 3v4M4 10h16"],
  chev: ["M6 9l6 6 6-6"],
  eye: ["M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z", "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z"],
  scan: ["M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M4 12h16"],
};

export default function Icon({ name, size = 24, width = 1.6 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {PATHS[name].map((d) => <path key={d} d={d} />)}
    </svg>
  );
}

export function Logo({ size = 46 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <g fill="none" stroke="#E6C88F" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
        <path d="M32 12v38M20 52h24M12 22h40M12 22l-7 14M12 22l7 14M52 22l-7 14M52 22l7 14M5 36h14a7 6 0 0 1-14 0zM45 36h14a7 6 0 0 1-14 0z" />
      </g>
    </svg>
  );
}
