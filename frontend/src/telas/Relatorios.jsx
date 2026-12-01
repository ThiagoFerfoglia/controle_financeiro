import { useCallback, useEffect, useState } from 'react'
import { api } from '../api.js'
import { Aviso } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'
import { CampoDinheiro, Dinheiro, NavMes, Topo } from '../componentes/Partes.jsx'
import { abrevMes, CATEGORIAS, lerReais, nomeMes, reais, soMes, somarMes } from '../formato.js'

const ABERTAS = ['vencida', 'vence_em_breve', 'pendente']
const COR_CAT = { moradia: 'c1', educacao: 'c5', cartao: 'c4', dividas: 'c2', servicos: 'c6', consumo: 'c3' }

// Numeros do mes a partir da resposta de /api/mes (mesma conta da tela Pagamentos)
function numeros(dados) {
  const contas = dados.contas
  const falta = contas.filter((c) => ABERTAS.includes(c.status)).reduce((s, c) => s + c.valor_centavos, 0)
  // Conta paga entra com o valor que foi pago de verdade (contas variam)
  const quitado = contas.filter((c) => !ABERTAS.includes(c.status))
    .reduce((s, c) => s + (c.pagamento?.valor_pago_centavos ?? c.valor_centavos), 0)
  return { total: falta + quitado, falta, quitado }
}

export default function Relatorios({ abrirMenu, mes, mudarMes, falha }) {
  const [meses, setMeses] = useState(null) // ultimos 6 meses, o atual por ultimo
  const [perfil, setPerfil] = useState(null)
  const [editandoRenda, setEditandoRenda] = useState(false)
  const [erro, setErro] = useState('')

  const carregar = useCallback(async () => {
    try {
      const lista = Array.from({ length: 6 }, (_, i) => somarMes(mes, i - 5))
      const [respostas, p] = await Promise.all([
        Promise.all(lista.map((m) => api.get(`/mes/${m}`))),
        api.get('/perfil'),
      ])
      setMeses(respostas)
      setPerfil(p.perfil)
      setErro('')
    } catch (err) {
      falha(err, setErro)
    }
  }, [mes, falha])

  useEffect(() => { setMeses(null); carregar() }, [carregar])

  const atual = meses?.[5]
  const n = atual && numeros(atual)
  const renda = perfil ? perfil.renda_piso_centavos + perfil.renda_extra_centavos : 0

  const porCategoria = atual
    ? Object.entries(atual.contas.reduce((acc, c) => ({ ...acc, [c.categoria]: (acc[c.categoria] || 0) + (c.pagamento?.valor_pago_centavos ?? c.valor_centavos) }), {}))
      .sort((a, b) => b[1] - a[1])
    : []
  const maiorCat = porCategoria[0]?.[1] || 1
  const maiorMes = meses ? Math.max(1, ...meses.map((d) => numeros(d).total)) : 1

  return (
    <>
      <Topo abrirMenu={abrirMenu} centro={<NavMes mes={mes} setMes={mudarMes} rotulo={nomeMes(mes)} />} />
      <Aviso>{erro}</Aviso>

      {editandoRenda && perfil && (
        <FormRenda perfil={perfil} falha={falha} aoCancelar={() => setEditandoRenda(false)} aoSalvar={(p) => { setPerfil(p); setEditandoRenda(false) }} />
      )}

      {n && perfil && (
        <>
          <section className="bloco">
            <div className="secao-t">
              <h2>Resumo de {soMes(mes)}</h2>
              {!editandoRenda && <button type="button" className="link-btn" onClick={() => setEditandoRenda(true)}>Editar renda</button>}
            </div>
            <div className="cartao-app extrato">
              <div className="item"><span>Salário</span><b><Dinheiro centavos={perfil.renda_piso_centavos} /></b></div>
              <div className="item"><span>Média de extras</span><b><Dinheiro centavos={perfil.renda_extra_centavos} /></b></div>
              <div className="item"><span>Contas do mês ({atual.contas.length})</span><b>- <Dinheiro centavos={n.total} /></b></div>
              <div className="item"><span>Já pago</span><b><Dinheiro centavos={n.quitado} /></b></div>
              <div className="item"><span>Falta pagar</span><b><Dinheiro centavos={n.falta} /></b></div>
              <div className="item total">
                <span>Sobra prevista</span>
                <b className={renda - n.total < 0 ? 'negativo' : 'positivo'}><Dinheiro centavos={renda - n.total} /></b>
              </div>
            </div>
            {renda === 0 && <p className="muted" style={{ marginTop: 10 }}>Cadastre sua renda em "Editar renda" para ver a sobra do mês.</p>}
          </section>

          <section className="bloco">
            <div className="secao-t"><h2>Para onde vai o dinheiro</h2><span>Por categoria</span></div>
            <div className="cartao-app cats">
              {porCategoria.length === 0 && <div className="vazio">Nenhuma conta em {soMes(mes)}.</div>}
              {porCategoria.map(([cat, valor]) => (
                <div className={`cat ${COR_CAT[cat]}`} key={cat}>
                  <span>{CATEGORIAS[cat]}</span>
                  <div className="barra"><span style={{ width: `${(valor / maiorCat) * 100}%`, background: 'var(--cor)' }} /></div>
                  <Dinheiro className="valor" centavos={valor} />
                </div>
              ))}
            </div>
          </section>

          <section className="bloco">
            <div className="secao-t"><h2>Últimos 6 meses</h2><span>Contas por mês</span></div>
            <div className="cartao-app">
              <div className="meses">
                {meses.map((d) => {
                  const x = numeros(d)
                  return (
                    <div className={`mes-col ${d.mes === mes ? 'atual' : ''}`} key={d.mes} title={`${nomeMes(d.mes)}: R$ ${reais(x.total)}`}>
                      <span className="num">{x.total ? `R$ ${reais(Math.round(x.total / 100) * 100).split(',')[0]}` : '-'}</span>
                      <div className="pilha" style={{ flex: 'none', height: `${Math.max(2, (x.total / maiorMes) * 150)}px` }}>
                        <div className="aberto" style={{ height: `${x.total ? (x.falta / x.total) * 100 : 0}%` }} />
                        <div className="pago" style={{ height: `${x.total ? (x.quitado / x.total) * 100 : 0}%` }} />
                      </div>
                      <span>{abrevMes(d.mes)}</span>
                    </div>
                  )
                })}
              </div>
              <div className="legenda">
                <span><i style={{ background: 'var(--azul)' }} />Pago</span>
                <span><i style={{ background: 'var(--ambar)' }} />Em aberto</span>
              </div>
            </div>
          </section>
        </>
      )}
    </>
  )
}

function FormRenda({ perfil, falha, aoSalvar, aoCancelar }) {
  const [piso, setPiso] = useState(reais(perfil.renda_piso_centavos))
  const [extra, setExtra] = useState(reais(perfil.renda_extra_centavos))
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  async function enviar(e) {
    e.preventDefault()
    const p = lerReais(piso || '0')
    const x = lerReais(extra || '0')
    if (p === null || x === null) return setErro('Confira os valores.')
    setEnviando(true)
    setErro('')
    try {
      const r = await api.patch('/perfil', { renda_piso_centavos: p, renda_extra_centavos: x })
      aoSalvar(r.perfil)
    } catch (err) {
      falha(err, setErro)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form className="painel etapa" onSubmit={enviar} noValidate>
      <h2>Sua renda</h2>
      <Aviso>{erro}</Aviso>
      <div className="grade" style={{ marginTop: erro ? 16 : 0 }}>
        <CampoDinheiro rotulo="Salário (o que entra todo mês)" valor={piso} aoMudar={setPiso} autoFocus />
        <CampoDinheiro rotulo="Média de extras" valor={extra} aoMudar={setExtra} />
      </div>
      <div className="acoes">
        <button className="btn btn-primary" disabled={enviando}><Icone nome="check" pequeno />{enviando ? 'Salvando...' : 'Salvar renda'}</button>
        <button type="button" className="btn btn-ghost" onClick={aoCancelar}>Cancelar</button>
      </div>
    </form>
  )
}
