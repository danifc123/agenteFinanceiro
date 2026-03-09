import { Component, EventEmitter, Input, Output } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-confirm-dialog',
  standalone: true,
  imports: [CommonModule],
  styleUrls: ['./confirm-dialog.component.css'],
  template: `
    <div class="dialog-overlay" (click)="onCancel()">
      <div
        class="dialog"
        (click)="$event.stopPropagation()"
        role="dialog"
        aria-modal="true"
        [attr.aria-labelledby]="'confirm-dialog-title'"
      >
        <div class="dialog-header">
          <h2 id="confirm-dialog-title">{{ titulo }}</h2>
          <button
            type="button"
            class="modal-close"
            (click)="onCancel()"
            aria-label="Fechar"
          >
            ×
          </button>
        </div>
        <div class="dialog-body">
          <p class="dialog-message">
            {{ mensagem }}
          </p>
        </div>
        <div class="dialog-actions">
          <button
            type="button"
            class="btn-outline"
            (click)="onCancel()"
            [disabled]="loading"
          >
            {{ textoCancelar }}
          </button>
          <button
            type="button"
            class="btn-danger"
            (click)="onConfirm()"
            [disabled]="loading"
          >
            {{ loading ? textoConfirmando : textoConfirmar }}
          </button>
        </div>
      </div>
    </div>
  `,
})
export class ConfirmDialogComponent {
  @Input() titulo = 'Confirmar ação';
  @Input() mensagem = 'Tem certeza que deseja prosseguir?';
  @Input() textoCancelar = 'Cancelar';
  @Input() textoConfirmar = 'Excluir';
  @Input() textoConfirmando = 'Excluindo...';
  @Input() loading = false;

  @Output() confirmar = new EventEmitter<void>();
  @Output() cancelar = new EventEmitter<void>();

  onCancel(): void {
    if (this.loading) return;
    this.cancelar.emit();
  }

  onConfirm(): void {
    if (this.loading) return;
    this.confirmar.emit();
  }
}

