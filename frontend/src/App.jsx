import { useEffect, useState } from 'react'
import { auth } from './api.js'
import Icone from './componentes/Icone.jsx'
import LayoutAuth from './componentes/LayoutAuth.jsx'
import Cadastro from './telas/Cadastro.jsx'
import CodigosRecuperacao from './telas/CodigosRecuperacao.jsx'
import Configurar2fa from './telas/Configurar2fa.jsx'
import Entrar from './telas/Entrar.jsx'
import Principal from './telas/Principal.jsx'
import Verificar2fa from './telas/Verificar2fa.jsx'

// Etapas do acesso:
//   entrar -> (2fa | configurar_2fa -> codigos) -> inicio
//   cadastro -> configurar_2fa -> codigos -> inicio
export default function App() {
  const [etapa, setEtapa] = useState('carregando')
  const [usuario, setUsuario] = useState(null)
  const [codigos, setCodigos] = useState([])
  const [restantes, setRestantes] = useState(null)
  const [aviso, setAviso] = useState('')

  // Ao abrir a pagina: ja existe sessao valida? (o cookie vai sozinho)
  useEffect(() => {
    auth.eu()
      .then((r) => { setUsuario(r.usuario); setEtapa('inicio') })
      .catch(() => setEtapa('entrar'))
  }, [])

  function irPara(nova, mensagem = '') {
    setAviso(mensagem)
    setEtapa(nova)
  }

  async function sair(mensagem = '') {
    await auth.sair().catch(() => {})
    setUsuario(null)
    setRestantes(null)
    setCodigos([])
    irPara('entrar', mensagem)
  }

  if (etapa === 'carregando') {
    return (
      <div className="loading" aria-busy="true" aria-label="Carregando">
        <span className="marca-sinal"><Icone nome="logo" /></span>
      </div>
    )
  }

  if (etapa === 'inicio' && usuario) {
    return (
      <Principal
        usuario={usuario}
        codigosRestantes={restantes}
        aoSair={() => sair('Você saiu da sua conta.')}
        aoSessaoExpirada={() => sair('Sua sessão terminou. Entre de novo.')}
      />
    )
  }

  const telas = {
    entrar: (
      <Entrar aviso={aviso} aoAvancar={(proxima) => irPara(proxima)} irParaCadastro={() => irPara('cadastro')} />
    ),
    cadastro: <Cadastro aoAvancar={(proxima) => irPara(proxima)} irParaEntrar={() => irPara('entrar')} />,
    '2fa': (
      <Verificar2fa
        aoEntrar={(u, r) => { setUsuario(u); setRestantes(r ?? null); irPara('inicio') }}
        aoVoltar={(mensagem) => sair(mensagem)}
      />
    ),
    configurar_2fa: (
      <Configurar2fa
        aoAtivar={(lista, u) => { setCodigos(lista); setUsuario(u); irPara('codigos') }}
        aoCancelar={() => sair()}
      />
    ),
    codigos: <CodigosRecuperacao codigos={codigos} aoContinuar={() => { setCodigos([]); irPara('inicio') }} />,
  }

  return (
    <LayoutAuth etapa={etapa} cartao={etapa === 'configurar_2fa' || etapa === 'codigos'}>
      {telas[etapa] ?? telas.entrar}
    </LayoutAuth>
  )
}
