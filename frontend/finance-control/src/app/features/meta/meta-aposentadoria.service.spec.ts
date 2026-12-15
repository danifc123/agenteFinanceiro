import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { MetaAposentadoriaService } from './meta-aposentadoria.service';
import { apiConfig } from '../../core/config/api.config';

const FORM = {
  dataNascimento: '1990-05-20',
  idadeDesejada: 60,
  rendaMensalDesejada: 8000,
};

describe('MetaAposentadoriaService', () => {
  let service: MetaAposentadoriaService;
  let http: HttpTestingController;
  const url = `${apiConfig.apiUrl}/meta-aposentadoria`;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(MetaAposentadoriaService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('obtém a meta com GET', () => {
    service.obter().subscribe();
    const req = http.expectOne(url);
    expect(req.request.method).toBe('GET');
    req.flush({});
  });

  it('cadastra com POST levando os três campos no corpo', () => {
    service.cadastrar(FORM).subscribe();
    const req = http.expectOne(url);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(FORM);
    req.flush({});
  });

  it('atualiza com PUT levando os três campos no corpo', () => {
    service.atualizar(FORM).subscribe();
    const req = http.expectOne(url);
    expect(req.request.method).toBe('PUT');
    expect(req.request.body).toEqual(FORM);
    req.flush({});
  });

  it('apaga com DELETE', () => {
    service.apagar().subscribe();
    const req = http.expectOne(url);
    expect(req.request.method).toBe('DELETE');
    req.flush(null, { status: 204, statusText: 'No Content' });
  });
});
