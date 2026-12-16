import { dataLocal } from '../../shared/data-local/data-local';
import { MascaraValorDirective } from '../../shared/mascara-valor/mascara-valor.directive';
import { IconComponent } from '../../shared/icon/icon.component';
import { Component, inject, OnInit, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ReceitaService, Receita, ReceitaForm, Categoria, TipoLancamento } from './receita.service';
import { NovaCategoriaDialogComponent } from '../../shared/nova-categoria-dialog/nova-categoria-dialog.component';
import { ConfirmDialogComponent } from '../../shared/confirm-dialog/confirm-dialog.component';

type FiltroPeriodo = 'este-mes' | 'mes-passado' | 'ultimos-3' | 'todos';
type FiltroTipo = 'todas' | 'fixas' | 'variaveis';

@Component({
  selector: 'app-receitas-list',
  standalone: true,
  imports: [IconComponent, CommonModule, ReactiveFormsModule, MascaraValorDirective, NovaCategoriaDialogComponent, ConfirmDialogComponent],
  templateUrl: './receitas-list.component.html',
  styleUrl: './receitas-list.component.css',
})
export class ReceitasListComponent implements OnInit {
  private receitaService = inject(ReceitaService);
  private fb = inject(FormBuilder);

  receitas = signal<Receita[]>([]);
  categorias = signal<Categoria[]>([]);
  loading = signal(true);
  error = signal<string | null>(null);
  modalAberto = signal(false);
  editandoId = signal<string | null>(null);
  salvando = signal(false);
  formError = signal<string | null>(null);
  excluindoId = signal<string | null>(null);

  filtroPeriodo = signal<FiltroPeriodo>('este-mes');
  filtroTipo = signal<FiltroTipo>('todas');

  form = this.fb.group({
    valor: ['', [Validators.required]],
    data: ['', Validators.required],
    descricao: ['', [Validators.required, Validators.maxLength(500)]],
    categoriaId: [null as string | null],
    tipo: ['variavel' as 'fixo' | 'variavel'],
  });

  /** Dialog de nova categoria */
  mostrandoNovaCategoria = signal(false);
  salvandoCategoria = signal(false);
  categoriaError = signal<string | null>(null);

  /** Dialog de confirmação de exclusão */
  confirmandoExclusao = signal(false);
  receitaParaExcluir = signal<Receita | null>(null);

  totalReceitas = computed(() =>
    this.receitas().reduce((s, r) => s + r.valor, 0)
  );

  totalFixas = computed(() =>
    this.receitas().filter((r) => this.ehFixa(r)).reduce((s, r) => s + r.valor, 0)
  );

  totalVariaveis = computed(() =>
    this.receitas().filter((r) => !this.ehFixa(r)).reduce((s, r) => s + r.valor, 0)
  );

  receitasFiltradas = computed(() => {
    const filtro = this.filtroTipo();
    if (filtro === 'todas') return this.receitas();
    return this.receitas().filter((r) => (filtro === 'fixas' ? this.ehFixa(r) : !this.ehFixa(r)));
  });

  /** Lançamento sem classificação (tipo nulo) é tratado como variável, igual ao backend. */
  ehFixa(r: Receita): boolean {
    return r.tipo === TipoLancamento.Fixo;
  }

  private static getDataInicioFim(filtro: FiltroPeriodo): { dataInicio?: string; dataFim?: string } {
    const now = new Date();
    let dataInicio: Date;
    let dataFim: Date;
    switch (filtro) {
      case 'este-mes':
        dataInicio = new Date(now.getFullYear(), now.getMonth(), 1);
        dataFim = new Date(now.getFullYear(), now.getMonth() + 1, 0);
        break;
      case 'mes-passado':
        dataInicio = new Date(now.getFullYear(), now.getMonth() - 1, 1);
        dataFim = new Date(now.getFullYear(), now.getMonth(), 0);
        break;
      case 'ultimos-3':
        dataFim = new Date(now.getFullYear(), now.getMonth() + 1, 0);
        dataInicio = new Date(now.getFullYear(), now.getMonth() - 2, 1);
        break;
      default:
        return {};
    }
    return {
      dataInicio: dataInicio.toISOString().slice(0, 10),
      dataFim: dataFim.toISOString().slice(0, 10),
    };
  }

  ngOnInit(): void {
    this.receitaService.listarCategoriasReceita().subscribe({
      next: (cats) => this.categorias.set(cats),
      error: () => {},
    });
    this.carregar();
  }

  carregar(): void {
    this.loading.set(true);
    this.error.set(null);
    const { dataInicio, dataFim } = ReceitasListComponent.getDataInicioFim(this.filtroPeriodo());
    this.receitaService.listar(dataInicio, dataFim).subscribe({
      next: (lista) => {
        this.receitas.set(lista);
        this.loading.set(false);
      },
      error: () => {
        this.error.set('Erro ao carregar receitas.');
        this.loading.set(false);
      },
    });
  }

  alterarFiltro(filtro: FiltroPeriodo): void {
    this.filtroPeriodo.set(filtro);
    this.carregar();
  }

  alterarFiltroTipo(filtro: FiltroTipo): void {
    this.filtroTipo.set(filtro);
  }

  abrirNova(): void {
    this.editandoId.set(null);
    this.mostrandoNovaCategoria.set(false);
    const hoje = dataLocal(new Date());
    this.form.reset({
      valor: '',
      data: hoje,
      descricao: '',
      categoriaId: null,
      tipo: 'variavel',
    });
    this.formError.set(null);
    this.modalAberto.set(true);
  }

  abrirEditar(r: Receita): void {
    this.editandoId.set(r.id);
    this.mostrandoNovaCategoria.set(false);
    this.form.patchValue({
      valor: this.formatarValorParaInput(r.valor),
      data: r.data.slice(0, 10),
      descricao: r.descricao,
      categoriaId: r.categoriaId ?? null,
      tipo: this.ehFixa(r) ? 'fixo' : 'variavel',
    });
    this.formError.set(null);
    this.modalAberto.set(true);
  }

  /** Converte valor numérico para string no formato brasileiro (ex: 1234.56 -> "1.234,56") */
  formatarValorParaInput(v: number): string {
    if (v == null || isNaN(v)) return '';
    return new Intl.NumberFormat('pt-BR', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(v);
  }

  /** Converte string do input (ex: "1.234,56" ou "1234,56") para número */
  private parseValor(s: string): number {
    if (!s || typeof s !== 'string') return 0;
    const cleaned = s.trim().replace(/\./g, '').replace(',', '.');
    const n = parseFloat(cleaned);
    return isNaN(n) ? 0 : n;
  }

  abrirNovaCategoria(): void {
    this.mostrandoNovaCategoria.set(true);
    this.categoriaError.set(null);
  }

  cancelarNovaCategoria(): void {
    this.mostrandoNovaCategoria.set(false);
    this.categoriaError.set(null);
  }

  salvarNovaCategoria(nome: string): void {
    if (!nome) return;
    this.salvandoCategoria.set(true);
    this.receitaService.criarCategoriaReceita(nome).subscribe({
      next: (cat) => {
        this.categorias.update((list) => [...list, cat].sort((a, b) => a.nome.localeCompare(b.nome)));
        this.form.patchValue({ categoriaId: cat.id });
        this.mostrandoNovaCategoria.set(false);
        this.salvandoCategoria.set(false);
      },
      error: (err) => {
        this.categoriaError.set(err?.error?.message ?? 'Erro ao criar categoria.');
        this.salvandoCategoria.set(false);
      },
    });
  }

  fecharModal(): void {
    this.modalAberto.set(false);
    this.editandoId.set(null);
    this.formError.set(null);
  }

  salvar(): void {
    const raw = this.form.getRawValue();
    const valorNum = this.parseValor(String(raw.valor ?? ''));
    if (valorNum < 0.01) {
      this.form.controls.valor.setErrors({ min: true });
      this.form.markAllAsTouched();
      return;
    }
    if (this.form.controls.data.invalid || this.form.controls.descricao.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const id = this.editandoId();
    const payload: ReceitaForm = {
      valor: valorNum,
      data: String(raw.data ?? ''),
      descricao: String(raw.descricao ?? '').trim(),
      categoriaId: raw.categoriaId ?? null,
      tipo: raw.tipo === 'fixo' ? TipoLancamento.Fixo : TipoLancamento.Variavel,
    };
    this.salvando.set(true);
    this.formError.set(null);
    const req = id
      ? this.receitaService.atualizar(id, payload)
      : this.receitaService.criar(payload);
    req.subscribe({
      next: () => {
        this.salvando.set(false);
        this.fecharModal();
        this.carregar();
      },
      error: (err) => {
        this.formError.set(err?.error?.message ?? 'Erro ao salvar.');
        this.salvando.set(false);
      },
    });
  }

  confirmarExcluir(r: Receita): void {
    this.receitaParaExcluir.set(r);
    this.confirmandoExclusao.set(true);
    this.error.set(null);
  }

  cancelarExclusao(): void {
    this.confirmandoExclusao.set(false);
    this.receitaParaExcluir.set(null);
  }

  confirmarExclusaoDefinitiva(): void {
    const r = this.receitaParaExcluir();
    if (!r) return;
    this.excluindoId.set(r.id);
    this.receitaParaExcluir.set(null);
    this.receitaService.excluir(r.id).subscribe({
      next: () => {
        this.excluindoId.set(null);
        this.confirmandoExclusao.set(false);
        this.carregar();
      },
      error: () => {
        this.excluindoId.set(null);
        this.confirmandoExclusao.set(false);
        this.error.set('Erro ao excluir.');
      },
    });
  }

  mensagemExclusao(r: Receita): string {
    return `Tem certeza que deseja excluir a receita "${r.descricao}" de ${this.formatarData(r.data)}?`;
  }

  /** Formata a parte da data (AAAA-MM-DD) do ISO diretamente, sem passar por Date/fuso horário
   * (criar `new Date('2026-10-03')` e usar toLocaleDateString despacha para o fuso do navegador e
   * pode exibir o dia anterior quando o horário local está atrás de UTC). */
  formatarData(iso: string): string {
    const [ano, mes, dia] = iso.slice(0, 10).split('-');
    return `${dia}/${mes}/${ano}`;
  }

  formatarValor(v: number): string {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(v);
  }
}
