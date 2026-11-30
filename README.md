# Em Dia

App pessoal de controle financeiro do casal: contas do mês com status pago/pendente, projetos de pagamento e relatórios.

- **Backend:** Flask (Python) + SQLite
- **Frontend:** React (Fase 2)

## Estrutura

```
backend/     API em Flask
  app/       código da aplicação (rotas em app/rotas/)
  tests/     testes automáticos (pytest)
  run.py     inicia o servidor
frontend/    app em React (ainda vazio)
design/      protótipo visual (fica só no seu computador, fora do git)
```

## Rodar o backend

Na primeira vez, dentro da pasta `backend`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Para iniciar o servidor:

```powershell
.\.venv\Scripts\python.exe run.py
```

Abra http://127.0.0.1:5000/api/saude no navegador. Deve aparecer `"status": "ok"`.

Para rodar os testes:

```powershell
.\.venv\Scripts\python.exe -m pytest
```
