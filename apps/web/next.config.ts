import type { NextConfig } from 'next';

/**
 * Em produção o Nginx envia /api, /ws, /admin e /static ao Django, e o
 * resto ao Next. No desenvolvimento, os rewrites abaixo fazem o mesmo papel:
 * o navegador fala só com o Next (mesma origem), então o cookie de sessão e
 * o CSRF do Django funcionam sem CORS.
 */
const djangoOrigin = process.env.DJANGO_ORIGIN ?? 'http://localhost:8000';

const nextConfig: NextConfig = {
  // Igual ao Django: toda URL termina em "/". Evita loop de redirects no
  // proxy para a API e mantém as URLs públicas atuais durante a migração.
  trailingSlash: true,
  cacheComponents: true,
  partialPrefetching: true,
  // Pacotes internos são publicados como código-fonte TypeScript.
  transpilePackages: ['@copa/api-client'],
  turbopack: {
    rules: {
      '*.css': {
        loaders: ['@tailwindcss/turbopack'],
        as: '*.css',
      },
    },
  },
  async rewrites() {
    if (process.env.NODE_ENV === 'production') return [];
    // O Next tira a barra final ao repassar; as rotas do Django precisam dela
    // (senão respondem 301). Arquivos estáticos e de mídia não levam barra.
    const routes = ['api', 'admin'].map((prefix) => ({
      source: `/${prefix}/:path*`,
      destination: `${djangoOrigin}/${prefix}/:path*/`,
    }));
    const files = ['static', 'media'].map((prefix) => ({
      source: `/${prefix}/:path*`,
      destination: `${djangoOrigin}/${prefix}/:path*`,
    }));
    return [...routes, ...files];
  },
};

export default nextConfig;
