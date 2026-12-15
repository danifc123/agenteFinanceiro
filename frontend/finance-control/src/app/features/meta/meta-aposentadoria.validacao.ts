/** Mirrors the server rules of the retirement goal (backend/app/services/meta.py). */

export const IDADE_ATUAL_MINIMA = 18;
export const IDADE_ATUAL_MAXIMA = 80;
export const IDADE_DESEJADA_MAXIMA = 100;
const CASAS_DECIMAIS_RENDA = 2;
const DIGITOS_MAXIMOS_RENDA = 18;

const FORMATO_DATA = /^(\d{4})-(\d{2})-(\d{2})$/;
const FORMATO_INTEIRO = /^-?\d+$/;
const FORMATO_DECIMAL = /^-?\d+(\.\d+)?$/;

/** Raw field values as typed by the user. */
export interface MetaEntrada {
  dataNascimento: string;
  idadeDesejada: string;
  rendaMensalDesejada: string;
}

interface Data {
  ano: number;
  dia: number;
  mes: number;
}

function lerData(texto: string): Data | null {
  const m = FORMATO_DATA.exec(texto.trim());
  if (!m) return null;
  const data = { ano: Number(m[1]), mes: Number(m[2]), dia: Number(m[3]) };
  const real = new Date(data.ano, data.mes - 1, data.dia);
  const existe =
    real.getFullYear() === data.ano && real.getMonth() === data.mes - 1 && real.getDate() === data.dia;
  return existe ? data : null;
}

function emOrdem(a: Data, b: Data): number {
  return (a.ano - b.ano) || (a.mes - b.mes) || (a.dia - b.dia);
}

/** Completed years on `hoje`; a Feb 29 birthday is celebrated on Mar 1 in common years. */
function calcularIdade(nascimento: Data, hoje: Data): number {
  const aindaNaoFez = (hoje.mes - nascimento.mes || hoje.dia - nascimento.dia) < 0;
  return hoje.ano - nascimento.ano - (aindaNaoFez ? 1 : 0);
}

function digitosDaRenda(texto: string): number {
  const [inteira, decimal = ''] = texto.replace('-', '').split('.');
  return inteira.replace(/^0+(?=\d)/, '').length + decimal.length;
}

function validarRenda(texto: string): string[] {
  const renda = texto.trim();
  if (!FORMATO_DECIMAL.test(renda)) return ['Informe a renda mensal desejada.'];
  if (Number(renda) <= 0) {
    return [`A renda mensal desejada deve ser maior que zero (recebido: ${renda}).`];
  }
  const casas = renda.split('.')[1]?.length ?? 0;
  if (casas > CASAS_DECIMAIS_RENDA) {
    return [`A renda mensal desejada deve ter no máximo ${CASAS_DECIMAIS_RENDA} casas decimais.`];
  }
  if (digitosDaRenda(renda) > DIGITOS_MAXIMOS_RENDA) {
    return [`A renda mensal desejada deve ter no máximo ${DIGITOS_MAXIMOS_RENDA} dígitos.`];
  }
  return [];
}

/** Rules that need the current age; `idadeAtual` is null when the birth date is unusable. */
function validarIdadeDesejada(texto: string, idadeAtual: number | null): string[] {
  const entrada = texto.trim();
  if (!entrada) return ['Informe a idade desejada para se aposentar.'];
  if (!FORMATO_INTEIRO.test(entrada)) return ['A idade desejada deve ser um número inteiro.'];
  const desejada = Number(entrada);
  if (desejada > IDADE_DESEJADA_MAXIMA) {
    return [
      `A idade desejada para se aposentar deve ser de no máximo ${IDADE_DESEJADA_MAXIMA} anos (recebido: ${desejada}).`,
    ];
  }
  if (idadeAtual !== null && desejada <= idadeAtual) {
    return [`A idade desejada (${desejada}) deve ser maior que a idade atual (${idadeAtual}).`];
  }
  return [];
}

function validarNascimento(texto: string, hoje: Data): { erros: string[]; idadeAtual: number | null } {
  if (!texto.trim()) return { erros: ['Informe a data de nascimento.'], idadeAtual: null };
  const nascimento = lerData(texto);
  if (!nascimento) return { erros: ['Informe uma data de nascimento válida.'], idadeAtual: null };
  if (emOrdem(nascimento, hoje) > 0) {
    return {
      erros: [`A data de nascimento não pode estar no futuro (recebido: ${texto.trim()}).`],
      idadeAtual: null,
    };
  }
  const idadeAtual = calcularIdade(nascimento, hoje);
  const dentroDaFaixa = idadeAtual >= IDADE_ATUAL_MINIMA && idadeAtual <= IDADE_ATUAL_MAXIMA;
  return {
    erros: dentroDaFaixa
      ? []
      : [
          `A idade atual deve estar entre ${IDADE_ATUAL_MINIMA} e ${IDADE_ATUAL_MAXIMA} anos (calculada: ${idadeAtual}).`,
        ],
    idadeAtual,
  };
}

/** Error messages, in the server's order of rules; an empty list means the goal is valid. */
export function validarMeta(entrada: MetaEntrada, hoje: Date): string[] {
  const dataHoje: Data = { ano: hoje.getFullYear(), mes: hoje.getMonth() + 1, dia: hoje.getDate() };
  const nascimento = validarNascimento(entrada.dataNascimento, dataHoje);
  return [
    ...nascimento.erros,
    ...validarIdadeDesejada(entrada.idadeDesejada, nascimento.idadeAtual),
    ...validarRenda(entrada.rendaMensalDesejada),
  ];
}
