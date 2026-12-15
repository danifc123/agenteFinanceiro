import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { ConfirmDialogComponent } from '../../shared/confirm-dialog/confirm-dialog.component';
import { MetaAposentadoria, MetaAposentadoriaService } from './meta-aposentadoria.service';
import { MetaEntrada, validarMeta } from './meta-aposentadoria.validacao';

const STATUS_NAO_ENCONTRADO = 404;

const MSG_CARGA = 'Não foi possível carregar a meta de aposentadoria.';
const MSG_SALVAR = 'Não foi possível salvar a meta. Tente novamente.';
const MSG_APAGAR = 'Não foi possível apagar a meta. Tente novamente.';

/** Texto do servidor (`message`) quando existe; senão o padrão. */
function mensagemDoServidor(erro: HttpErrorResponse, padrao: string): string {
  return typeof erro.error?.message === 'string' ? erro.error.message : padrao;
}

@Component({
  selector: 'app-meta-aposentadoria',
  standalone: true,
  imports: [ReactiveFormsModule, ConfirmDialogComponent],
  templateUrl: './meta-aposentadoria.component.html',
  styleUrl: './meta-aposentadoria.component.css',
})
export class MetaAposentadoriaComponent implements OnInit {
  private fb = inject(FormBuilder);
  private api = inject(MetaAposentadoriaService);

  readonly carregando = signal(true);
  readonly erroCarga = signal('');
  readonly meta = signal<MetaAposentadoria | null>(null);
  readonly editando = signal(false);
  readonly salvando = signal(false);
  readonly tentouEnviar = signal(false);
  readonly erroForm = signal('');
  readonly confirmandoExclusao = signal(false);
  readonly apagando = signal(false);
  readonly erroExclusao = signal('');

  readonly mostraFormulario = computed(
    () => !this.carregando() && !this.erroCarga() && (this.meta() === null || this.editando())
  );

  // Number inputs hand the form a number (or null when empty), so these two are not strings.
  readonly form = this.fb.group({
    dataNascimento: this.fb.nonNullable.control(''),
    idadeDesejada: this.fb.control<number | null>(null),
    rendaMensalDesejada: this.fb.control<number | null>(null),
  });

  ngOnInit(): void {
    this.carregar();
  }

  carregar(): void {
    this.carregando.set(true);
    this.erroCarga.set('');
    this.api.obter().subscribe({
      next: (meta) => {
        this.meta.set(meta);
        this.carregando.set(false);
      },
      error: (erro: HttpErrorResponse) => {
        this.carregando.set(false);
        if (erro.status === STATUS_NAO_ENCONTRADO) {
          this.meta.set(null);
        } else {
          this.erroCarga.set(MSG_CARGA);
        }
      },
    });
  }

  /** Same rules as the server, evaluated on the browser's current day. */
  errosDoFormulario(): string[] {
    return validarMeta(this.entrada(), new Date());
  }

  /** `AAAA-MM-DD` to `DD/MM/AAAA` without going through Date (no time zone shift). */
  formatarData(iso: string): string {
    const [ano, mes, dia] = iso.split('-');
    return `${dia}/${mes}/${ano}`;
  }

  formatarRenda(valor: number): string {
    return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
  }

  iniciarEdicao(): void {
    const atual = this.meta();
    if (!atual) return;
    this.form.reset({
      dataNascimento: atual.dataNascimento,
      idadeDesejada: atual.idadeDesejada,
      rendaMensalDesejada: atual.rendaMensalDesejada,
    });
    this.tentouEnviar.set(false);
    this.erroForm.set('');
    this.editando.set(true);
  }

  cancelarEdicao(): void {
    this.editando.set(false);
    this.limparFormulario();
  }

  salvar(): void {
    if (this.salvando()) return;
    this.tentouEnviar.set(true);
    this.erroForm.set('');
    if (this.errosDoFormulario().length > 0) return;

    const v = this.entrada();
    const corpo = {
      dataNascimento: v.dataNascimento.trim(),
      idadeDesejada: Number(v.idadeDesejada),
      rendaMensalDesejada: Number(v.rendaMensalDesejada),
    };
    const chamada = this.meta() === null ? this.api.cadastrar(corpo) : this.api.atualizar(corpo);

    this.salvando.set(true);
    chamada.subscribe({
      next: (meta) => {
        this.salvando.set(false);
        this.meta.set(meta);
        this.editando.set(false);
        this.limparFormulario();
      },
      error: (erro: HttpErrorResponse) => {
        this.salvando.set(false);
        this.erroForm.set(mensagemDoServidor(erro, MSG_SALVAR));
      },
    });
  }

  pedirExclusao(): void {
    this.erroExclusao.set('');
    this.confirmandoExclusao.set(true);
  }

  cancelarExclusao(): void {
    this.confirmandoExclusao.set(false);
  }

  confirmarExclusao(): void {
    if (this.apagando()) return;
    this.apagando.set(true);
    this.api.apagar().subscribe({
      next: () => {
        this.apagando.set(false);
        this.confirmandoExclusao.set(false);
        this.meta.set(null);
        this.editando.set(false);
        this.limparFormulario();
      },
      error: (erro: HttpErrorResponse) => {
        this.apagando.set(false);
        this.confirmandoExclusao.set(false);
        this.erroExclusao.set(mensagemDoServidor(erro, MSG_APAGAR));
      },
    });
  }

  private entrada(): MetaEntrada {
    const v = this.form.getRawValue();
    return {
      dataNascimento: v.dataNascimento,
      idadeDesejada: String(v.idadeDesejada ?? ''),
      rendaMensalDesejada: String(v.rendaMensalDesejada ?? ''),
    };
  }

  private limparFormulario(): void {
    this.form.reset();
    this.tentouEnviar.set(false);
    this.erroForm.set('');
  }
}
