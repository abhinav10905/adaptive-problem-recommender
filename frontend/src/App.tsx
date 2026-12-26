import { useEffect, useState } from 'react'
import {
  LayoutDashboard,
  BookOpen,
  Code2,
  CalendarDays,
  Brain,
  BarChart3,
  Settings,
  Search,
  Bell,
  Flame,
  Target,
  Trophy,
  Clock3,
  ChevronRight,
  ChevronDown,
  Plus,
  Menu,
  X,
  LogOut,
  Lock,
  CheckCircle2,
  Circle,
  ExternalLink,
  RefreshCw,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Navigate,
  Route,
  Routes,
  useNavigate,
} from 'react-router-dom'

import { useAuth } from './context/AuthContext'
import Login from './pages/Login'
import Register from './pages/Register'
import Analytics from './pages/Analytics'
import api from './lib/api'

const navigation = [
  { label: 'Dashboard', icon: LayoutDashboard },
  { label: 'Learning Path', icon: BookOpen },
  { label: 'Problems', icon: Code2 },
  { label: 'Daily Planner', icon: CalendarDays },
  { label: 'Revision', icon: Brain },
  { label: 'Analytics', icon: BarChart3 },
]

const chartData = [
  { day: 'Mon', solved: 2 },
  { day: 'Tue', solved: 4 },
  { day: 'Wed', solved: 3 },
  { day: 'Thu', solved: 6 },
  { day: 'Fri', solved: 5 },
  { day: 'Sat', solved: 8 },
  { day: 'Sun', solved: 7 },
]

const activities = [
  { title: 'Maximum Subarray', topic: 'Arrays', difficulty: 'Medium', time: 'Sample' },
  { title: 'Two Sum', topic: 'Arrays', difficulty: 'Easy', time: 'Sample' },
  { title: 'Valid Anagram', topic: 'Strings', difficulty: 'Easy', time: 'Sample' },
]

interface Topic {
  id: string
  name: string
  description: string
}

interface MasteryRecord {
  id: string
  topic_id: string
  mastery_score: number
  mastery_level: string
  problems_attempted: number
  problems_solved: number
  accuracy_percentage: number
}

interface DashboardTopic {
  id: string
  name: string
  progress: number
  level: string
  attempted: number
  solved: number
  color: string
}

interface PlatformAccount {
  id: string
  platform: string
  is_active: boolean | string | number
}

interface LeetCodeSnapshot {
  total_solved: number
  easy_solved: number
  medium_solved: number
  hard_solved: number
  total_questions: number
  global_ranking: number | null
  contest_rating: number | null
  fetched_at: string
}

interface LeetCodeProgress {
  total_snapshots: number
  latest_snapshot: LeetCodeSnapshot | null
  solved_trend: string
}

interface LearningProblem {
  problem_id: string
  platform: string
  external_problem_id: string
  title: string
  problem_url: string
  difficulty: string
  recommendation_reason: string
  is_attempted: boolean
  is_completed: boolean
  is_preview: boolean
}

interface LearningTopic {
  topic_id: string
  topic_name: string
  mastery_score: number
  accuracy_percentage: number
  priority: string
  recommended_difficulty: string
  prerequisites: string[]
  is_unlocked: boolean
  recommendation_reason: string
  problems: LearningProblem[]
  stage_number: number
  stage_total_problems: number
  stage_completed_problems: number
  stage_progress_percentage: number
  is_stage_completed: boolean
  is_topic_completed: boolean
  total_topic_problems: number
  total_completed_problems: number
  overall_progress_percentage: number
  total_recommended_problems: number
  completed_problems: number
  progress_percentage: number
}

interface LearningPathResponse {
  total_topics: number
  completed_topics: number
  pending_topics: number
  learning_path: LearningTopic[]
  message: string
}

interface DailyPlanProblem {
  problem_id: string
  platform: string
  external_problem_id: string
  title: string
  problem_url: string
  difficulty: string
  topic_id: string
  topic_name: string
  estimated_time_minutes: number
  recommendation_reason: string
}

interface DailyPlanResponse {
  plan_date: string
  daily_goal_minutes: number
  total_estimated_minutes: number
  total_problems: number
  problems: DailyPlanProblem[]
  message: string
}

interface RevisionProblem {
  problem_id: string
  platform: string
  external_problem_id: string
  title: string
  problem_url: string
  difficulty: string
  topic_names: string[]
  is_solved: boolean
  last_attempted_at: string
  days_since_last_attempt: number
  review_interval_days: number
  next_review_at: string
  is_due: boolean
  revision_reason: string
}

interface RevisionResponse {
  plan_date: string
  total_revision_problems: number
  due_problems: number
  upcoming_problems: number
  problems: RevisionProblem[]
}

const topicColors: Record<string, string> = {
  Arrays: 'bg-violet-500',
  Strings: 'bg-cyan-500',
  'Linked Lists': 'bg-emerald-500',
  Trees: 'bg-amber-500',
  'Dynamic Programming': 'bg-pink-500',
}

function normalizePlatformAccounts(data: unknown): PlatformAccount[] {
  if (Array.isArray(data)) {
    return data as PlatformAccount[]
  }

  if (data && typeof data === 'object') {
    const response = data as Record<string, unknown>

    const possibleArrays = [
      response.accounts,
      response.platform_accounts,
      response.items,
      response.data,
    ]

    for (const value of possibleArrays) {
      if (Array.isArray(value)) {
        return value as PlatformAccount[]
      }
    }
  }

  return []
}

function isAccountActive(value: PlatformAccount['is_active']): boolean {
  return (
    value === true ||
    value === 1 ||
    String(value).trim().toLowerCase() === 'true'
  )
}

function formatDate(dateString: string) {
  if (!dateString) return 'Not available'

  const date = new Date(dateString)

  if (Number.isNaN(date.getTime())) return 'Not available'

  return date.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#0b1120] text-slate-300">
        Loading your workspace...
      </div>
    )
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}

function DifficultyBadge({ difficulty }: { difficulty: string }) {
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

function LearningPathPage({
  data,
  loading,
  error,
  onRefresh,
}: {
  data: LearningPathResponse | null
  loading: boolean
  error: string
  onRefresh: () => void
}) {
  const [expandedTopic, setExpandedTopic] = useState<string | null>(null)

  if (loading) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-8 text-center">
        <RefreshCw className="mx-auto animate-spin text-violet-400" size={28} />
        <p className="mt-4 text-sm text-slate-400">Building your personalized learning path...</p>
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

  const unlockedCount = data.learning_path.filter((topic) => topic.is_unlocked).length
  const lockedCount = data.learning_path.length - unlockedCount

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-violet-500/20 bg-gradient-to-br from-violet-600/15 to-[#111c2e] p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="text-sm font-medium text-violet-300">Your learning journey</p>
            <h2 className="mt-2 text-2xl font-bold">Personalized Learning Path</h2>
            <p className="mt-2 text-sm text-slate-400">
              Follow your recommended topics and build your skills step by step.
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
            <p className="text-sm text-slate-400">Total Topics</p>
            <p className="mt-2 text-3xl font-bold">{data.total_topics}</p>
          </div>
          <div className="rounded-xl bg-slate-900/50 p-4">
            <p className="text-sm text-slate-400">Unlocked Topics</p>
            <p className="mt-2 text-3xl font-bold text-emerald-400">{unlockedCount}</p>
          </div>
          <div className="rounded-xl bg-slate-900/50 p-4">
            <p className="text-sm text-slate-400">Locked Topics</p>
            <p className="mt-2 text-3xl font-bold text-amber-400">{lockedCount}</p>
          </div>
        </div>
      </section>

      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold">Your topics</h3>
          <p className="mt-1 text-xs text-slate-400">
            Select a topic to view its recommended problems.
          </p>
        </div>
        <span className="text-xs text-slate-500">
          {data.completed_topics}/{data.total_topics} completed
        </span>
      </div>

      <div className="space-y-4">
        {data.learning_path.map((topic, index) => {
          const isExpanded = expandedTopic === topic.topic_id
          const topicColor = topicColors[topic.topic_name] || 'bg-violet-500'

          return (
            <section
              key={topic.topic_id}
              className={`overflow-hidden rounded-2xl border bg-[#111c2e] ${
                topic.is_unlocked ? 'border-slate-800' : 'border-slate-800/70'
              }`}
            >
              <button
                onClick={() =>
                  setExpandedTopic(isExpanded ? null : topic.topic_id)
                }
                className="w-full p-5 text-left transition hover:bg-slate-800/30"
              >
                <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
                  <div className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl ${topic.is_unlocked ? 'bg-violet-500/10 text-violet-300' : 'bg-slate-800 text-slate-500'}`}>
                    {topic.is_unlocked ? <BookOpen size={22} /> : <Lock size={21} />}
                  </div>

                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="font-semibold">{index + 1}. {topic.topic_name}</h4>
                      {topic.is_topic_completed && (
                        <span className="rounded-full bg-emerald-500/10 px-2 py-1 text-xs text-emerald-400">
                          Completed
                        </span>
                      )}
                      {!topic.is_unlocked && (
                        <span className="rounded-full bg-slate-700 px-2 py-1 text-xs text-slate-400">
                          Locked
                        </span>
                      )}
                    </div>

                    <p className="mt-1 text-xs text-slate-400">
                      {topic.is_unlocked
                        ? topic.recommendation_reason
                        : `Complete prerequisites: ${topic.prerequisites.join(', ')}`}
                    </p>
                  </div>

                  <div className="flex items-center gap-3">
                    <div className="text-right">
                      <p className="text-sm font-semibold">{topic.mastery_score.toFixed(2)}%</p>
                      <p className="text-xs text-slate-500">Mastery</p>
                    </div>
                    <ChevronDown
                      size={19}
                      className={`text-slate-400 transition-transform ${isExpanded ? 'rotate-180' : ''}`}
                    />
                  </div>
                </div>

                <div className="mt-5">
                  <div className="mb-2 flex justify-between text-xs">
                    <span className="text-slate-400">
                      {topic.is_unlocked ? `Stage ${topic.stage_number} progress` : 'Topic locked'}
                    </span>
                    <span className="text-slate-300">
                      {topic.is_unlocked ? `${topic.stage_progress_percentage}%` : 'Prerequisites required'}
                    </span>
                  </div>

                  <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                    <div
                      className={`h-full rounded-full ${topicColor}`}
                      style={{ width: `${Math.max(0, Math.min(100, topic.stage_progress_percentage))}%` }}
                    />
                  </div>

                  <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
                    <span>{topic.priority} priority</span>
                    <span>{topic.recommended_difficulty} recommended</span>
                    <span>{topic.accuracy_percentage}% accuracy</span>
                  </div>
                </div>
              </button>

              {isExpanded && (
                <div className="border-t border-slate-800 p-5">
                  <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h5 className="font-semibold">Recommended Problems</h5>
                      <p className="mt-1 text-xs text-slate-500">
                        {topic.problems.length} problems shown
                      </p>
                    </div>
                    <span className="text-xs text-slate-400">
                      {topic.stage_completed_problems}/{topic.stage_total_problems} stage problems completed
                    </span>
                  </div>

                  {topic.prerequisites.length > 0 && (
                    <div className="mb-4 rounded-xl bg-slate-800/50 p-3">
                      <p className="text-xs font-semibold text-slate-300">Prerequisites</p>
                      <p className="mt-1 text-sm text-slate-400">
                        {topic.prerequisites.join(', ')}
                      </p>
                    </div>
                  )}

                  <div className="space-y-3">
                    {topic.problems.map((problem) => (
                      <div
                        key={problem.problem_id}
                        className="flex flex-col justify-between gap-3 rounded-xl bg-slate-800/40 p-4 sm:flex-row sm:items-center"
                      >
                        <div className="flex min-w-0 items-start gap-3">
                          <div className="mt-0.5">
                            {problem.is_completed ? (
                              <CheckCircle2 className="text-emerald-400" size={19} />
                            ) : problem.is_preview ? (
                              <Lock className="text-slate-500" size={18} />
                            ) : (
                              <Circle className="text-slate-500" size={19} />
                            )}
                          </div>

                          <div className="min-w-0">
                            <p className="text-sm font-semibold">{problem.title}</p>
                            <p className="mt-1 text-xs text-slate-500">
                              {problem.platform} · {problem.recommendation_reason}
                            </p>
                            {problem.is_preview && (
                              <p className="mt-1 text-xs text-amber-400">
                                Preview only — unlock this topic to practice.
                              </p>
                            )}
                          </div>
                        </div>

                        <div className="flex shrink-0 items-center gap-2">
                          <DifficultyBadge difficulty={problem.difficulty} />

                          <a
                            href={problem.problem_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            onClick={(event) => event.stopPropagation()}
                            className={`flex items-center gap-1 rounded-lg px-3 py-2 text-xs font-semibold ${
                              problem.is_preview
                                ? 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                                : 'bg-violet-600 text-white hover:bg-violet-500'
                            }`}
                          >
                            Open <ExternalLink size={13} />
                          </a>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </section>
          )
        })}
      </div>
    </div>
  )
}

function DailyPlannerPage({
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
            <p className="mt-2 text-sm text-slate-400">
              {formattedDate}
            </p>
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
              <span className="ml-1 text-sm font-normal text-slate-400">
                min
              </span>
            </p>
          </div>

          <div className="rounded-xl bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Clock3 size={17} />
              <p className="text-sm">Planned Time</p>
            </div>
            <p className="mt-3 text-3xl font-bold text-cyan-400">
              {data.total_estimated_minutes}
              <span className="ml-1 text-sm font-normal text-slate-400">
                min
              </span>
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
            <span className="text-slate-300">
              {Math.round(plannedPercentage)}%
            </span>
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
          <h3 className="text-lg font-semibold">
            Today's Recommended Problems
          </h3>
          <p className="mt-1 text-xs text-slate-400">
            Problems selected based on your learning progress and topic mastery.
          </p>
        </div>

        {data.problems.length === 0 ? (
          <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-8 text-center">
            <CalendarDays
              size={32}
              className="mx-auto text-slate-500"
            />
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

                    <a
                      href={problem.problem_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1 rounded-lg bg-violet-600 px-3 py-2 text-xs font-semibold text-white hover:bg-violet-500"
                    >
                      Solve <ExternalLink size={13} />
                    </a>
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

function RevisionPage({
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
            <h2 className="mt-2 text-2xl font-bold">
              Revision Center
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Review previously solved problems to strengthen long-term retention.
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
            <p className="mt-3 text-3xl font-bold">
              {data.total_revision_problems}
            </p>
          </div>

          <div className="rounded-xl bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Clock3 size={17} />
              <p className="text-sm">Due for Review</p>
            </div>
            <p className="mt-3 text-3xl font-bold text-amber-400">
              {data.due_problems}
            </p>
          </div>

          <div className="rounded-xl bg-slate-900/50 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <CalendarDays size={17} />
              <p className="text-sm">Upcoming Reviews</p>
            </div>
            <p className="mt-3 text-3xl font-bold text-cyan-400">
              {data.upcoming_problems}
            </p>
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
            <CheckCircle2
              size={34}
              className="mx-auto text-emerald-400"
            />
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

                    <a
                      href={problem.problem_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1 rounded-lg bg-violet-600 px-3 py-2 text-xs font-semibold text-white hover:bg-violet-500"
                    >
                      Review Problem <ExternalLink size={13} />
                    </a>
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

function Dashboard() {
  const [activePage, setActivePage] = useState('Dashboard')
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const [topics, setTopics] = useState<DashboardTopic[]>([])
  const [masteryLoading, setMasteryLoading] = useState(true)
  const [masteryError, setMasteryError] = useState('')

  const [leetcodeStats, setLeetcodeStats] =
    useState<LeetCodeSnapshot | null>(null)
  const [leetcodeLoading, setLeetcodeLoading] = useState(true)
  const [leetcodeError, setLeetcodeError] = useState('')

  const [learningPath, setLearningPath] =
    useState<LearningPathResponse | null>(null)
  const [learningPathLoading, setLearningPathLoading] = useState(true)
  const [learningPathError, setLearningPathError] = useState('')

  const [dailyPlan, setDailyPlan] =
    useState<DailyPlanResponse | null>(null)
  const [dailyPlanLoading, setDailyPlanLoading] = useState(true)
  const [dailyPlanError, setDailyPlanError] = useState('')

  const [revisionData, setRevisionData] =
    useState<RevisionResponse | null>(null)
  const [revisionLoading, setRevisionLoading] = useState(true)
  const [revisionError, setRevisionError] = useState('')

  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const initials = user?.username?.charAt(0).toUpperCase() || 'U'

  async function loadLearningPath() {
    try {
      setLearningPathLoading(true)
      setLearningPathError('')

      const response = await api.get<LearningPathResponse>(
        '/learning-paths/my-path',
      )

      setLearningPath(response.data)
    } catch (error) {
      console.error('Failed to load learning path:', error)
      setLearningPathError(
        'Unable to load your learning path. Please check your connection and try again.',
      )
    } finally {
      setLearningPathLoading(false)
    }
  }

  async function loadDailyPlan() {
    try {
      setDailyPlanLoading(true)
      setDailyPlanError('')

      const response = await api.get<DailyPlanResponse>('/planner/daily')

      setDailyPlan(response.data)
    } catch (error) {
      console.error('Failed to load daily planner:', error)
      setDailyPlanError(
        'Unable to load your daily plan. Please check your connection and try again.',
      )
    } finally {
      setDailyPlanLoading(false)
    }
  }

  async function loadRevision() {
    try {
      setRevisionLoading(true)
      setRevisionError('')

      const response = await api.get<RevisionResponse>(
        '/recommendations/revision',
      )

      setRevisionData(response.data)
    } catch (error) {
      console.error('Failed to load revision schedule:', error)
      setRevisionError(
        'Unable to load your revision schedule. Please check your connection and try again.',
      )
    } finally {
      setRevisionLoading(false)
    }
  }

  async function loadLeetCodeStats() {
    try {
      setLeetcodeLoading(true)
      setLeetcodeError('')

      console.log('[LeetCode] Loading platform accounts...')

      const accountsResponse = await api.get<unknown>(
        '/users/me/platform-accounts',
      )

      console.log(
        '[LeetCode] Raw platform accounts response:',
        accountsResponse.data,
      )

      const accounts = normalizePlatformAccounts(accountsResponse.data)

      console.log('[LeetCode] Normalized accounts:', accounts)

      const leetcodeAccount = accounts.find(
        (account) =>
          typeof account.platform === 'string' &&
          account.platform.trim().toLowerCase() === 'leetcode' &&
          isAccountActive(account.is_active),
      )

      console.log('[LeetCode] Selected account:', leetcodeAccount)

      if (!leetcodeAccount) {
        setLeetcodeStats(null)

        if (accounts.length === 0) {
          setLeetcodeError(
            'No platform accounts were found. Please connect your LeetCode account in your profile settings.',
          )
        } else {
          setLeetcodeError(
            'No active LeetCode account was found. Please check your connected platform accounts.',
          )
        }

        return
      }

      const progressUrl =
        `/integrations/leetcode/${leetcodeAccount.id}/progress`

      console.log('[LeetCode] Requesting progress:', progressUrl)

      const progressResponse = await api.get<LeetCodeProgress>(
        progressUrl,
      )

      console.log(
        '[LeetCode] Progress response:',
        progressResponse.data,
      )

      const snapshot = progressResponse.data?.latest_snapshot ?? null

      setLeetcodeStats(snapshot)

      if (!snapshot) {
        setLeetcodeError(
          'No LeetCode statistics found yet. Sync your account to get started.',
        )
      }
    } catch (error: unknown) {
      console.error('[LeetCode] Failed to load statistics:', error)

      if (
        typeof error === 'object' &&
        error !== null &&
        'response' in error
      ) {
        const apiError = error as {
          response?: {
            status?: number
            data?: unknown
          }
        }

        console.error('[LeetCode] HTTP status:', apiError.response?.status)
        console.error('[LeetCode] API error response:', apiError.response?.data)

        if (apiError.response?.status === 401) {
          setLeetcodeError(
            'Your session may have expired. Please log in again.',
          )
        } else if (apiError.response?.status === 404) {
          setLeetcodeError(
            'LeetCode progress was not found. Please sync your account and try again.',
          )
        } else {
          setLeetcodeError(
            'Unable to load LeetCode statistics. Please refresh and try again.',
          )
        }
      } else {
        setLeetcodeError(
          'Unable to load LeetCode statistics. Please check your connection and try again.',
        )
      }

      setLeetcodeStats(null)
    } finally {
      setLeetcodeLoading(false)
    }
  }

  useEffect(() => {
    async function loadMasteryData() {
      try {
        setMasteryLoading(true)
        setMasteryError('')

        const [masteryResponse, topicsResponse] = await Promise.all([
          api.get<MasteryRecord[]>('/topic-mastery/my-mastery'),
          api.get<Topic[]>('/topic-mastery/topics'),
        ])

        const topicMap = new Map(
          topicsResponse.data.map((topic) => [topic.id, topic]),
        )

        const mappedTopics = masteryResponse.data
          .map((mastery) => {
            const topic = topicMap.get(mastery.topic_id)

            if (!topic || topic.name === 'Admin Permission Test') {
              return null
            }

            return {
              id: mastery.id,
              name: topic.name,
              progress: Math.max(0, Math.min(100, mastery.mastery_score)),
              level: mastery.mastery_level,
              attempted: mastery.problems_attempted,
              solved: mastery.problems_solved,
              color: topicColors[topic.name] || 'bg-violet-500',
            }
          })
          .filter((topic): topic is DashboardTopic => topic !== null)
          .sort((a, b) => b.progress - a.progress)

        setTopics(mappedTopics)
      } catch (error) {
        console.error('Failed to load topic mastery:', error)
        setMasteryError(
          'Unable to load your topic mastery. Please refresh the page.',
        )
      } finally {
        setMasteryLoading(false)
      }
    }

    loadMasteryData()
  }, [])

  useEffect(() => {
    void loadLeetCodeStats()
  }, [])

  useEffect(() => {
    loadLearningPath()
  }, [])

  useEffect(() => {
    loadDailyPlan()
  }, [])

  useEffect(() => {
    loadRevision()
  }, [])

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  const averageMastery = topics.length
    ? topics.reduce((total, topic) => total + topic.progress, 0) / topics.length
    : 0

  const beginnerTopics = topics.filter(
    (topic) => topic.level.toLowerCase() === 'beginner',
  ).length

  const developingTopics = topics.filter(
    (topic) => topic.level.toLowerCase() === 'developing',
  ).length

  const stats = [
    {
      title: 'Tracked Topics',
      value: masteryLoading ? '...' : String(topics.length),
      detail: 'Topics with mastery records',
      icon: Trophy,
      color: 'text-violet-400',
      bg: 'bg-violet-500/10',
    },
    {
      title: 'Average Mastery',
      value: masteryLoading ? '...' : `${averageMastery.toFixed(2)}%`,
      detail: 'Across tracked topics',
      icon: Target,
      color: 'text-cyan-400',
      bg: 'bg-cyan-500/10',
    },
    {
      title: 'Developing Topics',
      value: masteryLoading ? '...' : String(developingTopics),
      detail: 'Topics making progress',
      icon: Clock3,
      color: 'text-emerald-400',
      bg: 'bg-emerald-500/10',
    },
    {
      title: 'Beginner Topics',
      value: masteryLoading ? '...' : String(beginnerTopics),
      detail: 'Topics to strengthen',
      icon: Flame,
      color: 'text-orange-400',
      bg: 'bg-orange-400/10',
    },
  ]

  return (
    <div className="min-h-screen bg-[#0b1120] text-slate-100">
      {sidebarOpen && (
        <button
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close navigation"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-800 bg-[#101827] transition-transform lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-20 items-center justify-between border-b border-slate-800 px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-600">
              <Code2 size={23} />
            </div>
            <div>
              <h1 className="text-sm font-bold">Adaptive</h1>
              <p className="text-xs text-slate-400">Problem Recommender</p>
            </div>
          </div>

          <button
            className="text-slate-400 lg:hidden"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={20} />
          </button>
        </div>

        <div className="px-4 pt-7">
          <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-widest text-slate-500">
            Workspace
          </p>

          <nav className="space-y-1">
            {navigation.map(({ label, icon: Icon }) => (
              <button
                key={label}
                onClick={() => {
                  setActivePage(label)
                  setSidebarOpen(false)
                }}
                className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm transition ${
                  activePage === label
                    ? 'bg-violet-600/15 font-semibold text-violet-300'
                    : 'text-slate-400 hover:bg-slate-800 hover:text-white'
                }`}
              >
                <Icon size={19} />
                {label}
                {activePage === label && (
                  <span className="ml-auto h-2 w-2 rounded-full bg-violet-400" />
                )}
              </button>
            ))}
          </nav>
        </div>

        <div className="mt-auto border-t border-slate-800 p-4">
          <button
            onClick={() => setActivePage('Settings')}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <Settings size={19} />
            Settings
          </button>

          <div className="mt-4 flex items-center gap-3 rounded-xl bg-slate-800/70 p-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-violet-600 font-bold">
              {initials}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold">
                {user?.username || 'Your Profile'}
              </p>
              <p className="truncate text-xs text-slate-400">{user?.email}</p>
            </div>
            <button
              onClick={handleLogout}
              title="Logout"
              aria-label="Logout"
              className="rounded-lg p-2 text-slate-400 hover:bg-slate-700 hover:text-red-400"
            >
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </aside>

      <main className="min-h-screen lg:ml-64">
        <header className="sticky top-0 z-20 flex h-20 items-center justify-between border-b border-slate-800 bg-[#0b1120]/90 px-5 backdrop-blur-xl md:px-8">
          <div className="flex items-center gap-3">
            <button
              className="text-slate-300 lg:hidden"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={23} />
            </button>
            <div>
              <p className="text-xs text-slate-500">Workspace / {activePage}</p>
              <h2 className="text-lg font-bold">{activePage}</h2>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button className="hidden rounded-xl border border-slate-700 p-2.5 text-slate-400 hover:bg-slate-800 sm:block">
              <Search size={18} />
            </button>
            <button className="relative rounded-xl border border-slate-700 p-2.5 text-slate-400 hover:bg-slate-800">
              <Bell size={18} />
              <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-violet-500" />
            </button>
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-violet-600 font-semibold">
              {initials}
            </div>
          </div>
        </header>

        <div className="mx-auto max-w-[1500px] space-y-7 p-5 md:p-8">
          {activePage === 'Analytics' ? (
            <Analytics />
          ) : activePage === 'Learning Path' ? (
            <LearningPathPage
              data={learningPath}
              loading={learningPathLoading}
              error={learningPathError}
              onRefresh={loadLearningPath}
            />
          ) : activePage === 'Daily Planner' ? (
            <DailyPlannerPage
              data={dailyPlan}
              loading={dailyPlanLoading}
              error={dailyPlanError}
              onRefresh={loadDailyPlan}
            />
          ) : activePage === 'Revision' ? (
            <RevisionPage
              data={revisionData}
              loading={revisionLoading}
              error={revisionError}
              onRefresh={loadRevision}
            />
          ) : activePage === 'Dashboard' ? (
            <>
              <section className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
                <div>
                  <p className="text-sm text-slate-400">
                    Welcome, {user?.username}
                  </p>
                  <h2 className="mt-1 text-2xl font-bold tracking-tight md:text-3xl">
                    Build your coding skills.
                    <span className="text-violet-400"> One problem at a time.</span>
                  </h2>
                  <p className="mt-2 text-sm text-slate-400">
                    Your personalized problem-solving journey starts here.
                  </p>
                </div>

                <button
                  onClick={() => setActivePage('Problems')}
                  className="flex items-center justify-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold shadow-lg shadow-violet-950/30 transition hover:bg-violet-500"
                >
                  <Plus size={18} /> Explore Problems
                </button>
              </section>

              {masteryError && (
                <div className="rounded-xl border border-red-500/20 bg-red-500/5 px-4 py-3 text-sm text-red-300">
                  {masteryError}
                </div>
              )}

              <section className="space-y-4">
                <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
                  <div>
                    <h3 className="text-lg font-semibold">LeetCode Statistics</h3>
                    <p className="mt-1 text-xs text-slate-400">
                      Latest synchronized statistics from your connected account.
                    </p>

                    {leetcodeStats && (
                      <p className="mt-1 text-xs text-slate-500">
                        Last synced {new Date(leetcodeStats.fetched_at).toLocaleString()}
                      </p>
                    )}
                  </div>

                  <button
                    onClick={() => void loadLeetCodeStats()}
                    disabled={leetcodeLoading}
                    className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <RefreshCw
                      size={16}
                      className={leetcodeLoading ? 'animate-spin' : ''}
                    />
                    {leetcodeLoading ? 'Refreshing...' : 'Refresh'}
                  </button>
                </div>

                {leetcodeLoading ? (
                  <div className="rounded-xl border border-slate-800 bg-[#111c2e] p-5 text-sm text-slate-400">
                    Loading LeetCode statistics...
                  </div>
                ) : leetcodeError ? (
                  <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 px-4 py-3 text-sm text-amber-300">
                    {leetcodeError}
                  </div>
                ) : leetcodeStats ? (
                  <>
                    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                      {[
                        { title: 'Total Solved', value: leetcodeStats.total_solved, detail: `Out of ${leetcodeStats.total_questions.toLocaleString()} questions`, color: 'text-violet-400' },
                        { title: 'Easy Solved', value: leetcodeStats.easy_solved, detail: 'Easy problems', color: 'text-emerald-400' },
                        { title: 'Medium Solved', value: leetcodeStats.medium_solved, detail: 'Medium problems', color: 'text-amber-400' },
                        { title: 'Hard Solved', value: leetcodeStats.hard_solved, detail: 'Hard problems', color: 'text-rose-400' },
                      ].map((item) => (
                        <div key={item.title} className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
                          <p className="text-sm text-slate-400">{item.title}</p>
                          <p className={`mt-3 text-3xl font-bold ${item.color}`}>{item.value.toLocaleString()}</p>
                          <p className="mt-1 text-xs text-slate-500">{item.detail}</p>
                        </div>
                      ))}
                    </div>

                    <div className="grid gap-4 sm:grid-cols-2">
                      <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
                        <p className="text-sm text-slate-400">Global Ranking</p>
                        <p className="mt-2 text-2xl font-bold">
                          {leetcodeStats.global_ranking == null ? '—' : `#${leetcodeStats.global_ranking.toLocaleString()}`}
                        </p>
                      </div>
                      <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
                        <p className="text-sm text-slate-400">Contest Rating</p>
                        <p className="mt-2 text-2xl font-bold">
                          {leetcodeStats.contest_rating == null ? '—' : leetcodeStats.contest_rating.toFixed(2)}
                        </p>
                      </div>
                    </div>
                  </>
                ) : null}
              </section>

              <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {stats.map(({ title, value, detail, icon: Icon, color, bg }) => (
                  <div key={title} className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 transition hover:border-slate-700">
                    <div className="flex items-center justify-between">
                      <p className="text-sm text-slate-400">{title}</p>
                      <div className={`rounded-xl p-2.5 ${bg} ${color}`}>
                        <Icon size={20} />
                      </div>
                    </div>
                    <p className="mt-4 text-3xl font-bold">{value}</p>
                    <p className="mt-1 text-xs text-slate-500">{detail}</p>
                  </div>
                ))}
              </section>

              <section className="grid gap-5 xl:grid-cols-3">
                <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 xl:col-span-2">
                  <div className="mb-6 flex items-center justify-between">
                    <div>
                      <h3 className="font-semibold">Learning Activity</h3>
                      <p className="mt-1 text-xs text-slate-400">
                        Sample visualization — live activity integration is next.
                      </p>
                    </div>
                    <span className="rounded-lg bg-violet-500/10 px-3 py-1.5 text-xs text-violet-300">
                      Sample data
                    </span>
                  </div>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={chartData}>
                        <defs>
                          <linearGradient id="activityGradient" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="#8b5cf6" stopOpacity={0.35} />
                            <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <CartesianGrid stroke="#263449" strokeDasharray="4 4" vertical={false} />
                        <XAxis dataKey="day" stroke="#64748b" tickLine={false} axisLine={false} />
                        <YAxis stroke="#64748b" tickLine={false} axisLine={false} />
                        <Tooltip contentStyle={{ backgroundColor: '#172337', border: '1px solid #334155', borderRadius: '12px', color: '#fff' }} />
                        <Area type="monotone" dataKey="solved" stroke="#a78bfa" strokeWidth={3} fill="url(#activityGradient)" />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold">Topic Mastery</h3>
                    <button onClick={() => setActivePage('Learning Path')} className="text-xs text-violet-400 hover:text-violet-300">
                      View all
                    </button>
                  </div>
                  {masteryLoading ? (
                    <p className="mt-6 text-sm text-slate-400">Loading topic mastery...</p>
                  ) : masteryError ? (
                    <p className="mt-6 text-sm text-red-300">Topic mastery could not be loaded.</p>
                  ) : topics.length === 0 ? (
                    <p className="mt-6 text-sm text-slate-400">No topic mastery records yet.</p>
                  ) : (
                    <div className="mt-6 space-y-6">
                      {topics.map((topic) => (
                        <div key={topic.id}>
                          <div className="mb-2 flex items-center justify-between">
                            <span className="text-sm font-medium">{topic.name}</span>
                            <span className="text-xs text-slate-400">{topic.progress.toFixed(2)}%</span>
                          </div>
                          <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                            <div className={`h-full rounded-full ${topic.color}`} style={{ width: `${topic.progress}%` }} />
                          </div>
                          <div className="mt-1.5 flex justify-between text-xs text-slate-500">
                            <span>{topic.level}</span>
                            <span>{topic.solved}/{topic.attempted} solved</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </section>

              <section className="grid gap-5 xl:grid-cols-3">
                <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 xl:col-span-2">
                  <div className="mb-5 flex items-center justify-between">
                    <div>
                      <h3 className="font-semibold">Recent Problem Activity</h3>
                      <p className="mt-1 text-xs text-slate-400">
                        Sample activity — live integration is next.
                      </p>
                    </div>
                    <button onClick={() => setActivePage('Problems')} className="flex items-center gap-1 text-xs text-violet-400">
                      View all <ChevronRight size={15} />
                    </button>
                  </div>
                  <div className="space-y-3">
                    {activities.map((activity) => (
                      <div key={activity.title} className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-slate-800/40 p-4">
                        <div>
                          <p className="text-sm font-semibold">{activity.title}</p>
                          <p className="mt-1 text-xs text-slate-500">{activity.topic} · {activity.time}</p>
                        </div>
                        <DifficultyBadge difficulty={activity.difficulty} />
                      </div>
                    ))}
                  </div>
                </div>

                <div className="rounded-2xl border border-violet-500/20 bg-gradient-to-br from-violet-600/20 to-[#111c2e] p-5">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-violet-500/20 text-violet-300">
                    <Brain size={22} />
                  </div>
                  <h3 className="mt-5 text-lg font-bold">Your next step</h3>
                  <p className="mt-2 text-sm leading-6 text-slate-400">
                    Continue strengthening your topic foundations and keep practicing consistently.
                  </p>
                  <button
                    onClick={() => setActivePage('Learning Path')}
                    className="mt-6 flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-3 text-sm font-semibold hover:bg-violet-500"
                  >
                    Continue Learning <ChevronRight size={17} />
                  </button>
                </div>
              </section>
            </>
          ) : (
            <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-8">
              <h3 className="text-xl font-semibold">{activePage}</h3>
              <p className="mt-2 text-sm text-slate-400">
                This section has not been connected to the backend yet. We'll integrate it next.
              </p>
              {activePage === 'Problems' && (
                <button
                  onClick={() => setActivePage('Learning Path')}
                  className="mt-5 rounded-xl bg-violet-600 px-4 py-2.5 text-sm font-semibold hover:bg-violet-500"
                >
                  View recommended problems
                </button>
              )}
            </section>
          )}

          <footer className="border-t border-slate-800 py-5 text-center text-xs text-slate-500">
            Adaptive Problem Recommender · Personalized coding practice
          </footer>
        </div>
      </main>
    </div>
  )
}

function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
