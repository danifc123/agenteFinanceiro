import { Component, inject, OnInit, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { CdkDragDrop, DragDropModule, moveItemInArray } from '@angular/cdk/drag-drop';
import { AuthService } from '../../core/services/auth.service';
import { DashboardService, ResumoMensal } from '../../core/services/dashboard.service';
import { IconComponent } from '../../shared/icon/icon.component';

const MESES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];
const MESES_LONGOS = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];

/** Largura/altura do desenho do gráfico de linha (viewBox) do cartão principal. */
const LINHA_L = 120;
const LINHA_A = 40;

/** Indicadores que o usuário pode exibir/ocultar e reordenar na home. */
export type IndicadorHome = 'fixos' | 'gasto' | 'receita' | 'variaveis';

export interface IndicadorConfig {
  chave: IndicadorHome;
  visivel: boolean;
}

const INDICADORES_PADRAO: IndicadorConfig[] = [
  { chave: 'gasto', visivel: true },
  { chave: 'receita', visivel: true },
  { chave: 'fixos', visivel: true },
  { chave: 'variaveis', visivel: true },
];
const STORAGE_KEY_INDICADORES = 'finance-control-home-indicadores-v2';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [CommonModule, RouterLink, DragDropModule, IconComponent],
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

  editandoIndicadores = signal(false);
  indicadores = signal<IndicadorConfig[]>(this.carregarIndicadores());

  /** Em modo normal, só os visíveis (e nessa ordem); em edição, todos, pra poder reativar/reordenar. */
  indicadoresParaExibir = computed(() =>
    this.editandoIndicadores() ? this.indicadores() : this.indicadores().filter((i) => i.visivel)
  );

  /** Gráfico de barras: só os últimos 6 meses cabem legíveis no celular. */
  ultimosSeis = computed(() => this.resumo().slice(-6));

  /** Pontos (x,y) da linha de tendência do cartão principal, escalados para o viewBox. */
  linhaTendencia = computed(() => {
    const valores = this.ultimosSeis().map((m) => m.economizado);
    if (valores.length < 2) return null;
    const min = Math.min(...valores);
    const max = Math.max(...valores);
    const faixa = max - min || 1;
    const pad = 4;
    const pontos = valores.map((v, i) => ({
      x: (i / (valores.length - 1)) * LINHA_L,
      y: pad + (1 - (v - min) / faixa) * (LINHA_A - pad * 2),
    }));
    return {
      pontos: pontos.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' '),
      ultimo: pontos[pontos.length - 1],
    };
  });

  saudacao(): string {
    const h = new Date().getHours();
    return h < 12 ? 'Bom dia' : h < 18 ? 'Boa tarde' : 'Boa noite';
  }

  inicial(): string {
    return (this.auth.usuario()?.nome ?? '?').trim().charAt(0).toUpperCase();
  }

  nomeMesLongo(mes: number): string {
    return MESES_LONGOS[mes - 1] ?? '';
  }

  /** Mês anterior ao atual na lista, para o texto de comparação do cartão principal. */
  mesAnterior(): ResumoMensal | null {
    const lista = this.resumo();
    return lista.length > 1 ? lista[lista.length - 2] : null;
  }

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

  /** Último mês com dados (a lista vem do mais antigo ao mais recente). */
  mesAtual(): ResumoMensal | null {
    const lista = this.resumo();
    return lista.length > 0 ? lista[lista.length - 1] : null;
  }

  /** Variação do mês atual em relação ao anterior, ou null se não houver histórico suficiente. */
  variacaoMesAtual(): number | null {
    const lista = this.resumo();
    return this.variacaoVsMesAnterior(lista, lista.length - 1);
  }

  toggleEdicaoIndicadores(): void {
    this.editandoIndicadores.set(!this.editandoIndicadores());
  }

  toggleIndicador(chave: IndicadorHome): void {
    const atual = this.indicadores().map((i) =>
      i.chave === chave ? { ...i, visivel: !i.visivel } : i
    );
    this.persistir(atual);
  }

  reordenarIndicadores(event: CdkDragDrop<IndicadorConfig[]>): void {
    const atual = [...this.indicadores()];
    moveItemInArray(atual, event.previousIndex, event.currentIndex);
    this.persistir(atual);
  }

  private persistir(lista: IndicadorConfig[]): void {
    this.indicadores.set(lista);
    localStorage.setItem(STORAGE_KEY_INDICADORES, JSON.stringify(lista));
  }

  private carregarIndicadores(): IndicadorConfig[] {
    if (typeof localStorage === 'undefined') return INDICADORES_PADRAO;
    const armazenado = localStorage.getItem(STORAGE_KEY_INDICADORES);
    if (!armazenado) return INDICADORES_PADRAO;
    try {
      const lista = JSON.parse(armazenado) as IndicadorConfig[];
      // Garante que indicadores novos (adicionados em versões futuras) apareçam mesmo
      // pra quem já tinha uma lista salva, e descarta chaves que não existem mais.
      const chavesSalvas = new Set(lista.map((i) => i.chave));
      const faltando = INDICADORES_PADRAO.filter((i) => !chavesSalvas.has(i.chave));
      const validos = lista.filter((i) => INDICADORES_PADRAO.some((p) => p.chave === i.chave));
      return [...validos, ...faltando];
    } catch {
      return INDICADORES_PADRAO;
    }
  }
}
