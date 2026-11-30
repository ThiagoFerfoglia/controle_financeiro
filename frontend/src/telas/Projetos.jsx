import { useCallback, useEffect, useState } from 'react'
import { api } from '../api.js'
import { Aviso, Voltar } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'
import { CampoDinheiro, CampoLivre, Confirmar, Dinheiro, Topo } from '../componentes/Partes.jsx'
import { dataBR, hojeISO, lerReais, mesAtual, mesCurto, plural, reais, somarMes } from '../formato.js'

const CORES = ['c1', 'c2', 'c3', 'c4', 'c5', 'c6']
const COLUNAS = [['a_fazer', 'A fazer'], ['em_andamento', 'Em andamento'], ['concluida', 'Concluída']]
const SITUACAO = { ativo: 'Ativo', pausado: 'Pausado', concluido: 'Concluído' }

function ritmo(p) {
  if (p.falta_centavos === 0) return 'Meta alcançada'
  if (p.meses_restantes === 0) return `Prazo era ${mesCurto(p.prazo_mes)}`
  return `R$ ${reais(p.por_mes_centavos)} por mês até ${mesCurto(p.prazo_mes)}`
}

export default function Projetos({ abrirMenu, falha }) {
  const [projetos, setProjetos] = useState(null)
  const [aberto, setAberto] = useState(null) // id do projeto aberto
  const [criando, setCriando] = useState(false)
  const [erro, setErro] = useState('')

  const carregar = useCallback(async () => {
    try {
      setProjetos((await api.get('/projetos')).projetos)
    } catch (err) {
      falha(err, setErro)
    }
  }, [falha])

  useEffect(() => { carregar() }, [carregar])

  const projeto = projetos?.find((p) => p.id === aberto)
  if (projeto) {
    return (
      <Detalhe
        key={projeto.id}
        projeto={projeto}
        abrirMenu={abrirMenu}
        falha={falha}
        aoMudar={(p) => setProjetos((lista) => lista.map((x) => (x.id === p.id ? p : x)))}
        aoExcluir={() => { setAberto(null); carregar() }}
        aoVoltar={() => setAberto(null)}
      />
    )
  }

  return (
    <>
      <Topo
        abrirMenu={abrirMenu}
        acao={!criando && <button type="button" className="btn btn-primary" onClick={() => setCriando(true)}><Icone nome="plus" /><span>Novo projeto</span></button>}
      >
        <h1>Projetos</h1>
      </Topo>
      <Aviso>{erro}</Aviso>

      {criando && (
        <FormProjeto falha={falha} aoCancelar={() => setCriando(false)} aoSalvar={(p) => { setCriando(false); setProjetos((l) => [...l, p]); setAberto(p.id) }} />
      )}

      {projetos && projetos.length === 0 && !criando && (
        <div className="cartao-app vazio">
          <b>Nenhum projeto ainda.</b>
          <span>Reserva de emergência, quitar uma dívida, juntar para uma viagem.</span>
          <button type="button" className="btn btn-primary" onClick={() => setCriando(true)}>Criar projeto</button>
        </div>
      )}

      {projetos && projetos.length > 0 && (
        <div className="projs">
          {projetos.map((p) => (
            <button type="button" className={`proj ${p.cor}`} key={p.id} onClick={() => { setAberto(p.id); window.scrollTo(0, 0) }}>
              <div className="proj-t"><b>{p.nome}</b><span className="num">{p.percentual}%</span></div>
              <div className="barra"><span style={{ width: `${p.percentual}%` }} /></div>
              <small><Dinheiro centavos={p.guardado_centavos} /> de <Dinheiro centavos={p.meta_centavos} /> · {p.etapas_concluidas} de {plural(p.etapas_total, 'etapa', 'etapas')}</small>
              <small>{ritmo(p)}</small>
              {p.status !== 'ativo' && <span className="tag">{SITUACAO[p.status]}</span>}
            </button>
          ))}
        </div>
      )}
    </>
  )
}

function Detalhe({ projeto: p, abrirMenu, falha, aoMudar, aoExcluir, aoVoltar }) {
  const [editando, setEditando] = useState(false)
  const [excluindo, setExcluindo] = useState(false)
  const [erro, setErro] = useState('')
  const [ocupado, setOcupado] = useState(false)

  // Etapas e aportes: o servidor devolve o projeto inteiro atualizado
  async function mexer(fazer) {
    setOcupado(true)
    setErro('')
    try {
      const r = await fazer()
      if (r?.projeto) aoMudar(r.projeto)
      return true
    } catch (err) {
      falha(err, setErro)
      return false
    } finally {
      setOcupado(false)
    }
  }

  async function excluir() {
    if (await mexer(() => api.delete(`/projetos/${p.id}`))) aoExcluir()
  }

  return (
    <>
      <Topo
        abrirMenu={abrirMenu}
        acao={(
          <div className="acoes">
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => { setEditando(true); setExcluindo(false) }}><Icone nome="lapis" pequeno />Editar</button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setExcluindo(true)}><Icone nome="lixo" pequeno />Excluir</button>
          </div>
        )}
      >
        <Voltar onClick={aoVoltar}>Projetos</Voltar>
      </Topo>

      {excluindo && (
        <div className="painel">
          <Confirmar
            texto={`Excluir "${p.nome}" com todas as etapas e aportes?`}
            ocupado={ocupado}
            aoConfirmar={excluir}
            aoCancelar={() => setExcluindo(false)}
          />
        </div>
      )}
      <Aviso>{erro}</Aviso>

      {editando && (
        <FormProjeto projeto={p} falha={falha} aoCancelar={() => setEditando(false)} aoSalvar={(novo) => { setEditando(false); aoMudar(novo) }} />
      )}

      <section className={`proj-det ${p.cor}`}>
        <div>
          <h1>{p.nome}</h1>
          {p.descricao && <p>{p.descricao}</p>}
        </div>
        <span className="pct num">{p.percentual}%</span>
        <div className="barra todo"><span style={{ width: `${p.percentual}%` }} /></div>
        <div className="fatos todo">
          <span>Guardado <b><Dinheiro centavos={p.guardado_centavos} /></b></span>
          <span>Meta <b><Dinheiro centavos={p.meta_centavos} /></b></span>
          <span>Falta <b><Dinheiro centavos={p.falta_centavos} /></b></span>
          <span><b>{ritmo(p)}</b></span>
          {p.status !== 'ativo' && <span>Situação <b>{SITUACAO[p.status]}</b></span>}
        </div>
      </section>

      <section className="bloco">
        <div className="secao-t"><h2>Etapas</h2><span>{p.etapas_concluidas} de {plural(p.etapas_total, 'concluída', 'concluídas')}</span></div>
        <div className="quadro">
          {COLUNAS.map(([status, titulo], i) => {
            const etapas = p.etapas.filter((e) => e.status === status)
            return (
              <div className="coluna" key={status}>
                <h3>{titulo}<span>{etapas.length}</span></h3>
                {etapas.map((e) => (
                  <div className="etapa-card" key={e.id}>
                    {e.texto}
                    <div className="mover">
                      {i > 0 && (
                        <button type="button" className="icone-btn" disabled={ocupado} onClick={() => mexer(() => api.patch(`/etapas/${e.id}`, { status: COLUNAS[i - 1][0] }))} aria-label={`Mover para ${COLUNAS[i - 1][1]}`} title={`Mover para ${COLUNAS[i - 1][1]}`}>
                          <Icone nome="chevL" pequeno />
                        </button>
                      )}
                      {i < COLUNAS.length - 1 && (
                        <button type="button" className="icone-btn" disabled={ocupado} onClick={() => mexer(() => api.patch(`/etapas/${e.id}`, { status: COLUNAS[i + 1][0] }))} aria-label={`Mover para ${COLUNAS[i + 1][1]}`} title={`Mover para ${COLUNAS[i + 1][1]}`}>
                          <Icone nome="chevR" pequeno />
                        </button>
                      )}
                      <button type="button" className="icone-btn perigo" disabled={ocupado} onClick={() => mexer(() => api.delete(`/etapas/${e.id}`))} aria-label="Excluir etapa" title="Excluir etapa">
                        <Icone nome="lixo" pequeno />
                      </button>
                    </div>
                  </div>
                ))}
                {status === 'a_fazer' && <NovaEtapa ocupado={ocupado} aoCriar={(texto) => mexer(() => api.post(`/projetos/${p.id}/etapas`, { texto }))} />}
              </div>
            )
          })}
        </div>
      </section>

      <section className="bloco">
        <div className="secao-t"><h2>Aportes</h2><span>{plural(p.aportes.length, 'registro', 'registros')}</span></div>
        <div className="cartao-app">
          <NovoAporte ocupado={ocupado} aoCriar={(corpo) => mexer(() => api.post(`/projetos/${p.id}/aportes`, corpo))} />
          <div className="aportes">
            {p.aportes.length === 0 && <div className="vazio">Nenhum valor guardado ainda.</div>}
            {p.aportes.map((a) => (
              <div className="aporte" key={a.id}>
                <span className="muted num">{dataBR(a.data).slice(0, 5)}</span>
                <span className="nome"><b>{a.nota || 'Aporte'}</b><small className="num">{dataBR(a.data)}</small></span>
                <Dinheiro className="valor" centavos={a.valor_centavos} />
                <button type="button" className="icone-btn perigo" disabled={ocupado} onClick={() => mexer(() => api.delete(`/aportes/${a.id}`))} aria-label="Excluir aporte" title="Excluir aporte">
                  <Icone nome="lixo" pequeno />
                </button>
              </div>
            ))}
          </div>
        </div>
      </section>
    </>
  )
}

function NovaEtapa({ ocupado, aoCriar }) {
  const [texto, setTexto] = useState('')
  async function enviar(e) {
    e.preventDefault()
    if (!texto.trim()) return
    if (await aoCriar(texto.trim())) setTexto('')
  }
  return (
    <form onSubmit={enviar}>
      <input className="input" value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Nova etapa" maxLength={200} aria-label="Nova etapa" />
      <button className="btn btn-primary" disabled={ocupado || !texto.trim()} aria-label="Adicionar etapa"><Icone nome="plus" pequeno /></button>
    </form>
  )
}

function NovoAporte({ ocupado, aoCriar }) {
  const [valor, setValor] = useState('')
  const [data, setData] = useState(hojeISO)
  const [nota, setNota] = useState('')
  const [erro, setErro] = useState('')
  async function enviar(e) {
    e.preventDefault()
    const centavos = lerReais(valor)
    if (!centavos) return setErro('Informe um valor maior que zero.')
    setErro('')
    if (await aoCriar({ valor_centavos: centavos, data: data || null, nota: nota.trim() || null })) {
      setValor('')
      setNota('')
    }
  }
  return (
    <form className="form-linha" onSubmit={enviar} noValidate>
      <CampoDinheiro rotulo="Valor" valor={valor} aoMudar={setValor} erro={erro} />
      <CampoLivre rotulo="Nota (opcional)" value={nota} onChange={(e) => setNota(e.target.value)} maxLength={200} placeholder="Ex.: parte do 13º" />
      <CampoLivre rotulo="Data" type="date" value={data} onChange={(e) => setData(e.target.value)} />
      <button className="btn btn-primary" disabled={ocupado}>Guardar</button>
    </form>
  )
}

function FormProjeto({ projeto, falha, aoSalvar, aoCancelar }) {
  const [f, setF] = useState(() => projeto
    ? { nome: projeto.nome, descricao: projeto.descricao ?? '', meta: reais(projeto.meta_centavos), prazo_mes: projeto.prazo_mes, cor: projeto.cor, status: projeto.status }
    : { nome: '', descricao: '', meta: '', prazo_mes: somarMes(mesAtual(), 12), cor: 'c1', status: 'ativo' })
  const [campos, setCampos] = useState({})
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const muda = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }))

  async function enviar(e) {
    e.preventDefault()
    const meta = lerReais(f.meta)
    const locais = {}
    if (!f.nome.trim()) locais.nome = 'Dê um nome para o projeto.'
    if (!meta) locais.meta_centavos = 'Informe a meta.'
    if (!f.prazo_mes) locais.prazo_mes = 'Informe o prazo.'
    setCampos(locais)
    if (Object.keys(locais).length) return setErro('')
    const corpo = { nome: f.nome.trim(), descricao: f.descricao.trim() || null, meta_centavos: meta, prazo_mes: f.prazo_mes, cor: f.cor, status: f.status }
    setEnviando(true)
    setErro('')
    try {
      const r = projeto ? await api.patch(`/projetos/${projeto.id}`, corpo) : await api.post('/projetos', corpo)
      aoSalvar(r.projeto)
    } catch (err) {
      setCampos(err.campos || {})
      falha(err, setErro)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form className="painel etapa" onSubmit={enviar} noValidate>
      <h2>{projeto ? 'Editar projeto' : 'Novo projeto'}</h2>
      <Aviso>{erro}</Aviso>
      <div className="grade" style={{ marginTop: erro ? 16 : 0 }}>
        <CampoLivre rotulo="Nome" value={f.nome} onChange={muda('nome')} maxLength={80} erro={campos.nome} autoFocus placeholder="Ex.: Reserva de emergência" />
        <CampoDinheiro rotulo="Meta" valor={f.meta} aoMudar={(v) => setF((x) => ({ ...x, meta: v }))} erro={campos.meta_centavos} />
        <CampoLivre rotulo="Prazo" type="month" value={f.prazo_mes} onChange={muda('prazo_mes')} erro={campos.prazo_mes} />
        {projeto ? (
          <CampoLivre rotulo="Situação" como="select" value={f.status} onChange={muda('status')}>
            {Object.entries(SITUACAO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </CampoLivre>
        ) : <div />}
        <div className="field todo">
          <span className="rotulo">Cor</span>
          <div className="cores">
            {CORES.map((c) => (
              <button type="button" key={c} className={`${c} ${f.cor === c ? 'on' : ''}`} onClick={() => setF((x) => ({ ...x, cor: c }))} aria-label={`Cor ${c.slice(1)}`} aria-pressed={f.cor === c} />
            ))}
          </div>
        </div>
        <div className="todo">
          <CampoLivre rotulo="Descrição (opcional)" como="textarea" value={f.descricao} onChange={muda('descricao')} maxLength={300} erro={campos.descricao} />
        </div>
      </div>
      <div className="acoes">
        <button className="btn btn-primary" disabled={enviando}>{enviando ? 'Salvando...' : projeto ? 'Salvar alterações' : 'Criar projeto'}</button>
        <button type="button" className="btn btn-ghost" onClick={aoCancelar}>Cancelar</button>
      </div>
    </form>
  )
}
