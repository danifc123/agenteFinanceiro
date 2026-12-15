import { ComponentFixture, TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { ChatComponent } from './chat.component';
import { MensagemChat, PapelChat, PropostaPlano } from './chat.service';
import { apiConfig } from '../../core/config/api.config';

const BASE = `${apiConfig.apiUrl}/ia`;
const AVISO =
  'Este assistente usa inteligência artificial e pode errar. As respostas são informativas e ' +
  'não substituem a orientação de um profissional financeiro ou de investimentos habilitado. ' +
  'Confira os valores antes de decidir.';
const CONFIGURADA = { modelo: 'm', provedor: 0, chaveFinal4: '1234' };

function msg(id: string, papel: PapelChat, conteudo: string): MensagemChat {
  return { id, papel, conteudo, criadoEm: '2026-12-14T10:00:00Z' };
}

const PROPOSTA: PropostaPlano = {
  nome: 'Casa própria',
  objetivo: 1,
  perfilRisco: 1,
  prazoAnos: 10,
  valorInicial: 5000,
  aporteMensal: 800,
  taxaAnual: 8,
};

function resposta(texto: string, verificada = true, propostaPlano: PropostaPlano | null = null) {
  return {
    resposta: texto,
    verificada,
    propostaPlano,
    periodo: { descricao: 'últimos 3 meses', inicio: '2026-09-14', fim: '2026-12-14', truncado: false },
  };
}

describe('ChatComponent', () => {
  let fixture: ComponentFixture<ChatComponent>;
  let http: HttpTestingController;

  function montar(): void {
    TestBed.configureTestingModule({
      imports: [ChatComponent],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(ChatComponent);
    fixture.detectChanges();
  }

  /** Responde as duas buscas iniciais: provedor e histórico. */
  function carregar(
    historico: MensagemChat[] = [],
    provedor: { status: number; corpo: object | null } = { status: 200, corpo: CONFIGURADA }
  ): void {
    const p = http.expectOne(`${BASE}/provedor`);
    if (provedor.status === 200) p.flush(provedor.corpo);
    else p.flush(provedor.corpo, { status: provedor.status, statusText: 'x' });
    http.expectOne(`${BASE}/chat/historico`).flush(historico);
    fixture.detectChanges();
  }

  const el = (): HTMLElement => fixture.nativeElement as HTMLElement;
  const texto = (): string => (el().textContent ?? '').replace(/\s+/g, ' ');
  const caixa = (): HTMLTextAreaElement => el().querySelector('#pergunta') as HTMLTextAreaElement;
  const enviar = (): HTMLButtonElement => el().querySelector('button[type=submit]') as HTMLButtonElement;
  const botao = (rotulo: string): HTMLButtonElement | undefined =>
    Array.from(el().querySelectorAll('button')).find((b) =>
      (b.textContent ?? '').trim().includes(rotulo)
    );

  function digitar(valor: string): void {
    caixa().value = valor;
    caixa().dispatchEvent(new Event('input'));
    fixture.detectChanges();
  }

  function perguntar(valor: string): void {
    digitar(valor);
    enviar().click();
    fixture.detectChanges();
  }

  afterEach(() => http.verify());

  it('mostra o aviso permanente, com o texto exato da spec, já na renderização inicial', () => {
    montar();

    expect(texto()).toContain(AVISO);
    const aviso = el().querySelector('.aviso-ia') as HTMLElement;
    expect(aviso.getAttribute('role')).toBe('note');
    carregar();
    expect(texto()).toContain(AVISO);
  });

  it('mostra carregando e depois o estado vazio quando não há conversas', () => {
    montar();
    expect(texto()).toContain('Carregando');

    carregar([]);

    expect(texto()).not.toContain('Carregando');
    expect(texto()).toContain('Nenhuma conversa ainda');
  });

  it('mostra o histórico em ordem, distinguindo quem falou', () => {
    montar();
    carregar([
      msg('1', PapelChat.Usuario, 'Quanto gastei?'),
      msg('2', PapelChat.Assistente, 'Você gastou R$ 150,00.'),
    ]);

    const itens = Array.from(el().querySelectorAll('.mensagem'));
    expect(itens.length).toBe(2);
    expect(itens[0].textContent).toContain('Quanto gastei?');
    expect(itens[0].getAttribute('aria-label')).toContain('Você');
    expect(itens[1].textContent).toContain('Você gastou R$ 150,00.');
    expect(itens[1].getAttribute('aria-label')).toContain('Assistente');
  });

  it('sem provedor cadastrado orienta a cadastrar e não deixa perguntar', () => {
    montar();
    carregar([], { status: 404, corpo: { message: 'Nenhuma configuração de IA cadastrada.' } });

    expect(texto()).toContain('Cadastre o seu provedor de IA');
    expect(el().querySelector('a[href="/app/ia"]')).not.toBeNull();
    expect(caixa().disabled).toBe(true);
  });

  it('com a IA indisponível no ambiente (503) explica e não deixa perguntar', () => {
    montar();
    carregar([], { status: 503, corpo: { message: 'A IA está indisponível neste ambiente.' } });

    expect(texto()).toContain('A IA está indisponível neste ambiente.');
    expect(caixa().disabled).toBe(true);
  });

  it('não envia pergunta vazia ou só com espaços', () => {
    montar();
    carregar();

    perguntar('   ');

    http.expectNone(`${BASE}/chat`);
  });

  it('envia a pergunta sem espaços sobrando, mostra pendente e bloqueia novo envio', () => {
    montar();
    carregar();

    perguntar('  Quanto gastei?  ');

    const req = http.expectOne(`${BASE}/chat`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ pergunta: 'Quanto gastei?' });
    expect(texto()).toContain('Quanto gastei?');
    expect(texto()).toContain('Pensando');
    expect(enviar().disabled).toBe(true);
    enviar().click();
    http.expectNone(`${BASE}/chat`);
    req.flush(resposta('Você gastou R$ 150,00.'));
  });

  it('ao receber a resposta mostra pergunta e resposta, esconde o pendente e limpa a caixa', () => {
    montar();
    carregar([msg('1', PapelChat.Usuario, 'Antiga')]);
    perguntar('Quanto gastei?');

    http.expectOne(`${BASE}/chat`).flush(resposta('Você gastou R$ 150,00.'));
    fixture.detectChanges();

    expect(texto()).toContain('Antiga');
    expect(texto()).toContain('Quanto gastei?');
    expect(texto()).toContain('Você gastou R$ 150,00.');
    expect(texto()).not.toContain('Pensando');
    expect(caixa().value).toBe('');
    expect(el().querySelectorAll('.mensagem').length).toBe(3);
  });

  it('resposta com números não confirmados leva o selo de aviso', () => {
    montar();
    carregar();
    perguntar('Quanto gastei?');

    http
      .expectOne(`${BASE}/chat`)
      .flush(resposta('Não consegui confirmar os valores. Receitas: R$ 100,00.', false));
    fixture.detectChanges();

    expect(texto()).toContain('Números não confirmados');
  });

  it('o selo aparece só na última resposta, não nas anteriores do histórico', () => {
    montar();
    carregar([
      msg('1', PapelChat.Usuario, 'Antiga'),
      msg('2', PapelChat.Assistente, 'Resposta antiga.'),
    ]);
    perguntar('Quanto gastei?');

    http.expectOne(`${BASE}/chat`).flush(resposta('Não consegui confirmar.', false));
    fixture.detectChanges();

    const selos = el().querySelectorAll('.selo');
    expect(selos.length).toBe(1);
    expect(selos[0].closest('.mensagem')?.textContent).toContain('Não consegui confirmar.');
  });

  it('resposta verificada não leva o selo', () => {
    montar();
    carregar();
    perguntar('Oi');

    http.expectOne(`${BASE}/chat`).flush(resposta('Olá!'));
    fixture.detectChanges();

    expect(texto()).not.toContain('Números não confirmados');
  });

  it('mostra a simulação rotulada exatamente como veio do servidor', () => {
    montar();
    carregar();
    perguntar('E se eu economizar mais?');
    const rotulada = '(Simulação, valores hipotéticos que não são dados seus: R$ 500,00 por mês)';

    http.expectOne(`${BASE}/chat`).flush(resposta(rotulada));
    fixture.detectChanges();

    expect(texto()).toContain(rotulada);
  });

  it('exibe HTML da resposta como texto, nunca como elemento', () => {
    montar();
    carregar();
    perguntar('Oi');
    const perigoso = '<img src=x onerror="alert(1)"><script>alert(2)</script>';

    http.expectOne(`${BASE}/chat`).flush(resposta(perigoso));
    fixture.detectChanges();

    expect(texto()).toContain(perigoso);
    expect(el().querySelector('img')).toBeNull();
    expect(el().querySelector('script')).toBeNull();
  });

  it('também exibe como texto o HTML do histórico', () => {
    montar();
    carregar([msg('1', PapelChat.Assistente, '<b onclick="x()">negrito</b>')]);

    expect(el().querySelector('.mensagem b')).toBeNull();
    expect(texto()).toContain('<b onclick="x()">negrito</b>');
  });

  it('com erro do servidor mostra a mensagem, mantém a pergunta na caixa e libera de novo', () => {
    montar();
    carregar();
    perguntar('Quanto gastei?');

    http
      .expectOne(`${BASE}/chat`)
      .flush({ message: 'O provedor recusou a chave.' }, { status: 400, statusText: 'x' });
    fixture.detectChanges();

    expect(texto()).toContain('O provedor recusou a chave.');
    expect(caixa().value).toBe('Quanto gastei?');
    expect(enviar().disabled).toBe(false);
    expect(texto()).not.toContain('Pensando');
    expect(el().querySelectorAll('.mensagem').length).toBe(0);
  });

  it('no limite de perguntas (429) mostra a mensagem do servidor', () => {
    montar();
    carregar();
    perguntar('Oi');

    http
      .expectOne(`${BASE}/chat`)
      .flush({ message: 'Limite de perguntas excedido. Tente em 30 s.' }, { status: 429, statusText: 'x' });
    fixture.detectChanges();

    expect(texto()).toContain('Limite de perguntas excedido');
  });

  it('com falha sem mensagem mostra um texto genérico', () => {
    montar();
    carregar();
    perguntar('Oi');

    http.expectOne(`${BASE}/chat`).flush(null, { status: 500, statusText: 'x' });
    fixture.detectChanges();

    expect(texto()).toContain('Não foi possível obter a resposta');
  });

  it('recusa pergunta com mais de 2000 caracteres sem enviar', () => {
    montar();
    carregar();

    perguntar('a'.repeat(2001));

    http.expectNone(`${BASE}/chat`);
    expect(texto()).toContain('2000 caracteres');
  });

  it('a caixa tem rótulo, limite de 2000 e Enter envia enquanto Shift+Enter não', () => {
    montar();
    carregar();
    expect(el().querySelector('label[for=pergunta]')).not.toBeNull();
    expect(caixa().maxLength).toBe(2000);
    digitar('Oi');

    caixa().dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', shiftKey: true }));
    fixture.detectChanges();
    http.expectNone(`${BASE}/chat`);

    caixa().dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }));
    fixture.detectChanges();
    http.expectOne(`${BASE}/chat`).flush(resposta('Olá!'));
  });

  it('apagar o histórico pede confirmação, apaga com DELETE e volta ao vazio', () => {
    montar();
    carregar([msg('1', PapelChat.Usuario, 'Oi')]);

    botao('Apagar histórico')!.click();
    fixture.detectChanges();
    http.expectNone((r) => r.method === 'DELETE');
    expect(texto()).toContain('não pode ser desfeito');

    (el().querySelector('app-confirm-dialog .btn-danger') as HTMLButtonElement).click();
    fixture.detectChanges();
    http
      .expectOne((r) => r.method === 'DELETE' && r.url === `${BASE}/chat/historico`)
      .flush(null, { status: 204, statusText: 'x' });
    fixture.detectChanges();

    expect(texto()).toContain('Nenhuma conversa ainda');
    expect(el().querySelectorAll('.mensagem').length).toBe(0);
  });

  it('cancelar a exclusão do histórico não envia nada', () => {
    montar();
    carregar([msg('1', PapelChat.Usuario, 'Oi')]);
    botao('Apagar histórico')!.click();
    fixture.detectChanges();

    (el().querySelector('app-confirm-dialog .btn-outline') as HTMLButtonElement).click();
    fixture.detectChanges();

    http.expectNone((r) => r.method === 'DELETE');
    expect(texto()).toContain('Oi');
  });

  it('com falha ao carregar o histórico mostra erro e permite tentar de novo', () => {
    montar();
    http.expectOne(`${BASE}/provedor`).flush(CONFIGURADA);
    http.expectOne(`${BASE}/chat/historico`).flush(null, { status: 500, statusText: 'x' });
    fixture.detectChanges();

    expect(texto()).toContain('Não foi possível carregar o histórico');
    botao('Tentar de novo')!.click();
    fixture.detectChanges();
    http.expectOne(`${BASE}/chat/historico`).flush([]);
    fixture.detectChanges();
    expect(texto()).toContain('Nenhuma conversa ainda');
  });

  it('o aviso permanece visível em todos os estados', () => {
    montar();
    carregar([], { status: 404, corpo: null });
    expect(texto()).toContain(AVISO);
  });

  describe('proposta de plano', () => {
    const cartao = (): HTMLElement | null => el().querySelector('.proposta');

    function comProposta(): void {
      montar();
      carregar();
      perguntar('Monte um plano para mim');
      http.expectOne(`${BASE}/chat`).flush(resposta('Segue a proposta.', true, PROPOSTA));
      fixture.detectChanges();
    }

    it('mostra o cartão com os valores e o rótulo de taxa hipotética', () => {
      comProposta();

      expect(cartao()).not.toBeNull();
      expect(texto()).toContain('Casa própria');
      expect(texto()).toContain('Médio prazo');
      expect(texto()).toContain('Moderado');
      expect(texto()).toContain('10 anos');
      expect(texto()).toContain('5.000,00');
      expect(texto()).toContain('800,00');
      expect(texto()).toContain('8% ao ano');
      expect(texto()).toContain('hipotética');
      expect(texto()).toContain('não é garantia de retorno');
      expect(botao('Salvar plano')).toBeDefined();
      expect(botao('Descartar')).toBeDefined();
    });

    it('não mostra cartão quando a resposta não traz proposta', () => {
      montar();
      carregar();
      perguntar('Oi');
      http.expectOne(`${BASE}/chat`).flush(resposta('Olá.'));
      fixture.detectChanges();

      expect(cartao()).toBeNull();
    });

    it('não cria nada só por mostrar a proposta', () => {
      comProposta();

      http.expectNone(`${apiConfig.apiUrl}/planos-investimento`);
    });

    it('salvar cria o plano com os valores do cartão e confirma o sucesso', () => {
      comProposta();

      botao('Salvar plano')!.click();
      fixture.detectChanges();

      const req = http.expectOne(`${apiConfig.apiUrl}/planos-investimento`);
      expect(req.request.method).toBe('POST');
      expect(req.request.body).toEqual(PROPOSTA);
      expect(botao('Salvando')?.disabled).toBe(true);
      req.flush({ ...PROPOSTA, id: 'p1', criadoEm: '2026-12-15T10:00:00Z' });
      fixture.detectChanges();

      expect(texto()).toContain('Plano salvo');
      expect(el().querySelector('a[href="/app/planos-investimento"]')).not.toBeNull();
      expect(botao('Salvar plano')).toBeUndefined();
    });

    it('não permite salvar duas vezes enquanto a primeira chamada está em andamento', () => {
      comProposta();
      const salvar = botao('Salvar plano')!;

      salvar.click();
      salvar.click();
      fixture.detectChanges();

      const reqs = http.match(`${apiConfig.apiUrl}/planos-investimento`);
      expect(reqs.length).toBe(1);
      reqs[0].flush({ ...PROPOSTA, id: 'p1', criadoEm: '2026-12-15T10:00:00Z' });
    });

    it('descartar remove o cartão sem criar plano', () => {
      comProposta();

      botao('Descartar')!.click();
      fixture.detectChanges();

      expect(cartao()).toBeNull();
      http.expectNone(`${apiConfig.apiUrl}/planos-investimento`);
    });

    it('se o servidor recusar, mostra o erro e mantém o cartão para nova tentativa', () => {
      comProposta();

      botao('Salvar plano')!.click();
      http
        .expectOne(`${apiConfig.apiUrl}/planos-investimento`)
        .flush({ message: 'Informe um prazo válido.' }, { status: 400, statusText: 'x' });
      fixture.detectChanges();

      expect(el().querySelector('.proposta [role=alert]')?.textContent).toContain(
        'Informe um prazo válido.'
      );
      expect(botao('Salvar plano')?.disabled).toBe(false);
    });

    it('uma nova resposta sem proposta tira o cartão anterior', () => {
      comProposta();

      perguntar('Outra coisa');
      http.expectOne(`${BASE}/chat`).flush(resposta('Claro.'));
      fixture.detectChanges();

      expect(cartao()).toBeNull();
    });

    it('apagar o histórico também remove o cartão', () => {
      comProposta();

      botao('Apagar histórico')!.click();
      fixture.detectChanges();
      (el().querySelector('app-confirm-dialog .btn-danger') as HTMLButtonElement).click();
      http.expectOne(`${BASE}/chat/historico`).flush(null, { status: 204, statusText: 'x' });
      fixture.detectChanges();

      expect(cartao()).toBeNull();
    });
  });

  describe('experiência do chat', () => {
    afterEach(() => vi.useRealTimers());

    const indicador = (): HTMLElement | null => el().querySelector('.carregando');

    it('ao enviar limpa a caixa e mostra o balão animado do assistente', () => {
      montar();
      carregar();

      perguntar('Quanto gastei?');

      expect(caixa().value).toBe('');
      expect(texto()).toContain('Quanto gastei?');
      expect(indicador()?.getAttribute('role')).toBe('status');
      expect(indicador()?.textContent).toContain('Pensando');
      expect(indicador()?.querySelector('.pontos')).not.toBeNull();
      expect(texto()).not.toContain('Isso pode levar alguns segundos');
      http.expectOne(`${BASE}/chat`).flush(resposta('Olá'));
    });

    it('depois de 8 segundos sem resposta avisa que pode levar alguns segundos', () => {
      vi.useFakeTimers();
      montar();
      carregar();
      perguntar('Quanto gastei?');

      vi.advanceTimersByTime(7999);
      fixture.detectChanges();
      expect(texto()).not.toContain('Isso pode levar alguns segundos');

      vi.advanceTimersByTime(1);
      fixture.detectChanges();
      expect(indicador()?.textContent).toContain('Isso pode levar alguns segundos');
      http.expectOne(`${BASE}/chat`).flush(resposta('Olá'));
      fixture.detectChanges();
      expect(indicador()).toBeNull();
    });

    it('o aviso de demora não aparece numa pergunta seguinte', () => {
      vi.useFakeTimers();
      montar();
      carregar();
      perguntar('Primeira');
      vi.advanceTimersByTime(8000);
      http.expectOne(`${BASE}/chat`).flush(resposta('Ok'));
      fixture.detectChanges();

      perguntar('Segunda');
      fixture.detectChanges();

      expect(texto()).not.toContain('Isso pode levar alguns segundos');
      http.expectOne(`${BASE}/chat`).flush(resposta('Ok'));
    });

    it('com erro devolve a pergunta à caixa, mas não apaga o que foi digitado enquanto esperava', () => {
      montar();
      carregar();
      perguntar('Primeira');
      digitar('Segunda');

      http.expectOne(`${BASE}/chat`).flush({ message: 'Falhou.' }, { status: 400, statusText: 'x' });
      fixture.detectChanges();

      expect(caixa().value).toBe('Segunda');
      expect(indicador()).toBeNull();
    });

    it('mostra a resposta do assistente formatada e a mensagem do usuário como texto simples', () => {
      montar();
      carregar([
        msg('1', PapelChat.Usuario, 'use **negrito**'),
        msg('2', PapelChat.Assistente, '**Reserva de emergência**\n\n- Tesouro Selic\n- CDB'),
      ]);

      const [minha, resposta] = Array.from(el().querySelectorAll('.mensagem'));
      expect(minha.querySelector('.texto')?.textContent).toBe('use **negrito**');
      expect(minha.querySelector('.texto strong')).toBeNull();
      expect(resposta.querySelector('app-markdown strong')?.textContent).toBe('Reserva de emergência');
      expect(resposta.querySelectorAll('li')).toHaveLength(2);
    });

    it('o botão de enviar tem nome acessível e fica bloqueado enquanto espera', () => {
      montar();
      carregar();

      expect(enviar().getAttribute('aria-label')).toBe('Enviar');
      perguntar('Oi');
      expect(enviar().disabled).toBe(true);
      http.expectOne(`${BASE}/chat`).flush(resposta('Olá'));
    });

    it('o contador só aparece perto do limite', () => {
      montar();
      carregar();

      digitar('a'.repeat(100));
      expect(el().querySelector('.contador')).toBeNull();

      digitar('a'.repeat(1800));
      expect(el().querySelector('.contador')?.textContent).toContain('1800/2000');
    });

    it('o cabeçalho fica fora da lista que rola, com o botão de apagar', () => {
      montar();
      carregar([msg('1', PapelChat.Usuario, 'Oi')]);

      const cabecalho = el().querySelector('.cabecalho') as HTMLElement;
      const conversa = el().querySelector('.conversa') as HTMLElement;
      expect(cabecalho.textContent).toContain('Assistente');
      expect(cabecalho.textContent).toContain('Apagar histórico');
      expect(conversa.contains(cabecalho)).toBe(false);
      expect(conversa.contains(caixa())).toBe(false);
    });

    describe('sugestões', () => {
      const sugestoes = (): HTMLButtonElement[] =>
        Array.from(el().querySelectorAll<HTMLButtonElement>('.sugestao'));

      it('no estado vazio mostra sugestões e clicar envia a pergunta', () => {
        montar();
        carregar();

        expect(sugestoes().length).toBeGreaterThanOrEqual(3);
        const primeira = sugestoes()[0];
        const pergunta = (primeira.textContent ?? '').trim();
        primeira.click();
        fixture.detectChanges();

        expect(http.expectOne(`${BASE}/chat`).request.body).toEqual({ pergunta });
        expect(sugestoes()).toHaveLength(0);
      });

      it('com conversa no histórico não mostra sugestões', () => {
        montar();
        carregar([msg('1', PapelChat.Usuario, 'Oi')]);

        expect(sugestoes()).toHaveLength(0);
      });

      it('sem provedor cadastrado não mostra sugestões', () => {
        montar();
        carregar([], { status: 404, corpo: { message: 'Nenhuma configuração de IA cadastrada.' } });

        expect(sugestoes()).toHaveLength(0);
      });
    });
  });

  describe('pesquisa na internet', () => {
    const chave = (): HTMLButtonElement =>
      el().querySelector('button.chave-pesquisa') as HTMLButtonElement;
    const fontes = (): HTMLAnchorElement[] =>
      Array.from(el().querySelectorAll<HTMLAnchorElement>('.fontes a'));
    const quadro = (): HTMLIFrameElement | null =>
      el().querySelector<HTMLIFrameElement>('iframe.sugestoes-google');

    function respostaDePesquisa(
      fontesDaResposta: { titulo: string; url: string }[],
      sugestoesBusca: string | null = null
    ) {
      return {
        ...resposta('A Selic está alta.\n\n---\n\n*Pesquisa na internet em 14/12/2026.*'),
        periodo: null,
        pesquisaNaInternet: true,
        fontes: fontesDaResposta,
        sugestoesBusca,
      };
    }

    it('a chave começa desligada, tem nome acessível e explica o que é enviado', () => {
      montar();
      carregar();

      expect(chave().getAttribute('aria-pressed')).toBe('false');
      expect(chave().textContent).toContain('Pesquisar na internet');
      expect(texto()).not.toContain('não são enviados');

      chave().click();
      fixture.detectChanges();

      expect(chave().getAttribute('aria-pressed')).toBe('true');
      expect(texto()).toContain('Envia só a sua pergunta');
      expect(texto()).toContain('seus dados financeiros não são enviados');
    });

    it('com a chave ligada o pedido leva pesquisarNaInternet e a chave desliga ao enviar', () => {
      montar();
      carregar();
      chave().click();
      fixture.detectChanges();

      perguntar('Como está a Selic?');

      const req = http.expectOne(`${BASE}/chat`);
      expect(req.request.body).toEqual({ pergunta: 'Como está a Selic?', pesquisarNaInternet: true });
      expect(chave().getAttribute('aria-pressed')).toBe('false');
      req.flush(respostaDePesquisa([]));
    });

    it('sem a chave o pedido não leva o campo', () => {
      montar();
      carregar();

      perguntar('Oi');

      const req = http.expectOne(`${BASE}/chat`);
      expect(req.request.body).toEqual({ pergunta: 'Oi' });
      req.flush(resposta('Olá'));
    });

    it('enquanto pesquisa o balão diz que está pesquisando na internet', () => {
      montar();
      carregar();
      chave().click();
      fixture.detectChanges();

      perguntar('Como está a Selic?');

      expect(el().querySelector('.carregando')?.textContent).toContain('Pesquisando na internet');
      http.expectOne(`${BASE}/chat`).flush(respostaDePesquisa([]));
    });

    it('mostra as fontes como links que abrem em nova aba sem expor a página', () => {
      montar();
      carregar();
      perguntar('Selic?');

      http.expectOne(`${BASE}/chat`).flush(
        respostaDePesquisa([
          { titulo: 'bcb.gov.br', url: 'https://exemplo.com/a' },
          { titulo: 'tesourodireto.com.br', url: 'https://exemplo.com/b' },
        ])
      );
      fixture.detectChanges();

      expect(fontes().map((a) => a.textContent?.trim())).toEqual(['bcb.gov.br', 'tesourodireto.com.br']);
      expect(fontes()[0].getAttribute('href')).toBe('https://exemplo.com/a');
      expect(fontes()[0].getAttribute('target')).toBe('_blank');
      expect(fontes()[0].getAttribute('rel')).toBe('noopener noreferrer nofollow');
    });

    it('não cria link para endereço que não é http ou https', () => {
      montar();
      carregar();
      perguntar('Selic?');

      http.expectOne(`${BASE}/chat`).flush(
        respostaDePesquisa([
          { titulo: 'ruim', url: 'javascript:alert(1)' },
          { titulo: 'bom', url: 'https://exemplo.com/ok' },
        ])
      );
      fixture.detectChanges();

      expect(fontes().map((a) => a.textContent?.trim())).toEqual(['bom']);
    });

    it('exibe as sugestões de busca do Google num quadro isolado', () => {
      montar();
      carregar();
      perguntar('Selic?');

      http.expectOne(`${BASE}/chat`).flush(
        respostaDePesquisa([], '<style>.x{color:red}</style><div class="x">Google</div>')
      );
      fixture.detectChanges();

      const sandbox = quadro()?.getAttribute('sandbox') ?? '';
      expect(quadro()?.getAttribute('title')).toBe('Sugestões de busca do Google');
      expect(sandbox).not.toContain('allow-scripts');
      expect(sandbox).not.toContain('allow-same-origin');
      expect(quadro()?.getAttribute('srcdoc')).toContain('<div class="x">Google</div>');
      expect(el().querySelector('.mensagem style')).toBeNull();
    });

    it('sem sugestões não cria o quadro', () => {
      montar();
      carregar();
      perguntar('Selic?');

      http.expectOne(`${BASE}/chat`).flush(respostaDePesquisa([{ titulo: 'a', url: 'https://x.example' }]));
      fixture.detectChanges();

      expect(quadro()).toBeNull();
    });

    it('uma pergunta normal depois tira as fontes e o quadro da pesquisa anterior', () => {
      montar();
      carregar();
      perguntar('Selic?');
      http.expectOne(`${BASE}/chat`).flush(
        respostaDePesquisa([{ titulo: 'a', url: 'https://x.example' }], '<div>G</div>')
      );
      fixture.detectChanges();

      perguntar('Oi');
      http.expectOne(`${BASE}/chat`).flush(resposta('Olá'));
      fixture.detectChanges();

      expect(fontes()).toHaveLength(0);
      expect(quadro()).toBeNull();
    });

    it('a resposta de pesquisa aparece formatada, sem link clicável vindo do texto', () => {
      montar();
      carregar();
      perguntar('Selic?');

      http.expectOne(`${BASE}/chat`).flush(respostaDePesquisa([]));
      fixture.detectChanges();

      expect(el().querySelector('.mensagem hr')).not.toBeNull();
      expect(el().querySelector('.mensagem em')?.textContent).toContain('Pesquisa na internet');
    });

    it('com erro da pesquisa mostra a mensagem do servidor e a chave volta a ficar desligada', () => {
      montar();
      carregar();
      chave().click();
      fixture.detectChanges();
      perguntar('Selic?');

      http
        .expectOne(`${BASE}/chat`)
        .flush(
          { message: 'O seu provedor de IA não oferece pesquisa na internet.' },
          { status: 400, statusText: 'x' }
        );
      fixture.detectChanges();

      expect(texto()).toContain('não oferece pesquisa na internet');
      expect(caixa().value).toBe('Selic?');
      expect(chave().getAttribute('aria-pressed')).toBe('false');
    });

    it('sem provedor cadastrado a chave fica desabilitada', () => {
      montar();
      carregar([], { status: 404, corpo: { message: 'Nenhuma configuração de IA cadastrada.' } });

      expect(chave().disabled).toBe(true);
    });
  });
});
