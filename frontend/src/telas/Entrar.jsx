import { useState } from 'react'
import { auth } from '../api.js'
import { Aviso, Campo, CampoSenha } from '../componentes/Campos.jsx'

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
        <h1>Entrar</h1>
        <p>Acesse suas contas e projetos.</p>
      </div>
      {aviso && <Aviso tipo="ok">{aviso}</Aviso>}
      <form className="form" onSubmit={enviar} noValidate>
        <Aviso>{erro}</Aviso>
        <Campo
          rotulo="E-mail" type="email" value={email} onChange={(e) => setEmail(e.target.value)}
          autoComplete="username" inputMode="email" autoFocus maxLength={254} placeholder="nome@exemplo.com"
        />
        <CampoSenha value={senha} onChange={(e) => setSenha(e.target.value)} autoComplete="current-password" />
        <button className="btn btn-primary btn-lg btn-block" disabled={enviando}>
          {enviando ? 'Entrando...' : 'Entrar'}
        </button>
      </form>
      <p className="auth-alt">
        Ainda não tem acesso? <button type="button" className="link-btn" onClick={irParaCadastro}>Criar conta</button>
      </p>
    </>
  )
}
