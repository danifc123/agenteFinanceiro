import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { DespesasListComponent } from '../../features/despesas/despesas-list.component';
import { ReceitasListComponent } from '../../features/receitas/receitas-list.component';

describe('data padrão de um lançamento novo', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] });
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
  });

  afterEach(() => vi.useRealTimers());

  describe.each([
    ['despesa', DespesasListComponent],
    ['receita', ReceitasListComponent],
  ])('nova %s', (_, Tela) => {
    it.each([
      [new Date(2026, 11, 15, 22, 30), '2026-12-15'],
      [new Date(2026, 11, 31, 23, 59), '2026-12-31'],
      [new Date(2026, 11, 15, 0, 10), '2026-12-15'],
      [new Date(2026, 0, 5, 12, 0), '2026-01-05'],
    ])('em %s vem com %s', (agora, esperado) => {
      vi.setSystemTime(agora);
      const tela = TestBed.createComponent<DespesasListComponent | ReceitasListComponent>(Tela)
        .componentInstance;

      tela.abrirNova();

      expect(tela.form.controls.data.value).toBe(esperado);
    });
  });
});
