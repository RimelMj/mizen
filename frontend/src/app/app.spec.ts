import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { App } from './app';
import { API_URL } from './config';

const source = (number: number, cited: boolean) => ({
  number,
  reference: `Loi n° 2016-71, Article ${number}`,
  doc_id: 'loi_2016_71_fr',
  article: number,
  section: null,
  language: 'fr' as const,
  score: 0.6,
  text: `Texte de l'article ${number}.`,
  cited,
});

describe('App', () => {
  let http: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  it('shows the answer with a citation button and the cited source first', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const root = fixture.nativeElement as HTMLElement;

    (root.querySelector('.chip') as HTMLButtonElement).click(); // an example question
    const request = http.expectOne(`${API_URL}/ask`);
    expect(request.request.body.question).toContain('cadres');
    request.flush({ answer: 'Une proportion de **30 %** [2].', sources: [source(1, false), source(2, true)] });
    await fixture.whenStable();

    expect(root.querySelector('.cite')?.textContent?.trim()).toBe('2');
    expect(root.querySelector('strong')?.textContent).toBe('30 %');
    const references = Array.from(root.querySelectorAll('.source .reference')).map((e) => e.textContent);
    expect(references).toEqual(['Loi n° 2016-71, Article 2', 'Loi n° 2016-71, Article 1']); // cited first
  });

  it('shows a clear message when the API is unreachable', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const root = fixture.nativeElement as HTMLElement;

    (root.querySelector('.chip') as HTMLButtonElement).click();
    http.expectOne(`${API_URL}/ask`).error(new ProgressEvent('error'), { status: 0 });
    await fixture.whenStable();

    expect(root.querySelector('.error')?.textContent).toContain("Impossible de joindre le serveur");
  });
});