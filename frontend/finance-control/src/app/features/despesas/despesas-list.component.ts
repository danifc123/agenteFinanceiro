import { Component } from '@angular/core';

@Component({
  selector: 'app-despesas-list',
  standalone: true,
  template: `
    <div class="page">
      <h1>Despesas</h1>
      <p class="muted">Aqui você verá suas despesas. Em breve.</p>
    </div>
  `,
  styles: [
    `
      .page { padding: 0.5rem 0; }
      .page h1 { margin: 0 0 0.5rem 0; font-size: 1.5rem; color: var(--fc-text); }
      .muted { margin: 0; color: var(--fc-text-muted); font-size: 0.95rem; }
    `,
  ],
})
export class DespesasListComponent {}
