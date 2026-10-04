import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { apiConfig } from '../config/api.config';

export interface ResumoMensal {
  ano: number;
  mes: number;
  totalReceitas: number;
  totalDespesas: number;
  totalDespesasFixas: number;
  totalDespesasVariaveis: number;
  economizado: number;
}

@Injectable({ providedIn: 'root' })
export class DashboardService {
  private http = inject(HttpClient);

  getResumoMensal(ultimosMeses = 12) {
    return this.http.get<ResumoMensal[]>(
      `${apiConfig.apiUrl}/dashboard/resumo-mensal`,
      { params: { ultimosMeses } }
    );
  }
}
