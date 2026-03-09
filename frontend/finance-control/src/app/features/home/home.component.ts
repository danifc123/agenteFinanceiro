import { Component, inject } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-home',
  standalone: true,
  template: `
    <div class="home">
      <h1>Olá, {{ auth.usuario()?.nome ?? 'Usuário' }}!</h1>
      <p>Você está logado no FinanceControl.</p>
      <button type="button" class="btn-logout" (click)="logout()">Sair</button>
    </div>
  `,
  styles: `
    .home {
      padding: 2rem;
      text-align: center;
    }
    .home h1 { margin: 0 0 0.5rem 0; color: var(--fc-text); }
    .home p { margin: 0 0 1.5rem 0; color: var(--fc-text-muted); }
    .btn-logout {
      padding: 0.5rem 1rem;
      background: transparent;
      color: var(--fc-primary);
      border: 1px solid var(--fc-primary);
      border-radius: 8px;
      cursor: pointer;
      font-size: 0.95rem;
    }
    .btn-logout:hover { background: var(--fc-primary-soft); }
  `,
})
export class HomeComponent {
  protected auth = inject(AuthService);
  private router = inject(Router);

  logout(): void {
    this.auth.logout();
  }
}
