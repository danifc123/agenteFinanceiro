import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ProvedorIAComponent } from './provedor-ia.component';
import { TipoProvedorIA } from './provedor-ia.service';
import { apiConfig } from '../../core/config/api.config';

const URL = `${apiConfig.apiUrl}/ia/provedor`;
const CHAVE = 'sk-chave-secreta-ABCD1234';
const CONFIGURADA = {
  atualizadoEm: '2026-12-14T10:00:00Z',
  chaveFinal4: '1234',
  consentimentoEm: '2026-12-14T10:00:00Z',
  enderecoBase: null,
  modelo: 'claude-teste',
  provedor: TipoProvedorIA.Anthropic,
};

describe('ProvedorIAComponent', () => {
  let fixture: ComponentFixture<ProvedorIAComponent>;
  let http: HttpTestingController;

  function montar(): void {
    TestBed.configureTestingModule({
      imports: [ProvedorIAComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(ProvedorIAComponent);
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
  const campo = (id: string): HTMLInputElement | HTMLSelectElement =>
    el().querySelector(`#${id}`) as HTMLInputElement;
  const botao = (rotulo: string): HTMLButtonElement | undefined =>
    Array.from(el().querySelectorAll('button')).find((b) =>
      (b.textContent ?? '').trim().includes(rotulo)
    );

  function preencher(id: string, valor: string): void {
    const c = campo(id);
    c.value = valor;
    c.dispatchEvent(new Event(c.tagName === 'SELECT' ? 'change' : 'input'));
    fixture.detectChanges();
  }

  function marcarConsentimento(): void {
    const c = campo('consentimento') as HTMLInputElement;
    c.checked = true;
    c.dispatchEvent(new Event('change'));
    fixture.detectChanges();
  }

  function salvar(): void {
    (el().querySelector('button[type=submit]') as HTMLButtonElement).click();
    fixture.detectChanges();
  }

  function preencherCadastro(provedor = '0'): void {
    preencher('provedor', provedor);
    preencher('modelo', 'claude-teste');
    preencher('chaveApi', CHAVE);
    marcarConsentimento();
  }

  afterEach(() => http.verify());

  it('mostra carregando enquanto busca e depois o formulário vazio quando não há configuração (404)', () => {
    montar();
    expect(texto()).toContain('Carregando');

    carregar(404, { message: 'Nenhuma configuração de IA cadastrada.' });

    expect(texto()).not.toContain('Carregando');
    expect(campo('chaveApi')).not.toBeNull();
    expect(botao('Remover')).toBeUndefined();
  });

  it('todo campo tem rótulo associado e a chave é campo de senha sem preenchimento automático', () => {
    montar();
    carregar(404);

    for (const id of ['provedor', 'modelo', 'chaveApi', 'consentimento']) {
      expect(el().querySelector(`label[for=${id}]`), id).not.toBeNull();
    }
    expect((campo('chaveApi') as HTMLInputElement).type).toBe('password');
    expect((campo('chaveApi') as HTMLInputElement).autocomplete).toBe('off');
  });

  it('explica o consentimento: que dados saem, o que não sai e como revogar', () => {
    montar();
    carregar(404);

    expect(texto()).toContain('12 meses');
    expect(texto()).toContain('500 lançamentos');
    expect(texto()).toContain('nome e e-mail não são enviados');
    expect(texto()).toContain('removendo a configuração');
  });

  it('mostra o endereço base só para o provedor genérico', () => {
    montar();
    carregar(404);
    expect(campo('enderecoBase')).toBeNull();

    preencher('provedor', String(TipoProvedorIA.Generico));
    expect(campo('enderecoBase')).not.toBeNull();

    preencher('provedor', String(TipoProvedorIA.Google));
    expect(campo('enderecoBase')).toBeNull();
  });

  it('não envia sem consentimento e avisa o que falta', () => {
    montar();
    carregar(404);
    preencher('modelo', 'claude-teste');
    preencher('chaveApi', CHAVE);

    salvar();

    http.expectNone(() => true);
    expect(texto()).toContain('Confirme o consentimento');
  });

  it('não envia com campos obrigatórios vazios', () => {
    montar();
    carregar(404);
    marcarConsentimento();

    salvar();

    http.expectNone(() => true);
    expect(texto()).toContain('Informe o modelo');
    expect(texto()).toContain('Informe a chave');
  });

  it('exige o endereço base no genérico', () => {
    montar();
    carregar(404);
    preencherCadastro(String(TipoProvedorIA.Generico));

    salvar();

    http.expectNone(() => true);
    expect(texto()).toContain('Informe o endereço');
  });

  it('cadastra com POST, passa a mostrar a configuração e nunca mostra a chave completa', () => {
    montar();
    carregar(404);
    preencherCadastro();

    salvar();

    const req = http.expectOne((r) => r.method === 'POST');
    expect(req.request.body).toEqual({
      provedor: TipoProvedorIA.Anthropic,
      modelo: 'claude-teste',
      chaveApi: CHAVE,
      enderecoBase: null,
      consentimento: true,
    });
    req.flush(CONFIGURADA, { status: 201, statusText: 'Created' });
    fixture.detectChanges();

    expect(texto()).toContain('claude-teste');
    expect(texto()).toContain('1234');
    expect(texto()).not.toContain(CHAVE);
    expect(campo('chaveApi')).toBeNull();
    expect(botao('Testar')).toBeDefined();
    expect(botao('Remover')).toBeDefined();
  });

  it('no genérico envia o endereço base', () => {
    montar();
    carregar(404);
    preencherCadastro(String(TipoProvedorIA.Generico));
    preencher('enderecoBase', 'https://api.exemplo.com/v1');

    salvar();

    const req = http.expectOne((r) => r.method === 'POST');
    expect(req.request.body.enderecoBase).toBe('https://api.exemplo.com/v1');
    expect(req.request.body.provedor).toBe(TipoProvedorIA.Generico);
    req.flush({ ...CONFIGURADA, provedor: 3 }, { status: 201, statusText: 'Created' });
  });

  it('ao trocar do genérico para um provedor nativo não envia o endereço que ficou digitado', () => {
    montar();
    carregar(404);
    preencher('provedor', String(TipoProvedorIA.Generico));
    preencher('enderecoBase', 'https://api.exemplo.com/v1');
    preencherCadastro(String(TipoProvedorIA.Google));

    salvar();

    const req = http.expectOne((r) => r.method === 'POST');
    expect(req.request.body.provedor).toBe(TipoProvedorIA.Google);
    expect(req.request.body.enderecoBase).toBeNull();
    req.flush(CONFIGURADA, { status: 201, statusText: 'Created' });
  });

  it('mostra a mensagem do servidor quando o cadastro é recusado e mantém o formulário', () => {
    montar();
    carregar(404);
    preencherCadastro();
    salvar();

    http
      .expectOne((r) => r.method === 'POST')
      .flush(
        { message: 'O endereço aponta para a rede interna.' },
        { status: 400, statusText: 'Bad Request' }
      );
    fixture.detectChanges();

    expect(texto()).toContain('O endereço aponta para a rede interna.');
    expect(campo('chaveApi')).not.toBeNull();
    expect(texto()).not.toContain(CHAVE);
  });

  it('impede envio duplo enquanto salva', () => {
    montar();
    carregar(404);
    preencherCadastro();

    salvar();

    expect((el().querySelector('button[type=submit]') as HTMLButtonElement).disabled).toBe(true);
    salvar();
    http
      .expectOne((r) => r.method === 'POST')
      .flush(CONFIGURADA, { status: 201, statusText: 'Created' });
  });

  it('com configuração mostra provedor, modelo e só o final da chave, sem formulário', () => {
    montar();
    carregar(200, CONFIGURADA);

    expect(texto()).toContain('Anthropic');
    expect(texto()).toContain('claude-teste');
    expect(texto()).toContain('1234');
    expect(campo('chaveApi')).toBeNull();
  });

  it('substitui com PUT exigindo o consentimento de novo', () => {
    montar();
    carregar(200, CONFIGURADA);

    botao('Substituir')!.click();
    fixture.detectChanges();
    preencher('modelo', 'novo-modelo');
    preencher('chaveApi', CHAVE);
    salvar();
    http.expectNone(() => true);
    expect(texto()).toContain('Confirme o consentimento');

    marcarConsentimento();
    salvar();

    const req = http.expectOne((r) => r.method === 'PUT');
    expect(req.request.body.modelo).toBe('novo-modelo');
    expect(req.request.body.consentimento).toBe(true);
    req.flush({ ...CONFIGURADA, modelo: 'novo-modelo' });
    fixture.detectChanges();
    expect(texto()).toContain('novo-modelo');
    expect(campo('chaveApi')).toBeNull();
  });

  it('cancelar a substituição volta à configuração sem enviar nada', () => {
    montar();
    carregar(200, CONFIGURADA);
    botao('Substituir')!.click();
    fixture.detectChanges();

    botao('Cancelar')!.click();
    fixture.detectChanges();

    http.expectNone(() => true);
    expect(campo('chaveApi')).toBeNull();
    expect(texto()).toContain('claude-teste');
  });

  it('testa a chave e mostra o resultado de sucesso', () => {
    montar();
    carregar(200, CONFIGURADA);

    botao('Testar')!.click();
    fixture.detectChanges();
    http
      .expectOne(`${URL}/teste`)
      .flush({ sucesso: true, mensagem: 'O provedor aceitou a chave.' });
    fixture.detectChanges();

    expect(texto()).toContain('O provedor aceitou a chave.');
  });

  it('testa a chave e mostra a recusa do provedor sem expor nada além da mensagem', () => {
    montar();
    carregar(200, CONFIGURADA);

    botao('Testar')!.click();
    fixture.detectChanges();
    http
      .expectOne(`${URL}/teste`)
      .flush({ message: 'O provedor recusou a chave.' }, { status: 400, statusText: 'x' });
    fixture.detectChanges();

    expect(texto()).toContain('O provedor recusou a chave.');
  });

  it('no limite de testes (429) pede para aguardar', () => {
    montar();
    carregar(200, CONFIGURADA);

    botao('Testar')!.click();
    fixture.detectChanges();
    http.expectOne(`${URL}/teste`).flush({ message: 'x' }, { status: 429, statusText: 'x' });
    fixture.detectChanges();

    expect(texto()).toContain('Muitos testes');
  });

  it('remover pede confirmação, apaga com DELETE e volta ao estado vazio', () => {
    montar();
    carregar(200, CONFIGURADA);

    botao('Remover')!.click();
    fixture.detectChanges();
    http.expectNone(() => true);
    expect(texto()).toContain('apaga a chave');

    (el().querySelector('app-confirm-dialog .btn-danger') as HTMLButtonElement).click();
    fixture.detectChanges();
    http.expectOne((r) => r.method === 'DELETE').flush(null, { status: 204, statusText: 'x' });
    fixture.detectChanges();

    expect(campo('chaveApi')).not.toBeNull();
    expect(botao('Remover')).toBeUndefined();
  });

  it('cancelar a remoção não envia nada', () => {
    montar();
    carregar(200, CONFIGURADA);
    botao('Remover')!.click();
    fixture.detectChanges();

    (el().querySelector('app-confirm-dialog .btn-outline') as HTMLButtonElement).click();
    fixture.detectChanges();

    http.expectNone(() => true);
    expect(texto()).toContain('claude-teste');
  });

  it('com a IA indisponível no ambiente (503) explica e não oferece o formulário', () => {
    montar();
    carregar(503, { message: 'A IA está indisponível neste ambiente.' });

    expect(texto()).toContain('A IA está indisponível neste ambiente.');
    expect(campo('chaveApi')).toBeNull();
  });

  it('com falha ao carregar mostra erro e permite tentar de novo', () => {
    montar();
    carregar(500);

    expect(texto()).toContain('Não foi possível carregar');
    botao('Tentar de novo')!.click();
    fixture.detectChanges();
    carregar(404);
    expect(campo('chaveApi')).not.toBeNull();
  });
});
