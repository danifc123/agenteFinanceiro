import { DatePipe } from '@angular/common';
import { Component, ElementRef, OnDestroy, OnInit, inject, signal, viewChild } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ConfirmDialogComponent } from '../../shared/confirm-dialog/confirm-dialog.component';
import { IconComponent } from '../../shared/icon/icon.component';
import { MarkdownComponent } from '../../shared/markdown/markdown.component';
import { InvestimentoService } from '../investimentos/investimento.service';
import { ProvedorIAService } from '../ia/provedor-ia.service';
import { ChatService, FonteWeb, MensagemChat, PapelChat, PropostaPlano } from './chat.service';

/** Texto literal exigido pela spec ai-assistant-chat (Aviso de que a IA pode errar). */
export const AVISO_IA =
  'Este assistente usa inteligência artificial e pode errar. As respostas são informativas e ' +
  'não substituem a orientação de um profissional financeiro ou de investimentos habilitado. ' +
  'Confira os valores antes de decidir.';

export const TAMANHO_MAXIMO_PERGUNTA = 2000;
const STATUS_NAO_ENCONTRADO = 404;
const STATUS_IA_INDISPONIVEL = 503;
const MSG_IA_INDISPONIVEL = 'A IA está indisponível neste ambiente.';
const MSG_HISTORICO = 'Não foi possível carregar o histórico.';
const MSG_RESPOSTA = 'Não foi possível obter a resposta. Tente novamente.';
const MSG_APAGAR = 'Não foi possível apagar o histórico. Tente novamente.';
const MSG_SALVAR_PLANO = 'Não foi possível salvar o plano. Tente novamente.';
const ROTULOS_OBJETIVO: Record<number, string> = {
  0: 'Reserva de emergência',
  1: 'Médio prazo',
  2: 'Aposentadoria (longo prazo)',
};
const ROTULOS_PERFIL: Record<number, string> = { 0: 'Conservador', 1: 'Moderado', 2: 'Agressivo' };
const REAIS = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
const PERCENTUAL = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });
/** Depois disso o balão de carregamento avisa que a resposta está demorando. */
export const ESPERA_LONGA_MS = 8000;
/** O contador de caracteres só aparece a partir de 90% do limite. */
const FRACAO_CONTADOR = 0.9;
export const SUGESTOES = [
  'Como começo a investir sendo leigo?',
  'Quanto devo ter na reserva de emergência?',
  'Qual a diferença entre CDB, Tesouro e ações?',
  'Onde estou gastando mais?',
];
const MSG_TAMANHO = `A pergunta pode ter no máximo ${TAMANHO_MAXIMO_PERGUNTA} caracteres.`;

/** Fontes e quadro de sugestões da última pesquisa (só da resposta que acabou de chegar). */
interface PesquisaAtual {
  fontes: FonteWeb[];
  sugestoes: SafeHtml | null;
}

const ENDERECO_WEB = /^https?:\/\//i;

type EstadoIA = 'verificando' | 'pronto' | 'sem-provedor' | 'indisponivel';

@Component({
  selector: 'app-chat',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, DatePipe, ConfirmDialogComponent, IconComponent, MarkdownComponent],
  templateUrl: './chat.component.html',
  styleUrl: './chat.component.css',
})
export class ChatComponent implements OnInit, OnDestroy {
  private fb = inject(FormBuilder);
  private chat = inject(ChatService);
  private provedor = inject(ProvedorIAService);
  private investimentos = inject(InvestimentoService);
  private sanitizer = inject(DomSanitizer);
  private lista = viewChild<ElementRef<HTMLElement>>('lista');
  private caixa = viewChild<ElementRef<HTMLTextAreaElement>>('caixa');
  private temporizadorEspera: ReturnType<typeof setTimeout> | null = null;

  readonly aviso = AVISO_IA;
  readonly maximo = TAMANHO_MAXIMO_PERGUNTA;
  readonly sugestoes = SUGESTOES;
  readonly Papel = PapelChat;

  readonly estadoIA = signal<EstadoIA>('verificando');
  readonly mensagemIndisponivel = signal('');
  readonly carregando = signal(true);
  readonly erroHistorico = signal('');
  readonly mensagens = signal<MensagemChat[]>([]);
  readonly pendente = signal<string | null>(null);
  readonly demorando = signal(false);
  readonly pesquisar = signal(false);
  readonly pesquisando = signal(false);
  readonly pesquisaAtual = signal<PesquisaAtual | null>(null);
  readonly erroEnvio = signal('');
  readonly naoVerificada = signal(false);
  readonly confirmandoApagar = signal(false);
  readonly apagando = signal(false);
  readonly erroApagar = signal('');
  readonly proposta = signal<PropostaPlano | null>(null);
  readonly salvandoPlano = signal(false);
  readonly planoSalvo = signal(false);
  readonly erroSalvarPlano = signal('');

  readonly form = this.fb.nonNullable.group({ pergunta: [''] });

  ngOnInit(): void {
    this.verificarProvedor();
    this.carregarHistorico();
  }

  ngOnDestroy(): void {
    this.encerrarEspera();
  }

  get mostrarContador(): boolean {
    return this.form.controls.pergunta.value.length >= this.maximo * FRACAO_CONTADOR;
  }

  get podePerguntar(): boolean {
    return this.estadoIA() === 'pronto' || this.estadoIA() === 'verificando';
  }

  verificarProvedor(): void {
    this.provedor.obter().subscribe({
      next: () => this.estadoIA.set('pronto'),
      error: (erro: HttpErrorResponse) => {
        if (erro.status === STATUS_NAO_ENCONTRADO) {
          this.estadoIA.set('sem-provedor');
        } else if (erro.status === STATUS_IA_INDISPONIVEL) {
          this.mensagemIndisponivel.set(this.mensagemDe(erro, MSG_IA_INDISPONIVEL));
          this.estadoIA.set('indisponivel');
        } else {
          // Não sabemos: deixa tentar e o servidor responde com o motivo.
          this.estadoIA.set('pronto');
        }
      },
    });
  }

  carregarHistorico(): void {
    this.carregando.set(true);
    this.erroHistorico.set('');
    this.chat.historico().subscribe({
      next: (itens) => {
        this.mensagens.set(itens);
        this.carregando.set(false);
        this.rolarParaOFim();
      },
      error: () => {
        this.carregando.set(false);
        this.erroHistorico.set(MSG_HISTORICO);
      },
    });
  }

  aoTeclar(evento: KeyboardEvent): void {
    if (evento.key !== 'Enter' || evento.shiftKey || evento.isComposing) return;
    evento.preventDefault();
    this.enviar();
  }

  enviar(): void {
    if (this.pendente() !== null || !this.podePerguntar) return;
    const pergunta = this.form.controls.pergunta.getRawValue().trim();
    if (!pergunta) return;
    this.erroEnvio.set('');
    if (pergunta.length > this.maximo) {
      this.erroEnvio.set(MSG_TAMANHO);
      return;
    }
    const pesquisa = this.pesquisar();
    this.pesquisar.set(false);
    this.pesquisando.set(pesquisa);
    this.pendente.set(pergunta);
    // A caixa esvazia na hora: é o sinal de que a pergunta foi enviada.
    this.form.controls.pergunta.setValue('');
    this.ajustarAltura();
    this.iniciarEspera();
    this.rolarParaOFim();
    this.chat.perguntar(pergunta, pesquisa).subscribe({
      next: (r) => {
        const agora = new Date().toISOString();
        this.mensagens.update((itens) => [
          ...itens,
          { id: `local-p-${agora}`, papel: PapelChat.Usuario, conteudo: pergunta, criadoEm: agora },
          { id: `local-r-${agora}`, papel: PapelChat.Assistente, conteudo: r.resposta, criadoEm: agora },
        ]);
        this.naoVerificada.set(!r.verificada);
        this.definirProposta(r.propostaPlano ?? null);
        this.definirPesquisa(r.fontes ?? null, r.sugestoesBusca ?? null);
        this.encerrarEspera();
        this.pendente.set(null);
        this.rolarParaOFim();
      },
      error: (erro: HttpErrorResponse) => {
        this.encerrarEspera();
        this.pendente.set(null);
        // Devolve o texto para o usuário tentar de novo, sem apagar o que ele já digitou depois.
        if (this.form.controls.pergunta.getRawValue() === '') {
          this.form.controls.pergunta.setValue(pergunta);
          this.ajustarAltura();
        }
        this.erroEnvio.set(this.mensagemDe(erro, MSG_RESPOSTA));
      },
    });
  }

  alternarPesquisa(): void {
    if (!this.podePerguntar || this.pendente() !== null) return;
    this.pesquisar.update((ligada) => !ligada);
  }

  enviarSugestao(pergunta: string): void {
    if (this.pendente() !== null || !this.podePerguntar) return;
    this.form.controls.pergunta.setValue(pergunta);
    this.enviar();
  }

  /** A caixa cresce com o texto; o limite de altura (5 linhas) está no CSS. */
  ajustarAltura(): void {
    const el = this.caixa()?.nativeElement;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${el.scrollHeight}px`;
  }

  /** O selo vale só para a última resposta, que é a que acabou de ser verificada. */
  selo(indice: number): boolean {
    return this.naoVerificada() && indice === this.mensagens().length - 1;
  }

  /** Salvar é uma ação do usuário: só aqui o plano é criado, pelo endpoint de planos. */
  salvarPlano(): void {
    const proposta = this.proposta();
    if (proposta === null || this.salvandoPlano() || this.planoSalvo()) return;
    this.salvandoPlano.set(true);
    this.erroSalvarPlano.set('');
    this.investimentos.criarPlano(proposta).subscribe({
      next: () => {
        this.salvandoPlano.set(false);
        this.planoSalvo.set(true);
      },
      error: (erro: HttpErrorResponse) => {
        this.salvandoPlano.set(false);
        this.erroSalvarPlano.set(this.mensagemDe(erro, MSG_SALVAR_PLANO));
      },
    });
  }

  descartarProposta(): void {
    this.definirProposta(null);
  }

  rotuloObjetivo(valor: number): string {
    return ROTULOS_OBJETIVO[valor] ?? 'Objetivo';
  }

  rotuloPerfil(valor: number): string {
    return ROTULOS_PERFIL[valor] ?? 'Perfil';
  }

  reais(valor: number): string {
    return REAIS.format(valor);
  }

  percentual(valor: number): string {
    return PERCENTUAL.format(valor);
  }

  prazo(anos: number): string {
    return anos === 1 ? '1 ano' : `${anos} anos`;
  }

  pedirApagar(): void {
    this.erroApagar.set('');
    this.confirmandoApagar.set(true);
  }

  cancelarApagar(): void {
    this.confirmandoApagar.set(false);
  }

  confirmarApagar(): void {
    if (this.apagando()) return;
    this.apagando.set(true);
    this.chat.apagarHistorico().subscribe({
      next: () => {
        this.apagando.set(false);
        this.confirmandoApagar.set(false);
        this.mensagens.set([]);
        this.naoVerificada.set(false);
        this.definirProposta(null);
        this.pesquisaAtual.set(null);
      },
      error: () => {
        this.apagando.set(false);
        this.confirmandoApagar.set(false);
        this.erroApagar.set(MSG_APAGAR);
      },
    });
  }

  private definirPesquisa(fontes: FonteWeb[] | null, sugestoes: string | null): void {
    // Só endereços http/https viram link; o HTML do Google só entra em quadro isolado (sandbox).
    const seguras = (fontes ?? []).filter((f) => ENDERECO_WEB.test(f.url));
    const quadro = sugestoes ? this.sanitizer.bypassSecurityTrustHtml(sugestoes) : null;
    this.pesquisaAtual.set(seguras.length > 0 || quadro ? { fontes: seguras, sugestoes: quadro } : null);
  }

  private iniciarEspera(): void {
    if (this.temporizadorEspera !== null) clearTimeout(this.temporizadorEspera);
    this.temporizadorEspera = setTimeout(() => {
      this.demorando.set(true);
      this.rolarParaOFim();
    }, ESPERA_LONGA_MS);
  }

  private encerrarEspera(): void {
    if (this.temporizadorEspera !== null) clearTimeout(this.temporizadorEspera);
    this.temporizadorEspera = null;
    this.demorando.set(false);
    this.pesquisando.set(false);
  }

  private definirProposta(proposta: PropostaPlano | null): void {
    this.proposta.set(proposta);
    this.salvandoPlano.set(false);
    this.planoSalvo.set(false);
    this.erroSalvarPlano.set('');
  }

  private mensagemDe(erro: HttpErrorResponse, padrao: string): string {
    return typeof erro.error?.message === 'string' ? erro.error.message : padrao;
  }

  private rolarParaOFim(): void {
    setTimeout(() => {
      const el = this.lista()?.nativeElement;
      if (el) el.scrollTop = el.scrollHeight;
    });
  }
}
