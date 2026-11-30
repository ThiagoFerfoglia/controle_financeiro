import { useCallback, useEffect, useState } from 'react'
import { api } from '../api.js'
import { Aviso } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'
import { Dinheiro, NavMes, Topo } from '../componentes/Partes.jsx'
import { abrevMes, CATEGORIAS, diaMes, diasAte, nomeMes, plural, soMes, STATUS } from '../formato.js'

const ABERTAS = ['vencida', 'vence_em_breve', 'pendente']

function detalhe(c) {
  const partes = []
  if (c.status === 'pago') partes.push(`Pago em ${diaMes(c.pagamento.pago_em)}`)
  else if (c.status === 'folha') partes.push('Descontado no salário')
  else {
    const d = diasAte(c.vencimento)
    if (d < 0) partes.push(d === -1 ? 'Venceu ontem' : `Venceu há ${-d} dias`)
    else if (d === 0) partes.push('Vence hoje')
    else if (d === 1) partes.push('Vence amanhã')
    else if (c.status === 'vence_em_breve') partes.push(`Vence em ${d} dias`)
  }
  if (c.parcela) partes.push(`Parcela ${c.parcela.numero} de ${c.parcela.total}`)
  if (!partes.length) partes.push(CATEGORIAS[c.categoria])
  return partes.join(' · ')
}

export default function Pagamentos({ abrirMenu, mes, mudarMes, ir, falha }) {
  const [dados, setDados] = useState(null)
  const [erro, setErro] = useState('')
  const [ocupado, setOcupado] = useState(null)

  const carregar = useCallback(async () => {
    try {
      setDados(await api.get(`/mes/${mes}`))
      setErro('')
    } catch (err) {
      falha(err, setErro)
    }
  }, [mes, falha])

  useEffect(() => { setDados(null); carregar() }, [carregar])

  async function agir(conta, pagar) {
    setOcupado(conta.id)
    try {
      if (pagar) await api.post(`/contas/${conta.id}/pagamentos`, { mes })
      else await api.delete(`/contas/${conta.id}/pagamentos/${mes}`)
      await carregar()
    } catch (err) {
      falha(err, setErro)
    } finally {
      setOcupado(null)
    }
  }

  const contas = dados?.contas ?? []
  const abertas = contas
    .filter((c) => ABERTAS.includes(c.status))
    .sort((a, b) => ABERTAS.indexOf(a.status) - ABERTAS.indexOf(b.status) || a.vencimento.localeCompare(b.vencimento))
  const quitadas = contas.filter((c) => !ABERTAS.includes(c.status))
  const total = contas.reduce((s, c) => s + c.valor_centavos, 0)
  const falta = abertas.reduce((s, c) => s + c.valor_centavos, 0)
  const quitado = quitadas.reduce((s, c) => s + (c.pagamento?.valor_pago_centavos ?? c.valor_centavos), 0)
  const pct = total ? Math.round(((total - falta) / total) * 100) : 0
  const vencidas = abertas.filter((c) => c.status === 'vencida').length
  const breve = abertas.filter((c) => c.status === 'vence_em_breve').length

  function linha(c) {
    const aberta = ABERTAS.includes(c.status)
    return (
      <div className={`linha ${aberta ? '' : 'paga'}`} key={c.id}>
        <div className="dia"><b className="num">{c.vencimento.slice(8, 10)}</b><small>{abrevMes(mes)}</small></div>
        <div className="nome"><b>{c.nome}</b><small>{detalhe(c)}</small></div>
        <span className={`badge st-${c.status}`}>{STATUS[c.status]}</span>
        <Dinheiro className="valor" centavos={c.pagamento?.valor_pago_centavos ?? c.valor_centavos} />
        <div className="acao">
          {aberta && (
            <button type="button" className="btn btn-outline btn-sm" onClick={() => agir(c, true)} disabled={ocupado === c.id}>
              {ocupado === c.id ? 'Salvando...' : 'Pagar'}
            </button>
          )}
          {c.status === 'pago' && (
            <>
              <button type="button" className="icone-btn" onClick={() => agir(c, false)} disabled={ocupado === c.id} title="Desfazer pagamento" aria-label={`Desfazer pagamento de ${c.nome}`}>
                <Icone nome="desfazer" pequeno />
              </button>
            </>
          )}
        </div>
      </div>
    )
  }

  return (
    <>
      <Topo
        abrirMenu={abrirMenu}
        acao={<button type="button" className="btn btn-primary" onClick={() => ir('contas', { nova: true })}><Icone nome="plus" /><span>Nova conta</span></button>}
      >
        <NavMes mes={mes} setMes={mudarMes} rotulo={nomeMes(mes)} />
      </Topo>

      <Aviso>{erro}</Aviso>

      {dados && contas.length === 0 && (
        <div className="cartao-app vazio">
          <b>Nenhuma conta em {soMes(mes)}.</b>
          <span>Cadastre suas contas fixas e elas aparecem aqui todo mês.</span>
          <button type="button" className="btn btn-primary" onClick={() => ir('contas', { nova: true })}>Cadastrar conta</button>
        </div>
      )}

      {dados && contas.length > 0 && (
        <>
          <section className="hero">
            <div>
              <p className="kicker">{falta ? `Falta pagar em ${soMes(mes)}` : `Tudo pago em ${soMes(mes)}`}</p>
              <div className="grande"><Dinheiro centavos={falta} /></div>
            </div>
            <div className="hero-info">
              {abertas.length > 0 && (
                <div>
                  <strong>{plural(abertas.length, 'conta em aberto', 'contas em aberto')}</strong>
                  {vencidas > 0 && `, ${plural(vencidas, 'vencida', 'vencidas')}`}
                  {breve > 0 && `, ${breve} vencendo nos próximos dias`}.
                </div>
              )}
              <div className="barra" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Quanto do mês já foi pago">
                <span style={{ width: `${pct}%` }} />
              </div>
              <div><Dinheiro centavos={quitado} /> de <Dinheiro centavos={total} /> já pagos</div>
            </div>
          </section>

          <section>
            <div className="secao-t"><h2>Contas do mês</h2><span>Ordenadas por urgência</span></div>
            <div className="cartao-app">
              {abertas.map(linha)}
              {quitadas.length > 0 && abertas.length > 0 && <div className="sep">Pagas</div>}
              {quitadas.map(linha)}
            </div>
          </section>
        </>
      )}
    </>
  )
}
