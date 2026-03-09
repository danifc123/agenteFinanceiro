import { Component, inject, OnInit, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ReceitaService, Receita, ReceitaForm, Categoria } from './receita.service';

type FiltroPeriodo = 'este-mes' | 'mes-passado' | 'ultimos-3' | 'todos';

@Component({
  selector: 'app-receitas-list',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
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

  form = this.fb.group({
    valor: [0, [Validators.required, Validators.min(0.01)]],
    data: ['', Validators.required],
    descricao: ['', [Validators.required, Validators.maxLength(500)]],
    categoriaId: [null as string | null],
  });

  totalReceitas = computed(() =>
    this.receitas().reduce((s, r) => s + r.valor, 0)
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

  abrirNova(): void {
    this.editandoId.set(null);
    const hoje = new Date().toISOString().slice(0, 10);
    this.form.reset({
      valor: 0,
      data: hoje,
      descricao: '',
      categoriaId: null,
    });
    this.formError.set(null);
    this.modalAberto.set(true);
  }

  abrirEditar(r: Receita): void {
    this.editandoId.set(r.id);
    this.form.patchValue({
      valor: r.valor,
      data: r.data.slice(0, 10),
      descricao: r.descricao,
      categoriaId: r.categoriaId ?? null,
    });
    this.formError.set(null);
    this.modalAberto.set(true);
  }

  fecharModal(): void {
    this.modalAberto.set(false);
    this.editandoId.set(null);
    this.formError.set(null);
  }

  salvar(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const id = this.editandoId();
    const raw = this.form.getRawValue();
    const payload: ReceitaForm = {
      valor: Number(raw.valor),
      data: String(raw.data),
      descricao: String(raw.descricao ?? '').trim(),
      categoriaId: raw.categoriaId ?? null,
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
    if (!confirm(`Excluir a receita "${r.descricao}" de ${this.formatarData(r.data)}?`)) return;
    this.excluindoId.set(r.id);
    this.receitaService.excluir(r.id).subscribe({
      next: () => {
        this.excluindoId.set(null);
        this.carregar();
      },
      error: () => {
        this.excluindoId.set(null);
        this.error.set('Erro ao excluir.');
      },
    });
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
