import { useEffect, useState } from 'react'
import { auth } from '../api.js'
import { Aviso, CampoCodigo, Voltar } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'

// O QR code chega do servidor como SVG. Mostramos como <img> (data:), que
// nunca executa script, em vez de injetar o SVG direto na pagina.
const comoImagem = (svg) => `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
const emGrupos = (segredo) => segredo.match(/.{1,4}/g).join(' ')

export default function Configurar2fa({ aoAtivar, aoCancelar }) {
  const [dados, setDados] = useState(null)
  const [codigo, setCodigo] = useState('')
  const [erro, setErro] = useState('')
  const [erroCodigo, setErroCodigo] = useState('')
  const [copiado, setCopiado] = useState(false)
  const [enviando, setEnviando] = useState(false)

  useEffect(() => {
    let ativo = true
    auth.configurar2fa()
      .then((r) => ativo && setDados(r))
      .catch((err) => ativo && setErro(err.message))
    return () => { ativo = false }
  }, [])

  async function copiar() {
    try {
      await navigator.clipboard.writeText(dados.segredo)
      setCopiado(true)
      setTimeout(() => setCopiado(false), 2000)
    } catch { /* sem permissao de copiar: o usuario digita */ }
  }

  async function enviar(e) {
    e.preventDefault()
    if (codigo.length !== 6) return setErroCodigo('Digite os 6 números do app.')
    setEnviando(true)
    setErro('')
    setErroCodigo('')
    try {
      const r = await auth.ativar2fa(codigo)
      aoAtivar(r.codigos_recuperacao, r.usuario)
    } catch (err) {
      setCodigo('')
      if (err.status === 400) setErroCodigo(err.message)
      else setErro(err.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <Voltar onClick={aoCancelar}>Sair</Voltar>
      <div className="auth-head">
        <h1>Proteja seu acesso</h1>
        <p>Além da senha, o Em Dia pede um código que muda a cada 30 segundos no seu celular.</p>
      </div>
      <Aviso>{erro}</Aviso>
      <ol className="steps">
        <li className="step">
          <span className="step-n">1</span>
          <div className="step-body">
            <b>Instale um app autenticador</b>
            <p>Google Authenticator, Microsoft Authenticator ou outro de sua preferência.</p>
          </div>
        </li>
        <li className="step">
          <span className="step-n">2</span>
          <div className="step-body">
            <b>Escaneie o QR code com o app</b>
            <div className="qr-box">
              <div className="qr">
                {dados ? <img src={comoImagem(dados.qr_svg)} alt="QR code para o app autenticador" /> : <div className="skeleton qr-skeleton" />}
              </div>
              <div className="qr-side">
                <span>Não consegue escanear? Digite esta chave no app:</span>
                <span className="secret num">{dados ? emGrupos(dados.segredo) : '...'}</span>
                <button type="button" className="btn btn-outline" onClick={copiar} disabled={!dados}>
                  <Icone nome={copiado ? 'check' : 'copy'} pequeno /> {copiado ? 'Copiada' : 'Copiar chave'}
                </button>
                {dados && (
                  <a href={dados.link} className="open-app">Está no celular? Abrir no app</a>
                )}
              </div>
            </div>
          </div>
        </li>
        <li className="step">
          <span className="step-n">3</span>
          <div className="step-body">
            <b>Digite o código que aparece no app</b>
            <form className="form" onSubmit={enviar} noValidate>
              <CampoCodigo rotulo="Código de 6 números" valor={codigo} aoMudar={setCodigo} erro={erroCodigo} autoFocus={false} />
              <button className="btn btn-primary btn-lg btn-block" disabled={enviando || !dados}>
                {enviando ? 'Confirmando...' : 'Ativar e continuar'}
              </button>
            </form>
          </div>
        </li>
      </ol>
    </>
  )
}
