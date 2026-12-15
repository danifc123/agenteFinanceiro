import { IconComponent } from '../../shared/icon/icon.component';
import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterLink } from '@angular/router';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { apiConfig } from '../../core/config/api.config';
import { ThemeService } from '../../core/services/theme.service';
import { AuthService, type LoginResponse } from '../../core/services/auth.service';

@Component({
  selector: 'app-registro',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink, IconComponent],
  templateUrl: './registro.component.html',
  styleUrl: './registro.component.css',
})
export class RegistroComponent {
  private fb = inject(FormBuilder);
  private http = inject(HttpClient);
  private auth = inject(AuthService);
  private theme = inject(ThemeService);
  private router = inject(Router);

  loading = false;
  errorMessage = '';

  form = this.fb.nonNullable.group({
    nome: ['', [Validators.required, Validators.minLength(2)]],
    email: ['', [Validators.required, Validators.email]],
    senha: [
      '',
      [
        Validators.required,
        Validators.minLength(8),
        Validators.pattern(/^(?=.*\p{L})(?=.*\d).*$/u),
      ],
    ],
  });

  get isDark() {
    return this.theme.isDark();
  }

  toggleTheme(): void {
    this.theme.toggleTheme();
  }

  onSubmit(): void {
    this.errorMessage = '';
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const body = this.form.getRawValue();
    this.loading = true;
    this.http
      .post<LoginResponse>(`${apiConfig.apiUrl}/auth/registro`, body)
      .subscribe({
        next: (res) => {
          this.loading = false;
          if (res?.token && res?.usuario) {
            this.auth.setSession(res.token, res.usuario);
            this.router.navigate(['/app']);
          }
        },
        error: (err) => {
          this.loading = false;
          this.errorMessage = err?.error?.message ?? 'Erro ao criar conta. Tente outro e-mail.';
        },
      });
  }
}
