/**
 * Configuração ESLint compartilhada (flat config).
 *
 * - `shared`: regras do time, aplicadas por cima da config de cada framework
 *   (Next.js, Expo), que já registra o plugin do TypeScript para .ts/.tsx.
 * - `library()`: config completa para pacotes internos sem framework.
 * - `prettier`: desliga regras de estilo que conflitam com o Prettier;
 *   deve ser sempre o último item.
 */
import js from '@eslint/js';
import prettier from 'eslint-config-prettier';
import globals from 'globals';
import tseslint from 'typescript-eslint';

const TS_FILES = ['**/*.{ts,tsx,mts,cts}'];

const baseRules = {
  'no-console': ['warn', { allow: ['warn', 'error'] }],
  eqeqeq: ['error', 'smart'],
};

const typescriptRules = {
  '@typescript-eslint/consistent-type-imports': ['error', { fixStyle: 'inline-type-imports' }],
  '@typescript-eslint/no-unused-vars': [
    'error',
    { argsIgnorePattern: '^_', varsIgnorePattern: '^_', ignoreRestSiblings: true },
  ],
};

/** Regras do time para usar depois da config do framework. */
export const shared = [{ rules: baseRules }, { files: TS_FILES, rules: typescriptRules }];

export { prettier };

/** @param {{ ignores?: string[] }} [options] */
export function library({ ignores = [] } = {}) {
  return tseslint.config(
    { ignores: ['dist/**', 'coverage/**', ...ignores] },
    js.configs.recommended,
    ...tseslint.configs.recommended,
    { languageOptions: { globals: { ...globals.browser, ...globals.node } } },
    ...shared,
    prettier,
  );
}
