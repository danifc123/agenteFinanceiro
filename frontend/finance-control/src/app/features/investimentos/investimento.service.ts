import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { apiConfig } from '../../core/config/api.config';

export enum PerfilRisco {
  Conservador = 0,
  Moderado = 1,
  Agressivo = 2,
}

export enum ObjetivoInvestimento {
  ReservaEmergencia = 0,
  MedioPrazo = 1,
  AposentadoriaLongoPrazo = 2,
}

export interface CarteiraClasseResponse {
  classeAtivo: string;
  percentual: number;
  descricaoClasse: string;
}

export interface RecomendacaoInvestimentoResponse {
  carteiraNome: string;
  carteiraDescricao: string;
  perfilRisco: PerfilRisco;
  objetivo: ObjetivoInvestimento;
  prazoSugeridoMinAnos: number;
  prazoSugeridoMaxAnos: number | null;
  alocacoes: CarteiraClasseResponse[];
  resumoTexto: string;
}

export interface RecomendacaoInvestimentoRequest {
  perfilRisco: PerfilRisco;
  objetivo: ObjetivoInvestimento;
  prazoAnos: number;
  valorInicial: number;
  aporteMensal: number;
}

export interface PlanoInvestimento {
  id: string;
  nome: string;
  valorInicial: number;
  aporteMensal: number;
  taxaAnual: number;
  prazoAnos: number;
  criadoEm: string;
  perfilRisco: PerfilRisco;
  objetivo: ObjetivoInvestimento;
}

export interface PlanoInvestimentoDetail extends PlanoInvestimento {}

export interface PlanoInvestimentoCreateRequest {
  nome: string;
  valorInicial: number;
  aporteMensal: number;
  taxaAnual: number;
  prazoAnos: number;
  perfilRisco: PerfilRisco;
  objetivo: ObjetivoInvestimento;
}

@Injectable({ providedIn: 'root' })
export class InvestimentoService {
  private http = inject(HttpClient);

  gerarRecomendacao(body: RecomendacaoInvestimentoRequest) {
    return this.http.post<RecomendacaoInvestimentoResponse>(
      `${apiConfig.apiUrl}/investimentos/recomendacao`,
      body
    );
  }

  listarPlanos() {
    return this.http.get<PlanoInvestimento[]>(
      `${apiConfig.apiUrl}/planos-investimento`
    );
  }

  criarPlano(body: PlanoInvestimentoCreateRequest) {
    return this.http.post<PlanoInvestimentoDetail>(
      `${apiConfig.apiUrl}/planos-investimento`,
      body
    );
  }

  obterPlano(id: string) {
    return this.http.get<PlanoInvestimentoDetail>(
      `${apiConfig.apiUrl}/planos-investimento/${id}`
    );
  }

  obterRecomendacaoPlano(id: string) {
    return this.http.get<RecomendacaoInvestimentoResponse>(
      `${apiConfig.apiUrl}/planos-investimento/${id}/recomendacao`
    );
  }
}

