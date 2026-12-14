/**
 * Endereço da API. Segue o host da página, então abrir o app pelo IP do computador no celular
 * (ex.: http://192.168.0.10:4200) também fala com a API desse mesmo computador, na porta 5188.
 */
const host = typeof location === 'undefined' ? 'localhost' : location.hostname;

export const apiConfig = {
  apiUrl: `http://${host}:5188/api`,
} as const;
