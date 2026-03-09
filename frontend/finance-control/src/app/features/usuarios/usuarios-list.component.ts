import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { apiConfig } from '../../core/config/api.config';

interface UsuarioItem {
  id: string;
  nome: string;
  email: string;
  tipoUsuario: number;
  dataCriacao: string;
}

@Component({
  selector: 'app-usuarios-list',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="page">
      <h1>Usuários do sistema</h1>
      @if (loading()) {
        <p class="muted">Carregando...</p>
      } @else if (error()) {
        <p class="error">{{ error() }}</p>
      } @else {
        <ul class="list">
          @for (u of usuarios(); track u.id) {
            <li class="item">
              <span class="nome">{{ u.nome }}</span>
              <span class="email">{{ u.email }}</span>
              <span class="tipo">{{ u.tipoUsuario === 1 ? 'Root' : 'Normal' }}</span>
            </li>
          }
        </ul>
        @if (usuarios().length === 0) {
          <p class="muted">Nenhum usuário cadastrado.</p>
        }
      }
    </div>
  `,
  styles: [
    `
      .page { padding: 0.5rem 0; }
      .page h1 { margin: 0 0 1rem 0; font-size: 1.5rem; color: var(--fc-text); }
      .muted { margin: 0; color: var(--fc-text-muted); font-size: 0.95rem; }
      .error { margin: 0; color: var(--fc-error); font-size: 0.95rem; }
      .list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.5rem; }
      .item {
        display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center;
        padding: 0.75rem; background: var(--fc-bg-card); border-radius: 10px;
        border: 1px solid var(--fc-border);
      }
      .nome { font-weight: 600; color: var(--fc-text); }
      .email { font-size: 0.9rem; color: var(--fc-text-muted); }
      .tipo { font-size: 0.75rem; padding: 0.2rem 0.5rem; background: var(--fc-primary-soft); color: var(--fc-primary); border-radius: 6px; }
    `,
  ],
})
export class UsuariosListComponent {
  private http = inject(HttpClient);
  usuarios = signal<UsuarioItem[]>([]);
  loading = signal(true);
  error = signal<string | null>(null);

  ngOnInit(): void {
    this.http.get<UsuarioItem[]>(`${apiConfig.apiUrl}/usuarios`).subscribe({
      next: (list) => {
        this.usuarios.set(list);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(err?.error?.message ?? 'Erro ao carregar usuários.');
        this.loading.set(false);
      },
    });
  }
}
