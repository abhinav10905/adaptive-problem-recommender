interface DifficultyBadgeProps {
  difficulty: string
}

export function DifficultyBadge({ difficulty }: DifficultyBadgeProps) {
  const styles: Record<string, string> = {
    Easy: 'bg-emerald-500/10 text-emerald-400',
    Medium: 'bg-amber-500/10 text-amber-400',
    Hard: 'bg-rose-500/10 text-rose-400',
  }

  return (
    <span className={`rounded-lg px-3 py-1.5 text-xs font-medium ${styles[difficulty] || 'bg-slate-700 text-slate-300'}`}>
      {difficulty}
    </span>
  )
}
