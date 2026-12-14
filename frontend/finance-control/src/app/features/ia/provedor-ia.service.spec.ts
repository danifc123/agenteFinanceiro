import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ProvedorIAService, TipoProvedorIA } from './provedor-ia.service';
import { apiConfig } from '../../core/config/api.config';

const FORM = {
  provedor: TipoProvedorIA.Anthropic,
  modelo: 'm',
  chaveApi: 'sk-x',
  enderecoBase: null,
  consentimento: true,
};

describe('ProvedorIAService', () => {
  let service: ProvedorIAService;
  let http: HttpTestingController;
  const url = `${apiConfig.apiUrl}/ia/provedor`;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ProvedorIAService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('usa os valores numéricos do backend para os provedores', () => {
    expect(TipoProvedorIA.Anthropic).toBe(0);
    expect(TipoProvedorIA.Google).toBe(1);
    expect(TipoProvedorIA.OpenAI).toBe(2);
    expect(TipoProvedorIA.Generico).toBe(3);
  });

  it('obtém a configuração com GET', () => {
    service.obter().subscribe();
    const req = http.expectOne(url);
    expect(req.request.method).toBe('GET');
    req.flush({});
  });

  it('cadastra com POST e substitui com PUT, levando a chave só no corpo', () => {
    service.cadastrar(FORM).subscribe();
    const post = http.expectOne((r) => r.method === 'POST');
    expect(post.request.url).toBe(url);
    expect(post.request.body).toEqual(FORM);
    expect(post.request.urlWithParams).not.toContain('sk-x');
    post.flush({});

    service.substituir(FORM).subscribe();
    const put = http.expectOne((r) => r.method === 'PUT');
    expect(put.request.url).toBe(url);
    expect(put.request.body).toEqual(FORM);
    put.flush({});
  });

  it('remove com DELETE e testa com POST em /teste', () => {
    service.remover().subscribe();
    http.expectOne((r) => r.method === 'DELETE' && r.url === url).flush(null);

    service.testar().subscribe();
    const teste = http.expectOne(`${url}/teste`);
    expect(teste.request.method).toBe('POST');
    teste.flush({ sucesso: true, mensagem: 'ok' });
  });
});
