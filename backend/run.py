"""Inicia o servidor de desenvolvimento no seu computador.

Uso: aperte F5 no VS Code, ou (dentro da pasta backend, com o ambiente ativado):
    python run.py
Depois abra http://127.0.0.1:5000/api/saude no navegador.
"""

from app import create_app

# No seu PC o servidor roda em HTTP (sem cadeado), entao o cookie de sessao
# nao pode exigir HTTPS. Em producao isto fica ligado (padrao do app).
app = create_app({"COOKIE_SEGURO": False})

if __name__ == "__main__":
    app.run(debug=True)
