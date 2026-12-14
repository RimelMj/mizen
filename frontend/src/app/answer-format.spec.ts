import { parseAnswer, parseInline } from './answer-format';

describe('parseInline', () => {
  it('splits text, bold and citations', () => {
    expect(parseInline('Oui **vraiment** [1][3].', 3)).toEqual([
      { kind: 'text', text: 'Oui ' },
      { kind: 'bold', text: 'vraiment' },
      { kind: 'text', text: ' ' },
      { kind: 'cite', number: 1 },
      { kind: 'cite', number: 3 },
      { kind: 'text', text: '.' },
    ]);
  });

  it('handles italic without confusing it with bold', () => {
    expect(parseInline('*note* et **gras**', 1)).toEqual([
      { kind: 'italic', text: 'note' },
      { kind: 'text', text: ' et ' },
      { kind: 'bold', text: 'gras' },
    ]);
  });

  it('keeps a citation to a missing source as plain text', () => {
    expect(parseInline('voir [9]', 3)).toEqual([
      { kind: 'text', text: 'voir ' },
      { kind: 'text', text: '[9]' },
    ]);
  });

  it('never produces HTML: tags stay plain text', () => {
    expect(parseInline('<img src=x onerror=alert(1)>', 2)).toEqual([
      { kind: 'text', text: '<img src=x onerror=alert(1)>' },
    ]);
  });
});

describe('parseAnswer', () => {
  it('recognises paragraphs and list items, skipping blank lines', () => {
    const blocks = parseAnswer('Intro [1]\n\n- un\n- deux [2]\n1. trois', 2);
    expect(blocks.map((b) => b.kind)).toEqual(['paragraph', 'item', 'item', 'item']);
    expect(blocks[2].inlines).toEqual([
      { kind: 'text', text: 'deux ' },
      { kind: 'cite', number: 2 },
    ]);
  });
});