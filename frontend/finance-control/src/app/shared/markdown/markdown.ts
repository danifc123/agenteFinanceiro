/**
 * Leitor de markdown para as respostas do assistente.
 *
 * Devolve uma árvore de dados (blocos e trechos), nunca HTML. Quem exibe usa componentes do Angular,
 * então o texto da IA não consegue virar marcação: HTML bruto fica como texto, imagens não são
 * carregadas e só links http/https recebem `href`.
 */

export interface Trecho {
  texto: string;
  negrito?: boolean;
  italico?: boolean;
  codigo?: boolean;
  /** Só http ou https. Qualquer outro esquema vira texto sem link. */
  href?: string;
}

export interface ItemLista {
  trechos: Trecho[];
  sub: Lista | null;
}

export interface Lista {
  tipo: 'lista';
  ordenada: boolean;
  itens: ItemLista[];
}

export type Bloco =
  | { tipo: 'paragrafo'; trechos: Trecho[] }
  | { tipo: 'titulo'; nivel: 1 | 2 | 3; trechos: Trecho[] }
  | Lista
  | { tipo: 'citacao'; blocos: Bloco[] }
  | { tipo: 'codigo'; texto: string }
  | { tipo: 'tabela'; cabecalho: Trecho[][]; linhas: Trecho[][][] }
  | { tipo: 'divisor' };

// Limites que impedem entrada malformada de gerar recursão ou varredura sem fim.
const PROFUNDIDADE_INLINE = 8;
const PROFUNDIDADE_LISTA = 5;
const PROFUNDIDADE_CITACAO = 3;
const JANELA_FECHAMENTO = 4000;

const ESCAPAVEIS = '\\`*_{}[]()#+-.!|>~<';
const RE_LETRA_OU_NUMERO = /[\p{L}\p{N}]/u;
const RE_ESPACO = /\s/;

const RE_CERCA = /^ {0,3}(```|~~~)/;
const RE_DIVISOR = /^ {0,3}(?:(?:-[ \t]*){3,}|(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$/;
const RE_TITULO = /^ {0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$/;
const RE_CITACAO = /^ {0,3}>[ \t]?(.*)$/;
const RE_ITEM = /^([ \t]*)([-*+]|\d{1,9}[.)])[ \t]+(\S.*)$/;
const RE_SEPARADOR_TABELA = /^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$/;

// ---------------------------------------------------------------------------------------------
// Trechos (formatação dentro da linha)
// ---------------------------------------------------------------------------------------------

type Marcas = Pick<Trecho, 'negrito' | 'italico' | 'href'>;

export function analisarTrechos(texto: string): Trecho[] {
  return lerTrechos(texto, {}, 0);
}

function lerTrechos(s: string, marcas: Marcas, prof: number): Trecho[] {
  const saida: Trecho[] = [];
  let pendente = '';
  const soltar = (): void => {
    if (pendente) {
      juntar(saida, { texto: pendente, ...marcas });
      pendente = '';
    }
  };
  const anexar = (trechos: Trecho[]): void => {
    for (const t of trechos) juntar(saida, t);
  };

  let i = 0;
  while (i < s.length) {
    const c = s[i];

    if (c === '\\' && i + 1 < s.length && ESCAPAVEIS.includes(s[i + 1])) {
      pendente += s[i + 1];
      i += 2;
      continue;
    }

    if (c === '`') {
      const fim = s.indexOf('`', i + 1);
      if (fim > i + 1) {
        soltar();
        juntar(saida, { texto: s.slice(i + 1, fim), ...marcas, codigo: true });
        i = fim + 1;
        continue;
      }
    }

    if (prof < PROFUNDIDADE_INLINE) {
      if (c === '!' && s[i + 1] === '[') {
        // Imagem: nada é carregado, só o texto alternativo aparece.
        const link = lerLink(s, i + 1);
        if (link) {
          soltar();
          anexar(lerTrechos(link.rotulo, marcas, prof + 1));
          i = link.fim;
          continue;
        }
      }

      if (c === '[') {
        const link = lerLink(s, i);
        if (link) {
          soltar();
          const href = urlSegura(link.url);
          anexar(lerTrechos(link.rotulo, href ? { ...marcas, href } : marcas, prof + 1));
          i = link.fim;
          continue;
        }
      }

      if (c === '*' || c === '_') {
        const enfase = lerEnfase(s, i);
        if (enfase) {
          soltar();
          const nova: Marcas = enfase.forte ? { ...marcas, negrito: true } : { ...marcas, italico: true };
          anexar(lerTrechos(enfase.conteudo, nova, prof + 1));
          i = enfase.fim;
          continue;
        }
      }
    }

    pendente += c;
    i++;
  }

  soltar();
  return saida;
}

/** Junta com o trecho anterior quando a formatação é a mesma, para o texto não ficar picado. */
function juntar(saida: Trecho[], trecho: Trecho): void {
  const ultimo = saida.at(-1);
  if (
    ultimo &&
    !ultimo.codigo &&
    !trecho.codigo &&
    ultimo.negrito === trecho.negrito &&
    ultimo.italico === trecho.italico &&
    ultimo.href === trecho.href
  ) {
    ultimo.texto += trecho.texto;
  } else {
    saida.push({ ...trecho });
  }
}

function lerLink(s: string, i: number): { rotulo: string; url: string; fim: number } | null {
  const fechaRotulo = s.indexOf(']', i + 1);
  if (fechaRotulo === -1 || s[fechaRotulo + 1] !== '(') return null;
  const fechaUrl = s.indexOf(')', fechaRotulo + 2);
  if (fechaUrl === -1) return null;
  return {
    rotulo: s.slice(i + 1, fechaRotulo),
    url: s.slice(fechaRotulo + 2, fechaUrl),
    fim: fechaUrl + 1,
  };
}

/** Aceita só http e https. Qualquer outra coisa (javascript:, data:, file:...) não vira link. */
function urlSegura(bruta: string): string | null {
  let url = bruta.trim().split(/\s+/)[0] ?? '';
  if (url.startsWith('<') && url.endsWith('>')) url = url.slice(1, -1);
  if (!/^https?:\/\/[^\s<>"'`]+$/i.test(url)) return null;
  try {
    const analisada = new URL(url);
    const protocoloOk = analisada.protocol === 'http:' || analisada.protocol === 'https:';
    return protocoloOk && analisada.hostname ? url : null;
  } catch {
    return null;
  }
}

function lerEnfase(s: string, i: number): { conteudo: string; fim: number; forte: boolean } | null {
  const c = s[i];
  const forte = s[i + 1] === c;
  const marca = forte ? c + c : c;
  const inicio = i + marca.length;

  const seguinte = s[inicio];
  if (seguinte === undefined || RE_ESPACO.test(seguinte)) return null;
  if (!forte && seguinte === c) return null;

  const sublinhado = c === '_';
  if (sublinhado) {
    const anterior = s[i - 1];
    if (anterior !== undefined && RE_LETRA_OU_NUMERO.test(anterior)) return null;
  }

  const limite = Math.min(s.length, inicio + JANELA_FECHAMENTO);
  for (let k = inicio; k < limite; k++) {
    if (s[k] === '\\') {
      k++;
      continue;
    }
    if (s[k] === '`') {
      const fechaCodigo = s.indexOf('`', k + 1);
      if (fechaCodigo !== -1) k = fechaCodigo;
      continue;
    }
    if (k === inicio || !s.startsWith(marca, k)) continue;
    if (RE_ESPACO.test(s[k - 1])) continue;
    if (!forte && (s[k + 1] === c || s[k - 1] === c)) continue;
    if (sublinhado) {
      const depois = s[k + marca.length];
      if (depois !== undefined && RE_LETRA_OU_NUMERO.test(depois)) continue;
    }
    return { conteudo: s.slice(inicio, k), fim: k + marca.length, forte };
  }
  return null;
}

// ---------------------------------------------------------------------------------------------
// Blocos
// ---------------------------------------------------------------------------------------------

export function analisarMarkdown(texto: string): Bloco[] {
  return lerBlocos(texto.split(/\r?\n/), 0);
}

function lerBlocos(linhas: string[], prof: number): Bloco[] {
  const saida: Bloco[] = [];
  let i = 0;

  while (i < linhas.length) {
    const linha = linhas[i];
    if (linha.trim() === '') {
      i++;
      continue;
    }

    const cerca = RE_CERCA.exec(linha);
    if (cerca) {
      const codigo: string[] = [];
      let j = i + 1;
      while (j < linhas.length && !linhas[j].trim().startsWith(cerca[1])) {
        codigo.push(linhas[j]);
        j++;
      }
      saida.push({ tipo: 'codigo', texto: codigo.join('\n') });
      i = j < linhas.length ? j + 1 : j;
      continue;
    }

    if (RE_DIVISOR.test(linha.trimEnd())) {
      saida.push({ tipo: 'divisor' });
      i++;
      continue;
    }

    const titulo = RE_TITULO.exec(linha);
    if (titulo) {
      const nivel = Math.min(titulo[1].length, 3) as 1 | 2 | 3;
      saida.push({ tipo: 'titulo', nivel, trechos: analisarTrechos(titulo[2]) });
      i++;
      continue;
    }

    if (ehTabela(linhas, i)) {
      const r = lerTabela(linhas, i);
      saida.push(r.bloco);
      i = r.proximo;
      continue;
    }

    if (prof < PROFUNDIDADE_CITACAO && RE_CITACAO.test(linha)) {
      const interior: string[] = [];
      let j = i;
      while (j < linhas.length) {
        const m = RE_CITACAO.exec(linhas[j]);
        if (!m) break;
        interior.push(m[1]);
        j++;
      }
      saida.push({ tipo: 'citacao', blocos: lerBlocos(interior, prof + 1) });
      i = j;
      continue;
    }

    if (RE_ITEM.test(linha)) {
      const r = lerLista(linhas, i, 0);
      saida.push(r.lista);
      i = r.proximo;
      continue;
    }

    let j = i + 1;
    while (j < linhas.length && linhas[j].trim() !== '' && !iniciaBloco(linhas, j, prof)) j++;
    const texto = linhas
      .slice(i, j)
      .map((l) => l.trim())
      .join('\n');
    saida.push({ tipo: 'paragrafo', trechos: analisarTrechos(texto) });
    i = j;
  }

  return saida;
}

/** Linha que encerra um parágrafo. Lista numerada só interrompe quando começa em 1. */
function iniciaBloco(linhas: string[], i: number, prof: number): boolean {
  const linha = linhas[i];
  if (RE_CERCA.test(linha) || RE_DIVISOR.test(linha.trimEnd()) || RE_TITULO.test(linha)) return true;
  if (ehTabela(linhas, i)) return true;
  if (prof < PROFUNDIDADE_CITACAO && RE_CITACAO.test(linha)) return true;
  const item = RE_ITEM.exec(linha);
  return item !== null && (!/^\d/.test(item[2]) || /^1[.)]$/.test(item[2]));
}

function larguraDe(espacos: string): number {
  let largura = 0;
  for (const c of espacos) largura += c === '\t' ? 4 : 1;
  return largura;
}

function lerLista(linhas: string[], inicio: number, prof: number): { lista: Lista; proximo: number } {
  const primeiro = RE_ITEM.exec(linhas[inicio]);
  if (!primeiro) return { lista: { tipo: 'lista', ordenada: false, itens: [] }, proximo: inicio + 1 };

  const indentacao = larguraDe(primeiro[1]);
  const ordenada = /^\d/.test(primeiro[2]);
  const textos: string[] = [];
  const subs: (Lista | null)[] = [];

  let i = inicio;
  while (i < linhas.length) {
    const linha = linhas[i];

    if (linha.trim() === '') {
      // Linha em branco entre itens não quebra a lista, desde que o próximo item continue nela.
      let j = i + 1;
      while (j < linhas.length && linhas[j].trim() === '') j++;
      const proximo = j < linhas.length ? RE_ITEM.exec(linhas[j]) : null;
      if (proximo && larguraDe(proximo[1]) >= indentacao) {
        i = j;
        continue;
      }
      break;
    }

    const item = RE_ITEM.exec(linha);
    if (item) {
      const largura = larguraDe(item[1]);
      if (largura < indentacao) break;
      if (largura > indentacao && prof < PROFUNDIDADE_LISTA) {
        const r = lerLista(linhas, i, prof + 1);
        const atual = subs[subs.length - 1];
        if (atual) atual.itens.push(...r.lista.itens);
        else subs[subs.length - 1] = r.lista;
        i = r.proximo;
        continue;
      }
      if (largura === indentacao && /^\d/.test(item[2]) !== ordenada) break;
      textos.push(item[3]);
      subs.push(null);
      i++;
      continue;
    }

    // Linha de continuação do item anterior (recuada, sem marcador).
    const recuo = larguraDe(/^[ \t]*/.exec(linha)?.[0] ?? '');
    if (recuo > indentacao && textos.length > 0 && subs[subs.length - 1] === null) {
      textos[textos.length - 1] += ' ' + linha.trim();
      i++;
      continue;
    }
    break;
  }

  const itens: ItemLista[] = textos.map((t, k) => ({ trechos: analisarTrechos(t), sub: subs[k] }));
  return { lista: { tipo: 'lista', ordenada, itens }, proximo: i };
}

function celulasDe(linha: string): string[] {
  let t = linha.trim();
  if (t.startsWith('|')) t = t.slice(1);
  if (t.endsWith('|') && !t.endsWith('\\|')) t = t.slice(0, -1);

  const celulas: string[] = [];
  let atual = '';
  for (let k = 0; k < t.length; k++) {
    if (t[k] === '\\' && t[k + 1] === '|') {
      atual += '|';
      k++;
    } else if (t[k] === '|') {
      celulas.push(atual.trim());
      atual = '';
    } else {
      atual += t[k];
    }
  }
  celulas.push(atual.trim());
  return celulas;
}

function ehTabela(linhas: string[], i: number): boolean {
  if (i + 1 >= linhas.length || !linhas[i].includes('|')) return false;
  const separador = linhas[i + 1];
  if (!RE_SEPARADOR_TABELA.test(separador) || !separador.includes('-')) return false;
  return celulasDe(linhas[i]).length === celulasDe(separador).length;
}

function lerTabela(linhas: string[], inicio: number): { bloco: Bloco; proximo: number } {
  const titulos = celulasDe(linhas[inicio]);
  const n = titulos.length;
  const corpo: Trecho[][][] = [];

  let i = inicio + 2;
  while (i < linhas.length && linhas[i].trim() !== '' && linhas[i].includes('|')) {
    const celulas = celulasDe(linhas[i]).slice(0, n);
    while (celulas.length < n) celulas.push('');
    corpo.push(celulas.map(analisarTrechos));
    i++;
  }

  return { bloco: { tipo: 'tabela', cabecalho: titulos.map(analisarTrechos), linhas: corpo }, proximo: i };
}
