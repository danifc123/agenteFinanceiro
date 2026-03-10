import { Component, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

interface ProjecaoMes {
  mesIndex: number;
  ano: number;
  mes: number;
  aporte: number;
  juros: number;
  saldo: number;
}

@Component({
  selector: 'app-investimentos',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './investimentos.component.html',
  styleUrls: ['./investimentos.component.css'],
})
export class InvestimentosComponent {
  private fb = inject(FormBuilder);

  form = this.fb.group({
    valorInicial: [0, [Validators.min(0)]],
    aporteMensal: [500, [Validators.required, Validators.min(0)]],
    taxaAnual: [8, [Validators.required, Validators.min(0)]],
    anos: [5, [Validators.required, Validators.min(1)]],
  });

  projecao = signal<ProjecaoMes[]>([]);
  erro = signal<string | null>(null);

  totalAportado = computed(() =>
    this.projecao().reduce((s, p) => s + p.aporte, 0)
  );
  totalJuros = computed(() =>
    this.projecao().reduce((s, p) => s + p.juros, 0)
  );
  saldoFinal = computed(() =>
    this.projecao().length
      ? this.projecao()[this.projecao().length - 1].saldo
      : 0
  );

  constructor() {
    this.simular();
  }

  private calcularProjecao(
    valorInicial: number,
    aporteMensal: number,
    taxaAnual: number,
    anos: number
  ): ProjecaoMes[] {
    const meses = anos * 12;
    const taxaMensal = taxaAnual / 100 / 12;
    const resultado: ProjecaoMes[] = [];

    let saldo = valorInicial;
    const agora = new Date();
    let ano = agora.getFullYear();
    let mes = agora.getMonth() + 1; // 1-12

    for (let i = 0; i < meses; i++) {
      const juros = saldo * taxaMensal;
      saldo += juros + aporteMensal;

      resultado.push({
        mesIndex: i,
        ano,
        mes,
        aporte: aporteMensal,
        juros,
        saldo,
      });

      mes++;
      if (mes > 12) {
        mes = 1;
        ano++;
      }
    }

    return resultado;
  }

  simular(): void {
    this.form.updateValueAndValidity();
    const raw = this.form.getRawValue();
    const valorInicial = this.parseNum(raw.valorInicial, 0);
    const aporteMensal = this.parseNum(raw.aporteMensal, 500);
    const taxaAnual = this.parseNum(raw.taxaAnual, 8);
    const anos = Math.max(1, this.parseNum(raw.anos, 5));

    if (aporteMensal <= 0 && valorInicial <= 0) {
      this.erro.set('Informe um valor inicial ou um aporte mensal maior que zero.');
      this.projecao.set([]);
      return;
    }
    this.erro.set(null);
    this.projecao.set(
      this.calcularProjecao(valorInicial, aporteMensal, taxaAnual, anos)
    );
  }

  private parseNum(val: unknown, fallback: number): number {
    if (val === null || val === undefined || val === '') return fallback;
    const n = Number(val);
    return isNaN(n) ? fallback : n;
  }

  nomeMes(mes: number): string {
    const MESES = [
      'Jan',
      'Fev',
      'Mar',
      'Abr',
      'Mai',
      'Jun',
      'Jul',
      'Ago',
      'Set',
      'Out',
      'Nov',
      'Dez',
    ];
    return MESES[mes - 1] ?? '';
  }

  formatarValor(v: number): string {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(v);
  }
}

