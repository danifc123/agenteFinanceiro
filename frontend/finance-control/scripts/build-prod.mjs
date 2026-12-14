// Build de produção com o endereço da API definido por variável de ambiente.
// Uso: API_URL=https://minha-api.onrender.com/api npm run build:prod
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';

const apiUrl = (process.env.API_URL ?? '').trim();
if (!apiUrl) {
  console.warn('Aviso: API_URL não definida; o app vai chamar a API no mesmo host, porta 5188.');
} else if (!/^https?:\/\//.test(apiUrl)) {
  console.error('API_URL deve começar com http:// ou https:// (ex.: https://minha-api.onrender.com/api).');
  process.exit(1);
}

const ng = createRequire(import.meta.url).resolve('@angular/cli/bin/ng.js');
const args = [ng, 'build', '--configuration', 'production'];
if (apiUrl) args.push('--define', `API_URL=${JSON.stringify(apiUrl)}`);

const resultado = spawnSync(process.execPath, args, { stdio: 'inherit' });
process.exit(resultado.status ?? 1);
