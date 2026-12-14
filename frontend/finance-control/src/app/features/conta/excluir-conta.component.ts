import { Component, computed, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { AuthService } from '../../core/services/auth.service';
import { ContaService } from '../../core/services/conta.service';

const TIPO_USUARIO_ROOT = 1;
const STATUS_SENHA_INCORRETA = 400;
const STATUS_LIMITE_EXCEDIDO = 429;
const MENSAGEM_LIMITE = 'Muitas tentativas. Aguarde um minuto e tente de novo.';
const MENSAGEM_GENERICA = 'Não foi possível excluir a conta. Tente novamente.';

@Component({
  selector: 'app-excluir-conta',
  standalone: true,
  imports: [ReactiveFormsModule],
  templateUrl: './excluir-conta.component.html',
  styleUrl: './excluir-conta.component.css',
})
export class ExcluirContaComponent {
  private fb = inject(FormBuilder);
  private auth = inject(AuthService);
  private conta = inject(ContaService);

  readonly ehRoot = computed(() => this.auth.usuario()?.tipoUsuario === TIPO_USUARIO_ROOT);
  readonly excluindo = signal(false);
  readonly erro = signal('');

  readonly form = this.fb.nonNullable.group({
    senha: ['', [Validators.required]],
  });

  excluir(): void {
    const usuario = this.auth.usuario();
    if (!usuario || this.excluindo()) return;
    this.erro.set('');
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.excluindo.set(true);
    this.conta.excluir(usuario.id, this.form.controls.senha.getRawValue()).subscribe({
      next: () => this.auth.logout(),
      error: (erro: HttpErrorResponse) => {
        this.excluindo.set(false);
        this.erro.set(this.mensagemDoErro(erro));
      },
    });
  }

  private mensagemDoErro(erro: HttpErrorResponse): string {
    if (erro.status === STATUS_LIMITE_EXCEDIDO) return MENSAGEM_LIMITE;
    if (erro.status === STATUS_SENHA_INCORRETA && typeof erro.error?.message === 'string') {
      return erro.error.message;
    }
    return MENSAGEM_GENERICA;
  }
}
