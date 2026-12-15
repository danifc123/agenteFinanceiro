import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { apiConfig } from '../../core/config/api.config';

/** Espelha PapelChat do backend. */
export enum PapelChat {
  Usuario = 0,
  Assistente = 1,
}

export interface MensagemChat {
  conteudo: string;
  criadoEm: string;
  id: string;
  papel: PapelChat;
}

export interface PeriodoConsiderado {
  descricao: string;
  fim: string;
  inicio: string;
  truncado: boolean;
}

/**
 * Proposta de plano do assistente: só um dado para o usuário revisar. Tem o mesmo formato do corpo
 * de criação de plano, e nada é salvo até o usuário confirmar.
 */
export interface PropostaPlano {
  nome: string;
  objetivo: number;
  perfilRisco: number;
  prazoAnos: number;
  valorInicial: number;
  aporteMensal: number;
  /** Hipótese de rentabilidade em % ao ano, nunca garantia. */
  taxaAnual: number;
}

export interface RespostaChat {
  periodo: PeriodoConsiderado;
  /** Nula quando o assistente não propôs plano ou a proposta era inválida. */
  propostaPlano: PropostaPlano | null;
  resposta: string;
  /** false: os números não puderam ser confirmados e o servidor trocou a resposta. */
  verificada: boolean;
}

@Injectable({ providedIn: 'root' })
export class ChatService {
  private http = inject(HttpClient);
  private readonly url = `${apiConfig.apiUrl}/ia/chat`;

  perguntar(pergunta: string) {
    return this.http.post<RespostaChat>(this.url, { pergunta });
  }

  historico() {
    return this.http.get<MensagemChat[]>(`${this.url}/historico`);
  }

  apagarHistorico() {
    return this.http.delete<void>(`${this.url}/historico`);
  }
}
