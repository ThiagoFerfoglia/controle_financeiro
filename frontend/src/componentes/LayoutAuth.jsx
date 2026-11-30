import Icone from './Icone.jsx'
import { Marca } from './Campos.jsx'

// Tela dividida: lado esquerdo com a marca e uma amostra do app (some no
// celular), lado direito com o formulario da etapa atual.
export default function LayoutAuth({ etapa, largo = false, children }) {
  return (
    <div className="auth">
      <aside className="auth-side" aria-hidden="true">
        <Marca />
        <div className="side-copy">
          <h2>Suas contas do mês, sem susto no vencimento.</h2>
          <p>Veja o que já foi pago, o que vence nos próximos dias e quanto falta para cada projeto.</p>
        </div>
        <div className="sample">
          <div className="sample-top">
            <b>Novembro</b>
            <span className="muted num">5 de 6 pagas</span>
          </div>
          <div className="sample-bar"><span /></div>
          <div className="sample-row">
            <span className="dot"><Icone nome="wifi" pequeno /></span>
            <span className="nm">Internet</span>
            <span className="pill st-proximo">Vence amanhã</span>
          </div>
          <div className="sample-row">
            <span className="dot"><Icone nome="check" pequeno /></span>
            <span className="nm">Condomínio</span>
            <span className="pill st-pago">Pago</span>
          </div>
          <div className="sample-row">
            <span className="dot"><Icone nome="lock" pequeno /></span>
            <span className="nm">Empréstimo</span>
            <span className="pill st-folha">Na folha</span>
          </div>
        </div>
        <div className="side-foot">
          <Icone nome="shield" pequeno />
          Senha protegida e verificação em duas etapas em todo acesso.
        </div>
      </aside>

      <main className="auth-main">
        <div className={`auth-card etapa ${largo ? 'wide' : ''}`} key={etapa}>
          <div className="auth-mobile-brand"><Marca /></div>
          {children}
        </div>
      </main>
    </div>
  )
}
