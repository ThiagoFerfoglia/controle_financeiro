"""Comandos de terminal para cuidar do banco.

Uso (dentro da pasta backend):
    .\\.venv\\Scripts\\python.exe -m flask --app run banco-exemplo
ou pelo F5 no VS Code, escolhendo "Recriar banco com dados de exemplo".
"""

import click
from flask import Flask, current_app

from .dados_exemplo import popular_exemplo
from .extensoes import db


def registrar_comandos(app: Flask) -> None:
    @app.cli.command("banco-exemplo")
    def banco_exemplo():
        """APAGA o banco e recria com os dados de exemplo do prototipo."""
        db.drop_all()
        db.create_all()
        senhas = popular_exemplo()
        click.echo(f"Banco recriado com dados de exemplo em: {_caminho_banco()}")
        click.echo("Usuários de exemplo (as senhas mudam a cada recriação):")
        for email, senha in senhas.items():
            click.echo(f"  {email}  senha: {senha}")
        click.echo("No primeiro login cada um configura o app autenticador (2FA).")

    @app.cli.command("criar-banco")
    def criar_banco():
        """Cria as tabelas que ainda nao existem (nao apaga nada)."""
        db.create_all()
        click.echo(f"Tabelas conferidas em: {_caminho_banco()}")


def _caminho_banco() -> str:
    return current_app.config["SQLALCHEMY_DATABASE_URI"].removeprefix("sqlite:///")
