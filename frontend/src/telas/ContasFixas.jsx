import { useCallback, useEffect, useState } from 'react'
import { api } from '../api.js'
import { Aviso } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'
import { CampoDinheiro, CampoLivre, Confirmar, Dinheiro, Topo } from '../componentes/Partes.jsx'
import { CATEGORIAS, lerReais, mesAtual, mesCurto, plural, reais } from '../formato.js'

const VAZIA = {
  nome: '', valor: '', dia_vencimento: '', categoria: 'moradia', inicio_mes: mesAtual(), fim_mes: '',
  parcelado: false, desconto_folha: false, observacao: '', ativo: true,
}

function periodo(c) {
  if (c.fim_mes) return `${mesCurto(c.inicio_mes)} até ${mesCurto(c.fim_mes)}`
  return `desde ${mesCurto(c.inicio_mes)}`
}

export default function ContasFixas({ abrirMenu, pedido, falha }) {
  const [contas, setContas] = useState(null)
  const [erro, setErro] = useState('')
  const [editando, setEditando] = useState(pedido?.nova ? 'nova' : null) // 'nova' | conta
  const [excluindo, setExcluindo] = useState(null)
  const [ocupado, setOcupado] = useState(false)

  const carregar = useCallback(async () => {
    try {
      setContas((await api.get('/contas')).contas)
    } catch (err) {
      falha(err, setErro)
    }
  }, [falha])

  useEffect(() => { carregar() }, [carregar])

  async function excluir(conta) {
    setOcupado(true)
    try {
      await api.delete(`/contas/${conta.id}`)
      setExcluindo(null)
      await carregar()
    } catch (err) {
      falha(err, setErro)
    } finally {
      setOcupado(false)
    }
  }

  const ativas = contas?.filter((c) => c.ativo) ?? []
  const totalAtivas = ativas.reduce((s, c) => s + c.valor_centavos, 0)

  return (
    <>
      <Topo
        abrirMenu={abrirMenu}
        acao={editando ? null : (
          <button type="button" className="btn btn-primary" onClick={() => { setEditando('nova'); setExcluindo(null) }}>
            <Icone nome="plus" /><span>Nova conta</span>
          </button>
        )}
      >
        <h1>Contas fixas</h1>
      </Topo>

      <Aviso>{erro}</Aviso>

      {editando && (
        <FormConta
          key={editando === 'nova' ? 'nova' : editando.id}
          conta={editando === 'nova' ? null : editando}
          falha={falha}
          aoSalvar={async () => { setEditando(null); await carregar() }}
          aoCancelar={() => setEditando(null)}
        />
      )}

      {contas && contas.length === 0 && !editando && (
        <div className="cartao-app vazio">
          <b>Nenhuma conta cadastrada.</b>
          <span>Aluguel, internet, escola, cartão: tudo o que se repete todo mês.</span>
          <button type="button" className="btn btn-primary" onClick={() => setEditando('nova')}>Cadastrar conta</button>
        </div>
      )}

      {contas && contas.length > 0 && (
        <section>
          <div className="secao-t">
            <h2>{plural(contas.length, 'conta', 'contas')}</h2>
            <span>R$ {reais(totalAtivas)} por mês nas ativas</span>
          </div>
          <div className="cartao-app">
            {contas.map((c) => (
              <div className={`conta ${c.ativo ? '' : 'inativa'}`} key={c.id}>
                <div className="nome">
                  <b>{c.nome}</b>
                  <small>{CATEGORIAS[c.categoria]} · dia {c.dia_vencimento} · {periodo(c)}</small>
                </div>
                <div className="tags">
                  {c.parcelado && <span className="tag">Parcelada</span>}
                  {c.desconto_folha && <span className="tag">Na folha</span>}
                  {!c.ativo && <span className="tag">Pausada</span>}
                </div>
                <Dinheiro className="valor" centavos={c.valor_centavos} />
                <div className="acao">
                  <button type="button" className="icone-btn" onClick={() => { setEditando(c); setExcluindo(null); window.scrollTo(0, 0) }} aria-label={`Editar ${c.nome}`} title="Editar">
                    <Icone nome="lapis" pequeno />
                  </button>
                  <button type="button" className="icone-btn perigo" onClick={() => setExcluindo(c.id)} aria-label={`Excluir ${c.nome}`} title="Excluir">
                    <Icone nome="lixo" pequeno />
                  </button>
                </div>
                {excluindo === c.id && (
                  <Confirmar
                    texto={`Excluir "${c.nome}" e todo o histórico de pagamentos dela?`}
                    ocupado={ocupado}
                    aoConfirmar={() => excluir(c)}
                    aoCancelar={() => setExcluindo(null)}
                  />
                )}
              </div>
            ))}
          </div>
        </section>
      )}
    </>
  )
}

function FormConta({ conta, falha, aoSalvar, aoCancelar }) {
  const [f, setF] = useState(() => conta
    ? { ...conta, valor: reais(conta.valor_centavos), fim_mes: conta.fim_mes ?? '', observacao: conta.observacao ?? '' }
    : VAZIA)
  const [campos, setCampos] = useState({})
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const muda = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))

  async function enviar(e) {
    e.preventDefault()
    const locais = {}
    const valor = lerReais(f.valor)
    const dia = Number(f.dia_vencimento)
    if (!f.nome.trim()) locais.nome = 'Dê um nome para a conta.'
    if (!valor) locais.valor_centavos = 'Informe um valor maior que zero.'
    if (!Number.isInteger(dia) || dia < 1 || dia > 31) locais.dia_vencimento = 'Dia entre 1 e 31.'
    if (!f.inicio_mes) locais.inicio_mes = 'Informe o primeiro mês.'
    if (f.parcelado && !f.fim_mes) locais.fim_mes = 'Conta parcelada precisa do mês da última parcela.'
    setCampos(locais)
    if (Object.keys(locais).length) return setErro('')

    const corpo = {
      nome: f.nome.trim(), valor_centavos: valor, dia_vencimento: dia, categoria: f.categoria,
      inicio_mes: f.inicio_mes, fim_mes: f.fim_mes || null, parcelado: f.parcelado,
      desconto_folha: f.desconto_folha, observacao: f.observacao.trim() || null,
    }
    if (conta) corpo.ativo = f.ativo
    setEnviando(true)
    setErro('')
    try {
      if (conta) await api.patch(`/contas/${conta.id}`, corpo)
      else await api.post('/contas', corpo)
      await aoSalvar()
    } catch (err) {
      setCampos(err.campos || {})
      falha(err, setErro)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form className="painel etapa" onSubmit={enviar} noValidate>
      <h2>{conta ? `Editar ${conta.nome}` : 'Nova conta'}</h2>
      <Aviso>{erro}</Aviso>
      <div className="grade" style={{ marginTop: erro ? 16 : 0 }}>
        <CampoLivre rotulo="Nome" value={f.nome} onChange={muda('nome')} maxLength={80} erro={campos.nome} autoFocus placeholder="Ex.: Aluguel" />
        <CampoDinheiro rotulo="Valor por mês" valor={f.valor} aoMudar={(v) => setF((x) => ({ ...x, valor: v }))} erro={campos.valor_centavos} />
        <CampoLivre rotulo="Dia do vencimento" type="number" min={1} max={31} inputMode="numeric" value={f.dia_vencimento} onChange={muda('dia_vencimento')} erro={campos.dia_vencimento} />
        <CampoLivre rotulo="Categoria" como="select" value={f.categoria} onChange={muda('categoria')} erro={campos.categoria}>
          {Object.entries(CATEGORIAS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </CampoLivre>
        <CampoLivre rotulo="Primeiro mês" type="month" value={f.inicio_mes} onChange={muda('inicio_mes')} erro={campos.inicio_mes} />
        <CampoLivre rotulo="Último mês (vazio se não tem fim)" type="month" value={f.fim_mes} onChange={muda('fim_mes')} erro={campos.fim_mes} />
        <label className="check"><input type="checkbox" checked={f.parcelado} onChange={muda('parcelado')} /><span>É parcelada (mostra "parcela 3 de 10")</span></label>
        <label className="check"><input type="checkbox" checked={f.desconto_folha} onChange={muda('desconto_folha')} /><span>Descontada direto no salário</span></label>
        {conta && <label className="check"><input type="checkbox" checked={f.ativo} onChange={muda('ativo')} /><span>Ativa (desmarque para pausar sem apagar)</span></label>}
        <div className="todo">
          <CampoLivre rotulo="Observação" como="textarea" value={f.observacao} onChange={muda('observacao')} maxLength={200} erro={campos.observacao} />
        </div>
      </div>
      <div className="acoes">
        <button className="btn btn-primary" disabled={enviando}>{enviando ? 'Salvando...' : conta ? 'Salvar alterações' : 'Cadastrar conta'}</button>
        <button type="button" className="btn btn-ghost" onClick={aoCancelar}>Cancelar</button>
      </div>
    </form>
  )
}
