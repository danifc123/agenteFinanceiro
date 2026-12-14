import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ContaService } from './conta.service';
import { apiConfig } from '../config/api.config';

describe('ContaService', () => {
  let service: ContaService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ContaService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('envia DELETE para a conta do usuário com a senha no corpo', () => {
    let concluiu = false;

    service.excluir('id-do-usuario', 'Senha@123').subscribe(() => (concluiu = true));

    const req = http.expectOne(`${apiConfig.apiUrl}/usuarios/id-do-usuario`);
    expect(req.request.method).toBe('DELETE');
    expect(req.request.body).toEqual({ senha: 'Senha@123' });
    req.flush(null, { status: 204, statusText: 'No Content' });
    expect(concluiu).toBe(true);
  });

  it('não põe a senha na URL', () => {
    service.excluir('id-do-usuario', 'Senha@123').subscribe();

    const req = http.expectOne((r) => r.method === 'DELETE');
    expect(req.request.urlWithParams).not.toContain('Senha');
    req.flush(null, { status: 204, statusText: 'No Content' });
  });
});
