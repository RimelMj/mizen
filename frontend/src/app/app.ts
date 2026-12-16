import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';

import { AskService } from './ask.service';
import { Block, parseAnswer } from './answer-format';
import { HeroArt } from './hero-art';
import { Icon, IconName } from './icon';
import { Source } from './models';

interface Example {
  label: string;
  question: string;
  icon: IconName;
}

interface Feature {
  icon: IconName;
  title: string;
  text: string;
}

@Component({
  selector: 'app-root',
  imports: [FormsModule, NgTemplateOutlet, Icon, HeroArt],
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App {
  private readonly asker = inject(AskService);

  protected readonly examples: Example[] = [
    {
      label: 'Cadres étrangers',
      question: 'Quelle proportion de cadres étrangers une entreprise peut-elle recruter ?',
      icon: 'users',
    },
    {
      label: 'Transfert de capitaux',
      question: "Un investisseur étranger peut-il transférer ses capitaux à l'étranger ?",
      icon: 'transfer',
    },
    { label: 'التحكيم', question: 'هل يمكن اللجوء إلى التحكيم عند وجود نزاع مع الدولة؟', icon: 'gavel' },
    { label: 'الحوافز الجبائية', question: 'ما هي الحوافز الجبائية للمؤسسات المصدرة كليا؟', icon: 'percent' },
  ];

  protected readonly features: Feature[] = [
    {
      icon: 'document',
      title: 'Textes officiels',
      text: "Loi de l'investissement 2016-71, loi 2017-8 sur les avantages fiscaux et décret 2017-390.",
    },
    { icon: 'globe', title: 'Français et arabe', text: 'Posez votre question dans la langue de votre choix.' },
    { icon: 'check', title: 'Réponses sourcées', text: "Chaque affirmation renvoie à l'article de loi exact." },
  ];

  protected readonly question = signal('');
  protected readonly loading = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly asked = signal<string | null>(null);
  protected readonly answer = signal<Block[] | null>(null);
  protected readonly noAnswer = signal(false);
  protected readonly sources = signal<Source[]>([]);
  protected readonly highlighted = signal<number | null>(null);

  protected readonly cited = computed(() => this.sources().filter((s) => s.cited));
  protected readonly others = computed(() => this.sources().filter((s) => !s.cited));
  protected readonly canAsk = computed(() => this.question().trim().length >= 3 && !this.loading());

  protected ask(text?: string): void {
    if (text !== undefined) this.question.set(text);
    const question = this.question().trim();
    if (question.length < 3 || this.loading()) return;

    this.loading.set(true);
    this.error.set(null);
    this.highlighted.set(null);
    this.asked.set(question);

    this.asker.ask({ question }).subscribe({
      next: (response) => {
        this.sources.set(response.sources);
        this.noAnswer.set(response.answer === null);
        this.answer.set(response.answer ? parseAnswer(response.answer, response.sources.length) : null);
        this.loading.set(false);
      },
      error: (error: HttpErrorResponse) => {
        this.answer.set(null);
        this.sources.set([]);
        this.error.set(this.describe(error));
        this.loading.set(false);
      },
    });
  }

  /** Clicking a citation [n] scrolls to its source and highlights it for two seconds. */
  protected goToSource(number: number): void {
    this.highlighted.set(number);
    document.getElementById(`source-${number}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    setTimeout(() => this.highlighted() === number && this.highlighted.set(null), 2000);
  }

  protected onEnter(event: Event): void {
    const key = event as KeyboardEvent;
    if (key.shiftKey) return; // Shift+Enter = new line
    key.preventDefault();
    this.ask();
  }

  protected languageName(source: Source): string {
    return source.language === 'ar' ? 'العربية' : 'Français';
  }

  private describe(error: HttpErrorResponse): string {
    if (error.status === 0) {
      return "Impossible de joindre le serveur. Vérifiez que l'API tourne sur " + 'http://localhost:8000 (uvicorn).';
    }
    if (error.status === 422) return 'Question invalide : entre 3 et 500 caractères.';
    if (error.status === 502) {
      return `Le serveur a échoué (${error.error?.detail ?? 'erreur inconnue'}). Vérifiez Qdrant et la clé du modèle.`;
    }
    return `Erreur ${error.status}.`;
  }
}