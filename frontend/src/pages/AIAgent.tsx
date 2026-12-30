import { useCallback, useEffect, useState } from 'react'
import { BrainCircuit, RefreshCw, Sparkles, AlertTriangle } from 'lucide-react'
import api from '../lib/api'

interface PlatformAnalysis {
  platform: string
  username: string
  connected: boolean
  verified: boolean
  last_synced_at: string | null
  snapshot_at: string | null
  total_solved_reported: number | null
  submissions_scanned: number | null
  accepted_submissions: number | null
  current_rating: number | null
  data_availability: string
  problem_history: string
  per_problem_records?: number
  per_problem_solved?: number
  per_problem_attempted_not_solved?: number
  per_problem_attempted_unknown?: number
  recent_accepted_problem_count?: number
  coverage_notes: string[]
}

interface AgentAnalysis {
  generated_at: string
  platform_coverage: {
    connected_accounts: number
    synced_accounts: number
    platforms_with_profile_data: string[]
  }
  platforms: PlatformAnalysis[]
  practice_history: {
    attempt_records: number
    solved_outcomes: number
    not_solved_outcomes: number
    accuracy_percentage: number | null
    difficulty_distribution: Record<string, number>
  }
  model_training_data?: {
    total_records: number
    apr_attempt_records: number
    external_problem_records: number
    external_sources: string[]
  }
  topic_mastery: Array<{
    topic: string
    mastery_score: number
    problems_attempted: number
    problems_solved: number
    accuracy_percentage: number
    last_practiced_at: string | null
  }>
  priority_topics: Array<{
    topic: string
    mastery_score: number
    problems_attempted: number
  }>
  insights: Array<{
    type: string
    title: string
    value: string | number | null
    unit?: string
    evidence: string
  }>
  model: {
    status: string
    algorithm: string
    training_records: number
    class_counts?: { not_solved: number; solved: number }
    balanced_accuracy?: number
    f1_score?: number
    model_persisted: boolean
    note: string
  }
  data_limitations: string[]
}

function platformLabel(platform: string) {
  return platform.charAt(0).toUpperCase() + platform.slice(1)
}

export default function AIAgentPage() {
  const [analysis, setAnalysis] = useState<AgentAnalysis | null>(null)
  const [loading, setLoading] = useState(true)
  const [training, setTraining] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const loadAnalysis = useCallback(async () => {
    try {
      setLoading(true)
      setError('')
      const response = await api.get<AgentAnalysis>('/ai-agent/analysis')
      setAnalysis(response.data)
    } catch (requestError) {
      console.error('Unable to load AI analysis:', requestError)
      setError('Unable to load AI analysis. Check the backend deployment and try again.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadAnalysis()
  }, [loadAnalysis])

  async function handleTrain() {
    try {
      setTraining(true)
      setError('')
      setMessage('')
      const response = await api.post('/ai-agent/train')
      const status = response.data?.training?.status
      setMessage(
        status === 'trained_on_demand'
          ? 'The model was trained and evaluated using your APR attempts and eligible external per-problem outcomes.'
          : 'The model could not be fitted yet. Review the training requirements below.',
      )
      await loadAnalysis()
    } catch (requestError) {
      console.error('AI model training failed:', requestError)
      setError('Model training failed. Please check the backend logs and try again.')
    } finally {
      setTraining(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center gap-3 rounded-2xl border border-slate-800 bg-[#111c2e] p-12 text-slate-400">
        <RefreshCw size={18} className="animate-spin" />
        Analyzing your coding profile...
      </div>
    )
  }

  if (error && !analysis) {
    return (
      <div className="rounded-2xl border border-red-500/20 bg-red-500/5 p-6 text-sm text-red-300">
        <p>{error}</p>
        <button onClick={() => void loadAnalysis()} className="mt-4 rounded-lg bg-slate-800 px-4 py-2 text-white">
          Retry
        </button>
      </div>
    )
  }

  if (!analysis) return null

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-violet-500/20 bg-gradient-to-br from-violet-600/15 to-[#111c2e] p-6">
        <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-center">
          <div className="flex items-start gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-violet-500/15 text-violet-300">
              <BrainCircuit size={25} />
            </div>
            <div>
              <p className="text-sm font-medium text-violet-300">Personal learning intelligence</p>
              <h3 className="mt-1 text-2xl font-bold">AI Coding Account Analyzer</h3>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
                Combines your connected platform snapshots, APR attempts and topic mastery.
                Model training uses only your own recorded outcomes.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <button onClick={() => void loadAnalysis()} disabled={loading || training} className="flex items-center gap-2 rounded-xl border border-slate-700 px-4 py-3 text-sm text-slate-300 hover:bg-slate-800 disabled:opacity-50">
              <RefreshCw size={15} /> Refresh
            </button>
            <button onClick={() => void handleTrain()} disabled={training || loading} className="flex items-center gap-2 rounded-xl bg-violet-600 px-4 py-3 text-sm font-semibold text-white hover:bg-violet-500 disabled:opacity-50">
              {training ? <RefreshCw size={15} className="animate-spin" /> : <Sparkles size={15} />}
              {training ? 'Training...' : 'Train My Model'}
            </button>
          </div>
        </div>
      </section>

      {error && <p className="rounded-xl border border-red-500/20 bg-red-500/5 p-3 text-sm text-red-300">{error}</p>}
      {message && <p className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3 text-sm text-emerald-300">{message}</p>}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          ['Connected accounts', analysis.platform_coverage.connected_accounts],
          ['Accounts with data', analysis.platform_coverage.synced_accounts],
          ['APR attempt records', analysis.practice_history.attempt_records],
          ['Recorded accuracy', analysis.practice_history.accuracy_percentage == null ? '—' : analysis.practice_history.accuracy_percentage + '%'],
        ].map(([label, value]) => (
          <div key={String(label)} className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
            <p className="text-sm text-slate-400">{label}</p>
            <p className="mt-2 text-2xl font-bold text-white">{value}</p>
          </div>
        ))}
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
        <div className="mb-4">
          <h3 className="text-lg font-semibold">Four-platform data coverage</h3>
          <p className="mt-1 text-xs text-slate-500">Aggregate statistics and problem-history availability are reported separately.</p>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          {analysis.platforms.map((platform) => (
            <article key={platform.platform} className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
              <div className="flex items-center justify-between gap-3">
                <h4 className="font-semibold">{platformLabel(platform.platform)}</h4>
                <span className={platform.snapshot_at ? 'rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs text-emerald-300' : 'rounded-full bg-slate-700 px-2.5 py-1 text-xs text-slate-400'}>
                  {platform.snapshot_at ? 'Data synced' : 'Not synced'}
                </span>
              </div>
              <p className="mt-1 text-sm text-slate-400">{platform.username} · {platform.connected ? 'Connected' : 'Disconnected'}</p>
              <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
                <div className="rounded-lg bg-slate-800/70 p-3">
                  <p className="text-xs text-slate-500">Reported solved</p>
                  <p className="mt-1 font-semibold">{platform.total_solved_reported ?? '—'}</p>
                </div>
                <div className="rounded-lg bg-slate-800/70 p-3">
                  <p className="text-xs text-slate-500">Problem history</p>
                  <p className="mt-1 font-semibold">{platform.problem_history.replaceAll('_', ' ')}</p>
                </div>
              </div>
              {platform.platform === 'leetcode' && platform.recent_accepted_problem_count !== undefined && (
                <div className="mt-3 rounded-lg bg-slate-800/70 p-3 text-xs">
                  <p className="text-slate-500">Recent accepted problems (partial history)</p>
                  <p className="mt-1 font-semibold text-emerald-300">{platform.recent_accepted_problem_count}</p>
                </div>
              )}
              {platform.platform === 'codeforces' && platform.per_problem_records !== undefined && (
                <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
                  <div className="rounded-lg bg-slate-800/70 p-2">
                    <p className="text-slate-500">Solved</p>
                    <p className="mt-1 font-semibold text-emerald-300">{platform.per_problem_solved ?? 0}</p>
                  </div>
                  <div className="rounded-lg bg-slate-800/70 p-2">
                    <p className="text-slate-500">Attempted, not solved</p>
                    <p className="mt-1 font-semibold">{platform.per_problem_attempted_not_solved ?? 0}</p>
                  </div>
                  <div className="rounded-lg bg-slate-800/70 p-2">
                    <p className="text-slate-500">Unknown</p>
                    <p className="mt-1 font-semibold text-amber-300">{platform.per_problem_attempted_unknown ?? 0}</p>
                  </div>
                </div>
              )}
              {platform.coverage_notes.map((note) => (
                <p key={note} className="mt-3 text-xs leading-5 text-slate-500">{note}</p>
              ))}
            </article>
          ))}
          {analysis.platforms.length === 0 && <p className="text-sm text-slate-400">Connect a platform account in Settings to begin collecting profile data.</p>}
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
          <h3 className="text-lg font-semibold">Personal model status</h3>
          <p className="mt-2 text-sm text-violet-300">{analysis.model.status.replaceAll('_', ' ')}</p>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <div className="rounded-xl bg-slate-800/60 p-3">
              <p className="text-xs text-slate-400">Training records</p>
              <p className="mt-1 text-xl font-bold">{analysis.model.training_records}</p>
            </div>
            <div className="rounded-xl bg-slate-800/60 p-3">
              <p className="text-xs text-slate-400">Balanced accuracy</p>
              <p className="mt-1 text-xl font-bold">{analysis.model.balanced_accuracy == null ? '—' : (analysis.model.balanced_accuracy * 100).toFixed(1) + '%'}</p>
            </div>
          </div>
          <div className="mt-3 flex flex-wrap gap-2 text-xs">
            <span className={analysis.model.model_persisted ? 'rounded-full bg-emerald-500/10 px-2.5 py-1 text-emerald-300' : 'rounded-full bg-amber-500/10 px-2.5 py-1 text-amber-300'}>
              {analysis.model.model_persisted ? 'Saved in database' : 'Not persisted'}
            </span>
            {analysis.model_training_data && (
              <span className="rounded-full bg-slate-800 px-2.5 py-1 text-slate-300">
                {analysis.model_training_data.external_problem_records} external problem records
              </span>
            )}
          </div>
          <p className="mt-4 text-xs leading-5 text-slate-500">{analysis.model.note}</p>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
          <h3 className="text-lg font-semibold">Recorded practice outcomes</h3>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <div className="rounded-xl bg-emerald-500/5 p-3">
              <p className="text-xs text-slate-400">Solved outcomes</p>
              <p className="mt-1 text-xl font-bold text-emerald-300">{analysis.practice_history.solved_outcomes}</p>
            </div>
            <div className="rounded-xl bg-rose-500/5 p-3">
              <p className="text-xs text-slate-400">Not solved outcomes</p>
              <p className="mt-1 text-xl font-bold text-rose-300">{analysis.practice_history.not_solved_outcomes}</p>
            </div>
          </div>
          <p className="mt-4 text-xs leading-5 text-slate-500">These are APR attempt labels only. External aggregate solved counts are not converted into artificial per-problem training labels.</p>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
        <h3 className="text-lg font-semibold">Topic mastery and focus areas</h3>
        {analysis.topic_mastery.length ? (
          <div className="mt-4 space-y-4">
            {analysis.topic_mastery.map((topic) => (
              <div key={topic.topic}>
                <div className="mb-2 flex justify-between gap-3 text-sm">
                  <span className="font-medium">{topic.topic}</span>
                  <span className="text-slate-400">{topic.mastery_score.toFixed(2)}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                  <div className="h-full rounded-full bg-violet-500" style={{ width: topic.mastery_score + '%' }} />
                </div>
                <p className="mt-1 text-xs text-slate-500">{topic.problems_solved} solved / {topic.problems_attempted} attempted · {topic.accuracy_percentage}% accuracy</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="mt-3 text-sm text-slate-400">Topic mastery will appear after APR records practice activity.</p>
        )}
      </section>

      <section className="rounded-2xl border border-amber-500/20 bg-amber-500/5 p-5">
        <div className="flex items-start gap-3">
          <AlertTriangle size={18} className="mt-0.5 shrink-0 text-amber-300" />
          <div>
            <h3 className="font-semibold text-amber-200">Data quality and limitations</h3>
            <ul className="mt-3 list-disc space-y-2 pl-5 text-xs leading-5 text-slate-400">
              {analysis.data_limitations.map((item) => <li key={item}>{item}</li>)}
            </ul>
          </div>
        </div>
      </section>
    </div>
  )
}
