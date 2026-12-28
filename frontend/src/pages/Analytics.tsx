
import { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  Clock3,
  Target,
  Trophy,
  CheckCircle2,
  XCircle,
  RefreshCw,
  CalendarDays,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Bar,
  BarChart,
} from 'recharts'
import api from '../lib/api'

interface AnalyticsOverview {
  total_attempts: number
  unique_problems_attempted: number
  solved_attempts: number
  unsolved_attempts: number
  accuracy_percentage: number
}

interface DailyActivity {
  activity_date: string
  attempts: number
  solved: number
}

interface DifficultyAnalytics {
  difficulty: string
  attempts: number
  solved: number
  accuracy_percentage: number
}

interface TopicAnalytics {
  topic_id: string
  topic_name: string
  mastery_score: number
  problems_attempted: number
  problems_solved: number
  accuracy_percentage: number
  last_practiced_at: string | null
}

interface TimeAnalytics {
  total_time_minutes: number
  total_time_hours: number
  timed_attempts: number
  average_time_per_attempt: number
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

interface AnalyticsResponse {
  period_days: number
  overview: AnalyticsOverview
  daily_activity: DailyActivity[]
  difficulty_breakdown: DifficultyAnalytics[]
  topic_performance: TopicAnalytics[]
  time_analysis: TimeAnalytics
  recent_activity: RecentActivity[]
}

function formatDate(value: string) {
  const date = new Date(value)

  if (Number.isNaN(date.getTime())) {
    return 'Not available'
  }

  return date.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function formatChartDate(value: string) {
  const date = new Date(`${value}T00:00:00`)

  return date.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
  })
}

function DifficultyBadge({ difficulty }: { difficulty: string }) {
  const styles: Record<string, string> = {
    Easy: 'bg-emerald-500/10 text-emerald-400',
    Medium: 'bg-amber-500/10 text-amber-400',
    Hard: 'bg-rose-500/10 text-rose-400',
  }

  return (
    <span
      className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
        styles[difficulty] || 'bg-slate-700 text-slate-300'
      }`}
    >
      {difficulty}
    </span>
  )
}

function MetricCard({
  title,
  value,
  detail,
  icon: Icon,
  color,
  bg,
}: {
  title: string
  value: string
  detail: string
  icon: typeof Activity
  color: string
  bg: string
}) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">{title}</p>
        <div className={`rounded-xl p-2.5 ${bg} ${color}`}>
          <Icon size={20} />
        </div>
      </div>

      <p className="mt-4 text-3xl font-bold">{value}</p>
      <p className="mt-1 text-xs text-slate-500">{detail}</p>
    </div>
  )
}

export default function Analytics() {
  const [data, setData] = useState<AnalyticsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [period, setPeriod] = useState(30)

  const loadAnalytics = useCallback(async (selectedPeriod: number) => {
    try {
      setLoading(true)
      setError('')

      const response = await api.get<AnalyticsResponse>(
        '/analytics/my-analytics',
        {
          params: {
            days: selectedPeriod,
            recent_limit: 10,
          },
        },
      )

      setData(response.data)
    } catch (err) {
      console.error('Failed to load analytics:', err)

      setError(
        'Unable to load your analytics. Please check your connection and try again.',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadAnalytics(period)
  }, [period, loadAnalytics])

  if (loading && !data) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-10 text-center">
        <RefreshCw
          className="mx-auto animate-spin text-violet-400"
          size={30}
        />
        <p className="mt-4 text-sm text-slate-400">
          Loading your personal analytics...
        </p>
      </div>
    )
  }

  if (error && !data) {
    return (
      <div className="rounded-2xl border border-red-500/20 bg-red-500/5 p-6">
        <p className="text-sm text-red-300">{error}</p>

        <button
          onClick={() => loadAnalytics(period)}
          className="mt-4 flex items-center gap-2 rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold hover:bg-violet-500"
        >
          <RefreshCw size={16} />
          Try again
        </button>
      </div>
    )
  }

  if (!data) return null

  const overview = data.overview
  const time = data.time_analysis

  const chartData = data.daily_activity.map((item) => ({
    ...item,
    day: formatChartDate(item.activity_date),
  }))

  const metrics = [
    {
      title: 'Total Attempts',
      value: overview.total_attempts.toLocaleString(),
      detail: `${overview.unique_problems_attempted} unique problems attempted`,
      icon: Activity,
      color: 'text-violet-400',
      bg: 'bg-violet-500/10',
    },
    {
      title: 'Problems Solved',
      value: overview.solved_attempts.toLocaleString(),
      detail: 'Successful in-app attempts',
      icon: Trophy,
      color: 'text-emerald-400',
      bg: 'bg-emerald-500/10',
    },
    {
      title: 'Accuracy',
      value: `${overview.accuracy_percentage.toFixed(2)}%`,
      detail: 'Solved attempts / total attempts',
      icon: Target,
      color: 'text-cyan-400',
      bg: 'bg-cyan-500/10',
    },
    {
      title: 'Practice Time',
      value: `${time.total_time_hours.toFixed(2)} hrs`,
      detail: `${time.total_time_minutes.toFixed(0)} minutes recorded`,
      icon: Clock3,
      color: 'text-amber-400',
      bg: 'bg-amber-500/10',
    },
  ]

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-violet-500/20 bg-gradient-to-br from-violet-600/15 to-[#111c2e] p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="text-sm font-medium text-violet-300">
              Your learning insights
            </p>

            <h2 className="mt-2 text-2xl font-bold">
              Performance Analytics
            </h2>

            <p className="mt-2 text-sm text-slate-400">
              Understand your coding practice, performance, and progress.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <select
              value={period}
              onChange={(event) => setPeriod(Number(event.target.value))}
              className="rounded-xl border border-slate-700 bg-[#111c2e] px-4 py-2.5 text-sm text-slate-200 outline-none focus:border-violet-500"
            >
              <option value={7}>Last 7 days</option>
              <option value={30}>Last 30 days</option>
              <option value={60}>Last 60 days</option>
              <option value={90}>Last 90 days</option>
            </select>

            <button
              onClick={() => loadAnalytics(period)}
              disabled={loading}
              className="flex items-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 hover:bg-slate-800 disabled:opacity-50"
            >
              <RefreshCw
                size={16}
                className={loading ? 'animate-spin' : ''}
              />
              Refresh
            </button>
          </div>
        </div>

        <div className="mt-6 flex items-center gap-2 text-xs text-slate-400">
          <CalendarDays size={15} />
          Showing your in-app practice activity for the last {period} days.
        </div>

        {error && (
          <p className="mt-3 text-sm text-amber-300">
            Refresh failed. Displaying the last successfully loaded data.
          </p>
        )}
      </section>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map((metric) => (
          <MetricCard key={metric.title} {...metric} />
        ))}
      </section>

      {overview.total_attempts === 0 && (
        <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 px-4 py-3 text-sm text-amber-200">
          No in-app practice attempts were recorded in this period. Open Problem Explorer and log an attempt after practicing to build your activity, accuracy and time analytics.
        </div>
      )}

      <section className="grid gap-5 xl:grid-cols-3">
        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 xl:col-span-2">
          <div className="mb-6">
            <h3 className="font-semibold">Daily Learning Activity</h3>
            <p className="mt-1 text-xs text-slate-400">
              Your actual recorded attempts and solved problems.
            </p>
          </div>

          <div className="h-72 w-full">
            {overview.total_attempts === 0 ? (
              <div className="flex h-full flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 px-5 text-center">
                <Activity size={27} className="text-slate-500" />
                <p className="mt-3 text-sm font-medium text-slate-300">Your activity chart will appear here</p>
                <p className="mt-1 max-w-sm text-xs leading-5 text-slate-500">Record practice attempts in Problem Explorer to see daily progress.</p>
              </div>
            ) : (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient
                    id="analyticsSolvedGradient"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop
                      offset="0%"
                      stopColor="#8b5cf6"
                      stopOpacity={0.35}
                    />
                    <stop
                      offset="95%"
                      stopColor="#8b5cf6"
                      stopOpacity={0}
                    />
                  </linearGradient>
                </defs>

                <CartesianGrid
                  stroke="#263449"
                  strokeDasharray="4 4"
                  vertical={false}
                />

                <XAxis
                  dataKey="day"
                  stroke="#64748b"
                  tickLine={false}
                  axisLine={false}
                  minTickGap={20}
                />

                <YAxis
                  stroke="#64748b"
                  tickLine={false}
                  axisLine={false}
                  allowDecimals={false}
                />

                <Tooltip
                  contentStyle={{
                    backgroundColor: '#172337',
                    border: '1px solid #334155',
                    borderRadius: '12px',
                    color: '#fff',
                  }}
                  labelStyle={{ color: '#cbd5e1' }}
                />

                <Area
                  type="monotone"
                  dataKey="attempts"
                  name="Attempts"
                  stroke="#38bdf8"
                  strokeWidth={2}
                  fill="transparent"
                />

                <Area
                  type="monotone"
                  dataKey="solved"
                  name="Solved"
                  stroke="#a78bfa"
                  strokeWidth={3}
                  fill="url(#analyticsSolvedGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
            )}
          </div>

          <div className="mt-3 flex flex-wrap gap-5 text-xs text-slate-400">
            <span className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-sky-400" />
              Attempts
            </span>

            <span className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-violet-400" />
              Solved
            </span>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
          <h3 className="font-semibold">Difficulty Breakdown</h3>

          <p className="mt-1 text-xs text-slate-400">
            Performance across problem difficulty levels.
          </p>

          <div className="mt-6 h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data.difficulty_breakdown}
                layout="vertical"
                margin={{ left: 0, right: 12 }}
              >
                <CartesianGrid
                  stroke="#263449"
                  strokeDasharray="4 4"
                  horizontal={false}
                />

                <XAxis
                  type="number"
                  stroke="#64748b"
                  tickLine={false}
                  axisLine={false}
                  allowDecimals={false}
                />

                <YAxis
                  type="category"
                  dataKey="difficulty"
                  stroke="#94a3b8"
                  tickLine={false}
                  axisLine={false}
                  width={65}
                />

                <Tooltip
                  contentStyle={{
                    backgroundColor: '#172337',
                    border: '1px solid #334155',
                    borderRadius: '12px',
                    color: '#fff',
                  }}
                />

                <Bar
                  dataKey="solved"
                  name="Solved"
                  fill="#8b5cf6"
                  radius={[0, 6, 6, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 space-y-3">
            {data.difficulty_breakdown.map((item) => (
              <div
                key={item.difficulty}
                className="flex items-center justify-between rounded-xl bg-slate-800/40 p-3"
              >
                <div>
                  <DifficultyBadge difficulty={item.difficulty} />
                  <p className="mt-2 text-xs text-slate-500">
                    {item.solved}/{item.attempts} solved
                  </p>
                </div>

                <p className="text-sm font-semibold">
                  {item.accuracy_percentage.toFixed(1)}%
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="grid gap-5 xl:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
          <div className="mb-5">
            <h3 className="font-semibold">Topic Performance</h3>
            <p className="mt-1 text-xs text-slate-400">
              Your topic mastery and recorded accuracy.
            </p>
          </div>

          {data.topic_performance.length === 0 ? (
            <p className="rounded-xl bg-slate-800/40 p-5 text-sm text-slate-400">
              No topic mastery records are available yet.
            </p>
          ) : (
            <div className="space-y-6">
              {data.topic_performance.map((topic) => (
                <div key={topic.topic_id}>
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold">
                      {topic.topic_name}
                    </span>

                    <span className="text-sm text-violet-300">
                      {topic.mastery_score.toFixed(2)}% mastery
                    </span>
                  </div>

                  <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                    <div
                      className="h-full rounded-full bg-violet-500 transition-all"
                      style={{
                        width: `${Math.max(
                          0,
                          Math.min(100, topic.mastery_score),
                        )}%`,
                      }}
                    />
                  </div>

                  <div className="mt-2 flex flex-wrap justify-between gap-2 text-xs text-slate-500">
                    <span>
                      {topic.problems_solved}/{topic.problems_attempted} solved
                    </span>

                    <span>
                      {topic.accuracy_percentage.toFixed(1)}% accuracy
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
          <h3 className="font-semibold">Time Analysis</h3>

          <p className="mt-1 text-xs text-slate-400">
            Time recorded against your in-app problem attempts.
          </p>

          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl bg-slate-800/50 p-4">
              <Clock3 className="text-amber-400" size={21} />
              <p className="mt-3 text-2xl font-bold">
                {time.total_time_minutes.toFixed(0)}
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Total minutes
              </p>
            </div>

            <div className="rounded-xl bg-slate-800/50 p-4">
              <Activity className="text-cyan-400" size={21} />
              <p className="mt-3 text-2xl font-bold">
                {time.average_time_per_attempt.toFixed(1)}
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Average minutes per timed attempt
              </p>
            </div>

            <div className="rounded-xl bg-slate-800/50 p-4">
              <Target className="text-violet-400" size={21} />
              <p className="mt-3 text-2xl font-bold">
                {time.total_time_hours.toFixed(2)}
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Total hours
              </p>
            </div>

            <div className="rounded-xl bg-slate-800/50 p-4">
              <CheckCircle2 className="text-emerald-400" size={21} />
              <p className="mt-3 text-2xl font-bold">
                {time.timed_attempts}
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Attempts with recorded time
              </p>
            </div>
          </div>

          <div className="mt-5 rounded-xl border border-slate-800 p-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-slate-400">
                Unsolved attempts
              </span>
              <span className="font-semibold text-rose-400">
                {overview.unsolved_attempts}
              </span>
            </div>

            <div className="mt-3 flex items-center justify-between">
              <span className="text-sm text-slate-400">
                Solved attempts
              </span>
              <span className="font-semibold text-emerald-400">
                {overview.solved_attempts}
              </span>
            </div>
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
        <div className="mb-5">
          <h3 className="font-semibold">Recent Problem Activity</h3>
          <p className="mt-1 text-xs text-slate-400">
            Your latest recorded in-app problem attempts.
          </p>
        </div>

        {data.recent_activity.length === 0 ? (
          <div className="rounded-xl bg-slate-800/40 p-6 text-center">
            <Activity className="mx-auto text-slate-500" size={28} />
            <p className="mt-3 text-sm text-slate-400">
              No problem activity recorded yet.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {data.recent_activity.map((item) => (
              <article
                key={item.attempt_id}
                className="flex flex-col justify-between gap-3 rounded-xl bg-slate-800/40 p-4 sm:flex-row sm:items-center"
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h4 className="text-sm font-semibold">
                      {item.problem_title}
                    </h4>

                    {item.is_solved ? (
                      <CheckCircle2
                        size={16}
                        className="text-emerald-400"
                      />
                    ) : (
                      <XCircle size={16} className="text-rose-400" />
                    )}
                  </div>

                  <p className="mt-1 text-xs text-slate-500">
                    {item.platform} · {formatDate(item.attempted_at)}
                  </p>

                  <p className="mt-1 text-xs text-slate-500">
                    {item.time_taken_minutes == null
                      ? 'Time not recorded'
                      : `${item.time_taken_minutes} minutes`}
                    {' · '}
                    {item.attempts_count} attempt(s)
                  </p>
                </div>

                <div className="flex shrink-0 items-center gap-3">
                  <DifficultyBadge difficulty={item.difficulty} />

                  <span
                    className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                      item.is_solved
                        ? 'bg-emerald-500/10 text-emerald-400'
                        : 'bg-rose-500/10 text-rose-400'
                    }`}
                  >
                    {item.is_solved ? 'Solved' : 'Unsolved'}
                  </span>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <p className="text-center text-xs text-slate-500">
        Analytics are calculated from your in-app practice records.
        External platform statistics are displayed separately on your Dashboard.
      </p>
    </div>
  )
}
