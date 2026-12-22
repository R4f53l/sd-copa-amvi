import { configureApiClient } from '@copa/api-client';

function readCookie(name: string): string | undefined {
  if (typeof document === 'undefined') return undefined;
  const prefix = `${name}=`;
  const cookie = document.cookie.split('; ').find((entry) => entry.startsWith(prefix));
  return cookie ? decodeURIComponent(cookie.slice(prefix.length)) : undefined;
}

/**
 * A web fala com o Django pela mesma origem (Nginx em produção, rewrites do
 * Next no desenvolvimento) e se autentica pela sessão do Django.
 */
export function setupApiClient(): void {
  configureApiClient({
    baseUrl: '',
    credentials: 'same-origin',
    getCsrfToken: () => readCookie('csrftoken'),
    getLanguage: () => (typeof document === 'undefined' ? 'pt-br' : document.documentElement.lang),
  });
}
