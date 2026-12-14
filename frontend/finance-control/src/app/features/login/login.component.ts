import { IconComponent } from '../../shared/icon/icon.component';
import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ThemeService } from '../../core/services/theme.service';
import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink, IconComponent],
  templateUrl: './login.component.html',
  styleUrl: './login.component.css',
})
export class LoginComponent {
  private fb = inject(FormBuilder);
  private auth = inject(AuthService);
  private theme = inject(ThemeService);
  private router = inject(Router);
  private route = inject(ActivatedRoute);

  loading = false;
  errorMessage = this.route.snapshot.queryParamMap.get('motivo') === 'expirada'
    ? 'Sua sessão expirou. Faça login novamente.'
    : '';

  form = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    senha: ['', [Validators.required, Validators.minLength(4)]],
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
    const { email, senha } = this.form.getRawValue();
    this.loading = true;
    this.auth.login(email, senha).subscribe({
      next: (res) => {
        this.loading = false;
        if (res) {
          this.router.navigate(['/app']);
        } else {
          this.errorMessage = 'Email ou senha inválidos. Tente novamente.';
        }
      },
      error: () => {
        this.loading = false;
        this.errorMessage = 'Erro ao conectar. Verifique se a API está rodando.';
      },
    });
  }
}
