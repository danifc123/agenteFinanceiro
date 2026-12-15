import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { apiConfig } from '../../core/config/api.config';

/** Meta guardada; `idadeAtual` é calculada pelo servidor a partir da data de nascimento. */
export interface MetaAposentadoria {
  atualizadoEm: string;
  dataNascimento: string;
  idadeAtual: number;
  idadeDesejada: number;
  rendaMensalDesejada: number;
}

/** Corpo de cadastro e atualização. `dataNascimento` no formato AAAA-MM-DD. */
export interface MetaAposentadoriaForm {
  dataNascimento: string;
  idadeDesejada: number;
  rendaMensalDesejada: number;
}

@Injectable({ providedIn: 'root' })
export class MetaAposentadoriaService {
  private http = inject(HttpClient);
  private readonly url = `${apiConfig.apiUrl}/meta-aposentadoria`;

  obter() {
    return this.http.get<MetaAposentadoria>(this.url);
  }

  cadastrar(form: MetaAposentadoriaForm) {
    return this.http.post<MetaAposentadoria>(this.url, form);
  }

  atualizar(form: MetaAposentadoriaForm) {
    return this.http.put<MetaAposentadoria>(this.url, form);
  }

  apagar() {
    return this.http.delete<void>(this.url);
  }
}
