import Icone from './Icone.jsx'
import { Marca } from './Campos.jsx'

// Entrada no layout "D. Azul": fundo azul inteiro, formulario na esquerda e,
// na direita, pedacos do app com anotacoes a mao (some no celular).
// `cartao` coloca a etapa num cartao branco (etapas longas: 2FA e codigos).
export default function LayoutAuth({ etapa, cartao = false, children }) {
  return (
    <div className="auth">
      <div className="auth-esq">
        <Marca />
        <main className="auth-main">
          <div className={`auth-card etapa ${cartao ? 'cartao' : ''}`} key={etapa}>
            {children}
          </div>
        </main>
      </div>
      <Arte />
    </div>
  )
}

// Ilustracao com numeros de exemplo: nao vem do banco.
function Arte() {
  const linhas = [
    ['Cartão de crédito', 'vencida', 'Vencida', '1.320', '55'],
    ['Água', 'vence_em_breve', 'Vence em breve', '86', '40'],
    ['Aluguel', 'pago', 'Pago', '1.800', '00'],
  ]
  return (
    <div className="auth-arte" aria-hidden="true">
      <div className="comp">
        <span className="nota" style={{ left: 70, top: 14 }}>quanto já foi pago</span>
        <svg className="seta" style={{ left: 236, top: 2 }} viewBox="0 0 64 54"><path d="M4 12 C 26 4, 46 14, 54 38 M46 33 L54 39 L58 30" /></svg>
        <div className="janela">
          <div className="jbar"><i /><i /><i /></div>
          <div className="jcorpo">
            <p className="jt">Novembro</p>
            <p className="jbig num">R$ 2.426<small>,85</small><em>falta pagar</em></p>
            {linhas.map(([nome, st, rotulo, r, c]) => (
              <div className="jlin" key={nome}>
                <b>{nome}</b>
                <span className={`badge st-${st}`}>{rotulo}</span>
                <span className="num">R$ {r}<small>,{c}</small></span>
              </div>
            ))}
          </div>
        </div>
        <div className="graf">
          <svg viewBox="0 0 100 100">
            <circle cx="50" cy="50" r="38" fill="none" stroke="#E3E9F2" strokeWidth="15" />
            <circle cx="50" cy="50" r="38" fill="none" stroke="#2F6FDE" strokeWidth="15" strokeDasharray="126.5 238.8" transform="rotate(-90 50 50)" />
            <text x="50" y="56" textAnchor="middle" fontWeight="800" fontSize="18" fill="#15213B">53%</text>
          </svg>
          <div className="leg">
            <span><i style={{ background: '#2F6FDE' }} />Pago R$ 2.784</span>
            <span><i style={{ background: '#E3E9F2' }} />Falta R$ 2.427</span>
          </div>
        </div>
        <div className="pj">
          <span className="pj-ico"><Icone nome="projetos" /></span>
          <div>
            <b>Reserva de emergência</b>
            <div className="barra"><span style={{ width: '49%' }} /></div>
            <small>R$ 9.800 de R$ 20.000</small>
          </div>
          <strong>49%</strong>
        </div>
        <svg className="seta" style={{ left: 296, top: 338 }} viewBox="0 0 64 54"><path d="M58 46 C 50 22, 34 12, 10 22 M18 14 L9 22 L19 27" /></svg>
        <span className="nota" style={{ left: 300, top: 396 }}>quanto já guardou</span>
      </div>
    </div>
  )
}
