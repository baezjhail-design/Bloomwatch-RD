/**
 * Purpose: Full-bleed backdrop for the access screen — a drawn field at low sun
 *          under a soft blur, film grain and a cool blueprint wash, drifting very
 *          slowly (~0.2x, no parallax jerk). Purely decorative; sits behind the
 *          frosted instrument. Swap the <svg> for a real photo by dropping one in
 *          `src/access/assets/` and pointing a <image>/background at it.
 * Inputs:  none.
 * Outputs: An aria-hidden layer that fills its positioned parent.
 */

export function AuthBackdrop() {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden>
      <svg
        className="bw-drift absolute -inset-[8%] h-[116%] w-[116%]"
        style={{ filter: 'blur(11px) saturate(1.06) brightness(0.94)' }}
        viewBox="0 0 1200 800"
        preserveAspectRatio="xMidYMid slice"
      >
        <defs>
          <linearGradient id="bwbg-sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#8ea6b6" />
            <stop offset="0.4" stopColor="#c3bda6" />
            <stop offset="0.62" stopColor="#ecd9b2" />
          </linearGradient>
          <radialGradient id="bwbg-sun" cx="0.33" cy="0.62" r="0.6">
            <stop offset="0" stopColor="#fbeccb" stopOpacity="0.95" />
            <stop offset="1" stopColor="#fbeccb" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="bwbg-soil" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#74824f" />
            <stop offset="0.45" stopColor="#5a6a3c" />
            <stop offset="1" stopColor="#39472a" />
          </linearGradient>
          <linearGradient id="bwbg-strip" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#7f8d55" />
            <stop offset="1" stopColor="#63713f" />
          </linearGradient>
        </defs>

        <rect width="1200" height="520" fill="url(#bwbg-sky)" />
        <rect width="1200" height="520" fill="url(#bwbg-sun)" />
        <circle cx="396" cy="452" r="34" fill="#fdf0d2" />

        <ellipse cx="840" cy="150" rx="220" ry="30" fill="#ffffff" opacity="0.16" />
        <ellipse cx="330" cy="98" rx="150" ry="22" fill="#ffffff" opacity="0.12" />

        <path
          d="M0 452 Q 220 430 430 446 T 820 442 T 1200 436 L1200 500 L0 500 Z"
          fill="#3f4b3a"
        />
        <ellipse cx="150" cy="454" rx="70" ry="30" fill="#354031" />
        <ellipse cx="1010" cy="452" rx="90" ry="34" fill="#354031" />
        <rect x="0" y="446" width="1200" height="52" fill="#f3e7c9" opacity="0.3" />

        <path d="M0 486 L1200 486 L1200 800 L0 800 Z" fill="url(#bwbg-soil)" />
        <path d="M0 556 L1200 512 L1200 604 L0 686 Z" fill="url(#bwbg-strip)" opacity="0.55" />
        <path d="M0 726 L1200 636 L1200 726 L0 800 Z" fill="#4c5a34" opacity="0.5" />

        <g stroke="#2b331f" strokeOpacity="0.32" strokeWidth="3">
          <line x1="452" y1="486" x2="-320" y2="800" />
          <line x1="452" y1="486" x2="20" y2="800" />
          <line x1="452" y1="486" x2="300" y2="800" />
          <line x1="452" y1="486" x2="470" y2="800" />
          <line x1="452" y1="486" x2="680" y2="800" />
          <line x1="452" y1="486" x2="1020" y2="800" />
          <line x1="452" y1="486" x2="1560" y2="800" />
        </g>
        <g stroke="#ece0c0" strokeOpacity="0.14" strokeWidth="2">
          <line x1="452" y1="486" x2="-120" y2="800" />
          <line x1="452" y1="486" x2="150" y2="800" />
          <line x1="452" y1="486" x2="900" y2="800" />
        </g>
        <g stroke="#20281a" strokeOpacity="0.22" strokeWidth="2">
          <path d="M0 545 L1200 505" />
          <path d="M0 610 L1200 556" />
          <path d="M0 700 L1200 620" />
        </g>
        <rect x="0" y="640" width="1200" height="160" fill="#1c2416" opacity="0.28" />
      </svg>

      <div className="bw-grain absolute inset-0 opacity-[0.09] mix-blend-overlay" />
      <div
        className="absolute inset-0"
        style={{
          background:
            'radial-gradient(115% 85% at 18% 4%, rgba(226,236,244,0.22), transparent 52%), radial-gradient(140% 120% at 50% 120%, rgba(12,24,38,0.5), transparent 60%), linear-gradient(180deg, rgba(33,66,99,0.26), rgba(28,54,82,0.5))',
        }}
      />
    </div>
  )
}
