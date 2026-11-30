import { Aviso, Marca } from '../componentes/Campos.jsx'
import Icone from '../componentes/Icone.jsx'

// Provisoria: confirma que o login funcionou. As telas do app (Pagamentos,
// Projetos, Contas fixas, Relatorios) entram nas proximas etapas.
export default function Inicio({ usuario, codigosRestantes, aoSair }) {
  const primeiroNome = usuario.nome.split(' ')[0]
  return (
    <div className="home">
      <div className="home-card etapa">
        <Marca />
        <h1>Olá, {primeiroNome}.</h1>
        <p>Você entrou com senha e verificação em duas etapas. As telas de Pagamentos e Projetos chegam na próxima etapa.</p>
        {codigosRestantes != null && (
          <Aviso tipo={codigosRestantes <= 2 ? 'warn' : 'info'}>
            Você usou um código de recuperação. Restam {codigosRestantes} códigos.
          </Aviso>
        )}
        <button className="btn btn-outline" onClick={aoSair}>
          <Icone nome="logout" pequeno /> Sair
        </button>
      </div>
    </div>
  )
}
