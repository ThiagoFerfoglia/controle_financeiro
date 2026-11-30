import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// O navegador so conversa com o Vite (localhost:5173). Tudo o que comeca com
// /api o Vite repassa para o Flask (127.0.0.1:5000). Para o navegador, site e
// API sao o MESMO endereco: por isso o cookie de sessao pode ser SameSite=Strict
// e nao precisamos liberar CORS (outros sites continuam sem acesso a API).
// EMDIA_API troca o endereco do backend (ex.: um servidor de teste em outra porta)
const API = process.env.EMDIA_API || 'http://127.0.0.1:5000'

// CSP: de onde a pagina pode carregar coisas. Tudo so do proprio site ('self');
// imagens tambem aceitam data: (o QR code do 2FA). Nada de scripts de fora.
const CSP_BASE = {
  "default-src": "'self'",
  "img-src": "'self' data:",
  "font-src": "'self'",
  "object-src": "'none'",
  "base-uri": "'none'",
  "form-action": "'self'",
  "frame-ancestors": "'none'",
}

// Na versao final (build), nem script nem estilo embutido no HTML e aceito.
const CSP_FINAL = { ...CSP_BASE, "script-src": "'self'", "style-src": "'self'", "connect-src": "'self'" }

// Durante o desenvolvimento o Vite injeta scripts e estilos para recarregar a
// tela na hora (hot reload), entao a CSP precisa ser um pouco mais aberta.
const CSP_DEV = {
  ...CSP_BASE,
  "script-src": "'self' 'unsafe-inline'",
  "style-src": "'self' 'unsafe-inline'",
  "connect-src": "'self' ws://localhost:5173",
}

const texto = (csp) => Object.entries(csp).map(([k, v]) => `${k} ${v}`).join('; ')

const cabecalhos = (csp) => ({
  'Content-Security-Policy': texto(csp),
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'Referrer-Policy': 'no-referrer',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
})

export default defineConfig({
  plugins: [react()],
  server: {
    host: 'localhost',
    port: 5173,
    strictPort: true,
    headers: cabecalhos(CSP_DEV),
    proxy: { '/api': { target: API, changeOrigin: false } },
  },
  preview: {
    host: 'localhost',
    port: 4173,
    strictPort: true,
    headers: cabecalhos(CSP_FINAL),
    proxy: { '/api': { target: API, changeOrigin: false } },
  },
  // assetsInlineLimit 0: fontes e imagens sempre viram arquivos (nunca data: no
  // CSS), assim a CSP pode continuar com font-src 'self'.
  build: { sourcemap: false, assetsInlineLimit: 0 },
})
