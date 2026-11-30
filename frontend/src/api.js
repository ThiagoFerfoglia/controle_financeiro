// Toda conversa com o backend passa por aqui.
//
// Como a sessao fica segura:
// 1. O "crachá" do login e um cookie HttpOnly que o Flask grava. Este codigo
//    (e qualquer script malicioso que entrasse na pagina) NAO consegue ler esse
//    cookie: o navegador anexa ele sozinho em cada pedido para /api.
// 2. O cookie e SameSite=Strict: o navegador so envia quando o pedido sai do
//    proprio Em Dia. Um site falso nao consegue fazer o seu navegador agir por voce.
// 3. Para pedidos que ALTERAM dados, mandamos tambem o token CSRF no cabecalho
//    X-CSRF-Token. Ele fica so na memoria da pagina (nunca no localStorage) e
//    some ao fechar a aba; ao reabrir, o /api/auth/eu entrega de novo.

let csrf = null

export function guardarCsrf(token) {
  csrf = token || null
}

export class ErroDaApi extends Error {
  constructor(status, dados) {
    super(dados?.erro || 'Não foi possível falar com o servidor.')
    this.status = status
    this.campos = dados?.campos || {}
    this.dados = dados || {}
  }
}

async function pedir(metodo, caminho, corpo) {
  const cabecalhos = { Accept: 'application/json' }
  if (corpo !== undefined) cabecalhos['Content-Type'] = 'application/json'
  if (metodo !== 'GET' && csrf) cabecalhos['X-CSRF-Token'] = csrf

  let resposta
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      headers: cabecalhos,
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
      credentials: 'same-origin', // so manda o cookie para o proprio site
      cache: 'no-store',
      redirect: 'error',
    })
  } catch {
    throw new ErroDaApi(0, { erro: 'Sem conexão com o servidor. Ele está ligado?' })
  }

  const dados = await resposta.json().catch(() => ({}))
  if (!resposta.ok) throw new ErroDaApi(resposta.status, dados)
  if (dados.csrf) guardarCsrf(dados.csrf) // login e 2FA trocam o token
  return dados
}

export const api = {
  get: (caminho) => pedir('GET', caminho),
  post: (caminho, corpo = {}) => pedir('POST', caminho, corpo),
  patch: (caminho, corpo = {}) => pedir('PATCH', caminho, corpo),
  delete: (caminho) => pedir('DELETE', caminho),
}

// Atalhos do login
export const auth = {
  eu: () => api.get('/auth/eu'),
  entrar: (email, senha) => api.post('/auth/login', { email, senha }),
  cadastrar: (nome, email, senha) => api.post('/auth/cadastro', { nome, email, senha }),
  configurar2fa: () => api.post('/auth/2fa/configurar'),
  ativar2fa: (codigo) => api.post('/auth/2fa/ativar', { codigo }),
  verificar2fa: (codigo) => api.post('/auth/2fa/verificar', { codigo }),
  sair: () => api.post('/auth/logout').finally(() => guardarCsrf(null)),
}
