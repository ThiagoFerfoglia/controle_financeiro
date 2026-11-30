from app import create_app


def test_saude_responde_ok():
    app = create_app({"TESTING": True})
    resposta = app.test_client().get("/api/saude")

    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert dados["status"] == "ok"
    assert dados["app"] == "Em Dia"
