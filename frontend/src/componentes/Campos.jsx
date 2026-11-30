import { useId, useState } from 'react'
import Icone from './Icone.jsx'

export function Marca() {
  return (
    <div className="brand">
      <span className="logo"><Icone nome="logo" /></span>
      <span className="brand-name">Em Dia</span>
    </div>
  )
}

export function Aviso({ tipo = 'bad', children }) {
  if (!children) return null
  const icone = { bad: 'alert', info: 'info', ok: 'check', warn: 'alert' }[tipo]
  return (
    <div className={`alert alert-${tipo}`} role={tipo === 'bad' ? 'alert' : 'status'}>
      <Icone nome={icone} pequeno />
      <div>{children}</div>
    </div>
  )
}

export function Campo({ rotulo, erro, extra, ...props }) {
  const id = useId()
  return (
    <div className="field">
      <div className="field-top">
        <label htmlFor={id}>{rotulo}</label>
        {extra}
      </div>
      <input
        id={id}
        className={`input ${erro ? 'is-error' : ''}`}
        aria-invalid={erro ? 'true' : undefined}
        aria-describedby={erro ? `${id}-erro` : undefined}
        {...props}
      />
      {erro && <span className="err" id={`${id}-erro`}>{erro}</span>}
    </div>
  )
}

export function CampoSenha({ rotulo = 'Senha', erro, extra, ...props }) {
  const id = useId()
  const [visivel, setVisivel] = useState(false)
  return (
    <div className="field">
      <div className="field-top">
        <label htmlFor={id}>{rotulo}</label>
        {extra}
      </div>
      <div className="with-btn">
        <input
          id={id}
          type={visivel ? 'text' : 'password'}
          className={`input ${erro ? 'is-error' : ''}`}
          aria-invalid={erro ? 'true' : undefined}
          aria-describedby={erro ? `${id}-erro` : undefined}
          maxLength={128}
          {...props}
        />
        <button type="button" onClick={() => setVisivel((v) => !v)} aria-label={visivel ? 'Esconder senha' : 'Mostrar senha'}>
          <Icone nome={visivel ? 'eyeOff' : 'eye'} pequeno />
        </button>
      </div>
      {erro && <span className="err" id={`${id}-erro`}>{erro}</span>}
    </div>
  )
}

// Codigo de 6 digitos do app autenticador (ou de recuperacao, se `recuperacao`)
export function CampoCodigo({ rotulo, valor, aoMudar, erro, recuperacao = false, autoFocus = true }) {
  const id = useId()
  const limpar = (texto) =>
    recuperacao
      ? texto.toLowerCase().replace(/[^a-z0-9-]/g, '').slice(0, 11)
      : texto.replace(/\D/g, '').slice(0, 6)
  return (
    <div className="field">
      <label htmlFor={id}>{rotulo}</label>
      <input
        id={id}
        className={`input code-input num ${recuperacao ? 'is-recovery' : ''} ${erro ? 'is-error' : ''}`}
        value={valor}
        onChange={(e) => aoMudar(limpar(e.target.value))}
        inputMode={recuperacao ? 'text' : 'numeric'}
        autoComplete="one-time-code"
        autoCapitalize="off"
        spellCheck="false"
        placeholder={recuperacao ? 'xxxxx-xxxxx' : '000000'}
        autoFocus={autoFocus}
        aria-invalid={erro ? 'true' : undefined}
        aria-describedby={erro ? `${id}-erro` : undefined}
      />
      {erro && <span className="err" id={`${id}-erro`}>{erro}</span>}
    </div>
  )
}

export function Voltar({ onClick, children = 'Voltar' }) {
  return (
    <button type="button" className="back" onClick={onClick}>
      <Icone nome="arrowL" pequeno /> {children}
    </button>
  )
}
