/**
 * Turns the model's answer (light markdown with [n] citations) into a structure Angular can render
 * without innerHTML: no HTML injection is possible because we never insert raw HTML.
 *
 * Supported: paragraphs, "- " / "* " / "1. " list items, **bold**, *italic*, and citations like [1] or [1][3].
 */
export type Inline =
  | { kind: 'text'; text: string }
  | { kind: 'bold'; text: string }
  | { kind: 'italic'; text: string }
  | { kind: 'cite'; number: number };

export interface Block {
  kind: 'paragraph' | 'item';
  inlines: Inline[];
}

const INLINE = /\*\*(.+?)\*\*|\*(.+?)\*|\[(\d+)\]/g;

export function parseInline(line: string, sourceCount: number): Inline[] {
  const out: Inline[] = [];
  let last = 0;
  for (const match of line.matchAll(INLINE)) {
    const start = match.index ?? 0;
    if (start > last) out.push({ kind: 'text', text: line.slice(last, start) });
    if (match[1] !== undefined) {
      out.push({ kind: 'bold', text: match[1] });
    } else if (match[2] !== undefined) {
      out.push({ kind: 'italic', text: match[2] });
    } else {
      const number = Number(match[3]);
      // A [n] that does not match a real source stays plain text.
      out.push(number >= 1 && number <= sourceCount ? { kind: 'cite', number } : { kind: 'text', text: match[0] });
    }
    last = start + match[0].length;
  }
  if (last < line.length) out.push({ kind: 'text', text: line.slice(last) });
  return out;
}

export function parseAnswer(answer: string, sourceCount: number): Block[] {
  const blocks: Block[] = [];
  for (const raw of answer.split('\n')) {
    const line = raw.trim();
    if (!line) continue;
    const item = line.match(/^(?:[-*•]|\d+[.)])\s+(.*)$/);
    blocks.push(
      item
        ? { kind: 'item', inlines: parseInline(item[1], sourceCount) }
        : { kind: 'paragraph', inlines: parseInline(line, sourceCount) },
    );
  }
  return blocks;
}