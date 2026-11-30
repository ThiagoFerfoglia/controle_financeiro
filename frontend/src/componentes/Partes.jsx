import { useId } from 'react'
import { reais } from '../formato.js'
import Icone from './Icone.jsx'

// R$ 1.234,56 com os centavos menores
export function Dinheiro({ centavos, className = '' }) {
  const [inteiro, cent] = reais(centavos).split(',')
  return <span className={`num ${className}`}>R$ {inteiro}<small>,{cent}</small></span>
}

// Topo de cada aba: menu na esquerda, `centro` no meio (ex.: o mes, como no
// prototipo) e a acao principal na direita
export function Topo({ abrirMenu, children, centro, acao }) {
  return (
    <header className="topo">
      <div className="topo-esq">
        <button type="button" className="redondo" onClick={abrirMenu} aria-label="Abrir menu"><Icone nome="menu" /></button>
        {children}
      </div>
      <div className="topo-centro">{centro}</div>
      <div className="topo-dir">{acao}</div>
    </header>
  )
}

export function NavMes({ mes, setMes, rotulo }) {
  return (
    <div className="mes-nav">
      <button type="button" className="redondo" onClick={() => setMes(-1)} aria-label="Mês anterior"><Icone nome="chevL" /></button>
      <strong>{rotulo}</strong>
      <button type="button" className="redondo" onClick={() => setMes(1)} aria-label="Próximo mês"><Icone nome="chevR" /></button>
    </div>
  )
}

export function CampoDinheiro({ rotulo, valor, aoMudar, erro, ...props }) {
  const id = useId()
  return (
    <div className="field">
      <label htmlFor={id}>{rotulo}</label>
      <div className="prefixo">
        <span>R$</span>
        <input
          id={id} className={`input num ${erro ? 'is-error' : ''}`} inputMode="decimal" placeholder="0,00"
          value={valor} onChange={(e) => aoMudar(e.target.value.replace(/[^\d.,]/g, ''))}
          aria-invalid={erro ? 'true' : undefined} maxLength={16} {...props}
        />
      </div>
      {erro && <span className="err">{erro}</span>}
    </div>
  )
}

export function CampoLivre({ rotulo, erro, como = 'input', children, ...props }) {
  const id = useId()
  const Tag = como
  return (
    <div className="field">
      <label htmlFor={id}>{rotulo}</label>
      <Tag id={id} className={`input ${erro ? 'is-error' : ''}`} aria-invalid={erro ? 'true' : undefined} {...props}>{children}</Tag>
      {erro && <span className="err">{erro}</span>}
    </div>
  )
}

// Pergunta "tem certeza?" na propria linha, sem janela por cima
export function Confirmar({ texto, sim = 'Excluir', aoConfirmar, aoCancelar, ocupado }) {
  return (
    <div className="confirmar" role="alert">
      <span>{texto}</span>
      <button type="button" className="btn btn-perigo btn-sm" onClick={aoConfirmar} disabled={ocupado}>{ocupado ? 'Excluindo...' : sim}</button>
      <button type="button" className="btn btn-ghost btn-sm" onClick={aoCancelar}>Cancelar</button>
    </div>
  )
}
