import { DifficultyBadge } from './DifficultyBadge'
import {
  CalendarDays,
  Brain,
  Clock3,
  CheckCircle2,
  ExternalLink,
  RefreshCw
} from 'lucide-react'
import type { RevisionResponse } from '../types'
import { formatDate } from '../lib/dashboardUtils'

export function RevisionPage({
  data,
  loading,
  error,
  onRefresh,
}: {
  data: RevisionResponse | null
  loading: boolean
  error: string
  onRefresh: () => void
}) {
  if (loading) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-8 text-center">
        <RefreshCw className="mx-auto animate-spin text-violet-400" size={28} />
        <p className="mt-4 text-sm text-slate-400">
          Loading your revision schedule...
        </p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="rounded-2xl border border-red-500/20 bg-red-500/5 p-6">
        <p className="text-sm text-red-300">{error}</p>
        <button
          onClick={onRefresh}
          className="mt-4 flex items-center gap-2 rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold hover:bg-violet-500"
        >
          <RefreshCw size={16} /> Try again
        </button>
      </div>
    )
  }

  if (!data) return null

  const formattedDate = new Date(
    `${data.plan_date}T00:00:00`,
  ).toLocaleDateString(undefined, {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-violet-500/20 bg-gradient-to-br from-violet-600/15 to-[#111c2e] p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="text-sm font-medium text-violet-300">
              Spaced repetition schedule
            </p>
            <h2 className="mt-2 text-2xl font-bold">Revision Center</h2>
            <p className="mt-2 text-sm text-slate-400">
              Revisit previously attempted problems at the right intervals to strengthen long-term retention.
            </p>
            <p className="mt-2 text-xs text-slate-500">
              Schedule date: {formattedDate}
            </p>
          </div>

          <button
            onClick={onRefresh}
            className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 hover:bg-slate-800"
          >
            <RefreshCw size={16} /> Refresh
          </button>
        </div>

        <div className="mt-7 grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Brain size={17} />
              <p className="text-sm">Total Revisions</p>
            </div>
            <p className="mt-3 text-3xl font-bold">{data.total_revision_problems}</p>
          </div>

          <div className="rounded-xl bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Clock3 size={17} />
              <p className="text-sm">Due for Review</p>
            </div>
            <p className="mt-3 text-3xl font-bold text-amber-400">{data.due_problems}</p>
          </div>

          <div className="rounded-xl bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <CalendarDays size={17} />
              <p className="text-sm">Upcoming Reviews</p>
            </div>
            <p className="mt-3 text-3xl font-bold text-cyan-400">{data.upcoming_problems}</p>
          </div>
        </div>
      </section>

      <section>
        <div className="mb-4">
          <h3 className="text-lg font-semibold">Your Revision Queue</h3>
          <p className="mt-1 text-xs text-slate-400">
            Problems selected by your revision schedule.
          </p>
        </div>

        {data.problems.length === 0 ? (
          <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-8 text-center">
            <CheckCircle2 size={34} className="mx-auto text-emerald-400" />
            <p className="mt-3 font-semibold">No revisions scheduled</p>
            <p className="mt-1 text-sm text-slate-400">
              You have no problems due or upcoming for revision.
              Keep practicing to build your revision history.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {data.problems.map((problem, index) => (
              <article
                key={problem.problem_id}
                className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 transition hover:border-slate-700"
              >
                <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-start">
                  <div className="flex min-w-0 items-start gap-4">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-500/10 font-bold text-violet-300">
                      {index + 1}
                    </div>

                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <h4 className="font-semibold">{problem.title}</h4>

                        {problem.is_due ? (
                          <span className="rounded-full bg-amber-500/10 px-2.5 py-1 text-xs font-medium text-amber-400">
                            Due for review
                          </span>
                        ) : (
                          <span className="rounded-full bg-cyan-500/10 px-2.5 py-1 text-xs font-medium text-cyan-400">
                            Upcoming
                          </span>
                        )}
                      </div>

                      <p className="mt-1 text-xs text-slate-400">
                        {problem.platform} · {problem.external_problem_id}
                      </p>

                      <div className="mt-3 flex flex-wrap gap-2">
                        {problem.topic_names.map((topic) => (
                          <span
                            key={topic}
                            className="rounded-lg bg-slate-800 px-2.5 py-1 text-xs text-slate-300"
                          >
                            {topic}
                          </span>
                        ))}
                      </div>

                      <p className="mt-3 text-sm leading-6 text-slate-400">
                        {problem.revision_reason}
                      </p>
                    </div>
                  </div>

                  <div className="flex shrink-0 flex-wrap items-center gap-2 lg:justify-end">
                    <DifficultyBadge difficulty={problem.difficulty} />

                    {problem.problem_url ? (
                      <a
                        href={problem.problem_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-1 rounded-lg bg-violet-600 px-3 py-2 text-xs font-semibold text-white hover:bg-violet-500"
                      >
                        Review Problem <ExternalLink size={13} />
                      </a>
                    ) : (
                      <span className="rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-400">
                        Link unavailable
                      </span>
                    )}
                  </div>
                </div>

                <div className="mt-5 grid gap-3 border-t border-slate-800 pt-4 sm:grid-cols-3">
                  <div>
                    <p className="text-xs text-slate-500">Last Attempted</p>
                    <p className="mt-1 text-sm font-medium text-slate-300">
                      {formatDate(problem.last_attempted_at)}
                    </p>
                  </div>

                  <div>
                    <p className="text-xs text-slate-500">Days Since Attempt</p>
                    <p className="mt-1 text-sm font-medium text-slate-300">
                      {problem.days_since_last_attempt} days
                    </p>
                  </div>

                  <div>
                    <p className="text-xs text-slate-500">Review Interval</p>
                    <p className="mt-1 text-sm font-medium text-slate-300">
                      {problem.review_interval_days} days
                    </p>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                  <CalendarDays size={14} />
                  Next review: {formatDate(problem.next_review_at)}
                  <span>·</span>
                  {problem.is_solved ? 'Previously solved' : 'Previously attempted'}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

/* -------------------------------------------------------------------------- */
/*                                DASHBOARD                                   */
/* -------------------------------------------------------------------------- */
