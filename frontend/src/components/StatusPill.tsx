export function StatusPill({ value }: { value: string }) {
  const normalized = value.toLowerCase()
  const tone = normalized.includes('online') || normalized.includes('connected') || normalized.includes('resolved') || normalized.includes('normal') || normalized.includes('completed')
    ? 'good' : normalized.includes('critical') || normalized.includes('suspected') || normalized.includes('failure') || normalized.includes('offline') || normalized.includes('depleted')
      ? 'bad' : 'warn'
  return <span className={`status ${tone}`}>{value.replaceAll('_', ' ')}</span>
}

