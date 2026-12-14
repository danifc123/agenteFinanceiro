import { DatePipe } from '@angular/common';
import { Component, ElementRef, OnInit, inject, signal, viewChild } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ConfirmDialogComponent } from '../../shared/confirm-dialog/confirm-dialog.component';
import { ProvedorIAService } from '../ia/provedor-ia.service';
import { ChatService, MensagemChat, PapelChat } from './chat.service';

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
const MSG_TAMANHO = `A pergunta pode ter no máximo ${TAMANHO_MAXIMO_PERGUNTA} caracteres.`;

type EstadoIA = 'verificando' | 'pronto' | 'sem-provedor' | 'indisponivel';

@Component({
  selector: 'app-chat',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, DatePipe, ConfirmDialogComponent],
  templateUrl: './chat.component.html',
  styleUrl: './chat.component.css',
})
export class ChatComponent implements OnInit {
  private fb = inject(FormBuilder);
  private chat = inject(ChatService);
  private provedor = inject(ProvedorIAService);
  private lista = viewChild<ElementRef<HTMLElement>>('lista');

  readonly aviso = AVISO_IA;
  readonly maximo = TAMANHO_MAXIMO_PERGUNTA;
  readonly Papel = PapelChat;

  readonly estadoIA = signal<EstadoIA>('verificando');
  readonly mensagemIndisponivel = signal('');
  readonly carregando = signal(true);
  readonly erroHistorico = signal('');
  readonly mensagens = signal<MensagemChat[]>([]);
  readonly pendente = signal<string | null>(null);
  readonly erroEnvio = signal('');
  readonly naoVerificada = signal(false);
  readonly confirmandoApagar = signal(false);
  readonly apagando = signal(false);
  readonly erroApagar = signal('');

  readonly form = this.fb.nonNullable.group({ pergunta: [''] });

  ngOnInit(): void {
    this.verificarProvedor();
    this.carregarHistorico();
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
    if (evento.key !== 'Enter' || evento.shiftKey) return;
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
    this.pendente.set(pergunta);
    this.rolarParaOFim();
    this.chat.perguntar(pergunta).subscribe({
      next: (r) => {
        const agora = new Date().toISOString();
        this.mensagens.update((itens) => [
          ...itens,
          { id: `local-p-${agora}`, papel: PapelChat.Usuario, conteudo: pergunta, criadoEm: agora },
          { id: `local-r-${agora}`, papel: PapelChat.Assistente, conteudo: r.resposta, criadoEm: agora },
        ]);
        this.naoVerificada.set(!r.verificada);
        this.pendente.set(null);
        this.form.controls.pergunta.setValue('');
        this.rolarParaOFim();
      },
      error: (erro: HttpErrorResponse) => {
        this.pendente.set(null);
        this.erroEnvio.set(this.mensagemDe(erro, MSG_RESPOSTA));
      },
    });
  }

  /** O selo vale só para a última resposta, que é a que acabou de ser verificada. */
  selo(indice: number): boolean {
    return this.naoVerificada() && indice === this.mensagens().length - 1;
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
      },
      error: () => {
        this.apagando.set(false);
        this.confirmandoApagar.set(false);
        this.erroApagar.set(MSG_APAGAR);
      },
    });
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
