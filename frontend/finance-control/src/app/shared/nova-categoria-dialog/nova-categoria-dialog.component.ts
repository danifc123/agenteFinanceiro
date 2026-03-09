import { Component, EventEmitter, Input, Output, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

@Component({
  selector: 'app-nova-categoria-dialog',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  styleUrls: ['./nova-categoria-dialog.component.css'],
  template: `
    <div class="dialog-overlay" (click)="onCancel()">
      <div
        class="dialog dialog-categoria"
        (click)="$event.stopPropagation()"
        (keydown.escape)="onCancel()"
        role="dialog"
        [attr.aria-labelledby]="'dialog-cat-title'"
        aria-modal="true"
      >
        <div class="dialog-header">
          <h2 id="dialog-cat-title">{{ titulo }}</h2>
          <button
            type="button"
            class="modal-close"
            (click)="onCancel()"
            aria-label="Fechar"
          >
            ×
          </button>
        </div>
        <form [formGroup]="form" (ngSubmit)="onSubmit()" class="dialog-body">
          @if (mensagemErro) {
            <p class="form-error">{{ mensagemErro }}</p>
          }
          <div class="field">
            <label for="novaCategoriaNome">{{ label }}</label>
            <input
              id="novaCategoriaNome"
              type="text"
              formControlName="nome"
              [placeholder]="placeholder"
              maxlength="100"
              autocomplete="off"
              autofocus
            />
          </div>
          <div class="dialog-actions">
            <button
              type="button"
              class="btn-outline"
              (click)="onCancel()"
            >
              Cancelar
            </button>
            <button
              type="submit"
              class="btn-primary"
              [disabled]="form.invalid || salvando"
            >
              {{ salvando ? 'Salvando...' : 'Cadastrar' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  `,
})
export class NovaCategoriaDialogComponent {
  @Input() titulo = 'Nova categoria';
  @Input() label = 'Nome da categoria';
  @Input() placeholder = '';
  @Input() mensagemErro: string | null = null;
  @Input() salvando = false;

  @Output() salvar = new EventEmitter<string>();
  @Output() cancelar = new EventEmitter<void>();

  private fb = inject(FormBuilder);

  form = this.fb.nonNullable.group({
    nome: ['', [Validators.required, Validators.maxLength(100)]],
  });

  onCancel(): void {
    this.form.reset({ nome: '' });
    this.cancelar.emit();
  }

  onSubmit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const nome = this.form.controls.nome.value.trim();
    if (!nome) {
      this.form.controls.nome.setErrors({ required: true });
      this.form.markAllAsTouched();
      return;
    }
    this.salvar.emit(nome);
  }
}

