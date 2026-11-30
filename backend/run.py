"""Inicia o servidor de desenvolvimento.

Uso (dentro da pasta backend, com o ambiente ativado):
    python run.py
Depois abra http://127.0.0.1:5000/api/saude no navegador.
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
