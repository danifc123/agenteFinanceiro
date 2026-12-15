import { validarMeta } from './meta-aposentadoria.validacao';

// Local date, as the form uses the browser's calendar day.
const HOJE = new Date(2026, 11, 14);

describe('validarMeta', () => {
  const validar = (nascimento: string, desejada: string, renda: string): string[] =>
    validarMeta({ dataNascimento: nascimento, idadeDesejada: desejada, rendaMensalDesejada: renda }, HOJE);

  it('aceita uma meta válida (35 anos, aposentar aos 55, R$ 8.000,00)', () => {
    expect(validar('1991-12-14', '55', '8000')).toEqual([]);
  });

  it('pede os três campos quando estão vazios', () => {
    expect(validar('', '', '')).toEqual([
      'Informe a data de nascimento.',
      'Informe a idade desejada para se aposentar.',
      'Informe a renda mensal desejada.',
    ]);
  });

  it('recusa data de nascimento no futuro com a mensagem do servidor', () => {
    expect(validar('2026-12-15', '55', '8000')).toContain(
      'A data de nascimento não pode estar no futuro (recebido: 2026-12-15).'
    );
  });

  it('aceita nascimento hoje como não futuro (mas fora da faixa de idade)', () => {
    const erros = validar('2026-12-14', '55', '8000');
    expect(erros.some((e) => e.includes('no futuro'))).toBe(false);
    expect(erros).toContain('A idade atual deve estar entre 18 e 80 anos (calculada: 0).');
  });

  it('idade atual: 18 anos completos hoje passa e 17 anos e 364 dias falha', () => {
    expect(validar('2008-12-14', '30', '1')).toEqual([]);
    expect(validar('2008-12-15', '30', '1')).toEqual([
      'A idade atual deve estar entre 18 e 80 anos (calculada: 17).',
    ]);
  });

  it('idade atual: 80 passa e 81 falha', () => {
    expect(validar('1946-12-14', '100', '1')).toEqual([]);
    expect(validar('1945-12-14', '100', '1')).toEqual([
      'A idade atual deve estar entre 18 e 80 anos (calculada: 81).',
    ]);
  });

  it('idade desejada: 100 passa e 101 falha com o máximo', () => {
    expect(validar('1991-12-14', '100', '1')).toEqual([]);
    expect(validar('1991-12-14', '101', '1')).toEqual([
      'A idade desejada para se aposentar deve ser de no máximo 100 anos (recebido: 101).',
    ]);
  });

  it('idade desejada igual ou menor que a atual falha, maior em um ano passa', () => {
    const regra = (d: number): string =>
      `A idade desejada (${d}) deve ser maior que a idade atual (35).`;
    expect(validar('1991-12-14', '35', '1')).toEqual([regra(35)]);
    expect(validar('1991-12-14', '34', '1')).toEqual([regra(34)]);
    expect(validar('1991-12-14', '36', '1')).toEqual([]);
  });

  it('renda zero ou negativa falha com a mensagem do servidor', () => {
    expect(validar('1991-12-14', '55', '0')).toEqual([
      'A renda mensal desejada deve ser maior que zero (recebido: 0).',
    ]);
    expect(validar('1991-12-14', '55', '-10')).toEqual([
      'A renda mensal desejada deve ser maior que zero (recebido: -10).',
    ]);
  });

  it('renda mínima de R$ 0,01 passa; mais de duas casas decimais falha', () => {
    expect(validar('1991-12-14', '55', '0.01')).toEqual([]);
    expect(validar('1991-12-14', '55', '0.001')).toEqual([
      'A renda mensal desejada deve ter no máximo 2 casas decimais.',
    ]);
  });

  it('renda com mais de 18 dígitos falha', () => {
    expect(validar('1991-12-14', '55', '1234567890123456.78')).toEqual([]);
    expect(validar('1991-12-14', '55', '12345678901234567.89')).toEqual([
      'A renda mensal desejada deve ter no máximo 18 dígitos.',
    ]);
  });

  it('renda não numérica e idade desejada não inteira falham', () => {
    expect(validar('1991-12-14', '55', 'abc')).toEqual(['Informe a renda mensal desejada.']);
    expect(validar('1991-12-14', '55.5', '1')).toEqual([
      'A idade desejada deve ser um número inteiro.',
    ]);
  });

  it('nascimento em 29 de fevereiro conta aniversário só em 1º de março nos anos comuns', () => {
    // On 2026-02-28 someone born 2008-02-29 is still 17.
    const erros = validarMeta(
      { dataNascimento: '2008-02-29', idadeDesejada: '30', rendaMensalDesejada: '1' },
      new Date(2026, 1, 28)
    );
    expect(erros).toEqual(['A idade atual deve estar entre 18 e 80 anos (calculada: 17).']);
    const ok = validarMeta(
      { dataNascimento: '2008-02-29', idadeDesejada: '30', rendaMensalDesejada: '1' },
      new Date(2026, 2, 1)
    );
    expect(ok).toEqual([]);
  });
});
