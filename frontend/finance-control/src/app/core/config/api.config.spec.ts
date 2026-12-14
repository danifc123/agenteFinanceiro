import { describe, expect, it } from 'vitest';
import { apiConfig, normalizarApiUrl } from './api.config';

describe('api.config', () => {
  it('deveria remover espaços e barras finais do endereço', () => {
    expect(normalizarApiUrl('  https://api.exemplo.com/api// ')).toBe('https://api.exemplo.com/api');
  });

  it('deveria devolver vazio quando a variável não foi definida', () => {
    expect(normalizarApiUrl(undefined)).toBe('');
  });

  it('deveria usar o host da página na porta 5188 quando API_URL não foi definida no build', () => {
    expect(apiConfig.apiUrl).toMatch(/^http:\/\/[^/]+:5188\/api$/);
  });
});
