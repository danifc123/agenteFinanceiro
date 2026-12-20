import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { apiConfig } from '../../core/config/api.config';
import { TipoLancamento } from '../despesas/despesa.service';

export type Origem = 'conta' | 'cartao';
export type Natureza = 'despesa' | 'receita';
export type Selo = 'estorno' | 'pagamento_fatura' | 'transferencia';

export interface ItemDaPrevia {
  categoriaId: string | null;
  data: string;
  descricao: string;
  marcado: boolean;
  natureza: Natureza;
  possivelRepetido: boolean;
  selo: Selo | null;
  tipo: TipoLancamento;
  valor: number;
}

export interface ItemConfirmado {
  categoriaId: string | null;
  data: string;
  descricao: string;
  natureza: Natureza;
  tipo: TipoLancamento;
  valor: number;
}

@Injectable({ providedIn: 'root' })
export class ImportacaoService {
  private http = inject(HttpClient);

  /** O PDF vai como corpo da requisição (não multipart); o servidor não o guarda. */
  ler(arquivo: Blob, origem: Origem): Observable<{ itens: ItemDaPrevia[] }> {
    return this.http.post<{ itens: ItemDaPrevia[] }>(`${apiConfig.apiUrl}/importacao/extrato`, arquivo, {
      params: { origem, consentimento: 'true' },
      headers: { 'Content-Type': 'application/pdf' },
    });
  }

  confirmar(itens: ItemConfirmado[]): Observable<{ despesas: number; receitas: number }> {
    return this.http.post<{ despesas: number; receitas: number }>(
      `${apiConfig.apiUrl}/importacao/confirmar`,
      { itens },
    );
  }
}
