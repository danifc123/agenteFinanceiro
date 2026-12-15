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

  it('devolve a proposta de plano da resposta quando existe', () => {
    let proposta: unknown;
    service.perguntar('Monte um plano').subscribe((r) => (proposta = r.propostaPlano));

    http.expectOne(base).flush({
      resposta: 'Segue.',
      verificada: true,
      periodo: { descricao: 'x', inicio: '2026-09-14', fim: '2026-12-14', truncado: false },
      propostaPlano: {
        nome: 'Casa', objetivo: 1, perfilRisco: 1, prazoAnos: 10,
        valorInicial: 5000, aporteMensal: 800, taxaAnual: 8,
      },
    });

    expect(proposta).toEqual({
      nome: 'Casa', objetivo: 1, perfilRisco: 1, prazoAnos: 10,
      valorInicial: 5000, aporteMensal: 800, taxaAnual: 8,
    });
  });

  it('perguntar com pesquisa envia pesquisarNaInternet e sem pesquisa não envia o campo', () => {
    service.perguntar('Selic?', true).subscribe();
    const comPesquisa = http.expectOne(`${apiConfig.apiUrl}/ia/chat`);
    expect(comPesquisa.request.body).toEqual({ pergunta: 'Selic?', pesquisarNaInternet: true });
    comPesquisa.flush({});

    service.perguntar('Oi').subscribe();
    const semPesquisa = http.expectOne(`${apiConfig.apiUrl}/ia/chat`);
    expect(semPesquisa.request.body).toEqual({ pergunta: 'Oi' });
    semPesquisa.flush({});
  });
});
