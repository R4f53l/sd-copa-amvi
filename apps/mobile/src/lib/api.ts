import { configureApiClient } from '@copa/api-client';

/**
 * O app fala com a API pela URL pública (EXPO_PUBLIC_API_URL).
 *
 * A autenticação por JWT (`getAccessToken` lendo o expo-secure-store e
 * renovação do token) entra com a tela de login, na Fase 1.
 */
export function setupApiClient(): void {
  const baseUrl = process.env.EXPO_PUBLIC_API_URL;
  if (!baseUrl) {
    throw new Error('Defina EXPO_PUBLIC_API_URL em apps/mobile/.env.local (veja .env.example).');
  }
  configureApiClient({ baseUrl, credentials: 'omit' });
}
