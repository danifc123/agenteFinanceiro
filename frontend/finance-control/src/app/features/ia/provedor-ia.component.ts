import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { ConfirmDialogComponent } from '../../shared/confirm-dialog/confirm-dialog.component';
import {
  ConfiguracaoIA,
  ProvedorIAService,
  TipoProvedorIA,
} from './provedor-ia.service';

const STATUS_NAO_ENCONTRADO = 404;
const STATUS_LIMITE_EXCEDIDO = 429;
const STATUS_IA_INDISPONIVEL = 503;

const MSG_IA_INDISPONIVEL = 'A IA está indisponível neste ambiente.';
const MSG_CARGA = 'Não foi possível carregar a configuração de IA.';
const MSG_SALVAR = 'Não foi possível salvar a configuração. Tente novamente.';
const MSG_TESTE = 'Não foi possível testar a chave. Tente novamente.';
const MSG_LIMITE_TESTES = 'Muitos testes seguidos. Aguarde um minuto e tente de novo.';
const MSG_REMOVER = 'Não foi possível remover a configuração. Tente novamente.';

export const PROVEDORES: { valor: TipoProvedorIA; nome: string }[] = [
  { valor: TipoProvedorIA.Anthropic, nome: 'Anthropic (Claude)' },
  { valor: TipoProvedorIA.Google, nome: 'Google (Gemini)' },
  { valor: TipoProvedorIA.OpenAI, nome: 'OpenAI' },
  { valor: TipoProvedorIA.Generico, nome: 'Genérico (compatível com OpenAI)' },
];

/** Texto do servidor (`message`) quando existe; senão o padrão. */
function mensagemDoServidor(erro: HttpErrorResponse, padrao: string): string {
  return typeof erro.error?.message === 'string' ? erro.error.message : padrao;
}

@Component({
  selector: 'app-provedor-ia',
  standalone: true,
  imports: [ReactiveFormsModule, ConfirmDialogComponent],
  templateUrl: './provedor-ia.component.html',
  styleUrl: './provedor-ia.component.css',
})
export class ProvedorIAComponent implements OnInit {
  private fb = inject(FormBuilder);
  private api = inject(ProvedorIAService);

  readonly provedores = PROVEDORES;
  readonly generico = String(TipoProvedorIA.Generico);

  readonly carregando = signal(true);
  readonly erroCarga = signal('');
  readonly indisponivel = signal('');
  readonly configuracao = signal<ConfiguracaoIA | null>(null);
  readonly editando = signal(false);
  readonly salvando = signal(false);
  readonly tentouEnviar = signal(false);
  readonly erroForm = signal('');
  readonly testando = signal(false);
  readonly resultadoTeste = signal<{ ok: boolean; mensagem: string } | null>(null);
  readonly confirmandoRemocao = signal(false);
  readonly removendo = signal(false);
  readonly erroRemocao = signal('');

  readonly mostraFormulario = computed(
    () =>
      !this.carregando() &&
      !this.erroCarga() &&
      !this.indisponivel() &&
      (this.configuracao() === null || this.editando())
  );

  readonly form = this.fb.nonNullable.group({
    provedor: [String(TipoProvedorIA.Anthropic)],
    modelo: [''],
    chaveApi: [''],
    enderecoBase: [''],
    consentimento: [false],
  });

  ngOnInit(): void {
    this.carregar();
  }

  carregar(): void {
    this.carregando.set(true);
    this.erroCarga.set('');
    this.indisponivel.set('');
    this.api.obter().subscribe({
      next: (config) => {
        this.configuracao.set(config);
        this.carregando.set(false);
      },
      error: (erro: HttpErrorResponse) => {
        this.carregando.set(false);
        if (erro.status === STATUS_NAO_ENCONTRADO) {
          this.configuracao.set(null);
        } else if (erro.status === STATUS_IA_INDISPONIVEL) {
          this.indisponivel.set(mensagemDoServidor(erro, MSG_IA_INDISPONIVEL));
        } else {
          this.erroCarga.set(MSG_CARGA);
        }
      },
    });
  }

  nomeDoProvedor(tipo: TipoProvedorIA): string {
    return this.provedores.find((p) => p.valor === tipo)?.nome ?? String(tipo);
  }

  ehGenerico(): boolean {
    return this.form.controls.provedor.value === this.generico;
  }

  /** Mensagens do formulário (a regra de endereço seguro é do servidor). */
  errosDoFormulario(): string[] {
    const v = this.form.getRawValue();
    const erros: string[] = [];
    if (!v.modelo.trim()) erros.push('Informe o modelo.');
    if (!v.chaveApi.trim()) erros.push('Informe a chave de API.');
    if (this.ehGenerico() && !v.enderecoBase.trim()) erros.push('Informe o endereço base do provedor.');
    if (!v.consentimento) erros.push('Confirme o consentimento para continuar.');
    return erros;
  }

  iniciarSubstituicao(): void {
    const atual = this.configuracao();
    if (!atual) return;
    this.form.reset({
      provedor: String(atual.provedor),
      modelo: atual.modelo,
      chaveApi: '',
      enderecoBase: atual.enderecoBase ?? '',
      consentimento: false,
    });
    this.tentouEnviar.set(false);
    this.erroForm.set('');
    this.editando.set(true);
  }

  cancelarSubstituicao(): void {
    this.editando.set(false);
    this.limparFormulario();
  }

  salvar(): void {
    if (this.salvando()) return;
    this.tentouEnviar.set(true);
    this.erroForm.set('');
    if (this.errosDoFormulario().length > 0) return;

    const v = this.form.getRawValue();
    const corpo = {
      provedor: Number(v.provedor) as TipoProvedorIA,
      modelo: v.modelo.trim(),
      chaveApi: v.chaveApi,
      enderecoBase: this.ehGenerico() ? v.enderecoBase.trim() : null,
      consentimento: v.consentimento,
    };
    const chamada =
      this.configuracao() === null ? this.api.cadastrar(corpo) : this.api.substituir(corpo);

    this.salvando.set(true);
    chamada.subscribe({
      next: (config) => {
        this.salvando.set(false);
        this.configuracao.set(config);
        this.editando.set(false);
        this.resultadoTeste.set(null);
        this.limparFormulario();
      },
      error: (erro: HttpErrorResponse) => {
        this.salvando.set(false);
        this.erroForm.set(mensagemDoServidor(erro, MSG_SALVAR));
      },
    });
  }

  testar(): void {
    if (this.testando()) return;
    this.testando.set(true);
    this.resultadoTeste.set(null);
    this.api.testar().subscribe({
      next: (r) => {
        this.testando.set(false);
        this.resultadoTeste.set({ ok: r.sucesso, mensagem: r.mensagem });
      },
      error: (erro: HttpErrorResponse) => {
        this.testando.set(false);
        const mensagem =
          erro.status === STATUS_LIMITE_EXCEDIDO
            ? MSG_LIMITE_TESTES
            : mensagemDoServidor(erro, MSG_TESTE);
        this.resultadoTeste.set({ ok: false, mensagem });
      },
    });
  }

  pedirRemocao(): void {
    this.erroRemocao.set('');
    this.confirmandoRemocao.set(true);
  }

  cancelarRemocao(): void {
    this.confirmandoRemocao.set(false);
  }

  confirmarRemocao(): void {
    if (this.removendo()) return;
    this.removendo.set(true);
    this.api.remover().subscribe({
      next: () => {
        this.removendo.set(false);
        this.confirmandoRemocao.set(false);
        this.configuracao.set(null);
        this.editando.set(false);
        this.resultadoTeste.set(null);
        this.limparFormulario();
      },
      error: (erro: HttpErrorResponse) => {
        this.removendo.set(false);
        this.confirmandoRemocao.set(false);
        this.erroRemocao.set(mensagemDoServidor(erro, MSG_REMOVER));
      },
    });
  }

  private limparFormulario(): void {
    this.form.reset();
    this.tentouEnviar.set(false);
    this.erroForm.set('');
  }
}
