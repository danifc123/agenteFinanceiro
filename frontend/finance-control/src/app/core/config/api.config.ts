/**
 * Endereço da API.
 *
 * - Build de produção (`npm run build:prod`): usa `API_URL`, injetada em tempo de build.
 * - Desenvolvimento: segue o host da página, então abrir o app pelo IP do computador no celular
 *   (ex.: http://192.168.0.10:4200) também fala com a API desse mesmo computador, na porta 5188.
 */
declare const API_URL: string | undefined;

/** Remove espaços e barras finais; vazio quando a variável não foi definida no build. */
export function normalizarApiUrl(valor: string | undefined): string {
  return (valor ?? '').trim().replace(/\/+$/, '');
}

const definida = normalizarApiUrl(typeof API_URL === 'string' ? API_URL : undefined);
const host = typeof location === 'undefined' ? 'localhost' : location.hostname;

export const apiConfig = {
  apiUrl: definida || `http://${host}:5188/api`,
} as const;
