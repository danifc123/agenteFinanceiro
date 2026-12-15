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

/** Página consultada pela pesquisa na internet. */
export interface FonteWeb {
  titulo: string;
  url: string;
}

export interface RespostaChat {
  /** Nulo na pesquisa na internet: nenhum lançamento do usuário foi usado. */
  periodo: PeriodoConsiderado | null;
  /** Fontes da pesquisa; nulo quando a pergunta não foi uma pesquisa. */
  fontes: FonteWeb[] | null;
  pesquisaNaInternet: boolean;
  /** HTML das sugestões de busca do Google: só pode ir em quadro isolado (iframe com sandbox). */
  sugestoesBusca: string | null;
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

  perguntar(pergunta: string, pesquisarNaInternet = false) {
    const corpo = pesquisarNaInternet ? { pergunta, pesquisarNaInternet: true } : { pergunta };
    return this.http.post<RespostaChat>(this.url, corpo);
  }

  historico() {
    return this.http.get<MensagemChat[]>(`${this.url}/historico`);
  }

  apagarHistorico() {
    return this.http.delete<void>(`${this.url}/historico`);
  }
}
