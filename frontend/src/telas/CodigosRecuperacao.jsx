import { useState } from 'react'
import { Aviso } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'

// Os codigos so aparecem UMA vez (no banco fica so o hash deles).
export default function CodigosRecuperacao({ codigos, aoContinuar }) {
  const [guardei, setGuardei] = useState(false)
  const [copiado, setCopiado] = useState(false)
  const texto = `Em Dia - códigos de recuperação\nCada código funciona uma vez só.\n\n${codigos.join('\n')}\n`

  async function copiar() {
    try {
      await navigator.clipboard.writeText(texto)
      setCopiado(true)
      setTimeout(() => setCopiado(false), 2000)
    } catch { /* sem permissao: o usuario pode baixar */ }
  }

  function baixar() {
    const url = URL.createObjectURL(new Blob([texto], { type: 'text/plain;charset=utf-8' }))
    const a = document.createElement('a')
    a.href = url
    a.download = 'em-dia-codigos-de-recuperacao.txt'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <>
      <div className="auth-head">
        <h1>Guarde seus códigos</h1>
        <p>Se perder o celular, use um destes códigos no lugar do código do app. Cada um funciona uma vez só.</p>
      </div>
      <Aviso tipo="warn">Eles não aparecem de novo. Guarde num lugar seguro, fora deste celular.</Aviso>
      <ul className="codes num" aria-label="Códigos de recuperação">
        {codigos.map((c) => <li key={c}>{c}</li>)}
      </ul>
      <div className="row-btns">
        <button type="button" className="btn btn-outline" onClick={copiar}>
          <Icone nome={copiado ? 'check' : 'copy'} pequeno /> {copiado ? 'Copiados' : 'Copiar'}
        </button>
        <button type="button" className="btn btn-outline" onClick={baixar}>
          <Icone nome="download" pequeno /> Baixar .txt
        </button>
      </div>
      <label className="check">
        <input type="checkbox" checked={guardei} onChange={(e) => setGuardei(e.target.checked)} />
        <span>Guardei meus códigos em um lugar seguro.</span>
      </label>
      <button className="btn btn-primary btn-lg btn-block" disabled={!guardei} onClick={aoContinuar}>
        Continuar
      </button>
    </>
  )
}
