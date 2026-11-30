# Frontend (React + Vite)

Visual baseado no protótipo aprovado (`design/prototipo.html`).

## Rodar

Na primeira vez, dentro da pasta `frontend`:

```powershell
npm install
```

Depois, com o backend ligado:

```powershell
npm run dev
```

Abra http://localhost:5173. Ou, no VS Code, escolha **"Em Dia (backend + site)"** no F5 para ligar os dois juntos.

## Como o site conversa com a API

```
navegador  --->  Vite (localhost:5173)  --- /api/... --->  Flask (127.0.0.1:5000)
```

- O navegador só fala com um endereço. O Vite repassa tudo o que começa com `/api` para o Flask. Por isso o cookie de sessão pode ser `SameSite=Strict` e a API não precisa liberar acesso de outros sites (sem CORS).
- O login fica num cookie `HttpOnly`: o JavaScript da página não consegue ler esse cookie, então um script malicioso não conseguiria roubá-lo.
- Pedidos que alteram dados levam o cabeçalho `X-CSRF-Token`, que fica só na memória da página (nunca no localStorage).
- Toda a conversa com a API está em `src/api.js`.

## CSP

Configurada em `vite.config.js`:

- **Versão final** (`npm run build` + `npm run preview`): scripts, estilos e fontes só do próprio site; imagens também aceitam `data:` (o QR code do 2FA). Nada de fora, nada embutido no HTML.
- **Desenvolvimento** (`npm run dev`): libera scripts e estilos embutidos, porque o Vite precisa deles para atualizar a tela na hora.

As fontes (Figtree e Caveat, a letra de mão das anotações da entrada) vêm do próprio projeto, não do Google Fonts.

Para apontar o site para outro backend (por exemplo, um servidor de teste em outra porta), defina `EMDIA_API` antes do `npm run dev`. Sem ela, o site usa `http://127.0.0.1:5000`.

## Estrutura

```
src/
  api.js            conversa com o backend
  formato.js        dinheiro, meses e datas no formato brasileiro
  App.jsx           decide entre as telas de acesso e o app
  estilos.css       cores, fontes e componentes (visual "D. Azul")
  componentes/      ícones, campos, layout da entrada e peças do app
  telas/            acesso: Entrar, Cadastro, Configurar2fa, CodigosRecuperacao, Verificar2fa
                    app: Principal (menu recolhido), Pagamentos, Projetos, ContasFixas, Relatorios
```
