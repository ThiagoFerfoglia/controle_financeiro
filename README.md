# Em Dia

App pessoal de controle financeiro do casal: contas do mês com status pago/pendente, projetos de pagamento e relatórios.

- **Backend:** Flask (Python) + SQLite
- **Frontend:** React + Vite

## Estrutura

```
backend/     API em Flask
  app/       código da aplicação (rotas em app/rotas/)
  tests/     testes automáticos (pytest)
  run.py     inicia o servidor
frontend/    site em React (veja frontend/README.md)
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

Ou aperte **F5** no VS Code (configuração "Backend (Flask)").

## Rodar o site

Na primeira vez, dentro da pasta `frontend`: `npm install`. Depois, no VS Code, escolha **"Em Dia (backend + site)"** no F5 e abra http://localhost:5173.

## Banco de dados

SQLite, num arquivo só: `backend/instance/emdia.db` (fora do git). As tabelas nascem do código em `backend/app/modelos.py` e são criadas sozinhas quando o servidor sobe.

Para apagar e recriar o banco com os dados de exemplo do protótipo, escolha "Recriar banco com dados de exemplo" no F5, ou rode:

```powershell
.\.venv\Scripts\python.exe -m flask --app run banco-exemplo
```

Dinheiro é guardado em centavos (`39000` = R$ 390,00) e mês como texto `AAAA-MM`.

O comando de exemplo cria dois usuários (`thiago@exemplo.com` e `esposa@exemplo.com`) e mostra no terminal uma senha aleatória para cada um.

## API

Tudo em `/api`, sempre JSON. Fora o login, toda rota exige estar logado, e as que alteram dados exigem o cabeçalho `X-CSRF-Token`.

| O quê | Rotas |
|---|---|
| Login | `POST /auth/cadastro`, `/auth/login`, `/auth/2fa/configurar`, `/auth/2fa/ativar`, `/auth/2fa/verificar`, `/auth/logout`, `GET /auth/eu` |
| Perfil e renda | `GET` e `PATCH /perfil` |
| Contas fixas | `GET` e `POST /contas`, `GET`, `PATCH` e `DELETE /contas/<id>` |
| Mês | `GET /mes/AAAA-MM`: contas do mês com vencimento, status e resumo |
| Pagamentos | `POST /contas/<id>/pagamentos` (marca paga, com valor opcional), `PATCH /contas/<id>/pagamentos/AAAA-MM` (corrige valor ou data), `DELETE /contas/<id>/pagamentos/AAAA-MM` (desfaz) |
| Projetos | `GET` e `POST /projetos`, `GET`, `PATCH` e `DELETE /projetos/<id>` |
| Etapas (quadro) | `POST /projetos/<id>/etapas`, `PATCH /etapas/<id>` (texto, coluna, posição), `DELETE /etapas/<id>` |
| Aportes | `POST /projetos/<id>/aportes`, `DELETE /aportes/<id>` |

Status de uma conta no mês: `pago`, `folha` (desconto em folha), `vencida`, `vence_em_breve` (até 3 dias) ou `pendente`. As regras ficam em `backend/app/regras.py`.

## Segurança

Cada pessoa tem o próprio login e só vê as próprias contas e projetos.

- **Senhas:** guardadas só como hash Argon2id. Exigem 6+ caracteres com maiúscula, minúscula, número e símbolo, sem palavras fáceis nem o próprio nome.
- **Dois fatores (2FA):** obrigatório para todos, com app autenticador (Google Authenticator, Microsoft Authenticator...) e 8 códigos de recuperação de uso único.
- **Bloqueio:** 5 tentativas erradas (senha ou código) bloqueiam a conta por 45 segundos.
- **Sessão:** token aleatório em cookie `HttpOnly` + `SameSite=Strict`; no banco fica só o hash. Ações que alteram dados exigem o cabeçalho `X-CSRF-Token`.
- **Acesso:** toda consulta filtra pelo dono; pedir o id de algo de outra pessoa responde 404.
- **Validação:** todo JSON é validado (campos extras, tipos, tamanhos); textos recusam `<`, `>` e caracteres de controle. Consultas sempre parametrizadas pelo SQLAlchemy (sem SQL montado à mão).
- **Cabeçalhos:** CSP `default-src 'none'`, `X-Frame-Options`, `nosniff`, `Referrer-Policy` e `Cache-Control: no-store` em toda resposta da API.

Os testes em `backend/tests/test_auth.py` e `backend/tests/test_acesso_e_ataques.py` comprovam cada item acima.

## Testes

Para rodar os testes:

```powershell
.\.venv\Scripts\python.exe -m pytest
```
