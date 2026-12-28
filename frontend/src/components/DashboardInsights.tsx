import { useEffect, useState } from 'react'
import {
  Activity,
  CheckCircle2,
  Clock3,
  RefreshCw,
  Target,
  XCircle,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import api from '../lib/api'

interface DailyActivity {
  activity_date: string
  attempts: number
  solved: number
}

interface RecentActivity {
  attempt_id: string
  problem_id: string
  problem_title: string
  platform: string
  difficulty: string
  is_solved: boolean
  attempts_count: number
  time_taken_minutes: number | null
  attempted_at: string
}

interface DashboardAnalytics {
  period_days: number
  overview: {
    total_attempts: number
    unique_problems_attempted: number
    solved_attempts: number
    unsolved_attempts: number
    accuracy_percentage: number
  }
  daily_activity: DailyActivity[]
  time_analysis: {
    total_time_minutes: number
    total_time_hours: number
    timed_attempts: number
    average_time_per_attempt: number
  }
  recent_activity: RecentActivity[]
}

function formatDay(value: string) {
  const date = new Date(`${value}T00:00:00`)
  return date.toLocaleDateString(undefined, { weekday: 'short', day: 'numeric' })
}

function formatAttemptDate(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Date unavailable'
  return date.toLocaleString(undefined, {
    day: 'numeric',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit',
  })
}

function formatDuration(value: number | null) {
  if (value == null || !Number.isFinite(value)) return 'Time not recorded'
  return value < 1 ? 'Under 1 min' : `${Math.round(value)} min`
}

function difficultyClass(value: string) {
  const difficulty = value.toLowerCase()
  if (difficulty === 'easy') return 'bg-emerald-500/10 text-emerald-400'
  if (difficulty === 'medium') return 'bg-amber-500/10 text-amber-400'
  if (difficulty === 'hard') return 'bg-rose-500/10 text-rose-400'
  return 'bg-slate-700 text-slate-300'
}

export function DashboardInsights() {
  const [data, setData] = useState<DashboardAnalytics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let cancelled = false

    async function load() {
      try {
        setLoading(true)
        setError('')
        const response = await api.get<DashboardAnalytics>(
          '/analytics/my-analytics',
          { params: { days: 7, recent_limit: 5 } },
        )
        if (!cancelled) setData(response.data)
      } catch (requestError) {
        console.error('Failed to load dashboard insights:', requestError)
        if (!cancelled) {
          setError('Practice insights could not be loaded. Try refreshing.')
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    void load()
    return () => {
      cancelled = true
    }
  }, [refreshKey])

  return (
    <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 xl:col-span-2">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-semibold">Learning Activity</h3>
          <p className="mt-1 text-xs text-slate-400">
            Your actual in-app practice attempts over the last 7 days.
          </p>
        </div>
        <button
          onClick={() => setRefreshKey((value) => value + 1)}
          disabled={loading}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300 hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      {loading && !data ? (
        <div className="flex min-h-52 items-center justify-center gap-2 text-sm text-slate-400">
          <RefreshCw size={17} className="animate-spin" />
          Loading your practice activity...
        </div>
      ) : error && !data ? (
        <div className="mt-5 rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">
          <p className="text-sm text-amber-300">{error}</p>
          <button
            onClick={() => setRefreshKey((value) => value + 1)}
            className="mt-3 text-xs font-semibold text-violet-300 hover:text-violet-200"
          >
            Try again
          </button>
        </div>
      ) : data ? (
        <>
          {error && (
            <p className="mt-3 text-xs text-amber-300">
              Refresh failed. Showing the last successfully loaded data.
            </p>
          )}

          <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-xl bg-slate-900/60 p-3">
              <div className="flex items-center gap-2 text-slate-400">
                <Activity size={15} />
                <span className="text-xs">Attempts</span>
              </div>
              <p className="mt-2 text-2xl font-bold">{data.overview.total_attempts}</p>
            </div>
            <div className="rounded-xl bg-slate-900/60 p-3">
              <div className="flex items-center gap-2 text-slate-400">
                <CheckCircle2 size={15} />
                <span className="text-xs">Solved</span>
              </div>
              <p className="mt-2 text-2xl font-bold text-emerald-400">
                {data.overview.solved_attempts}
              </p>
            </div>
            <div className="rounded-xl bg-slate-900/60 p-3">
              <div className="flex items-center gap-2 text-slate-400">
                <Target size={15} />
                <span className="text-xs">Accuracy</span>
              </div>
              <p className="mt-2 text-2xl font-bold text-cyan-400">
                {data.overview.accuracy_percentage.toFixed(1)}%
              </p>
            </div>
            <div className="rounded-xl bg-slate-900/60 p-3">
              <div className="flex items-center gap-2 text-slate-400">
                <Clock3 size={15} />
                <span className="text-xs">Practice time</span>
              </div>
              <p className="mt-2 text-2xl font-bold">
                {data.time_analysis.total_time_minutes.toFixed(0)}
                <span className="ml-1 text-xs font-normal text-slate-400">min</span>
              </p>
            </div>
          </div>

          <div className="mt-5 h-52 w-full">
            {data.daily_activity.some((item) => item.attempts > 0) ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={data.daily_activity.map((item) => ({
                    ...item,
                    day: formatDay(item.activity_date),
                  }))}
                  margin={{ top: 5, right: 4, left: -22, bottom: 0 }}
                >
                  <CartesianGrid stroke="#263449" strokeDasharray="4 4" vertical={false} />
                  <XAxis
                    dataKey="day"
                    stroke="#64748b"
                    tickLine={false}
                    axisLine={false}
                    tick={{ fontSize: 11 }}
                  />
                  <YAxis
                    stroke="#64748b"
                    tickLine={false}
                    axisLine={false}
                    allowDecimals={false}
                    tick={{ fontSize: 11 }}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#172337',
                      border: '1px solid #334155',
                      borderRadius: '10px',
                      color: '#fff',
                    }}
                  />
                  <Bar dataKey="attempts" name="Attempts" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="solved" name="Solved" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 px-4 text-center">
                <Activity size={24} className="text-slate-500" />
                <p className="mt-3 text-sm font-medium text-slate-300">
                  No in-app attempts recorded this week
                </p>
                <p className="mt-1 max-w-sm text-xs leading-5 text-slate-500">
                  Attempts you log in Adaptive Problem Recommender will appear here. External platform totals are shown separately above.
                </p>
              </div>
            )}
          </div>

          <div className="mt-5 border-t border-slate-800 pt-4">
            <div className="mb-3 flex items-center justify-between">
              <h4 className="text-sm font-semibold">Recent attempts</h4>
              <span className="text-xs text-slate-500">Latest {data.recent_activity.length}</span>
            </div>
            {data.recent_activity.length === 0 ? (
              <p className="rounded-xl bg-slate-900/50 p-4 text-sm text-slate-400">
                Your logged problem attempts will appear here.
              </p>
            ) : (
              <div className="space-y-2">
                {data.recent_activity.map((item) => (
                  <div
                    key={item.attempt_id}
                    className="flex flex-col gap-2 rounded-xl bg-slate-900/50 p-3 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-200">
                        {item.problem_title}
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        {item.platform} · {formatAttemptDate(item.attempted_at)} · {formatDuration(item.time_taken_minutes)}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <span className={`rounded-lg px-2.5 py-1 text-xs ${difficultyClass(item.difficulty)}`}>
                        {item.difficulty}
                      </span>
                      {item.is_solved ? (
                        <span className="flex items-center gap-1 text-xs text-emerald-400">
                          <CheckCircle2 size={14} /> Solved
                        </span>
                      ) : (
                        <span className="flex items-center gap-1 text-xs text-amber-400">
                          <XCircle size={14} /> Attempted
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      ) : null}
    </div>
  )
}
