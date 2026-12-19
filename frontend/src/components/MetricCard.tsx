import { type LucideIcon } from 'lucide-react'
export function MetricCard({ label, value, Icon, tone = 'blue' }: { label: string; value: number | string; Icon: LucideIcon; tone?: 'blue' | 'green' | 'amber' | 'red' }) {
  return <article className={`metric-card ${tone}`}><div><p>{label}</p><strong>{value}</strong></div><Icon size={22} /></article>
}

