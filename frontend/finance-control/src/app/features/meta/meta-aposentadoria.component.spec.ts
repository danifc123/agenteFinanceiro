import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { MetaAposentadoriaComponent } from './meta-aposentadoria.component';
import { apiConfig } from '../../core/config/api.config';

const URL = `${apiConfig.apiUrl}/meta-aposentadoria`;
const META = {
  atualizadoEm: '2026-12-14T10:00:00Z',
  dataNascimento: '1991-12-14',
  idadeAtual: 35,
  idadeDesejada: 55,
  rendaMensalDesejada: 8000,
};

describe('MetaAposentadoriaComponent', () => {
  let fixture: ComponentFixture<MetaAposentadoriaComponent>;
  let http: HttpTestingController;

  function montar(): void {
    TestBed.configureTestingModule({
      imports: [MetaAposentadoriaComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(MetaAposentadoriaComponent);
    fixture.detectChanges();
  }

  function carregar(status: number, corpo: object | null = null): void {
    const req = http.expectOne(URL);
    expect(req.request.method).toBe('GET');
    if (status === 200) req.flush(corpo);
    else req.flush(corpo, { status, statusText: 'x' });
    fixture.detectChanges();
  }

  const el = (): HTMLElement => fixture.nativeElement as HTMLElement;
  const texto = (): string => el().textContent ?? '';
  const campo = (id: string): HTMLInputElement => el().querySelector(`#${id}`) as HTMLInputElement;
  const botao = (rotulo: string): HTMLButtonElement | undefined =>
    Array.from(el().querySelectorAll('button')).find((b) =>
      (b.textContent ?? '').trim().includes(rotulo)
    );

  function preencher(id: string, valor: string): void {
    const c = campo(id);
    c.value = valor;
    c.dispatchEvent(new Event('input'));
    fixture.detectChanges();
  }

  function preencherValido(): void {
    preencher('dataNascimento', '1991-12-14');
    preencher('idadeDesejada', '55');
    preencher('rendaMensalDesejada', '8000');
  }

  function salvar(): void {
    (el().querySelector('button[type=submit]') as HTMLButtonElement).click();
    fixture.detectChanges();
  }

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2026, 11, 14, 12, 0, 0));
  });

  afterEach(() => {
    http.verify();
    vi.useRealTimers();
  });

  it('mostra carregando e depois o estado vazio com o formulário quando não há meta (404)', () => {
    montar();
    expect(texto()).toContain('Carregando');

    carregar(404, { message: 'Nenhuma meta de aposentadoria cadastrada.' });

    expect(texto()).not.toContain('Carregando');
    expect(texto()).toContain('ainda não cadastrou');
    expect(campo('dataNascimento')).not.toBeNull();
    expect(botao('Apagar')).toBeUndefined();
    expect(botao('Editar')).toBeUndefined();
  });

  it('todo campo tem rótulo associado', () => {
    montar();
    carregar(404);

    for (const id of ['dataNascimento', 'idadeDesejada', 'rendaMensalDesejada']) {
      expect(el().querySelector(`label[for=${id}]`), id).not.toBeNull();
    }
    expect(campo('dataNascimento').type).toBe('date');
    expect(campo('idadeDesejada').type).toBe('number');
    expect(campo('rendaMensalDesejada').type).toBe('number');
  });

  it('com falha ao carregar (500) mostra erro e permite tentar de novo', () => {
    montar();
    carregar(500, { message: 'detalhe interno' });

    expect(texto()).toContain('Não foi possível carregar');
    expect(campo('dataNascimento')).toBeNull();
    botao('Tentar de novo')!.click();
    fixture.detectChanges();
    carregar(404);
    expect(campo('dataNascimento')).not.toBeNull();
  });

  it('não envia com campos vazios e diz o que falta', () => {
    montar();
    carregar(404);

    salvar();

    http.expectNone(() => true);
    expect(texto()).toContain('Informe a data de nascimento.');
    expect(texto()).toContain('Informe a idade desejada');
    expect(texto()).toContain('Informe a renda mensal desejada.');
  });

  it('não envia nascimento no futuro', () => {
    montar();
    carregar(404);
    preencherValido();
    preencher('dataNascimento', '2026-12-15');

    salvar();

    http.expectNone(() => true);
    expect(texto()).toContain('A data de nascimento não pode estar no futuro');
  });

  it('não envia idade atual fora de 18 a 80', () => {
    montar();
    carregar(404);
    preencherValido();
    preencher('dataNascimento', '2008-12-15');
    salvar();
    expect(texto()).toContain('entre 18 e 80 anos (calculada: 17)');

    preencher('dataNascimento', '1945-12-14');
    salvar();
    expect(texto()).toContain('entre 18 e 80 anos (calculada: 81)');
    http.expectNone(() => true);
  });

  it('não envia idade desejada acima de 100 nem menor ou igual à atual', () => {
    montar();
    carregar(404);
    preencherValido();
    preencher('idadeDesejada', '101');
    salvar();
    expect(texto()).toContain('no máximo 100 anos (recebido: 101)');

    preencher('idadeDesejada', '35');
    salvar();
    expect(texto()).toContain('deve ser maior que a idade atual (35)');
    http.expectNone(() => true);
  });

  it('não envia renda zero nem negativa', () => {
    montar();
    carregar(404);
    preencherValido();
    preencher('rendaMensalDesejada', '0');
    salvar();
    expect(texto()).toContain('maior que zero (recebido: 0)');

    preencher('rendaMensalDesejada', '-5');
    salvar();
    expect(texto()).toContain('maior que zero (recebido: -5)');
    http.expectNone(() => true);
  });

  it('aceita os limites 18 anos, 80 anos e idade desejada 100', () => {
    montar();
    carregar(404);
    preencher('dataNascimento', '1946-12-14');
    preencher('idadeDesejada', '100');
    preencher('rendaMensalDesejada', '0.01');

    salvar();

    const req = http.expectOne((r) => r.method === 'POST');
    expect(req.request.body).toEqual({
      dataNascimento: '1946-12-14',
      idadeDesejada: 100,
      rendaMensalDesejada: 0.01,
    });
    req.flush({ ...META, idadeAtual: 80 }, { status: 201, statusText: 'Created' });
  });

  it('cadastra com POST e passa a mostrar a meta, sem formulário', () => {
    montar();
    carregar(404);
    preencherValido();

    salvar();

    const req = http.expectOne((r) => r.method === 'POST');
    expect(req.request.url).toBe(URL);
    expect(req.request.body).toEqual({
      dataNascimento: '1991-12-14',
      idadeDesejada: 55,
      rendaMensalDesejada: 8000,
    });
    req.flush(META, { status: 201, statusText: 'Created' });
    fixture.detectChanges();

    expect(texto()).toContain('14/12/1991');
    expect(texto()).toContain('35 anos');
    expect(texto()).toContain('55 anos');
    expect(texto()).toContain('8.000,00');
    expect(campo('dataNascimento')).toBeNull();
    expect(botao('Editar')).toBeDefined();
    expect(botao('Apagar')).toBeDefined();
  });

  it('depois de cadastrada, editar envia PUT e não cria outra meta', () => {
    montar();
    carregar(404);
    preencherValido();
    salvar();
    http
      .expectOne((r) => r.method === 'POST')
      .flush(META, { status: 201, statusText: 'Created' });
    fixture.detectChanges();

    botao('Editar')!.click();
    fixture.detectChanges();
    preencher('rendaMensalDesejada', '9500.5');
    salvar();

    http.expectNone((r) => r.method === 'POST');
    const req = http.expectOne((r) => r.method === 'PUT');
    expect(req.request.body.rendaMensalDesejada).toBe(9500.5);
    req.flush({ ...META, rendaMensalDesejada: 9500.5 });
    fixture.detectChanges();
    expect(texto()).toContain('9.500,50');
    expect(campo('dataNascimento')).toBeNull();
  });

  it('editar começa com os valores atuais e cancelar volta sem enviar nada', () => {
    montar();
    carregar(200, META);

    botao('Editar')!.click();
    fixture.detectChanges();
    expect(campo('dataNascimento').value).toBe('1991-12-14');
    expect(campo('idadeDesejada').value).toBe('55');
    expect(campo('rendaMensalDesejada').value).toBe('8000');

    botao('Cancelar')!.click();
    fixture.detectChanges();

    http.expectNone(() => true);
    expect(campo('dataNascimento')).toBeNull();
    expect(texto()).toContain('14/12/1991');
  });

  it('mostra a mensagem do servidor quando o cadastro é recusado e mantém o formulário preenchido', () => {
    montar();
    carregar(404);
    preencherValido();
    salvar();

    http
      .expectOne((r) => r.method === 'POST')
      .flush(
        { message: 'Já existe uma meta; só é permitida uma meta por usuário.' },
        { status: 400, statusText: 'Bad Request' }
      );
    fixture.detectChanges();

    expect(texto()).toContain('só é permitida uma meta por usuário');
    expect(campo('dataNascimento').value).toBe('1991-12-14');
    expect(campo('rendaMensalDesejada').value).toBe('8000');
    expect((el().querySelector('button[type=submit]') as HTMLButtonElement).disabled).toBe(false);
  });

  it('com erro 500 sem mensagem mostra texto padrão e mantém o formulário', () => {
    montar();
    carregar(404);
    preencherValido();
    salvar();

    http.expectOne((r) => r.method === 'POST').flush(null, { status: 500, statusText: 'x' });
    fixture.detectChanges();

    expect(texto()).toContain('Não foi possível salvar a meta');
    expect(campo('dataNascimento').value).toBe('1991-12-14');
  });

  it('impede envio duplo enquanto salva', () => {
    montar();
    carregar(404);
    preencherValido();

    salvar();

    expect((el().querySelector('button[type=submit]') as HTMLButtonElement).disabled).toBe(true);
    salvar();
    el().querySelector('form')!.dispatchEvent(new Event('submit'));
    fixture.detectChanges();
    http
      .expectOne((r) => r.method === 'POST')
      .flush(META, { status: 201, statusText: 'Created' });
  });

  it('apagar pede confirmação, usa DELETE e volta ao estado vazio', () => {
    montar();
    carregar(200, META);

    botao('Apagar')!.click();
    fixture.detectChanges();
    http.expectNone(() => true);
    expect(el().querySelector('app-confirm-dialog')).not.toBeNull();

    (el().querySelector('app-confirm-dialog .btn-danger') as HTMLButtonElement).click();
    fixture.detectChanges();
    http.expectOne((r) => r.method === 'DELETE').flush(null, { status: 204, statusText: 'x' });
    fixture.detectChanges();

    expect(el().querySelector('app-confirm-dialog')).toBeNull();
    expect(campo('dataNascimento')).not.toBeNull();
    expect(campo('dataNascimento').value).toBe('');
    expect(botao('Apagar')).toBeUndefined();
  });

  it('cancelar a confirmação de apagar não envia nada', () => {
    montar();
    carregar(200, META);
    botao('Apagar')!.click();
    fixture.detectChanges();

    (el().querySelector('app-confirm-dialog .btn-outline') as HTMLButtonElement).click();
    fixture.detectChanges();

    http.expectNone(() => true);
    expect(texto()).toContain('14/12/1991');
  });

  it('se apagar falha mostra a mensagem do servidor e mantém a meta', () => {
    montar();
    carregar(200, META);
    botao('Apagar')!.click();
    fixture.detectChanges();
    (el().querySelector('app-confirm-dialog .btn-danger') as HTMLButtonElement).click();
    fixture.detectChanges();

    http
      .expectOne((r) => r.method === 'DELETE')
      .flush({ message: 'Falha ao apagar.' }, { status: 500, statusText: 'x' });
    fixture.detectChanges();

    expect(texto()).toContain('Falha ao apagar.');
    expect(texto()).toContain('14/12/1991');
    expect(el().querySelector('app-confirm-dialog')).toBeNull();
  });

  it('apagar com duplo clique na confirmação envia um único DELETE', () => {
    montar();
    carregar(200, META);
    botao('Apagar')!.click();
    fixture.detectChanges();
    const confirmar = el().querySelector('app-confirm-dialog .btn-danger') as HTMLButtonElement;

    confirmar.click();
    confirmar.click();
    fixture.detectChanges();

    http.expectOne((r) => r.method === 'DELETE').flush(null, { status: 204, statusText: 'x' });
  });
});
