"""Cabecalhos de seguranca enviados em TODA resposta.

- Content-Security-Policy (CSP): diz ao navegador de onde pode carregar
  scripts, estilos e imagens. A API so devolve JSON, entao a regra e a mais
  fechada possivel: nada pode ser carregado nem executado a partir dela.
  O frontend React tera a CSP propria quando for publicado.
- Os demais impedem que a pagina seja embutida em outro site (clickjacking),
  que o navegador "adivinhe" o tipo do arquivo, e que dados sensiveis
  fiquem no cache.
"""

from flask import Flask, current_app, request

CSP_API = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"


def registrar_cabecalhos(app: Flask) -> None:
    @app.after_request
    def aplicar(resposta):
        h = resposta.headers
        h["Content-Security-Policy"] = CSP_API
        h["X-Content-Type-Options"] = "nosniff"
        h["X-Frame-Options"] = "DENY"
        h["Referrer-Policy"] = "no-referrer"
        h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
        h["Cross-Origin-Opener-Policy"] = "same-origin"
        h["Cross-Origin-Resource-Policy"] = "same-origin"
        if request.path.startswith("/api/"):
            h["Cache-Control"] = "no-store"
        if current_app.config["COOKIE_SEGURO"]:
            # So faz sentido com HTTPS (producao): obriga o navegador a usar HTTPS.
            h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return resposta
