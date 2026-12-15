import { IconComponent } from '../../shared/icon/icon.component';
import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { apiConfig } from '../../core/config/api.config';
import { ThemeService } from '../../core/services/theme.service';

@Component({
  selector: 'app-esqueci-senha',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink, IconComponent],
  templateUrl: './esqueci-senha.component.html',
  styleUrl: './esqueci-senha.component.css',
})
export class EsqueciSenhaComponent {
  private fb = inject(FormBuilder);
  private http = inject(HttpClient);
  private theme = inject(ThemeService);

  loading = false;
  success = false;
  errorMessage = '';

  form = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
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
    const email = this.form.controls.email.getRawValue();
    this.loading = true;
    this.http
      .post<{ mensagem: string }>(`${apiConfig.apiUrl}/auth/esqueci-senha`, { email })
      .subscribe({
        next: () => {
          this.loading = false;
          this.success = true;
        },
        error: () => {
          this.loading = false;
          this.errorMessage = 'Erro ao processar. Tente novamente.';
        },
      });
  }
}
