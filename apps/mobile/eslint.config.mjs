import { prettier, shared } from '@copa/config/eslint';
import expoConfig from 'eslint-config-expo/flat.js';
import { defineConfig } from 'eslint/config';

export default defineConfig([
  expoConfig,
  // Versão explícita: a detecção automática do eslint-plugin-react usa uma
  // API que o ESLint 10 removeu. Atualize junto com o React do Expo.
  { settings: { react: { version: '19.3' } } },
  ...shared,
  prettier,
  { ignores: ['.expo/**', 'dist/**', 'android/**', 'ios/**', 'expo-env.d.ts'] },
]);
