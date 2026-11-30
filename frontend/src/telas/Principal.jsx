import { useCallback, useEffect, useRef, useState } from 'react'
import { Aviso, Marca } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'
import { mesAtual, somarMes } from '../formato.js'
import ContasFixas from './ContasFixas.jsx'
import Pagamentos from './Pagamentos.jsx'
import Projetos from './Projetos.jsx'
import Relatorios from './Relatorios.jsx'

const ABAS = [
  ['pagamentos', 'Pagamentos', Pagamentos],
  ['projetos', 'Projetos', Projetos],
  ['contas', 'Contas fixas', ContasFixas],
  ['relatorios', 'Relatórios', Relatorios],
]

// Casca do app: menu recolhido que desliza devagar por cima da tela.
export default function Principal({ usuario, codigosRestantes, aoSair, aoSessaoExpirada }) {
  const [aba, setAba] = useState('pagamentos')
  const [pedido, setPedido] = useState(null) // ex.: { nova: true } abre o formulario
  const [menuAberto, setMenuAberto] = useState(false)
  const [mes, setMes] = useState(mesAtual)

  useEffect(() => {
    if (!menuAberto) return
    const fechar = (e) => e.key === 'Escape' && setMenuAberto(false)
    window.addEventListener('keydown', fechar)
    return () => window.removeEventListener('keydown', fechar)
  }, [menuAberto])

  function ir(destino, extra = null) {
    setAba(destino)
    setPedido(extra)
    setMenuAberto(false)
    window.scrollTo(0, 0)
  }

  // Erro da API: sessao vencida volta para o login; o resto vira mensagem.
  // Funcao estavel (useCallback + ref) para as telas poderem usar em efeitos.
  const expirou = useRef(aoSessaoExpirada)
  useEffect(() => { expirou.current = aoSessaoExpirada })
  const falha = useCallback((err, mostrar) => {
    if (err.status === 401) expirou.current()
    else mostrar(err.message)
  }, [])

  const Tela = ABAS.find(([chave]) => chave === aba)[2]
  const inicial = usuario.nome.trim().charAt(0).toUpperCase()

  return (
    <div className={`app ${menuAberto ? 'menu-aberto' : ''}`}>
      <nav className="menu" aria-label="Menu principal" aria-hidden={!menuAberto} inert={!menuAberto}>
        <div className="menu-topo">
          <Marca />
          <button type="button" className="menu-fechar" onClick={() => setMenuAberto(false)} aria-label="Fechar menu">
            <Icone nome="x" pequeno />
          </button>
        </div>
        {ABAS.map(([chave, rotulo]) => (
          <button type="button" key={chave} className={`menu-item ${aba === chave ? 'on' : ''}`} onClick={() => ir(chave)} aria-current={aba === chave ? 'page' : undefined}>
            <Icone nome={chave} />{rotulo}
          </button>
        ))}
        <div className="menu-pe">
          <span className="avatar">{inicial}</span>
          <div>{usuario.nome.split(' ')[0]}<small>{usuario.email}</small></div>
          <button type="button" className="menu-fechar menu-sair" onClick={aoSair} aria-label="Sair" title="Sair">
            <Icone nome="logout" pequeno />
          </button>
        </div>
      </nav>
      <div className="veu" onClick={() => setMenuAberto(false)} />

      <div className="pagina etapa" key={aba}>
        {codigosRestantes != null && aba === 'pagamentos' && (
          <div style={{ marginBottom: 20 }}>
            <Aviso tipo={codigosRestantes <= 2 ? 'warn' : 'info'}>
              Você entrou com um código de recuperação. Restam {codigosRestantes}.
            </Aviso>
          </div>
        )}
        <Tela
          abrirMenu={() => setMenuAberto(true)}
          mes={mes}
          mudarMes={(n) => setMes((m) => somarMes(m, n))}
          ir={ir}
          pedido={pedido}
          falha={falha}
        />
      </div>
    </div>
  )
}
