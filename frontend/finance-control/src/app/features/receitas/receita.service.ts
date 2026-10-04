import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, forkJoin, map } from 'rxjs';
import { apiConfig } from '../../core/config/api.config';

/** Espelha TipoLancamento do backend (Fixo = 0, Variavel = 1). */
export enum TipoLancamento {
  Fixo = 0,
  Variavel = 1,
}

export interface Receita {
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

export interface ReceitaForm {
  valor: number;
  data: string;
  descricao: string;
  categoriaId?: string | null;
  tipo?: TipoLancamento | null;
}

export interface Categoria {
  id: string;
  nome: string;
  tipo: number;
  usuarioId: string | null;
}

@Injectable({ providedIn: 'root' })
export class ReceitaService {
  private http = inject(HttpClient);

  listar(dataInicio?: string, dataFim?: string) {
    const params: Record<string, string> = {};
    if (dataInicio) params['dataInicio'] = dataInicio;
    if (dataFim) params['dataFim'] = dataFim;
    return this.http.get<Receita[]>(`${apiConfig.apiUrl}/receitas`, { params });
  }

  obter(id: string) {
    return this.http.get<Receita>(`${apiConfig.apiUrl}/receitas/${id}`);
  }

  criar(payload: ReceitaForm) {
    return this.http.post<Receita>(`${apiConfig.apiUrl}/receitas`, {
      valor: payload.valor,
      data: payload.data,
      descricao: payload.descricao?.trim() ?? '',
      categoriaId: payload.categoriaId ?? null,
      tipo: payload.tipo ?? null,
    });
  }

  atualizar(id: string, payload: ReceitaForm) {
    return this.http.put<Receita>(`${apiConfig.apiUrl}/receitas/${id}`, {
      valor: payload.valor,
      data: payload.data,
      descricao: payload.descricao?.trim() ?? '',
      categoriaId: payload.categoriaId ?? null,
      tipo: payload.tipo ?? null,
    });
  }

  excluir(id: string) {
    return this.http.delete(`${apiConfig.apiUrl}/receitas/${id}`);
  }

  criarCategoriaReceita(nome: string) {
    return this.http.post<Categoria>(`${apiConfig.apiUrl}/categorias`, {
      nome: nome.trim(),
      tipo: 0,
    });
  }

  /** Categorias do tipo Receita (sistema + do usuário), sem duplicatas. */
  listarCategoriasReceita(): Observable<Categoria[]> {
    return forkJoin({
      sistema: this.http.get<Categoria[]>(`${apiConfig.apiUrl}/categorias/sistema`, { params: { tipo: '0' } }),
      minhas: this.http.get<Categoria[]>(`${apiConfig.apiUrl}/categorias/minhas`, { params: { tipo: '0' } }),
    }).pipe(
      map(({ sistema, minhas }) => {
        const byId = new Map<string, Categoria>();
        [...sistema, ...minhas].forEach((c) => byId.set(c.id, c));
        return Array.from(byId.values()).sort((a, b) => a.nome.localeCompare(b.nome));
      })
    );
  }
}
