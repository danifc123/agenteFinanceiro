import { Component, inject, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/services/auth.service';
import { DashboardService, ResumoMensal } from '../../core/services/dashboard.service';

const MESES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './home.component.html',
  styleUrls: ['./home.component.css'],
})
export class HomeComponent implements OnInit {
  protected auth = inject(AuthService);
  private dashboard = inject(DashboardService);

  resumo = signal<ResumoMensal[]>([]);
  loading = signal(true);
  error = signal<string | null>(null);
  hover = signal<ResumoMensal | null>(null);

  ngOnInit(): void {
    this.dashboard.getResumoMensal(12).subscribe({
      next: (lista) => {
        this.resumo.set(lista);
        this.loading.set(false);
      },
      error: () => {
        this.error.set('Não foi possível carregar o resumo.');
        this.loading.set(false);
      },
    });
  }

  nomeMes(mes: number): string {
    return MESES[mes - 1] ?? '';
  }

  /** Valor máximo de economizado (em módulo) para escalar as barras. */
  maxAbsEconomizado(lista: ResumoMensal[]): number {
    if (lista.length === 0) return 1;
    const max = Math.max(...lista.map((x) => Math.abs(x.economizado)));
    return max > 0 ? max : 1;
  }

  alturaBarra(economizado: number, max: number): number {
    if (max <= 0) return 0;
    return Math.min(100, (Math.abs(economizado) / max) * 100);
  }

  isRoot(): boolean {
    return this.auth.usuario()?.tipoUsuario === 1;
  }

  /** Variação do economizado em relação ao mês anterior (lista ordenada do mais antigo ao mais recente). */
  variacaoVsMesAnterior(lista: ResumoMensal[], index: number): number | null {
    if (index <= 0 || index >= lista.length) return null;
    return lista[index].economizado - lista[index - 1].economizado;
  }

  setHover(item: ResumoMensal | null): void {
    this.hover.set(item);
  }
}
