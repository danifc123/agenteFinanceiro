import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { apiConfig } from '../../core/config/api.config';

/** Espelha TipoProvedorIA do backend (valores numéricos do contrato). */
export enum TipoProvedorIA {
  Anthropic = 0,
  Google = 1,
  OpenAI = 2,
  Generico = 3,
}

/** Configuração guardada: a chave nunca volta, só os 4 últimos caracteres. */
export interface ConfiguracaoIA {
  atualizadoEm: string;
  chaveFinal4: string;
  consentimentoEm: string;
  enderecoBase: string | null;
  modelo: string;
  provedor: TipoProvedorIA;
}

export interface ConfiguracaoIAForm {
  chaveApi: string;
  consentimento: boolean;
  enderecoBase: string | null;
  modelo: string;
  provedor: TipoProvedorIA;
}

export interface ResultadoTesteChave {
  mensagem: string;
  sucesso: boolean;
}

@Injectable({ providedIn: 'root' })
export class ProvedorIAService {
  private http = inject(HttpClient);
  private readonly url = `${apiConfig.apiUrl}/ia/provedor`;

  obter() {
    return this.http.get<ConfiguracaoIA>(this.url);
  }

  cadastrar(form: ConfiguracaoIAForm) {
    return this.http.post<ConfiguracaoIA>(this.url, form);
  }

  substituir(form: ConfiguracaoIAForm) {
    return this.http.put<ConfiguracaoIA>(this.url, form);
  }

  remover() {
    return this.http.delete<void>(this.url);
  }

  testar() {
    return this.http.post<ResultadoTesteChave>(`${this.url}/teste`, {});
  }
}
