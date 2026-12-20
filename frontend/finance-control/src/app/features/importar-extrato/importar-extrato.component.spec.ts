import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { ImportarExtratoComponent } from './importar-extrato.component';
import { ItemDaPrevia } from './importacao.service';

function item(mudancas: Partial<ItemDaPrevia> = {}): ItemDaPrevia {
  return {
    categoriaId: null,
    data: '2026-11-12',
    descricao: 'Mercado Central',
    marcado: true,
    natureza: 'despesa',
    possivelRepetido: false,
    selo: null,
    tipo: 1,
    valor: 45.9,
    ...mudancas,
  };
}

describe('ImportarExtratoComponent', () => {
  let tela: ImportarExtratoComponent;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const fixture = TestBed.createComponent(ImportarExtratoComponent);
    fixture.detectChanges();
    tela = fixture.componentInstance;
    http = TestBed.inject(HttpTestingController);
    http.match((r) => r.url.includes('/categorias')).forEach((r) => r.flush([]));
  });

  function escolher() {
    tela.arquivo.set(new File(['%PDF-'], 'extrato.pdf', { type: 'application/pdf' }));
  }

  function ler(...itens: ItemDaPrevia[]) {
    escolher();
    tela.consentimento.set(true);
    tela.ler();
    http.expectOne((r) => r.url.endsWith('/importacao/extrato')).flush({ itens });
  }

  it('não envia o PDF sem a autorização', () => {
    escolher();

    tela.ler();

    http.expectNone((r) => r.url.endsWith('/importacao/extrato'));
  });

  it('envia a origem escolhida', () => {
    escolher();
    tela.consentimento.set(true);
    tela.origem.set('cartao');

    tela.ler();

    const pedido = http.expectOne((r) => r.url.endsWith('/importacao/extrato'));
    expect(pedido.request.params.get('origem')).toBe('cartao');
  });

  it('abre a revisão com o valor já formatado e a marcação do servidor', () => {
    ler(item(), item({ marcado: false, selo: 'pagamento_fatura', valor: 1250 }));

    expect(tela.etapa()).toBe('revisar');
    expect(tela.linhas().map((l) => [l.valor, l.marcado])).toEqual([
      ['45,90', true],
      ['1.250,00', false],
    ]);
  });

  it('mostra o erro do servidor e continua na escolha do arquivo', () => {
    escolher();
    tela.consentimento.set(true);
    tela.ler();

    http
      .expectOne((r) => r.url.endsWith('/importacao/extrato'))
      .flush({ message: 'Esse PDF está protegido por senha.' }, { status: 400, statusText: 'Bad Request' });

    expect(tela.etapa()).toBe('escolher');
    expect(tela.erro()).toBe('Esse PDF está protegido por senha.');
  });

  it('importa só as linhas marcadas, com as edições', () => {
    ler(item(), item({ descricao: 'Netflix', marcado: false }));
    tela.alterar(0, { descricao: ' Feira ', valor: '1.050,25' });

    tela.importar();

    const pedido = http.expectOne((r) => r.url.endsWith('/importacao/confirmar'));
    expect(pedido.request.body.itens).toEqual([
      { categoriaId: null, data: '2026-11-12', descricao: 'Feira', natureza: 'despesa', tipo: 1, valor: 1050.25 },
    ]);
    pedido.flush({ despesas: 1, receitas: 0 });
    expect(tela.etapa()).toBe('pronto');
  });

  it('não envia de novo enquanto a importação está em andamento', () => {
    ler(item());

    tela.importar();
    tela.importar();

    expect(http.match((r) => r.url.endsWith('/importacao/confirmar')).length).toBe(1);
  });

  it.each([
    [{ valor: '' }],
    [{ descricao: '   ' }],
    [{ data: '' }],
  ])('não importa com uma linha marcada incompleta: %j', (mudanca) => {
    ler(item());
    tela.alterar(0, mudanca);

    tela.importar();

    http.expectNone((r) => r.url.endsWith('/importacao/confirmar'));
    expect(tela.erro()).toContain('Preencha');
  });

  it('trocar entre despesa e receita limpa a categoria', () => {
    ler(item({ categoriaId: 'alimentacao' }));

    tela.mudarNatureza(0, 'receita');

    expect(tela.linhas()[0].categoriaId).toBeNull();
  });
});
