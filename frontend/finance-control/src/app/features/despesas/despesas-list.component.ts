import { Component, inject, OnInit, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { DespesaService, Despesa, DespesaForm, CategoriaDespesa } from './despesa.service';
import { NovaCategoriaDialogComponent } from '../../shared/nova-categoria-dialog/nova-categoria-dialog.component';
import { ConfirmDialogComponent } from '../../shared/confirm-dialog/confirm-dialog.component';

type FiltroPeriodo = 'este-mes' | 'mes-passado' | 'ultimos-3' | 'todos';

@Component({
  selector: 'app-despesas-list',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, NovaCategoriaDialogComponent, ConfirmDialogComponent],
  templateUrl: './despesas-list.component.html',
  styleUrls: ['./despesas-list.component.css'],
})
export class DespesasListComponent implements OnInit {
  private despesaService = inject(DespesaService);
  private fb = inject(FormBuilder);

  despesas = signal<Despesa[]>([]);
  categorias = signal<CategoriaDespesa[]>([]);
  loading = signal(true);
  error = signal<string | null>(null);
  modalAberto = signal(false);
  editandoId = signal<string | null>(null);
  salvando = signal(false);
  formError = signal<string | null>(null);
  excluindoId = signal<string | null>(null);

  filtroPeriodo = signal<FiltroPeriodo>('este-mes');

  form = this.fb.group({
    valor: ['', [Validators.required]],
    data: ['', Validators.required],
    descricao: ['', [Validators.required, Validators.maxLength(500)]],
    categoriaId: [null as string | null],
  });

  /** Dialog de nova categoria */
  mostrandoNovaCategoria = signal(false);
  salvandoCategoria = signal(false);
  categoriaError = signal<string | null>(null);

  /** Dialog de confirmação de exclusão */
  confirmandoExclusao = signal(false);
  despesaParaExcluir = signal<Despesa | null>(null);

  totalDespesas = computed(() =>
    this.despesas().reduce((s, d) => s + d.valor, 0)
  );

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
    this.despesaService.listarCategoriasDespesa().subscribe({
      next: (cats) => this.categorias.set(cats),
      error: () => { },
    });
    this.carregar();
  }

  carregar(): void {
    this.loading.set(true);
    this.error.set(null);
    const { dataInicio, dataFim } = DespesasListComponent.getDataInicioFim(this.filtroPeriodo());
    this.despesaService.listar(dataInicio, dataFim).subscribe({
      next: (lista) => {
        this.despesas.set(lista);
        this.loading.set(false);
      },
      error: () => {
        this.error.set('Erro ao carregar despesas.');
        this.loading.set(false);
      },
    });
  }

  alterarFiltro(filtro: FiltroPeriodo): void {
    this.filtroPeriodo.set(filtro);
    this.carregar();
  }

  abrirNova(): void {
    this.editandoId.set(null);
    this.mostrandoNovaCategoria.set(false);
    const hoje = new Date().toISOString().slice(0, 10);
    this.form.reset({
      valor: '',
      data: hoje,
      descricao: '',
      categoriaId: null,
    });
    this.formError.set(null);
    this.modalAberto.set(true);
  }

  abrirEditar(d: Despesa): void {
    this.editandoId.set(d.id);
    this.mostrandoNovaCategoria.set(false);
    this.form.patchValue({
      valor: this.formatarValorParaInput(d.valor),
      data: d.data.slice(0, 10),
      descricao: d.descricao,
      categoriaId: d.categoriaId ?? null,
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
    this.despesaService.criarCategoriaDespesa(nome.trim()).subscribe({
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
    const payload: DespesaForm = {
      valor: valorNum,
      data: String(raw.data ?? ''),
      descricao: String(raw.descricao ?? '').trim(),
      categoriaId: raw.categoriaId ?? null,
    };
    this.salvando.set(true);
    this.formError.set(null);
    const req = id
      ? this.despesaService.atualizar(id, payload)
      : this.despesaService.criar(payload);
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

  confirmarExcluir(d: Despesa): void {
    this.despesaParaExcluir.set(d);
    this.confirmandoExclusao.set(true);
    this.error.set(null);
  }

  cancelarExclusao(): void {
    this.confirmandoExclusao.set(false);
    this.despesaParaExcluir.set(null);
  }

  confirmarExclusaoDefinitiva(): void {
    const d = this.despesaParaExcluir();
    if (!d) return;
    this.excluindoId.set(d.id);
    this.despesaParaExcluir.set(null);
    this.despesaService.excluir(d.id).subscribe({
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

  mensagemExclusao(d: Despesa): string {
    return `Tem certeza que deseja excluir a despesa "${d.descricao}" de ${this.formatarData(d.data)}?`;
  }

  formatarData(iso: string): string {
    const d = new Date(iso);
    return d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' });
  }

  formatarValor(v: number): string {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(v);
  }
}


