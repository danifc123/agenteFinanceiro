import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ChatService, PapelChat } from './chat.service';
import { apiConfig } from '../../core/config/api.config';

describe('ChatService', () => {
  let service: ChatService;
  let http: HttpTestingController;
  const base = `${apiConfig.apiUrl}/ia/chat`;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ChatService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('usa os valores numéricos do backend para os papéis', () => {
    expect(PapelChat.Usuario).toBe(0);
    expect(PapelChat.Assistente).toBe(1);
  });

  it('envia a pergunta com POST no corpo', () => {
    service.perguntar('Quanto gastei?').subscribe();

    const req = http.expectOne(base);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ pergunta: 'Quanto gastei?' });
    req.flush({});
  });

  it('busca o histórico com GET e apaga com DELETE', () => {
    service.historico().subscribe();
    const get = http.expectOne(`${base}/historico`);
    expect(get.request.method).toBe('GET');
    get.flush([]);

    service.apagarHistorico().subscribe();
    const del = http.expectOne(`${base}/historico`);
    expect(del.request.method).toBe('DELETE');
    del.flush(null, { status: 204, statusText: 'No Content' });
  });
});
