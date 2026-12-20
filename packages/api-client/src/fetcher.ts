/**
 * Camada HTTP usada por todo o código gerado pelo orval.
 *
 * Cada app chama `configureApiClient` uma vez na inicialização:
 *
 * - Web (mesmo domínio do Django via Nginx/rewrites): `baseUrl: ''`,
 *   `credentials: 'include'` e `getCsrfToken` lendo o cookie `csrftoken`.
 * - Mobile: `baseUrl` com a URL pública da API e `getAccessToken`
 *   devolvendo o JWT guardado no `expo-secure-store`.
 */

export interface ApiClientConfig {
  /** Origem da API, sem barra final. Vazio = mesma origem da página. */
  baseUrl: string;
  /** Envio de cookies (sessão do Django). Padrão: 'same-origin'. */
  credentials?: RequestCredentials;
  /** JWT de acesso, enviado como `Authorization: Bearer`. */
  getAccessToken?: () => string | null | undefined | Promise<string | null | undefined>;
  /** Token CSRF do Django, enviado em métodos que alteram dados. */
  getCsrfToken?: () => string | null | undefined;
  /** Idioma preferido (`Accept-Language`), por exemplo 'pt-br' ou 'en'. */
  getLanguage?: () => string | null | undefined;
  /** Chamado quando a API responde 401 (sessão expirada, token inválido). */
  onUnauthorized?: (error: ApiError) => void;
}

let config: ApiClientConfig = { baseUrl: '' };

export function configureApiClient(next: ApiClientConfig): void {
  config = { ...next, baseUrl: next.baseUrl.replace(/\/+$/, '') };
}

/** Erro de uma resposta HTTP fora da faixa 2xx. */
export class ApiError<TBody = unknown> extends Error {
  readonly status: number;
  readonly body: TBody;

  constructor(status: number, body: TBody, url: string) {
    super(`Requisição para ${url} falhou com status ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError;
}

const SAFE_METHODS = new Set(['GET', 'HEAD', 'OPTIONS', 'TRACE']);

async function parseBody(response: Response): Promise<unknown> {
  if (response.status === 204 || response.status === 205) return undefined;
  const text = await response.text();
  if (!text) return undefined;
  const contentType = response.headers.get('content-type') ?? '';
  if (contentType.includes('json')) {
    try {
      return JSON.parse(text);
    } catch {
      return text;
    }
  }
  return text;
}

export async function apiFetch<T>(url: string, options: RequestInit = {}): Promise<T> {
  const method = (options.method ?? 'GET').toUpperCase();
  const headers = new Headers(options.headers);
  headers.set('Accept', 'application/json');

  const token = await config.getAccessToken?.();
  if (token) headers.set('Authorization', `Bearer ${token}`);

  if (!SAFE_METHODS.has(method)) {
    const csrf = config.getCsrfToken?.();
    if (csrf) headers.set('X-CSRFToken', csrf);
  }

  const language = config.getLanguage?.();
  if (language) headers.set('Accept-Language', language);

  const requestUrl = `${config.baseUrl}${url}`;
  const response = await fetch(requestUrl, {
    ...options,
    method,
    headers,
    credentials: config.credentials ?? 'same-origin',
  });

  const body = await parseBody(response);
  if (!response.ok) {
    const error = new ApiError(response.status, body, requestUrl);
    if (response.status === 401) config.onUnauthorized?.(error);
    throw error;
  }
  return body as T;
}

/**
 * Tipos usados pelo código gerado para erros e corpos de requisição.
 * Além de respostas HTTP de erro (ApiError), a requisição pode falhar sem
 * resposta (rede fora, CORS): nesse caso o fetch lança um Error comum.
 */
export type ErrorType<TError> = ApiError<TError> | Error;
export type BodyType<TBody> = TBody;
