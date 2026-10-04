import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, forkJoin, map } from 'rxjs';
import { apiConfig } from '../../core/config/api.config';

/** Espelha TipoLancamento do backend (Fixo = 0, Variavel = 1). */
export enum TipoLancamento {
  Fixo = 0,
  Variavel = 1,
}

export interface Despesa {
  id: string;
  usuarioId: string;
  valor: number;
  data: string;
  descricao: string;
  categoriaId: string | null;
  categoriaNome: string | null;
  tipo: TipoLancamento | null;
  dataCriacao: string;
}

export interface DespesaForm {
  valor: number;
  data: string;
  descricao: string;
  categoriaId?: string | null;
  tipo?: TipoLancamento | null;
}

export interface CategoriaDespesa {
  id: string;
  nome: string;
  tipo: number;
  usuarioId: string | null;
}

@Injectable({ providedIn: 'root' })
export class DespesaService {
  private http = inject(HttpClient);

  listar(dataInicio?: string, dataFim?: string) {
    const params: Record<string, string> = {};
    if (dataInicio) params['dataInicio'] = dataInicio;
    if (dataFim) params['dataFim'] = dataFim;
    return this.http.get<Despesa[]>(`${apiConfig.apiUrl}/despesas`, { params });
  }

  obter(id: string) {
    return this.http.get<Despesa>(`${apiConfig.apiUrl}/despesas/${id}`);
  }

  criar(payload: DespesaForm) {
    return this.http.post<Despesa>(`${apiConfig.apiUrl}/despesas`, {
      valor: payload.valor,
      data: payload.data,
      descricao: payload.descricao?.trim() ?? '',
      categoriaId: payload.categoriaId ?? null,
      tipo: payload.tipo ?? null,
    });
  }

  atualizar(id: string, payload: DespesaForm) {
    return this.http.put<Despesa>(`${apiConfig.apiUrl}/despesas/${id}`, {
      valor: payload.valor,
      data: payload.data,
      descricao: payload.descricao?.trim() ?? '',
      categoriaId: payload.categoriaId ?? null,
      tipo: payload.tipo ?? null,
    });
  }

  excluir(id: string) {
    return this.http.delete(`${apiConfig.apiUrl}/despesas/${id}`);
  }

  criarCategoriaDespesa(nome: string) {
    return this.http.post<CategoriaDespesa>(`${apiConfig.apiUrl}/categorias`, {
      nome: nome.trim(),
      tipo: 1, // TipoCategoria.Despesa
    });
  }

  /** Categorias do tipo Despesa (sistema + do usuário), sem duplicatas. */
  listarCategoriasDespesa(): Observable<CategoriaDespesa[]> {
    return forkJoin({
      sistema: this.http.get<CategoriaDespesa[]>(`${apiConfig.apiUrl}/categorias/sistema`, { params: { tipo: '1' } }),
      minhas: this.http.get<CategoriaDespesa[]>(`${apiConfig.apiUrl}/categorias/minhas`, { params: { tipo: '1' } }),
    }).pipe(
      map(({ sistema, minhas }) => {
        const byId = new Map<string, CategoriaDespesa>();
        [...sistema, ...minhas].forEach((c) => byId.set(c.id, c));
        return Array.from(byId.values()).sort((a, b) => a.nome.localeCompare(b.nome));
      })
    );
  }
}


