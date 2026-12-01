import { Fragment, useCallback, useEffect, useState } from 'react'
import { api } from '../api.js'
import { Aviso } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'
import { CampoDinheiro, Dinheiro, NavMes, Topo } from '../componentes/Partes.jsx'
import { abrevMes, CATEGORIAS, diaMes, diasAte, hojeISO, lerReais, mesAtual, nomeMes, plural, reais, soMes, STATUS } from '../formato.js'

const ABERTAS = ['vencida', 'vence_em_breve', 'pendente']
const SEMANA = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S']
const VOLTA = 2 * Math.PI * 38 // circunferencia da rosca

function detalhe(c) {
  const partes = []
  if (c.status === 'pago') {
    partes.push(`Pago em ${diaMes(c.pagamento.pago_em)}`)
    if (c.pagamento.valor_pago_centavos !== c.valor_centavos) partes.push(`previsto R$ ${reais(c.valor_centavos)}`)
  } else if (c.status === 'folha') partes.push('Descontado no salário')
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
  const [perfil, setPerfil] = useState(null)
  const [erro, setErro] = useState('')
  const [ocupado, setOcupado] = useState(null)
  const [editando, setEditando] = useState(null) // id da conta com o "novo valor" aberto

  const carregar = useCallback(async () => {
    try {
      const [m, p] = await Promise.all([api.get(`/mes/${mes}`), api.get('/perfil')])
      setDados(m)
      setPerfil(p.perfil)
      setErro('')
    } catch (err) {
      falha(err, setErro)
    }
  }, [mes, falha])

  useEffect(() => { setDados(null); setEditando(null); carregar() }, [carregar])

  async function agir(conta, fazer) {
    setOcupado(conta.id)
    try {
      await fazer()
      setEditando(null)
      await carregar()
      return true
    } catch (err) {
      falha(err, setErro)
      return false
    } finally {
      setOcupado(null)
    }
  }

  const pagar = (c, valor) => agir(c, () => api.post(`/contas/${c.id}/pagamentos`, valor ? { mes, valor_pago_centavos: valor } : { mes }))
  const desfazer = (c) => agir(c, () => api.delete(`/contas/${c.id}/pagamentos/${mes}`))
  const corrigir = (c, valor) => agir(c, () => api.patch(`/contas/${c.id}/pagamentos/${mes}`, { valor_pago_centavos: valor }))

  const contas = dados?.contas ?? []
  const abertas = contas
    .filter((c) => ABERTAS.includes(c.status))
    .sort((a, b) => ABERTAS.indexOf(a.status) - ABERTAS.indexOf(b.status) || a.vencimento.localeCompare(b.vencimento))
  const quitadas = contas.filter((c) => !ABERTAS.includes(c.status))
  const valorDe = (c) => c.pagamento?.valor_pago_centavos ?? c.valor_centavos
  const falta = abertas.reduce((s, c) => s + c.valor_centavos, 0)
  const quitado = quitadas.reduce((s, c) => s + valorDe(c), 0)
  const total = falta + quitado
  const pct = total ? Math.round((quitado / total) * 100) : 0
  const vencidas = abertas.filter((c) => c.status === 'vencida').length
  const breve = abertas.filter((c) => c.status === 'vence_em_breve').length
  const renda = perfil ? perfil.renda_piso_centavos + perfil.renda_extra_centavos : 0

  function linha(c) {
    const aberta = ABERTAS.includes(c.status)
    return (
      <Fragment key={c.id}>
        <div className={`linha ${aberta ? '' : 'paga'}`}>
          <div className="dia"><b className="num">{c.vencimento.slice(8, 10)}</b><small>{abrevMes(mes)}</small></div>
          <div className="nome"><b>{c.nome}</b><small>{detalhe(c)}</small></div>
          <span className={`badge st-${c.status}`}>{STATUS[c.status]}</span>
          <Dinheiro className="valor" centavos={valorDe(c)} />
          <div className="acao">
            {c.status !== 'folha' && (
              <button type="button" className={`icone-btn ${editando === c.id ? 'on' : ''}`} onClick={() => setEditando(editando === c.id ? null : c.id)} title="Novo valor" aria-label={`Novo valor para ${c.nome}`} aria-expanded={editando === c.id}>
                <Icone nome="lapis" pequeno />
              </button>
            )}
            {aberta && (
              <button type="button" className="btn btn-outline btn-sm" onClick={() => pagar(c)} disabled={ocupado === c.id}>
                {ocupado === c.id ? 'Salvando...' : 'Pagar'}
              </button>
            )}
            {c.status === 'pago' && (
              <button type="button" className="icone-btn" onClick={() => desfazer(c)} disabled={ocupado === c.id} title="Desfazer pagamento" aria-label={`Desfazer pagamento de ${c.nome}`}>
                <Icone nome="desfazer" pequeno />
              </button>
            )}
          </div>
        </div>
        {editando === c.id && (
          <NovoValor
            conta={c}
            mes={mes}
            aberta={aberta}
            ocupado={ocupado === c.id}
            aoSalvar={(valor) => (aberta ? pagar(c, valor) : corrigir(c, valor))}
            aoCancelar={() => setEditando(null)}
          />
        )}
      </Fragment>
    )
  }

  return (
    <>
      <Topo
        abrirMenu={abrirMenu}
        centro={<NavMes mes={mes} setMes={mudarMes} rotulo={nomeMes(mes)} />}
        acao={<button type="button" className="btn btn-primary" onClick={() => ir('contas', { nova: true })}><Icone nome="plus" /><span>Nova conta</span></button>}
      />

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
          <section className="painel-mes">
            <div className="hero-num">
              <p className="kicker">{falta ? `Falta pagar em ${soMes(mes)}` : `Tudo pago em ${soMes(mes)}`}</p>
              <div className="grande"><Dinheiro centavos={falta} /></div>
              <p className="hero-frase">
                {abertas.length > 0
                  ? <><strong>{plural(abertas.length, 'conta em aberto', 'contas em aberto')}</strong>{vencidas > 0 && `, ${plural(vencidas, 'vencida', 'vencidas')}`}{breve > 0 && `, ${breve} vencendo nos próximos dias`}.</>
                  : <>Todas as {contas.length} contas do mês estão em dia.</>}
              </p>
            </div>

            <div className="rosca">
              <svg viewBox="0 0 100 100" role="img" aria-label={`${pct}% do mês já pago`}>
                <circle cx="50" cy="50" r="38" fill="none" stroke="var(--surface-3)" strokeWidth="13" />
                <circle cx="50" cy="50" r="38" fill="none" stroke="var(--azul)" strokeWidth="13" strokeLinecap={pct > 0 && pct < 100 ? 'round' : 'butt'} strokeDasharray={`${(pct / 100) * VOLTA} ${VOLTA}`} transform="rotate(-90 50 50)" />
                <text x="50" y="49" textAnchor="middle" className="rosca-pct">{pct}%</text>
                <text x="50" y="63" textAnchor="middle" className="rosca-rot">pago</text>
              </svg>
              <ul className="legenda-rosca">
                <li><i style={{ background: 'var(--azul)' }} />Pago<Dinheiro centavos={quitado} /></li>
                <li><i style={{ background: 'var(--surface-3)' }} />Falta<Dinheiro centavos={falta} /></li>
              </ul>
            </div>

            <dl className="seu-mes">
              <div><dt>Renda</dt><dd>{renda ? <Dinheiro centavos={renda} /> : <button type="button" className="link-btn" onClick={() => ir('relatorios')}>Cadastrar</button>}</dd></div>
              <div><dt>Contas do mês</dt><dd><Dinheiro centavos={total} /></dd></div>
              <div className="sobra">
                <dt>Sobra prevista</dt>
                <dd className={renda - total < 0 ? 'negativo' : 'positivo'}>{renda ? <Dinheiro centavos={renda - total} /> : '-'}</dd>
              </div>
            </dl>
          </section>

          <Calendario mes={mes} contas={contas} />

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

// Faixa com os dias do mes e um ponto em cada vencimento, na cor do status
function Calendario({ mes, contas }) {
  const ano = Number(mes.slice(0, 4))
  const m = Number(mes.slice(5))
  const dias = new Date(ano, m, 0).getDate()
  const hoje = mes === mesAtual() ? Number(hojeISO().slice(8, 10)) : null
  const porDia = {}
  for (const c of contas) (porDia[Number(c.vencimento.slice(8, 10))] ??= []).push(c)

  return (
    <section className="calendario" aria-label={`Vencimentos de ${soMes(mes)}`}>
      <div className="secao-t"><h2>Vencimentos</h2><span>{plural(contas.length, 'conta', 'contas')} em {soMes(mes)}</span></div>
      <div className="cal-faixa" style={{ gridTemplateColumns: `repeat(${dias}, minmax(26px, 1fr))` }}>
        {Array.from({ length: dias }, (_, i) => {
          const d = i + 1
          const semana = new Date(ano, m - 1, d).getDay()
          const doDia = porDia[d] ?? []
          return (
            <div key={d} className={`cal-dia ${semana === 0 || semana === 6 ? 'fim' : ''} ${d === hoje ? 'hoje' : ''} ${doDia.length ? 'tem' : ''}`} title={doDia.map((c) => `${c.nome}: ${STATUS[c.status]}`).join('\n') || undefined}>
              <small>{SEMANA[semana]}</small>
              <b className="num">{d}</b>
              <span className="pontos">{doDia.map((c) => <i key={c.id} className={`st-${c.status}`} />)}</span>
            </div>
          )
        })}
      </div>
    </section>
  )
}

function NovoValor({ conta, mes, aberta, ocupado, aoSalvar, aoCancelar }) {
  const [valor, setValor] = useState(reais(conta.pagamento?.valor_pago_centavos ?? conta.valor_centavos))
  const [erro, setErro] = useState('')

  function enviar(e) {
    e.preventDefault()
    const centavos = lerReais(valor)
    if (!centavos) return setErro('Informe um valor maior que zero.')
    setErro('')
    aoSalvar(centavos)
  }

  return (
    <form className="linha-edicao etapa" onSubmit={enviar} noValidate>
      <CampoDinheiro rotulo={`Valor de ${soMes(mes)}`} valor={valor} aoMudar={setValor} erro={erro} autoFocus />
      <p className="muted">
        {aberta
          ? `Veio diferente de R$ ${reais(conta.valor_centavos)}? Salve o valor certo e a conta fica paga.`
          : 'Corrige o valor que foi pago neste mês.'}
      </p>
      <div className="acoes">
        <button className="btn btn-primary btn-sm" disabled={ocupado}>{ocupado ? 'Salvando...' : aberta ? 'Pagar com esse valor' : 'Salvar valor'}</button>
        <button type="button" className="btn btn-ghost btn-sm" onClick={aoCancelar}>Cancelar</button>
      </div>
    </form>
  )
}
