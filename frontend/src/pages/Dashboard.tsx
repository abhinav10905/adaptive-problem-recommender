
import { useCallback, useEffect, useState } from 'react'
import {
  Code2,
  Brain,
  Settings,
  Search,
  Bell,
  Flame,
  Target,
  Trophy,
  Clock3,
  ChevronRight,
  Plus,
  Menu,
  X,
  LogOut,
  RefreshCw,
  ExternalLink,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import api from '../lib/api'
import { useAuth } from '../context/AuthContext'
import Analytics from './Analytics'
import CodeNudge from './CodeNudge'
import { SettingsPage } from '../components/SettingsPage'
import { LearningPathPage } from '../components/LearningPathPage'
import { DailyPlannerPage } from '../components/DailyPlannerPage'
import { RevisionPage } from '../components/RevisionPage'
import {
  navigation,
  topicColors,
  normalizePlatformAccounts,
  formatDate,
} from '../lib/dashboardUtils'
import type {
  Topic,
  MasteryRecord,
  DashboardTopic,
  LeetCodeSnapshot,
  LeetCodeProgress,
  PlatformAccount,
  PlatformSnapshot,
  PlatformHistoryResponse,
  LearningPathResponse,
  DailyPlanResponse,
  RevisionResponse,
} from '../types'

type PlatformKey = 'leetcode' | 'codeforces' | 'codechef' | 'hackerrank'

interface PlatformDashboardData {
  platform: PlatformKey
  account: PlatformAccount | null
  loading: boolean
  error: string
  snapshot: LeetCodeSnapshot | PlatformSnapshot | null
}

const platformInfo: Record<
  PlatformKey,
  {
    name: string
    description: string
    color: string
    accent: string
  }
> = {
  leetcode: {
    name: 'LeetCode',
    description: 'Problem-solving progress',
    color: 'text-amber-400',
    accent: 'border-amber-500/20',
  },
  codeforces: {
    name: 'Codeforces',
    description: 'Competitive programming progress',
    color: 'text-blue-400',
    accent: 'border-blue-500/20',
  },
  codechef: {
    name: 'CodeChef',
    description: 'Practice and contest progress',
    color: 'text-orange-400',
    accent: 'border-orange-500/20',
  },
  hackerrank: {
    name: 'HackerRank',
    description: 'Skills and practice progress',
    color: 'text-emerald-400',
    accent: 'border-emerald-500/20',
  },
}

const platformKeys: PlatformKey[] = [
  'leetcode',
  'codeforces',
  'codechef',
  'hackerrank',
]

function emptyPlatformData(platform: PlatformKey): PlatformDashboardData {
  return {
    platform,
    account: null,
    loading: true,
    error: '',
    snapshot: null,
  }
}

function isLeetCodeSnapshot(
  snapshot: LeetCodeSnapshot | PlatformSnapshot,
): snapshot is LeetCodeSnapshot {
  return 'easy_solved' in snapshot
}

function displayNumber(value: number | null | undefined): string {
  return value == null ? '—' : value.toLocaleString()
}

function PlatformCard({
  data,
  onOpenSettings,
}: {
  data: PlatformDashboardData
  onOpenSettings: () => void
}) {
  const info = platformInfo[data.platform]
  const snapshot = data.snapshot

  const leetcode: LeetCodeSnapshot | null =
    snapshot && isLeetCodeSnapshot(snapshot) ? snapshot : null

  const otherPlatform: PlatformSnapshot | null =
    snapshot && !isLeetCodeSnapshot(snapshot) ? snapshot : null

  const accountUrl = data.account?.profile_url

  return (
    <div className={`rounded-2xl border ${info.accent} bg-[#111c2e] p-5`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h4 className={`text-lg font-semibold ${info.color}`}>
            {info.name}
          </h4>
          <p className="mt-1 text-xs text-slate-400">{info.description}</p>
        </div>

        {data.account?.is_active && (
          <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs text-emerald-300">
            Active
          </span>
        )}

        {data.account && !data.account.is_active && (
          <span className="rounded-full bg-slate-700 px-2.5 py-1 text-xs text-slate-400">
            Inactive
          </span>
        )}
      </div>

      {data.loading ? (
        <div className="mt-6 flex items-center gap-2 text-sm text-slate-400">
          <RefreshCw size={15} className="animate-spin" />
          Loading statistics...
        </div>
      ) : !data.account ? (
        <div className="mt-6">
          <p className="text-sm text-slate-400">
            No connected {info.name} account.
          </p>
          <button
            onClick={onOpenSettings}
            className="mt-3 text-sm font-semibold text-violet-300 hover:text-violet-200"
          >
            Connect account <ChevronRight size={14} className="inline" />
          </button>
        </div>
      ) : !data.account.is_active ? (
        <div className="mt-6">
          <p className="text-sm text-slate-400">
            This account is inactive. Activate it in Settings to load its statistics.
          </p>
          <button
            onClick={onOpenSettings}
            className="mt-3 text-sm font-semibold text-violet-300 hover:text-violet-200"
          >
            Open Settings <ChevronRight size={14} className="inline" />
          </button>
        </div>
      ) : data.error ? (
        <div className="mt-6">
          <p className="text-sm text-amber-300">{data.error}</p>
          <button
            onClick={onOpenSettings}
            className="mt-3 text-sm font-semibold text-violet-300 hover:text-violet-200"
          >
            Check account settings <ChevronRight size={14} className="inline" />
          </button>
        </div>
      ) : !snapshot ? (
        <div className="mt-6">
          <p className="text-sm text-slate-400">
            No statistics available yet. Sync this account from Settings.
          </p>
          <button
            onClick={onOpenSettings}
            className="mt-3 text-sm font-semibold text-violet-300 hover:text-violet-200"
          >
            Open Settings <ChevronRight size={14} className="inline" />
          </button>
        </div>
      ) : (
        <>
          <div className="mt-5 flex items-center justify-between gap-2">
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-slate-200">
                {data.account.platform_username}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Synced {formatDate(snapshot.fetched_at)}
              </p>
            </div>

            {accountUrl && (
              <a
                href={accountUrl}
                target="_blank"
                rel="noreferrer"
                title={`Open ${info.name} profile`}
                className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <ExternalLink size={16} />
              </a>
            )}
          </div>

          <div className="mt-5 grid grid-cols-2 gap-3">
            <div className="rounded-xl bg-slate-800/60 p-3">
              <p className="text-xs text-slate-400">Problems solved</p>
              <p className="mt-2 text-2xl font-bold text-white">
                {displayNumber(snapshot.total_solved)}
              </p>
            </div>

            <div className="rounded-xl bg-slate-800/60 p-3">
              <p className="text-xs text-slate-400">Current rating</p>
              <p className="mt-2 text-2xl font-bold text-white">
                {displayNumber(
                  leetcode
                    ? leetcode.contest_rating
                    : otherPlatform
                      ? otherPlatform.current_rating
                      : null,
                )}
              </p>
            </div>

            <div className="rounded-xl bg-slate-800/60 p-3">
              <p className="text-xs text-slate-400">Rank</p>
              <p className="mt-2 truncate text-lg font-semibold text-white">
                {leetcode
                  ? leetcode.global_ranking == null
                    ? '—'
                    : `#${leetcode.global_ranking.toLocaleString()}`
                  : otherPlatform?.current_rank ?? '—'}
              </p>
            </div>

            <div className="rounded-xl bg-slate-800/60 p-3">
              <p className="text-xs text-slate-400">Contests</p>
              <p className="mt-2 text-lg font-semibold text-white">
                {leetcode
                  ? '—'
                  : displayNumber(otherPlatform?.contest_count)}
              </p>
            </div>
          </div>

          {leetcode && (
            <div className="mt-4 grid grid-cols-3 gap-2">
              <div className="rounded-lg bg-emerald-500/5 p-2 text-center">
                <p className="text-xs text-slate-400">Easy</p>
                <p className="mt-1 font-semibold text-emerald-400">
                  {leetcode.easy_solved}
                </p>
              </div>
              <div className="rounded-lg bg-amber-500/5 p-2 text-center">
                <p className="text-xs text-slate-400">Medium</p>
                <p className="mt-1 font-semibold text-amber-400">
                  {leetcode.medium_solved}
                </p>
              </div>
              <div className="rounded-lg bg-rose-500/5 p-2 text-center">
                <p className="text-xs text-slate-400">Hard</p>
                <p className="mt-1 font-semibold text-rose-400">
                  {leetcode.hard_solved}
                </p>
              </div>
            </div>
          )}

          {otherPlatform && (
            <div className="mt-4 flex flex-wrap justify-between gap-2 text-xs text-slate-500">
              <span>
                Accepted: {displayNumber(otherPlatform.accepted_submissions)}
              </span>
              <span>
                Max rating: {displayNumber(otherPlatform.max_rating)}
              </span>
            </div>
          )}

          {leetcode && (
            <p className="mt-4 text-xs text-slate-500">
              Total questions: {displayNumber(leetcode.total_questions)}
            </p>
          )}
        </>
      )}
    </div>
  )
}

export function Dashboard() {
  const [activePage, setActivePage] = useState('Dashboard')
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const [topics, setTopics] = useState<DashboardTopic[]>([])
  const [masteryLoading, setMasteryLoading] = useState(true)
  const [masteryError, setMasteryError] = useState('')

  const [platformData, setPlatformData] = useState<
    Record<PlatformKey, PlatformDashboardData>
  >({
    leetcode: emptyPlatformData('leetcode'),
    codeforces: emptyPlatformData('codeforces'),
    codechef: emptyPlatformData('codechef'),
    hackerrank: emptyPlatformData('hackerrank'),
  })

  const [platformsLoading, setPlatformsLoading] = useState(true)

  const [learningPath, setLearningPath] =
    useState<LearningPathResponse | null>(null)
  const [learningPathLoading, setLearningPathLoading] = useState(true)
  const [learningPathError, setLearningPathError] = useState('')

  const [dailyPlan, setDailyPlan] = useState<DailyPlanResponse | null>(null)
  const [dailyPlanLoading, setDailyPlanLoading] = useState(true)
  const [dailyPlanError, setDailyPlanError] = useState('')

  const [revisionData, setRevisionData] =
    useState<RevisionResponse | null>(null)
  const [revisionLoading, setRevisionLoading] = useState(true)
  const [revisionError, setRevisionError] = useState('')

  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const initials = user?.username?.charAt(0).toUpperCase() || 'U'

  const loadLearningPath = useCallback(async () => {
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
  }, [])

  const loadDailyPlan = useCallback(async () => {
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
  }, [])

  const loadRevision = useCallback(async () => {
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
  }, [])

  const loadPlatformStats = useCallback(async () => {
    setPlatformsLoading(true)

    setPlatformData({
      leetcode: emptyPlatformData('leetcode'),
      codeforces: emptyPlatformData('codeforces'),
      codechef: emptyPlatformData('codechef'),
      hackerrank: emptyPlatformData('hackerrank'),
    })

    try {
      const accountsResponse = await api.get<unknown>(
        '/users/me/platform-accounts',
      )

      const accounts = normalizePlatformAccounts(accountsResponse.data)
      const accountByPlatform = new Map<PlatformKey, PlatformAccount>()

      for (const platform of platformKeys) {
        const account = accounts.find(
          (item) =>
            item.platform?.trim().toLowerCase() === platform &&
            item.is_active === true,
        )

        if (account) {
          accountByPlatform.set(platform, account)
        }
      }

      const initialData = {} as Record<PlatformKey, PlatformDashboardData>

      for (const platform of platformKeys) {
        const account = accountByPlatform.get(platform) ?? null

        initialData[platform] = {
          platform,
          account,
          loading: Boolean(account),
          error: '',
          snapshot: null,
        }
      }

      setPlatformData(initialData)

      await Promise.all(
        platformKeys.map(async (platform) => {
          const account = accountByPlatform.get(platform)
          if (!account) return

          try {
            if (platform === 'leetcode') {
              const response = await api.get<LeetCodeProgress>(
                `/integrations/leetcode/${account.id}/progress`,
              )

              setPlatformData((previous) => ({
                ...previous,
                leetcode: {
                  platform,
                  account,
                  loading: false,
                  error: '',
                  snapshot: response.data?.latest_snapshot ?? null,
                },
              }))
            } else {
              const response = await api.get<PlatformHistoryResponse>(
                `/integrations/${platform}/${account.id}/history`,
              )

              const snapshots = response.data?.snapshots ?? []
              const latestSnapshot =
                snapshots.length > 0
                  ? [...snapshots].sort(
                      (a, b) =>
                        new Date(b.fetched_at).getTime() -
                        new Date(a.fetched_at).getTime(),
                    )[0]
                  : null

              setPlatformData((previous) => ({
                ...previous,
                [platform]: {
                  platform,
                  account,
                  loading: false,
                  error: '',
                  snapshot: latestSnapshot,
                },
              }))
            }
          } catch (error) {
            console.error(`Failed to load ${platform} statistics:`, error)

            setPlatformData((previous) => ({
              ...previous,
              [platform]: {
                platform,
                account,
                loading: false,
                error:
                  'Unable to load statistics. Please try syncing this account from Settings.',
                snapshot: null,
              },
            }))
          }
        }),
      )
    } catch (error) {
      console.error('Failed to load platform accounts:', error)

      const failedData = {} as Record<PlatformKey, PlatformDashboardData>

      for (const platform of platformKeys) {
        failedData[platform] = {
          platform,
          account: null,
          loading: false,
          error: 'Unable to load connected platform accounts.',
          snapshot: null,
        }
      }

      setPlatformData(failedData)
    } finally {
      setPlatformsLoading(false)
    }
  }, [])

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

    void loadMasteryData()
  }, [])

  useEffect(() => {
    void loadPlatformStats()
  }, [loadPlatformStats])

  useEffect(() => {
    void loadLearningPath()
  }, [loadLearningPath])

  useEffect(() => {
    void loadDailyPlan()
  }, [loadDailyPlan])

  useEffect(() => {
    void loadRevision()
  }, [loadRevision])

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

  const connectedPlatformCount = platformKeys.filter(
    (platform) => platformData[platform].account !== null,
  ).length

  const loadedPlatformCount = platformKeys.filter(
    (platform) => platformData[platform].snapshot !== null,
  ).length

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
            onClick={() => {
              setActivePage('Settings')
              setSidebarOpen(false)
            }}
            className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm transition ${
              activePage === 'Settings'
                ? 'bg-violet-600/15 font-semibold text-violet-300'
                : 'text-slate-400 hover:bg-slate-800 hover:text-white'
            }`}
          >
            <Settings size={19} />
            Settings
            {activePage === 'Settings' && (
              <span className="ml-auto h-2 w-2 rounded-full bg-violet-400" />
            )}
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
              <p className="text-xs text-slate-500">
                Workspace / {activePage}
              </p>
              <h2 className="text-lg font-bold">{activePage}</h2>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              className="hidden rounded-xl border border-slate-700 p-2.5 text-slate-400 hover:bg-slate-800 sm:block"
              aria-label="Search"
            >
              <Search size={18} />
            </button>
            <button
              className="relative rounded-xl border border-slate-700 p-2.5 text-slate-400 hover:bg-slate-800"
              aria-label="Notifications"
            >
              <Bell size={18} />
              <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-violet-500" />
            </button>
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-violet-600 font-semibold">
              {initials}
            </div>
          </div>
        </header>

        <div className="mx-auto max-w-[1500px] space-y-7 p-5 md:p-8">
          {activePage === 'Settings' ? (
            <SettingsPage />
          ) : activePage === 'CodeNudge' ? (
            <CodeNudge />
          ) : activePage === 'Analytics' ? (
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
                    <span className="text-violet-400">
                      {' '}One problem at a time.
                    </span>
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
                    <h3 className="text-lg font-semibold">
                      Platform Statistics
                    </h3>
                    <p className="mt-1 text-xs text-slate-400">
                      Statistics from your connected coding platforms.
                    </p>
                    {!platformsLoading && (
                      <p className="mt-1 text-xs text-slate-500">
                        {loadedPlatformCount} of {connectedPlatformCount} connected accounts have synchronized statistics.
                      </p>
                    )}
                  </div>

                  <button
                    onClick={() => void loadPlatformStats()}
                    disabled={platformsLoading}
                    className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <RefreshCw
                      size={16}
                      className={platformsLoading ? 'animate-spin' : ''}
                    />
                    {platformsLoading ? 'Refreshing...' : 'Refresh All'}
                  </button>
                </div>

                <div className="grid gap-4 md:grid-cols-2">
                  {platformKeys.map((platform) => (
                    <PlatformCard
                      key={platform}
                      data={platformData[platform]}
                      onOpenSettings={() => setActivePage('Settings')}
                    />
                  ))}
                </div>
              </section>

              <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {stats.map(
                  ({ title, value, detail, icon: Icon, color, bg }) => (
                    <div
                      key={title}
                      className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 transition hover:border-slate-700"
                    >
                      <div className="flex items-center justify-between">
                        <p className="text-sm text-slate-400">{title}</p>
                        <div className={`rounded-xl p-2.5 ${bg} ${color}`}>
                          <Icon size={20} />
                        </div>
                      </div>
                      <p className="mt-4 text-3xl font-bold">{value}</p>
                      <p className="mt-1 text-xs text-slate-500">{detail}</p>
                    </div>
                  ),
                )}
              </section>

              <section className="grid gap-5 xl:grid-cols-3">
                <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 xl:col-span-2">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="font-semibold">Learning Activity</h3>
                      <p className="mt-1 text-xs text-slate-400">
                        Your practice activity will appear here when an activity-history endpoint is available.
                      </p>
                    </div>
                    <span className="rounded-lg bg-slate-700/60 px-3 py-1.5 text-xs text-slate-400">
                      No activity feed
                    </span>
                  </div>

                  <div className="mt-6 flex min-h-48 flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 px-5 text-center">
                    <Clock3 size={28} className="text-slate-500" />
                    <p className="mt-3 text-sm font-medium text-slate-300">
                      Activity history is not connected yet
                    </p>
                    <p className="mt-1 max-w-md text-xs leading-5 text-slate-500">
                      Platform totals are available above. A dated activity feed is needed to display a genuine daily practice chart.
                    </p>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold">Topic Mastery</h3>
                    <button
                      onClick={() => setActivePage('Learning Path')}
                      className="text-xs text-violet-400 hover:text-violet-300"
                    >
                      View all
                    </button>
                  </div>

                  {masteryLoading ? (
                    <p className="mt-6 text-sm text-slate-400">
                      Loading topic mastery...
                    </p>
                  ) : masteryError ? (
                    <p className="mt-6 text-sm text-red-300">
                      Topic mastery could not be loaded.
                    </p>
                  ) : topics.length === 0 ? (
                    <p className="mt-6 text-sm text-slate-400">
                      No topic mastery records yet.
                    </p>
                  ) : (
                    <div className="mt-6 space-y-6">
                      {topics.map((topic) => (
                        <div key={topic.id}>
                          <div className="mb-2 flex items-center justify-between">
                            <span className="text-sm font-medium">
                              {topic.name}
                            </span>
                            <span className="text-xs text-slate-400">
                              {topic.progress.toFixed(2)}%
                            </span>
                          </div>
                          <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                            <div
                              className={`h-full rounded-full ${topic.color}`}
                              style={{ width: `${topic.progress}%` }}
                            />
                          </div>
                          <div className="mt-1.5 flex justify-between text-xs text-slate-500">
                            <span>{topic.level}</span>
                            <span>
                              {topic.solved}/{topic.attempted} solved
                            </span>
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
                        Recent attempts will appear here when the backend provides an activity-history feed.
                      </p>
                    </div>
                    <button
                      onClick={() => setActivePage('Problems')}
                      className="flex items-center gap-1 text-xs text-violet-400"
                    >
                      View problems <ChevronRight size={15} />
                    </button>
                  </div>

                  <div className="flex min-h-32 flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 px-4 text-center">
                    <Code2 size={25} className="text-slate-500" />
                    <p className="mt-3 text-sm text-slate-300">
                      No recent activity feed available
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      Your recommendations and revision schedule are available in their respective sections.
                    </p>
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
