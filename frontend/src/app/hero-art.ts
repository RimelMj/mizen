import { Component } from '@angular/core';

/** Decorative hero illustration: rising investment bars, a trend arrow, coins and the Mizen balance. */
@Component({
  selector: 'app-hero-art',
  host: { 'aria-hidden': 'true' },
  styles: `
    :host { display: block; }
    svg { display: block; width: 100%; height: auto; }
    .bar { transform-box: fill-box; transform-origin: bottom; animation: grow 0.9s cubic-bezier(.2,.8,.2,1) both; }
    .bar:nth-of-type(2) { animation-delay: .08s; }
    .bar:nth-of-type(3) { animation-delay: .16s; }
    .bar:nth-of-type(4) { animation-delay: .24s; }
    .trend { stroke-dasharray: 260; animation: draw 1.2s .35s ease-out both; }
    @keyframes grow { from { transform: scaleY(0); } }
    @keyframes draw { from { stroke-dashoffset: 260; } }
    @media (prefers-reduced-motion: reduce) { .bar, .trend { animation: none; } }
  `,
  template: `
    <svg viewBox="0 0 360 280">
      <defs>
        <linearGradient id="hero-bg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#fbece7" />
          <stop offset="1" stop-color="#f1e4d3" />
        </linearGradient>
        <filter id="hero-shadow" x="-30%" y="-30%" width="160%" height="160%">
          <feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#5a2a17" flood-opacity="0.14" />
        </filter>
      </defs>

      <rect x="20" y="20" width="320" height="240" rx="28" fill="url(#hero-bg)" />

      <!-- grid -->
      <g stroke="#e6d4c2" stroke-dasharray="4 6">
        <path d="M40 82h280" /><path d="M40 128h280" /><path d="M40 174h280" />
      </g>
      <path d="M40 222h280" stroke="#d9c3ad" stroke-width="2" />

      <!-- rising bars -->
      <g>
        <rect class="bar" x="110" y="172" width="32" height="50" rx="7" fill="#f0c3b4" />
        <rect class="bar" x="160" y="142" width="32" height="80" rx="7" fill="#e3937b" />
        <rect class="bar" x="210" y="112" width="32" height="110" rx="7" fill="#cc6447" />
        <rect class="bar" x="260" y="77" width="32" height="145" rx="7" fill="#b5391b" />
      </g>

      <!-- trend line with arrow -->
      <g fill="none" stroke="#1d2733" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">
        <path class="trend" d="M126 156 176 126 226 96 276 60 314 36" />
        <path d="M298 34h16v16" />
      </g>
      <g fill="#1d2733">
        <circle cx="126" cy="156" r="4.5" /><circle cx="176" cy="126" r="4.5" />
        <circle cx="226" cy="96" r="4.5" /><circle cx="276" cy="60" r="4.5" />
      </g>

      <!-- stack of coins -->
      <g stroke="#b8862a" stroke-width="1.5">
        <path d="M40 206v9a22 7 0 0 0 44 0v-9" fill="#d9a43a" />
        <ellipse cx="62" cy="206" rx="22" ry="7" fill="#f0c75e" />
        <path d="M40 194v9a22 7 0 0 0 44 0v-9" fill="#d9a43a" />
        <ellipse cx="62" cy="194" rx="22" ry="7" fill="#f0c75e" />
        <path d="M40 182v9a22 7 0 0 0 44 0v-9" fill="#d9a43a" />
        <ellipse cx="62" cy="182" rx="22" ry="7" fill="#f4d47e" />
      </g>
      <text x="62" y="186" text-anchor="middle" font-size="11" font-weight="700" fill="#9a6c17"
            font-family="system-ui, sans-serif">DT</text>

      <!-- the balance (ميزان) -->
      <g filter="url(#hero-shadow)">
        <circle cx="72" cy="86" r="34" fill="#ffffff" />
      </g>
      <g transform="translate(50 64) scale(1.85)" fill="none" stroke="#b5391b" stroke-width="1.5"
         stroke-linecap="round" stroke-linejoin="round">
        <path d="M12 3v17" /><path d="M8 21h8" /><path d="M4 7h16" /><circle cx="12" cy="4.5" r="1.5" />
        <path d="M4 7 1.5 13.5h5Z" /><path d="M1.5 13.5a2.5 2.5 0 0 0 5 0" />
        <path d="M20 7l-2.5 6.5h5Z" /><path d="M17.5 13.5a2.5 2.5 0 0 0 5 0" />
      </g>

      <!-- sparkles -->
      <g fill="#b5391b" opacity="0.5">
        <circle cx="330" cy="98" r="3" /><circle cx="124" cy="52" r="2.5" /><circle cx="318" cy="200" r="2" />
      </g>
    </svg>
  `,
})
export class HeroArt {}
