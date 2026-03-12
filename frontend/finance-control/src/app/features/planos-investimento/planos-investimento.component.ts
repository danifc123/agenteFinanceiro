import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import {
  InvestimentoService,
  PlanoInvestimento,
  RecomendacaoInvestimentoResponse,
} from '../investimentos/investimento.service';
import { RouterModule } from '@angular/router';

@Component({
  selector: 'app-planos-investimento',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './planos-investimento.component.html',
  styleUrl: './planos-investimento.component.css',
})
export class PlanosInvestimentoComponent implements OnInit {
  private investimentoService = inject(InvestimentoService);

  planos = signal<PlanoInvestimento[]>([]);
  loading = signal(true);
  error = signal<string | null>(null);

  planoSelecionado = signal<PlanoInvestimento | null>(null);
  recomendacao = signal<RecomendacaoInvestimentoResponse | null>(null);
  carregandoRecomendacao = signal(false);
  modalAberto = signal(false);

  ngOnInit(): void {
    this.carregar();
  }

  carregar(): void {
    this.loading.set(true);
    this.error.set(null);
    this.investimentoService.listarPlanos().subscribe({
      next: (lista) => {
        this.planos.set(lista);
        this.loading.set(false);
      },
      error: () => {
        this.error.set('Erro ao carregar planos de investimento.');
        this.loading.set(false);
      },
    });
  }

  selecionarPlano(plano: PlanoInvestimento): void {
    this.planoSelecionado.set(plano);
    this.recomendacao.set(null);
    this.carregandoRecomendacao.set(true);
    this.modalAberto.set(true);

    this.investimentoService.obterRecomendacaoPlano(plano.id).subscribe({
      next: (rec) => {
        this.recomendacao.set(rec);
        this.carregandoRecomendacao.set(false);
      },
      error: () => {
        this.recomendacao.set(null);
        this.carregandoRecomendacao.set(false);
      },
    });
  }

  fecharModal(): void {
    this.modalAberto.set(false);
    this.planoSelecionado.set(null);
    this.recomendacao.set(null);
    this.carregandoRecomendacao.set(false);
  }

  formatarData(iso: string): string {
    const d = new Date(iso);
    return d.toLocaleDateString('pt-BR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    });
  }
}

