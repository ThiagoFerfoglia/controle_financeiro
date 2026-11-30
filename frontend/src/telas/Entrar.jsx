import { useState } from 'react'
import { auth } from '../api.js'
import { Aviso, Campo, CampoSenha } from '../componentes/Campos.jsx'

function saudacao() {
  const h = new Date().getHours()
  return h < 12 ? 'Bom dia.' : h < 18 ? 'Boa tarde.' : 'Boa noite.'
}

export default function Entrar({ aoAvancar, irParaCadastro, aviso }) {
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  async function enviar(e) {
    e.preventDefault()
    if (!email.trim() || !senha) return setErro('Preencha e-mail e senha.')
    setEnviando(true)
    setErro('')
    try {
      const r = await auth.entrar(email.trim(), senha)
      aoAvancar(r.etapa) // "2fa" ou "configurar_2fa"
    } catch (err) {
      setErro(err.message)
      setSenha('')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <div className="auth-head">
        <p className="auth-saud">{saudacao()}</p>
        <h1>Veja como está o seu mês<span className="ponto">.</span></h1>
      </div>
      {aviso && <Aviso tipo="ok">{aviso}</Aviso>}
      <form className="form" onSubmit={enviar} noValidate>
        <Aviso>{erro}</Aviso>
        <Campo
          rotulo="E-mail" type="email" value={email} onChange={(e) => setEmail(e.target.value)}
          autoComplete="username" inputMode="email" autoFocus maxLength={254} placeholder="nome@exemplo.com"
        />
        <CampoSenha value={senha} onChange={(e) => setSenha(e.target.value)} autoComplete="current-password" />
        <div className="acoes">
          <button className="btn btn-primary btn-lg" disabled={enviando}>
            {enviando ? 'Entrando...' : 'Entrar'}
          </button>
          <button type="button" className="btn btn-outline btn-lg" onClick={irParaCadastro}>Criar conta</button>
        </div>
      </form>
    </>
  )
}
