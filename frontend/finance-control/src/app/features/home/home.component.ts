import { Component, inject } from '@angular/core';
import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-home',
  standalone: true,
  template: `
    <div class="home">
      <h1>Olá, {{ auth.usuario()?.nome ?? 'Usuário' }}!</h1>
      <p>Use o menu abaixo para acessar Receitas e Despesas.</p>
    </div>
  `,
  styles: `
    .home {
      padding: 0.5rem 0;
    }
    .home h1 { margin: 0 0 0.5rem 0; font-size: 1.5rem; color: var(--fc-text); }
    .home p { margin: 0; color: var(--fc-text-muted); font-size: 0.95rem; }
  `,
})
export class HomeComponent {
  protected auth = inject(AuthService);
}
