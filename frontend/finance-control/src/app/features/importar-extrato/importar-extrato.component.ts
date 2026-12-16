import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { IconComponent } from '../../shared/icon/icon.component';
import { MascaraValorDirective } from '../../shared/mascara-valor/mascara-valor.directive';
import { CategoriaDespesa, DespesaService, TipoLancamento } from '../despesas/despesa.service';
import { ReceitaService } from '../receitas/receita.service';
import {
  ImportacaoService,
  ItemConfirmado,
  ItemDaPrevia,
  Natureza,
  Origem,
  Selo,
} from './importacao.service';

type Etapa = 'escolher' | 'lendo' | 'revisar' | 'pronto';

/** Item da prévia em edição: o valor é o texto do campo, já com a máscara. */
interface Linha extends Omit<ItemDaPrevia, 'valor'> {
  valor: string;
}

const MAXIMO_DE_BYTES = 5 * 1024 * 1024;
const FORMATO = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const REAIS = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
const SELOS: Record<Selo, string> = {
  estorno: 'Estorno ou reembolso',
  pagamento_fatura: 'Pagamento de fatura: contaria o gasto duas vezes',
  transferencia: 'Transferência entre contas suas',
};

function paraNumero(valor: string): number {
  return Number(valor.replace(/\./g, '').replace(',', '.')) || 0;
}

@Component({
  selector: 'app-importar-extrato',
  standalone: true,
  imports: [FormsModule, RouterLink, IconComponent, MascaraValorDirective],
  templateUrl: './importar-extrato.component.html',
  styleUrl: './importar-extrato.component.css',
})
export class ImportarExtratoComponent implements OnInit {
  private importacao = inject(ImportacaoService);
  private despesas = inject(DespesaService);
  private receitas = inject(ReceitaService);

  protected readonly Tipo = TipoLancamento;

  readonly etapa = signal<Etapa>('escolher');
  readonly origem = signal<Origem>('conta');
  readonly arquivo = signal<File | null>(null);
  readonly consentimento = signal(false);
  readonly erro = signal<string | null>(null);
  readonly linhas = signal<Linha[]>([]);
  readonly salvando = signal(false);
  readonly resultado = signal({ despesas: 0, receitas: 0 });
  private readonly categorias = signal<Record<Natureza, CategoriaDespesa[]>>({ despesa: [], receita: [] });

  protected readonly marcadas = computed(() => this.linhas().filter((l) => l.marcado));
  protected readonly totais = computed(() => {
    const soma = (natureza: Natureza) =>
      this.marcadas()
        .filter((l) => l.natureza === natureza)
        .reduce((total, l) => total + paraNumero(l.valor), 0);
    return { despesas: REAIS.format(soma('despesa')), receitas: REAIS.format(soma('receita')) };
  });
  protected readonly faltaProvedor = computed(() => this.erro()?.includes('provedor de IA antes') ?? false);

  ngOnInit(): void {
    // Sem as categorias a revisão continua funcionando, só com "Nenhuma".
    this.despesas.listarCategoriasDespesa().subscribe({
      next: (lista) => this.categorias.update((c) => ({ ...c, despesa: lista })),
      error: () => {},
    });
    this.receitas.listarCategoriasReceita().subscribe({
      next: (lista) => this.categorias.update((c) => ({ ...c, receita: lista })),
      error: () => {},
    });
  }

  categoriasDe(natureza: Natureza): CategoriaDespesa[] {
    return this.categorias()[natureza];
  }

  textoDoSelo(linha: Linha): string | null {
    if (linha.possivelRepetido) return 'Parece que você já cadastrou esse';
    return linha.selo ? SELOS[linha.selo] : null;
  }

  aoEscolherArquivo(evento: Event): void {
    const arquivo = (evento.target as HTMLInputElement).files?.[0] ?? null;
    this.erro.set(null);
    if (arquivo && arquivo.size > MAXIMO_DE_BYTES) {
      this.arquivo.set(null);
      this.erro.set('O arquivo passa de 5 MB. Envie o extrato de um período menor.');
      return;
    }
    this.arquivo.set(arquivo);
  }

  ler(): void {
    const arquivo = this.arquivo();
    if (!arquivo || !this.consentimento() || this.etapa() === 'lendo') return;
    this.erro.set(null);
    this.etapa.set('lendo');
    this.importacao.ler(arquivo, this.origem()).subscribe({
      next: ({ itens }) => {
        this.linhas.set(itens.map((i) => ({ ...i, valor: FORMATO.format(i.valor) })));
        this.etapa.set('revisar');
      },
      error: (falha) => {
        this.erro.set(falha?.error?.message ?? 'Não consegui ler o PDF. Confira a conexão e tente de novo.');
        this.etapa.set('escolher');
      },
    });
  }

  alterar(indice: number, mudanca: Partial<Linha>): void {
    this.linhas.update((linhas) => linhas.map((l, i) => (i === indice ? { ...l, ...mudanca } : l)));
  }

  mudarNatureza(indice: number, natureza: Natureza): void {
    this.alterar(indice, { natureza, categoriaId: null });
  }

  importar(): void {
    if (this.salvando()) return;
    const marcadas = this.marcadas();
    if (marcadas.length === 0) return;
    const incompleta = marcadas.find((l) => !l.descricao.trim() || !l.data || paraNumero(l.valor) <= 0);
    if (incompleta) {
      const nome = incompleta.descricao.trim() || 'um item sem descrição';
      this.erro.set(`Preencha valor, data e descrição de "${nome}" ou desmarque o item.`);
      return;
    }
    const itens: ItemConfirmado[] = marcadas.map((l) => ({
      categoriaId: l.categoriaId,
      data: l.data,
      descricao: l.descricao.trim(),
      natureza: l.natureza,
      tipo: l.tipo,
      valor: paraNumero(l.valor),
    }));
    this.erro.set(null);
    this.salvando.set(true);
    this.importacao.confirmar(itens).subscribe({
      next: (resultado) => {
        this.resultado.set(resultado);
        this.salvando.set(false);
        this.etapa.set('pronto');
      },
      error: (falha) => {
        this.erro.set(falha?.error?.message ?? 'Não consegui importar. Nada foi salvo; tente de novo.');
        this.salvando.set(false);
      },
    });
  }

  recomecar(): void {
    this.arquivo.set(null);
    this.linhas.set([]);
    this.erro.set(null);
    this.etapa.set('escolher');
  }
}
