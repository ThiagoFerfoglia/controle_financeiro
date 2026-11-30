import { useState } from 'react'
import { auth } from '../api.js'
import { Aviso, CampoCodigo, Voltar } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'

export default function Verificar2fa({ aoEntrar, aoVoltar }) {
  const [recuperacao, setRecuperacao] = useState(false)
  const [codigo, setCodigo] = useState('')
  const [erro, setErro] = useState('')
  const [erroCodigo, setErroCodigo] = useState('')
  const [enviando, setEnviando] = useState(false)

  function trocarModo() {
    setRecuperacao((r) => !r)
    setCodigo('')
    setErroCodigo('')
  }

  async function enviar(e) {
    e.preventDefault()
    const completo = recuperacao ? codigo.length >= 10 : codigo.length === 6
    if (!completo) return setErroCodigo(recuperacao ? 'Digite o código de recuperação completo.' : 'Digite os 6 números do app.')
    setEnviando(true)
    setErro('')
    setErroCodigo('')
    try {
      const r = await auth.verificar2fa(codigo)
      aoEntrar(r.usuario, r.codigos_restantes)
    } catch (err) {
      setCodigo('')
      if (err.status === 401) return aoVoltar('Seu tempo para digitar o código acabou. Entre de novo.')
      if (err.status === 400) setErroCodigo(err.message)
      else setErro(err.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <>
      <Voltar onClick={() => aoVoltar()} />
      <div className="auth-head">
        <h1>Verificação em duas etapas<span className="ponto">.</span></h1>
        <p>
          {recuperacao
            ? 'Digite um dos códigos de recuperação que você guardou.'
            : 'Abra o app autenticador e digite o código do Em Dia.'}
        </p>
      </div>
      <form className="form" onSubmit={enviar} noValidate>
        <Aviso>{erro}</Aviso>
        <CampoCodigo
          key={recuperacao ? 'rec' : 'app'}
          rotulo={recuperacao ? 'Código de recuperação' : 'Código de 6 números'}
          valor={codigo} aoMudar={setCodigo} erro={erroCodigo} recuperacao={recuperacao}
        />
        <button className="btn btn-primary btn-lg btn-block" disabled={enviando}>
          {enviando ? 'Verificando...' : 'Confirmar'}
        </button>
      </form>
      <p className="auth-alt">
        <button type="button" className="link-btn" onClick={trocarModo}>
          <Icone nome={recuperacao ? 'phone' : 'key'} pequeno />{' '}
          {recuperacao ? 'Usar o código do app' : 'Perdeu o celular? Usar código de recuperação'}
        </button>
      </p>
    </>
  )
}
