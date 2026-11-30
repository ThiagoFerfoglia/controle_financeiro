import { useState } from 'react'
import { auth } from '../api.js'
import { Aviso, Campo, CampoSenha } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'

// Mesmas regras do backend (app/seguranca/senhas.py). Aqui so servem para
// mostrar na hora o que falta; quem decide de verdade e o servidor.
const REGRAS = [
  ['6 caracteres ou mais', (s) => s.length >= 6],
  ['Letra maiúscula', (s) => /[A-ZÀ-Ý]/.test(s)],
  ['Letra minúscula', (s) => /[a-zß-ÿ]/.test(s)],
  ['Número', (s) => /\d/.test(s)],
  ['Caractere especial', (s) => /[^\p{L}\p{N}]/u.test(s)],
]

export default function Cadastro({ aoAvancar, irParaEntrar }) {
  const [nome, setNome] = useState('')
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [confirma, setConfirma] = useState('')
  const [erro, setErro] = useState('')
  const [campos, setCampos] = useState({})
  const [enviando, setEnviando] = useState(false)

  const senhaOk = REGRAS.every(([, teste]) => teste(senha))

  async function enviar(e) {
    e.preventDefault()
    const locais = {}
    if (!nome.trim()) locais.nome = 'Informe seu nome.'
    if (!email.trim()) locais.email = 'Informe seu e-mail.'
    if (!senhaOk) locais.senha = 'A senha ainda não cumpre todas as regras.'
    else if (senha !== confirma) locais.confirma = 'As senhas não são iguais.'
    setCampos(locais)
    if (Object.keys(locais).length) return setErro('')

    setEnviando(true)
    setErro('')
    try {
      await auth.cadastrar(nome.trim(), email.trim(), senha)
      aoAvancar('configurar_2fa')
    } catch (err) {
      setErro(err.message)
      setCampos(err.campos)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <div className="auth-head">
        <h1>Criar conta</h1>
        <p>Cada pessoa tem o próprio acesso e vê só as próprias contas.</p>
      </div>
      <form className="form" onSubmit={enviar} noValidate>
        <Aviso>{erro}</Aviso>
        <Campo rotulo="Nome" value={nome} onChange={(e) => setNome(e.target.value)} autoComplete="name" autoFocus maxLength={80} erro={campos.nome} />
        <Campo
          rotulo="E-mail" type="email" value={email} onChange={(e) => setEmail(e.target.value)}
          autoComplete="email" inputMode="email" maxLength={254} placeholder="nome@exemplo.com" erro={campos.email}
        />
        <CampoSenha value={senha} onChange={(e) => setSenha(e.target.value)} autoComplete="new-password" erro={campos.senha} />
        <ul className="rules" aria-label="Regras da senha">
          {REGRAS.map(([texto, teste]) => {
            const ok = teste(senha)
            return (
              <li key={texto} className={ok ? 'ok' : ''}>
                <Icone nome={ok ? 'check' : 'x'} />
                {texto}
                <span className="sr-only">{ok ? '(cumprida)' : '(falta)'}</span>
              </li>
            )
          })}
        </ul>
        <CampoSenha
          rotulo="Confirme a senha" value={confirma} onChange={(e) => setConfirma(e.target.value)}
          autoComplete="new-password" erro={campos.confirma}
        />
        <button className="btn btn-primary btn-lg btn-block" disabled={enviando}>
          {enviando ? 'Criando...' : 'Criar conta'}
        </button>
      </form>
      <p className="auth-alt">
        Já tem acesso? <button type="button" className="link-btn" onClick={irParaEntrar}>Entrar</button>
      </p>
    </>
  )
}
