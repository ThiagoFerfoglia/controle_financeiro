// Formatos do Em Dia: dinheiro em centavos, mes "AAAA-MM", datas ISO.

const NOMES_MES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']
const ABREV_MES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

// 123456 -> "1.234,56"
export function reais(centavos) {
  const negativo = centavos < 0
  const c = Math.abs(centavos)
  const inteiro = Math.floor(c / 100).toLocaleString('pt-BR')
  return `${negativo ? '-' : ''}${inteiro},${String(c % 100).padStart(2, '0')}`
}

// "1.234,56" | "1234,5" | "1234" -> 123456 (ou null se nao for numero valido)
export function lerReais(texto) {
  const limpo = String(texto).trim().replace(/^R\$\s*/, '').replace(/\./g, '').replace(',', '.')
  if (!/^\d+(\.\d{0,2})?$/.test(limpo)) return null
  return Math.round(Number(limpo) * 100)
}

export function hojeISO() {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export const mesAtual = () => hojeISO().slice(0, 7)

export function somarMes(mes, n) {
  const total = Number(mes.slice(0, 4)) * 12 + Number(mes.slice(5)) - 1 + n
  return `${Math.floor(total / 12)}-${String((total % 12) + 1).padStart(2, '0')}`
}

const capital = (s) => s.charAt(0).toUpperCase() + s.slice(1)

// "2026-11" -> "Novembro 2026"
export const nomeMes = (mes) => `${capital(NOMES_MES[Number(mes.slice(5)) - 1])} ${mes.slice(0, 4)}`
// "2026-11" -> "novembro"
export const soMes = (mes) => NOMES_MES[Number(mes.slice(5)) - 1]
// "2026-11" -> "nov/26"
export const mesCurto = (mes) => `${ABREV_MES[Number(mes.slice(5)) - 1]}/${mes.slice(2, 4)}`
export const abrevMes = (mes) => ABREV_MES[Number(mes.slice(5)) - 1]

// "2026-11-04" -> "04/11"
export const diaMes = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`
// "2026-11-04" -> "04/11/2026"
export const dataBR = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`

// Dias de hoje ate a data (negativo = ja passou)
export function diasAte(iso) {
  const [a, m, d] = iso.split('-').map(Number)
  const alvo = Date.UTC(a, m - 1, d)
  const h = new Date()
  const hoje = Date.UTC(h.getFullYear(), h.getMonth(), h.getDate())
  return Math.round((alvo - hoje) / 86400000)
}

export const CATEGORIAS = {
  moradia: 'Moradia', educacao: 'Educação', cartao: 'Cartão', dividas: 'Dívidas', servicos: 'Serviços', consumo: 'Consumo',
}

export const STATUS = {
  vencida: 'Vencida', vence_em_breve: 'Vence em breve', pendente: 'Pendente', folha: 'Na folha', pago: 'Pago',
}

export const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`
