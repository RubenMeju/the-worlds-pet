/**
 * Mundo cinematográfico de fondo (Fase 2): cielo nocturno full-bleed con
 * Tierra, nubes, colinas, luciérnagas y atmósfera. Todo SVG/CSS puro, sin
 * imágenes pesadas; las animaciones se apagan con prefers-reduced-motion.
 */
export function NightSky() {
  // Posiciones deterministas (mismo render en SSR y cliente).
  const stars = Array.from({ length: 58 }, (_, i) => ({
    x: (i * 173.3) % 1440,
    y: (i * 97.7) % 900,
    r: 0.55 + ((i * 37) % 10) / 10 * 1.25,
    delay: ((i * 53) % 60) / 10,
    dur: 2.6 + ((i * 29) % 40) / 10,
    bright: 0.55 + ((i * 17) % 45) / 100,
  }));
  const fireflies = Array.from({ length: 16 }, (_, i) => ({
    left: 6 + ((i * 23.7) % 88),
    top: 30 + ((i * 41.3) % 60),
    delay: ((i * 37) % 70) / 10,
    dur: 5 + ((i * 19) % 55) / 10,
    size: 3 + ((i * 7) % 5),
  }));

  return (
    <div className="world" aria-hidden="true">
      <div className="world-sky" />
      <div className="world-nebula" />

      <svg
        className="world-stars"
        viewBox="0 0 1440 900"
        preserveAspectRatio="xMidYMid slice"
      >
        {stars.map((s, i) => (
          <circle
            key={i}
            className="star"
            cx={s.x}
            cy={s.y}
            r={s.r}
            fill="#f4f7ff"
            opacity={s.bright}
            style={{ animationDelay: `${s.delay}s`, animationDuration: `${s.dur}s` }}
          />
        ))}
      </svg>

      <div className="world-shoot-wrap">
        <div className="world-shoot" />
      </div>

      {/* Tierra: océano, continentes estilizados, nubes y atmósfera */}
      <div className="world-earth-wrap">
        <svg className="world-earth" viewBox="0 0 600 600">
          <defs>
            <radialGradient id="earth-ocean" cx="34%" cy="28%" r="78%">
              <stop offset="0%" stopColor="#a8ecff" />
              <stop offset="24%" stopColor="#4aa8ff" />
              <stop offset="52%" stopColor="#2466dd" />
              <stop offset="80%" stopColor="#152e86" />
              <stop offset="100%" stopColor="#0a1140" />
            </radialGradient>
            <linearGradient id="earth-land" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#9df0c2" />
              <stop offset="45%" stopColor="#4bc79a" />
              <stop offset="100%" stopColor="#1c7f72" />
            </linearGradient>
            <linearGradient id="earth-land-2" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#ffe2a8" />
              <stop offset="100%" stopColor="#c78a4e" />
            </linearGradient>
            <radialGradient id="earth-atmo" cx="50%" cy="50%" r="50%">
              <stop offset="60%" stopColor="#7fd4ff" stopOpacity="0" />
              <stop offset="78%" stopColor="#6cc2ff" stopOpacity="0.34" />
              <stop offset="90%" stopColor="#9bdcff" stopOpacity="0.16" />
              <stop offset="100%" stopColor="#9bdcff" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="earth-rim" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#ffffff" stopOpacity="0.95" />
              <stop offset="35%" stopColor="#a9e2ff" stopOpacity="0.55" />
              <stop offset="65%" stopColor="#6f8cff" stopOpacity="0" />
            </linearGradient>
            <clipPath id="earth-clip">
              <circle cx="300" cy="300" r="210" />
            </clipPath>
          </defs>

          <circle cx="300" cy="300" r="292" fill="url(#earth-atmo)" />
          <circle cx="300" cy="300" r="210" fill="url(#earth-ocean)" />

          <g clipPath="url(#earth-clip)">
            {/* Continentes */}
            <path
              d="M92 210 C 118 150 180 128 238 146 C 280 160 292 196 268 224 C 246 250 268 278 242 304 C 214 332 168 322 146 296 C 118 264 78 254 92 210 Z"
              fill="url(#earth-land)"
              opacity="0.9"
            />
            <path
              d="M246 318 C 286 292 344 298 372 332 C 398 364 386 414 346 432 C 314 446 286 476 252 462 C 220 448 236 398 214 368 C 200 348 224 332 246 318 Z"
              fill="url(#earth-land)"
              opacity="0.82"
            />
            <path
              d="M386 150 C 420 122 478 132 500 168 C 518 198 500 236 470 248 C 444 258 436 286 410 276 C 386 266 392 230 372 204 C 356 182 364 166 386 150 Z"
              fill="url(#earth-land-2)"
              opacity="0.88"
            />
            <path
              d="M320 168 C 340 154 364 164 366 184 C 368 204 346 216 326 208 C 308 200 304 180 320 168 Z"
              fill="url(#earth-land)"
              opacity="0.7"
            />
            {/* Brillo de relieve en los bordes de los continentes */}
            <path
              d="M100 206 C 128 150 182 134 236 150"
              fill="none"
              stroke="#eafff5"
              strokeOpacity="0.35"
              strokeWidth="3"
              strokeLinecap="round"
            />
            <path
              d="M352 418 C 380 400 390 372 380 342"
              fill="none"
              stroke="#0f4c5c"
              strokeOpacity="0.35"
              strokeWidth="5"
              strokeLinecap="round"
            />
            {/* Remolinos de nubes */}
            <g opacity="0.62">
              <path
                d="M70 260 C 160 230 230 250 286 286 C 336 318 402 318 468 286 C 512 264 544 232 552 190"
                fill="none"
                stroke="#ffffff"
                strokeWidth="18"
                strokeLinecap="round"
                strokeOpacity="0.5"
              />
              <path
                d="M120 140 C 200 168 250 150 320 168 C 390 186 430 230 520 214"
                fill="none"
                stroke="#eaf7ff"
                strokeWidth="13"
                strokeLinecap="round"
                strokeOpacity="0.42"
              />
              <path
                d="M150 392 C 220 356 280 380 336 402 C 380 420 430 412 476 380"
                fill="none"
                stroke="#ffffff"
                strokeWidth="22"
                strokeLinecap="round"
                strokeOpacity="0.4"
              />
              <ellipse cx="412" cy="310" rx="46" ry="18" fill="#ffffff" opacity="0.4" />
            </g>
            {/* Sombra nocturna del terminador */}
            <circle
              cx="434"
              cy="236"
              r="330"
              fill="#060a2c"
              opacity="0.55"
             
            />
            {/* Highlight especular suave */}
            <ellipse
              cx="206"
              cy="158"
              rx="108"
              ry="66"
              fill="#ffffff"
              opacity="0.12"
             
            />
          </g>

          {/* Atmósfera: borde luminoso */}
          <circle
            cx="300"
            cy="300"
            r="210"
            fill="none"
            stroke="url(#earth-rim)"
            strokeWidth="5"
            opacity="0.9"
          />
          <circle
            cx="300"
            cy="300"
            r="215"
            fill="none"
            stroke="#8fd0ff"
            strokeWidth="14"
            opacity="0.22"
           
          />
        </svg>
      </div>

      {/* Luna lejana */}
      <div className="world-moon" />

      {/* Nubes medias */}
      <svg
        className="world-clouds"
        viewBox="0 0 1440 420"
        preserveAspectRatio="xMidYMax slice"
      >
        <defs>
          <linearGradient id="cloud-a" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#c7b7ff" stopOpacity="0.55" className="w-cloud-a-0" />
            <stop offset="100%" stopColor="#6b5ac4" stopOpacity="0.25" className="w-cloud-a-1" />
          </linearGradient>
          <linearGradient id="cloud-b" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#ffd5b0" stopOpacity="0.45" className="w-cloud-b-0" />
            <stop offset="100%" stopColor="#8b5fb0" stopOpacity="0.2" className="w-cloud-b-1" />
          </linearGradient>
        </defs>
        <g>
          <path
            d="M-40 300 C 120 250 200 300 340 276 C 460 256 520 292 640 280 C 760 268 850 310 980 288 C 1100 268 1220 296 1480 260 L 1480 420 L -40 420 Z"
            fill="url(#cloud-a)"
          />
          <path
            d="M-40 352 C 100 320 240 350 380 330 C 520 310 610 348 760 332 C 900 318 1030 350 1180 324 C 1300 304 1390 328 1480 312 L 1480 420 L -40 420 Z"
            fill="url(#cloud-b)"
          />
        </g>
      </svg>

      <div className="world-rays" />

      {/* Colinas / horizonte */}
      <svg
        className="world-hills"
        viewBox="0 0 1440 420"
        preserveAspectRatio="none"
      >
        <defs>
          <linearGradient id="hill-far" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#3a2a73" className="w-hill-far-0" />
            <stop offset="100%" stopColor="#160f38" className="w-hill-far-1" />
          </linearGradient>
          <linearGradient id="hill-mid" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#251a55" className="w-hill-mid-0" />
            <stop offset="100%" stopColor="#0c0827" className="w-hill-mid-1" />
          </linearGradient>
          <linearGradient id="hill-near" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#171041" className="w-hill-near-0" />
            <stop offset="100%" stopColor="#07051c" className="w-hill-near-1" />
          </linearGradient>
        </defs>
        <path
          d="M0 210 C 180 150 300 190 460 164 C 640 134 760 196 920 174 C 1080 152 1220 190 1440 150 L 1440 420 L 0 420 Z"
          fill="url(#hill-far)"
          opacity="0.85"
        />
        <path
          d="M0 280 C 160 236 320 280 500 256 C 700 230 820 292 1000 266 C 1180 240 1310 286 1440 250 L 1440 420 L 0 420 Z"
          fill="url(#hill-mid)"
        />
        <path
          d="M0 352 C 200 322 360 358 560 342 C 760 326 940 368 1140 344 C 1280 326 1380 352 1440 340 L 1440 420 L 0 420 Z"
          fill="url(#hill-near)"
        />
      </svg>

      <div className="world-bokeh" />

      <div className="world-fireflies">
        {fireflies.map((f, i) => (
          <span
            key={i}
            className="firefly"
            style={{
              left: `${f.left}%`,
              top: `${f.top}%`,
              width: f.size,
              height: f.size,
              animationDelay: `${f.delay}s`,
              animationDuration: `${f.dur}s`,
            }}
          />
        ))}
      </div>

      <div className="world-vignette" />
      <div className="world-grain" />
    </div>
  );
}
