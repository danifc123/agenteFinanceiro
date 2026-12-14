import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { vi } from 'vitest';
import { ExcluirContaComponent } from './excluir-conta.component';
import { AuthService, UsuarioResponse } from '../../core/services/auth.service';
import { apiConfig } from '../../core/config/api.config';

const NORMAL: UsuarioResponse = {
  id: 'u1',
  nome: 'Ana',
  email: 'ana@exemplo.com',
  tipoUsuario: 0,
  dataCriacao: '2026-01-01T00:00:00Z',
};

describe('ExcluirContaComponent', () => {
  let fixture: ComponentFixture<ExcluirContaComponent>;
  let http: HttpTestingController;
  let logout: ReturnType<typeof vi.fn>;

  function montar(usuario: UsuarioResponse | null = NORMAL): void {
    logout = vi.fn();
    TestBed.configureTestingModule({
      imports: [ExcluirContaComponent],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: AuthService, useValue: { usuario: () => usuario, logout } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(ExcluirContaComponent);
    fixture.detectChanges();
  }

  const texto = (): string => fixture.nativeElement.textContent as string;
  const botao = (): HTMLButtonElement => fixture.nativeElement.querySelector('button[type=submit]');
  const campo = (): HTMLInputElement => fixture.nativeElement.querySelector('input[type=password]');

  function digitarSenha(valor: string): void {
    campo().value = valor;
    campo().dispatchEvent(new Event('input'));
    fixture.detectChanges();
  }

  function confirmar(): void {
    botao().click();
    fixture.detectChanges();
  }

  afterEach(() => http.verify());

  it('avisa que a exclusão é irreversível e apaga tudo, antes de pedir a senha', () => {
    montar();

    expect(texto()).toContain('irreversível');
    expect(texto()).toContain('histórico de conversas');
    expect(campo()).not.toBeNull();
    expect(campo().autocomplete).toBe('current-password');
  });

  it('não envia nada sem a senha e mostra que ela é obrigatória', () => {
    montar();

    confirmar();

    http.expectNone(() => true);
    expect(texto()).toContain('Informe sua senha');
    expect(logout).not.toHaveBeenCalled();
  });

  it('exclui a conta com a senha informada e encerra a sessão ao concluir', () => {
    montar();
    digitarSenha('Senha@123');

    confirmar();

    const req = http.expectOne(`${apiConfig.apiUrl}/usuarios/u1`);
    expect(req.request.method).toBe('DELETE');
    expect(req.request.body).toEqual({ senha: 'Senha@123' });
    expect(logout).not.toHaveBeenCalled();
    req.flush(null, { status: 204, statusText: 'No Content' });
    expect(logout).toHaveBeenCalledTimes(1);
  });

  it('impede um segundo envio enquanto a exclusão está em andamento', () => {
    montar();
    digitarSenha('Senha@123');

    confirmar();

    expect(botao().disabled).toBe(true);
    confirmar();
    http.expectOne(`${apiConfig.apiUrl}/usuarios/u1`).flush(null, { status: 204, statusText: 'x' });
  });

  it('com a senha errada mostra a mensagem do servidor, mantém a sessão e permite tentar de novo', () => {
    montar();
    digitarSenha('errada');
    confirmar();

    http
      .expectOne(`${apiConfig.apiUrl}/usuarios/u1`)
      .flush({ message: 'A senha não confere.' }, { status: 400, statusText: 'Bad Request' });
    fixture.detectChanges();

    expect(texto()).toContain('A senha não confere.');
    expect(logout).not.toHaveBeenCalled();
    expect(botao().disabled).toBe(false);
  });

  it('com o limite de tentativas excedido (429) pede para aguardar', () => {
    montar();
    digitarSenha('qualquer');
    confirmar();

    http
      .expectOne(`${apiConfig.apiUrl}/usuarios/u1`)
      .flush({ message: 'x' }, { status: 429, statusText: 'Too Many Requests' });
    fixture.detectChanges();

    expect(texto()).toContain('Muitas tentativas');
    expect(logout).not.toHaveBeenCalled();
  });

  it('com falha inesperada mostra mensagem genérica e não encerra a sessão', () => {
    montar();
    digitarSenha('Senha@123');
    confirmar();

    http
      .expectOne(`${apiConfig.apiUrl}/usuarios/u1`)
      .flush(null, { status: 500, statusText: 'Server Error' });
    fixture.detectChanges();

    expect(texto()).toContain('Não foi possível excluir a conta');
    expect(logout).not.toHaveBeenCalled();
  });

  it('não repete a senha digitada na tela depois de um erro', () => {
    montar();
    digitarSenha('SenhaSecreta1');
    confirmar();

    http
      .expectOne(`${apiConfig.apiUrl}/usuarios/u1`)
      .flush({ message: 'A senha não confere.' }, { status: 400, statusText: 'Bad Request' });
    fixture.detectChanges();

    expect(texto()).not.toContain('SenhaSecreta1');
  });

  it('para o Root não oferece a exclusão e explica o motivo', () => {
    montar({ ...NORMAL, tipoUsuario: 1 });

    expect(campo()).toBeNull();
    expect(texto()).toContain('Root');
    expect(texto()).toContain('não pode ser excluída');
  });
});
