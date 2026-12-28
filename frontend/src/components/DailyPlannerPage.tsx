import { DifficultyBadge } from './DifficultyBadge'
import {
  Code2,
  CalendarDays,
  Target,
  Clock3,
  ExternalLink,
  RefreshCw
} from 'lucide-react'
import type { DailyPlanResponse } from '../types'

export function DailyPlannerPage({
  data,
  loading,
  error,
  onRefresh,
}: {
  data: DailyPlanResponse | null
  loading: boolean
  error: string
  onRefresh: () => void
}) {
  if (loading) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-8 text-center">
        <RefreshCw className="mx-auto animate-spin text-violet-400" size={28} />
        <p className="mt-4 text-sm text-slate-400">
          Preparing your daily learning plan...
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

  const plannedPercentage =
    data.daily_goal_minutes > 0
      ? Math.min(
          100,
          (data.total_estimated_minutes / data.daily_goal_minutes) * 100,
        )
      : 0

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
              Your daily coding schedule
            </p>
            <h2 className="mt-2 text-2xl font-bold">Daily Learning Planner</h2>
            <p className="mt-2 text-sm text-slate-400">{formattedDate}</p>
          </div>

          <button
            onClick={onRefresh}
            className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 hover:bg-slate-800"
          >
            <RefreshCw size={16} /> Refresh Plan
          </button>
        </div>

        <div className="mt-7 grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Target size={17} />
              <p className="text-sm">Daily Goal</p>
            </div>
            <p className="mt-3 text-3xl font-bold">
              {data.daily_goal_minutes}
              <span className="ml-1 text-sm font-normal text-slate-400">min</span>
            </p>
          </div>

          <div className="rounded-xl bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Clock3 size={17} />
              <p className="text-sm">Planned Time</p>
            </div>
            <p className="mt-3 text-3xl font-bold text-cyan-400">
              {data.total_estimated_minutes}
              <span className="ml-1 text-sm font-normal text-slate-400">min</span>
            </p>
          </div>

          <div className="rounded-xl bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Code2 size={17} />
              <p className="text-sm">Recommended Problems</p>
            </div>
            <p className="mt-3 text-3xl font-bold text-emerald-400">
              {data.total_problems}
            </p>
          </div>
        </div>

        <div className="mt-6">
          <div className="mb-2 flex justify-between text-xs">
            <span className="text-slate-400">Daily goal planned</span>
            <span className="text-slate-300">{Math.round(plannedPercentage)}%</span>
          </div>

          <div className="h-2 overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-violet-500 transition-all"
              style={{ width: `${plannedPercentage}%` }}
            />
          </div>

          <p className="mt-2 text-xs text-slate-500">
            {data.total_estimated_minutes} of {data.daily_goal_minutes} minutes
            planned. This represents scheduled time, not completed work.
          </p>
        </div>
      </section>

      <section>
        <div className="mb-4">
          <h3 className="text-lg font-semibold">Today's Recommended Problems</h3>
          <p className="mt-1 text-xs text-slate-400">
            Problems selected based on your learning progress and topic mastery.
          </p>
        </div>

        {data.problems.length === 0 ? (
          <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-8 text-center">
            <CalendarDays size={32} className="mx-auto text-slate-500" />
            <p className="mt-3 font-semibold">No problems scheduled</p>
            <p className="mt-1 text-sm text-slate-400">
              Your planner has no recommended problems for this date.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {data.problems.map((problem, index) => (
              <div
                key={problem.problem_id}
                className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 transition hover:border-slate-700"
              >
                <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                  <div className="flex min-w-0 items-start gap-4">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-500/10 font-bold text-violet-300">
                      {index + 1}
                    </div>

                    <div className="min-w-0">
                      <h4 className="font-semibold">{problem.title}</h4>
                      <p className="mt-1 text-xs text-slate-400">
                        {problem.topic_name} · {problem.platform}
                      </p>
                      <p className="mt-2 text-xs leading-5 text-slate-500">
                        {problem.recommendation_reason}
                      </p>
                    </div>
                  </div>

                  <div className="flex shrink-0 flex-wrap items-center gap-2">
                    <DifficultyBadge difficulty={problem.difficulty} />

                    <span className="flex items-center gap-1 rounded-lg bg-slate-800 px-3 py-1.5 text-xs text-slate-300">
                      <Clock3 size={13} />
                      {problem.estimated_time_minutes} min
                    </span>

                    {problem.problem_url ? (
                      <a
                        href={problem.problem_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-1 rounded-lg bg-violet-600 px-3 py-2 text-xs font-semibold text-white hover:bg-violet-500"
                      >
                        Solve <ExternalLink size={13} />
                      </a>
                    ) : (
                      <span className="rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-400">
                        Link unavailable
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

/* -------------------------------------------------------------------------- */
/*                                 REVISION                                   */
/* -------------------------------------------------------------------------- */
