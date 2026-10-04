import { Injectable, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { tap, catchError, of } from 'rxjs';
import { apiConfig } from '../config/api.config';

export interface UsuarioResponse {
  id: string;
  nome: string;
  email: string;
  tipoUsuario: number;
  dataCriacao: string;
}

export interface LoginResponse {
  token: string;
  usuario: UsuarioResponse;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly tokenSignal = signal<string | null>(this.getStoredToken());
  private readonly userSignal = signal<UsuarioResponse | null>(this.getStoredUser());

  readonly token = this.tokenSignal.asReadonly();
  readonly usuario = this.userSignal.asReadonly();
  readonly isAuthenticated = computed(() => !!this.tokenSignal());

  constructor(
    private http: HttpClient,
    private router: Router
  ) {}

  private getStoredToken(): string | null {
    if (typeof localStorage === 'undefined') return null;
    return localStorage.getItem('finance-control-token');
  }

  private getStoredUser(): UsuarioResponse | null {
    if (typeof localStorage === 'undefined') return null;
    const raw = localStorage.getItem('finance-control-user');
    if (!raw) return null;
    try {
      return JSON.parse(raw) as UsuarioResponse;
    } catch {
      return null;
    }
  }

  login(email: string, senha: string) {
    return this.http
      .post<LoginResponse>(`${apiConfig.apiUrl}/auth/login`, { email, senha })
      .pipe(
        tap((res) => {
          this.tokenSignal.set(res.token);
          this.userSignal.set(res.usuario);
          localStorage.setItem('finance-control-token', res.token);
          localStorage.setItem('finance-control-user', JSON.stringify(res.usuario));
        }),
        catchError((err) => of(null))
      );
  }

  logout(motivo?: 'expirada'): void {
    this.tokenSignal.set(null);
    this.userSignal.set(null);
    localStorage.removeItem('finance-control-token');
    localStorage.removeItem('finance-control-user');
    this.router.navigate(['/login'], motivo ? { queryParams: { motivo } } : undefined);
  }

  getToken(): string | null {
    return this.tokenSignal();
  }

  setSession(token: string, usuario: UsuarioResponse): void {
    this.tokenSignal.set(token);
    this.userSignal.set(usuario);
    localStorage.setItem('finance-control-token', token);
    localStorage.setItem('finance-control-user', JSON.stringify(usuario));
  }
}
