import { Component, input } from '@angular/core';

export type IconName =
  | 'scale'
  | 'trending'
  | 'coins'
  | 'users'
  | 'transfer'
  | 'gavel'
  | 'percent'
  | 'document'
  | 'globe'
  | 'check'
  | 'arrow'
  | 'info'
  | 'chevron';

/** Small stroke icons drawn inline (no icon font, no network request). Decorative: hidden from screen readers. */
@Component({
  selector: 'app-icon',
  host: { 'aria-hidden': 'true' },
  styles: `
    :host { display: inline-flex; width: 1.25em; height: 1.25em; flex: none; }
    svg { width: 100%; height: 100%; }
  `,
  template: `
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"
         stroke-linecap="round" stroke-linejoin="round">
      @switch (name()) {
        @case ('scale') {
          <path d="M12 3v17" /><path d="M8 21h8" /><path d="M4 7h16" /><circle cx="12" cy="4.5" r="1.5" />
          <path d="M4 7 1.5 13.5h5Z" /><path d="M1.5 13.5a2.5 2.5 0 0 0 5 0" />
          <path d="M20 7l-2.5 6.5h5Z" /><path d="M17.5 13.5a2.5 2.5 0 0 0 5 0" />
        }
        @case ('trending') {
          <path d="m3 17 6-6 4 4 8-8" /><path d="M15 7h6v6" />
        }
        @case ('coins') {
          <ellipse cx="9" cy="7" rx="6" ry="3" />
          <path d="M3 7v4c0 1.7 2.7 3 6 3s6-1.3 6-3V7" />
          <path d="M3 11v4c0 1.7 2.7 3 6 3 1 0 2-.1 2.8-.4" />
          <ellipse cx="17" cy="15" rx="4.5" ry="2.2" />
          <path d="M12.5 15v3c0 1.2 2 2.2 4.5 2.2s4.5-1 4.5-2.2v-3" />
        }
        @case ('users') {
          <circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0" />
          <path d="M16 4.5a3.5 3.5 0 0 1 0 7" /><path d="M18 14.2a6.5 6.5 0 0 1 3.5 5.8" />
        }
        @case ('transfer') {
          <path d="M4 8h15" /><path d="m15 4 4 4-4 4" /><path d="M20 16H5" /><path d="m9 12-4 4 4 4" />
        }
        @case ('gavel') {
          <rect x="11" y="6" width="9" height="5" rx="1" transform="rotate(45 15.5 8.5)" />
          <path d="M13.7 10.3 4 20" /><path d="M13 21h8" />
        }
        @case ('percent') {
          <path d="M19 5 5 19" /><circle cx="6.5" cy="6.5" r="2.5" /><circle cx="17.5" cy="17.5" r="2.5" />
        }
        @case ('document') {
          <path d="M14 3H6.5A1.5 1.5 0 0 0 5 4.5v15A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5V8Z" />
          <path d="M14 3v5h5" /><path d="M9 13h6" /><path d="M9 17h6" />
        }
        @case ('globe') {
          <circle cx="12" cy="12" r="9" /><path d="M3 12h18" />
          <path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18" />
        }
        @case ('check') {
          <circle cx="12" cy="12" r="9" /><path d="m8.5 12 2.5 2.5 4.5-5" />
        }
        @case ('arrow') {
          <path d="M5 12h14" /><path d="m13 6 6 6-6 6" />
        }
        @case ('info') {
          <circle cx="12" cy="12" r="9" /><path d="M12 11v5" /><path d="M12 8h.01" />
        }
        @case ('chevron') {
          <path d="m9 6 6 6-6 6" />
        }
      }
    </svg>
  `,
})
export class Icon {
  readonly name = input.required<IconName>();
}
