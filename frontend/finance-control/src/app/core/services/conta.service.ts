import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { apiConfig } from '../config/api.config';

@Injectable({ providedIn: 'root' })
export class ContaService {
  private http = inject(HttpClient);

  /**
   * Exclui a conta do próprio usuário e todos os dados dela (irreversível).
   * A senha vai no corpo do DELETE, nunca na URL.
   */
  excluir(usuarioId: string, senha: string) {
    return this.http.delete<void>(`${apiConfig.apiUrl}/usuarios/${usuarioId}`, {
      body: { senha },
    });
  }
}
