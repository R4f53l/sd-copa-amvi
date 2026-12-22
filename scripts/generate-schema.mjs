#!/usr/bin/env node
/**
 * Gera packages/api-client/openapi.yaml a partir do Django (drf-spectacular).
 *
 * Usa o Python do virtualenv backend/.venv quando ele existe; senão, a
 * variável PYTHON ou o `python` do PATH (é o caso do CI). Não precisa de
 * banco de dados: valores padrão são usados para as variáveis obrigatórias
 * quando não estão definidas.
 */
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const backend = join(root, 'backend');
const output = join(root, 'packages', 'api-client', 'openapi.yaml');

const venvPython =
  process.platform === 'win32'
    ? join(backend, '.venv', 'Scripts', 'python.exe')
    : join(backend, '.venv', 'bin', 'python');
const python = process.env.PYTHON ?? (existsSync(venvPython) ? venvPython : 'python');

const env = {
  SECRET_KEY: 'schema-generation-only',
  DEBUG: 'False',
  ALLOWED_HOSTS: 'localhost',
  DATABASE_URL: 'sqlite:///:memory:',
  ...process.env,
};

const result = spawnSync(
  python,
  ['manage.py', 'spectacular', '--validate', '--fail-on-warn', '--file', output],
  { cwd: backend, env, stdio: 'inherit' },
);

if (result.error) {
  console.error(`Não foi possível executar "${python}": ${result.error.message}`);
  process.exit(1);
}
process.exit(result.status ?? 1);
