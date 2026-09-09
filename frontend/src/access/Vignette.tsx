/**
 * Purpose: The animated instrument vignette on the access panel — seven small
 *          SVG scenes, one per surveyor's note, that cross-fade as the phrase
 *          rotates. White line-work over the accent glass; each scene carries its
 *          own motion (scan, orbiting satellite, radar sweep, sunrise, …). Hover
 *          on the wrapper slows every scene down (see `--vs` in access.css).
 * Inputs:  `phase` (0..6) — which scene is lit.
 * Outputs: A stack of absolutely-positioned scenes.
 */
import { cn } from '@/lib/cn'

const MONO = 'Fira Code, monospace'
const SANS = 'Fira Sans, sans-serif'

function Scene({ n, phase, children }: { n: number; phase: number; children: React.ReactNode }) {
  return (
    <div className={cn('bw-scene absolute inset-0 grid place-items-center', phase === n && 'bw-scene--on')}>
      <svg viewBox="0 0 320 200" className="h-auto w-full max-w-[296px] overflow-visible">
        {children}
      </svg>
    </div>
  )
}

export function Vignette({ phase }: { phase: number }) {
  return (
    <>
      {/* 1 · every green zone, measured */}
      <Scene n={0} phase={phase}>
        <path
          d="M40 44 L262 34 L292 154 L64 172 Z"
          fill="rgba(255,255,255,.05)"
          stroke="#fff"
          strokeOpacity=".82"
          strokeWidth="1.6"
        />
        <path
          d="M40 44 L292 154 M262 34 L64 172"
          stroke="#fff"
          strokeOpacity=".3"
          strokeDasharray="3 6"
          strokeWidth="1"
        />
        <line className="bw-scan" x1="0" y1="26" x2="0" y2="182" stroke="#7ee0a6" strokeWidth="2.4" strokeOpacity=".9" />
        <circle className="bw-z" cx="118" cy="72" r="5" fill="#fff" />
        <circle className="bw-z bw-z2" cx="206" cy="94" r="5" fill="#fff" />
        <circle className="bw-z bw-z3" cx="150" cy="134" r="5" fill="#fff" />
        <g stroke="#fff" strokeOpacity=".7" strokeWidth="1">
          <path d="M40 182 h60" />
          <path d="M40 178 v8 M70 179 v6 M100 178 v8" />
        </g>
        <text x="108" y="190" fill="#fff" fillOpacity=".62" fontSize="9" fontFamily={MONO}>
          24 zonas · 3,5 ha c/u
        </text>
      </Scene>

      {/* 2 · model recommends, professional decides */}
      <Scene n={1} phase={phase}>
        <rect
          x="32"
          y="72"
          width="88"
          height="50"
          rx="4"
          fill="rgba(255,255,255,.05)"
          stroke="#fff"
          strokeOpacity=".82"
          strokeWidth="1.6"
        />
        <text x="76" y="101" textAnchor="middle" fill="#fff" fontSize="11" fontFamily={MONO} letterSpacing="1">
          MODELO
        </text>
        <path d="M122 97 h56" stroke="#fff" strokeOpacity=".3" strokeWidth="1.4" />
        <circle className="bw-particle p1" r="3.2" fill="#7ee0a6" />
        <circle className="bw-particle p2" r="3.2" fill="#7ee0a6" />
        <circle className="bw-particle p3" r="3.2" fill="#7ee0a6" />
        <path d="M172 91 l8 6 -8 6" fill="none" stroke="#fff" strokeWidth="1.6" />
        <circle cx="224" cy="97" r="22" fill="none" stroke="#fff" strokeOpacity=".82" strokeWidth="1.6" />
        <path
          className="bw-chk"
          d="M214 98 l7 7 12 -15"
          fill="none"
          stroke="#7ee0a6"
          strokeWidth="2.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <g stroke="#fff" strokeOpacity=".82" strokeWidth="1.6" fill="none">
          <circle cx="224" cy="146" r="6" />
          <path d="M224 152 v13 M212 158 h24" />
        </g>
        <text x="224" y="182" textAnchor="middle" fill="#fff" fillOpacity=".6" fontSize="9" fontFamily={MONO}>
          aprueba una persona
        </text>
      </Scene>

      {/* 3 · satellite + field sensor */}
      <Scene n={2} phase={phase}>
        <path d="M18 156 q142 -32 284 0" fill="none" stroke="#fff" strokeOpacity=".5" strokeWidth="1.4" />
        <ellipse
          cx="160"
          cy="88"
          rx="122"
          ry="42"
          fill="none"
          stroke="#fff"
          strokeOpacity=".24"
          strokeWidth="1"
          strokeDasharray="3 6"
        />
        <g className="bw-orb">
          <g transform="translate(282,88)">
            <rect x="-7" y="-6" width="14" height="12" fill="#fff" />
            <rect x="-19" y="-3" width="10" height="6" fill="#fff" fillOpacity=".7" />
            <rect x="9" y="-3" width="10" height="6" fill="#fff" fillOpacity=".7" />
          </g>
        </g>
        <circle className="bw-ping" cx="152" cy="128" r="3" fill="none" stroke="#7ee0a6" strokeWidth="1.8" />
        <circle className="bw-ping p2" cx="152" cy="128" r="3" fill="none" stroke="#7ee0a6" strokeWidth="1.8" />
        <path d="M198 100 L152 152" stroke="#fff" strokeOpacity=".25" strokeWidth="1.4" />
        <circle className="bw-beamdot" r="3" fill="#7ee0a6" />
        <g stroke="#fff" strokeWidth="1.6" fill="#fff">
          <path d="M152 152 v-24" />
          <circle cx="152" cy="126" r="3.6" />
        </g>
        <text x="160" y="190" textAnchor="middle" fill="#fff" fillOpacity=".6" fontSize="9" fontFamily={MONO}>
          satélite + sensor de campo
        </text>
      </Scene>

      {/* 4 · 48 h risk horizon */}
      <Scene n={3} phase={phase}>
        <circle
          cx="150"
          cy="150"
          r="48"
          fill="rgba(255,255,255,.04)"
          stroke="#fff"
          strokeOpacity=".26"
          strokeWidth="1"
          strokeDasharray="2 5"
        />
        <path
          d="M150 150 C110 150 92 116 96 88 C132 92 150 122 150 150 Z"
          fill="rgba(255,255,255,.1)"
          stroke="#fff"
          strokeOpacity=".82"
          strokeWidth="1.6"
        />
        <path
          d="M150 150 C190 150 208 116 204 88 C168 92 150 122 150 150 Z"
          fill="rgba(255,255,255,.1)"
          stroke="#fff"
          strokeOpacity=".82"
          strokeWidth="1.6"
        />
        <path d="M150 150 v-64" stroke="#fff" strokeOpacity=".82" strokeWidth="1.6" />
        <path
          className="bw-arc"
          d="M150 102 A48 48 0 0 1 194 174"
          fill="none"
          stroke="#f0b8a0"
          strokeWidth="2.6"
          strokeLinecap="round"
        />
        <line className="bw-sweep" x1="150" y1="150" x2="150" y2="104" stroke="#f6cbb8" strokeWidth="2" strokeOpacity=".8" />
        <path
          d="M56 170 q40 -8 60 6 q30 22 70 -2 q28 -18 68 -28"
          fill="none"
          stroke="#fff"
          strokeOpacity=".3"
          strokeWidth="1.4"
        />
        <circle className="bw-fcdot" r="3" fill="#fff" />
        <g className="bw-warn" transform="translate(206,168)">
          <path d="M0 -9 L9 8 L-9 8 Z" fill="none" stroke="#f0b8a0" strokeWidth="2" strokeLinejoin="round" />
          <path d="M0 -3 v6" stroke="#f0b8a0" strokeWidth="2" strokeLinecap="round" />
          <circle cx="0" cy="5.5" r="1.1" fill="#f0b8a0" />
        </g>
        <text x="150" y="192" textAnchor="middle" fill="#fff" fillOpacity=".6" fontSize="9" fontFamily={MONO}>
          horizonte 48 h
        </text>
      </Scene>

      {/* 5 · open the app, know how the crop woke up */}
      <Scene n={4} phase={phase}>
        <rect
          x="86"
          y="40"
          width="148"
          height="108"
          rx="12"
          fill="rgba(255,255,255,.05)"
          stroke="#fff"
          strokeOpacity=".82"
          strokeWidth="1.6"
        />
        <line x1="86" y1="58" x2="234" y2="58" stroke="#fff" strokeOpacity=".3" strokeWidth="1" />
        <circle cx="105" cy="49" r="2" fill="#fff" fillOpacity=".5" />
        <clipPath id="bw-scr">
          <rect x="88" y="60" width="144" height="86" rx="6" />
        </clipPath>
        <g clipPath="url(#bw-scr)">
          <line x1="96" y1="118" x2="224" y2="118" stroke="#fff" strokeOpacity=".35" strokeWidth="1" />
          <g className="bw-sunrise">
            <circle cx="150" cy="116" r="13" fill="#f6cf8b" />
            <g className="bw-sray" stroke="#f6cf8b" strokeWidth="2" strokeLinecap="round">
              <path d="M150 96 v-7 M150 143 v7 M130 116 h-7 M170 116 h7 M136 102 l-5 -5 M164 102 l5 -5" />
            </g>
          </g>
        </g>
        <path
          className="bw-appchk"
          d="M206 132 l6 6 12 -14"
          fill="none"
          stroke="#7ee0a6"
          strokeWidth="2.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <text x="160" y="176" textAnchor="middle" fill="#fff" fillOpacity=".6" fontSize="9" fontFamily={MONO}>
          ≈ 10 s para saber cómo amaneció
        </text>
      </Scene>

      {/* 6 · from the hunch to the data */}
      <Scene n={5} phase={phase}>
        <line x1="40" y1="158" x2="286" y2="158" stroke="#fff" strokeOpacity=".4" strokeWidth="1.4" />
        <line x1="52" y1="158" x2="52" y2="52" stroke="#fff" strokeOpacity=".25" strokeWidth="1.2" />
        <text className="bw-q" x="86" y="86" fill="#fff" fillOpacity=".7" fontSize="26" fontFamily={SANS} fontWeight="700">
          ?
        </text>
        <text
          className="bw-q bw-q2"
          x="120"
          y="70"
          fill="#fff"
          fillOpacity=".55"
          fontSize="20"
          fontFamily={SANS}
          fontWeight="700"
        >
          ?
        </text>
        <text
          className="bw-q bw-q3"
          x="150"
          y="94"
          fill="#fff"
          fillOpacity=".4"
          fontSize="16"
          fontFamily={SANS}
          fontWeight="700"
        >
          ?
        </text>
        <path
          className="bw-trend"
          d="M56 148 L110 132 L150 138 L196 100 L246 72"
          fill="none"
          stroke="#7ee0a6"
          strokeWidth="2.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <g className="bw-pin" transform="translate(246,72)">
          <path d="M0 0 C-9 -12 -9 -22 0 -22 C9 -22 9 -12 0 0 Z" fill="none" stroke="#fff" strokeWidth="1.8" />
          <circle cx="0" cy="-15" r="3.4" fill="#fff" />
        </g>
        <text x="160" y="186" textAnchor="middle" fill="#fff" fillOpacity=".6" fontSize="9" fontFamily={MONO}>
          de la corazonada al dato
        </text>
      </Scene>

      {/* 7 · your experience + the model, pulling together */}
      <Scene n={6} phase={phase}>
        <path
          className="bw-lp"
          d="M44 150 C86 150 120 130 158 104"
          fill="none"
          stroke="#fff"
          strokeOpacity=".85"
          strokeWidth="2"
          strokeLinecap="round"
        />
        <path
          className="bw-rp"
          d="M276 150 C234 150 200 130 162 104"
          fill="none"
          stroke="#7ee0a6"
          strokeWidth="2"
          strokeLinecap="round"
        />
        <circle className="bw-mhead" cx="44" cy="150" r="7" fill="none" stroke="#fff" strokeWidth="1.8" />
        <path className="bw-mhead" d="M44 150 v14 M33 158 h22" stroke="#fff" strokeWidth="1.8" fill="none" />
        <rect className="bw-mhead" x="269" y="143" width="14" height="14" rx="2" fill="none" stroke="#7ee0a6" strokeWidth="1.8" />
        <path className="bw-merge" d="M160 104 V54" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
        <circle className="bw-merge" cx="160" cy="50" r="4" fill="#fff" />
        <text x="160" y="186" textAnchor="middle" fill="#fff" fillOpacity=".6" fontSize="9" fontFamily={MONO}>
          persona + modelo = mejor decisión
        </text>
      </Scene>
    </>
  )
}
