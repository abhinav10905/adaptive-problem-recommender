import { useCallback, useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { BookOpen, ExternalLink, Filter, Search, RefreshCw, Target, Layers3, Sparkles, CheckCircle2, X } from 'lucide-react'
import api from '../lib/api'
import { DifficultyBadge } from '../components/DifficultyBadge'

interface RecommendedProblem {
  id: string
  platform: string
  external_problem_id: string
  title: string
  problem_url: string | null
  difficulty: string
}
interface TopicRecommendation {
  topic_id: string
  topic_name: string
  mastery_score: number
  accuracy_percentage: number
  recent_attempts: number
  recent_solved: number
  recent_accuracy_percentage: number
  recommended_difficulty: string
  recommendation_reason: string
  problems: RecommendedProblem[]
}
interface ProblemWithTopics extends RecommendedProblem {
  topic_names: string[]
  recommendation_reasons: string[]
}
const PLATFORM_NAMES: Record<string, string> = {
  leetcode: 'LeetCode', codeforces: 'Codeforces', codechef: 'CodeChef', hackerrank: 'HackerRank',
}

export default function ProblemsPage({ onAttemptRecorded }: { onAttemptRecorded: () => void }) {
  const [recommendations, setRecommendations] = useState<TopicRecommendation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [topicFilter, setTopicFilter] = useState('all')
  const [difficultyFilter, setDifficultyFilter] = useState('all')
  const [platformFilter, setPlatformFilter] = useState('all')
  const [selectedProblem, setSelectedProblem] = useState<ProblemWithTopics | null>(null)
  const [isSolved, setIsSolved] = useState(true)
  const [attemptCount, setAttemptCount] = useState('1')
  const [timeTaken, setTimeTaken] = useState('')
  const [attemptNotes, setAttemptNotes] = useState('')
  const [savingAttempt, setSavingAttempt] = useState(false)
  const [attemptError, setAttemptError] = useState('')
  const [attemptSuccess, setAttemptSuccess] = useState('')

  const loadRecommendations = useCallback(async () => {
    try {
      setLoading(true)
      setError('')
      const response = await api.get<TopicRecommendation[]>('/recommendations/difficulty', { params: { limit: 20 } })
      const personalized = Array.isArray(response.data) ? response.data : []

      // The difficulty endpoint intentionally excludes previously attempted problems.
      // If that leaves the explorer empty, fall back to the active learning-path
      // problems so the page remains useful instead of showing an empty catalogue.
      const hasPersonalizedProblems = personalized.some(
        (topic) => Array.isArray(topic.problems) && topic.problems.length > 0,
      )

      if (hasPersonalizedProblems) {
        setRecommendations(personalized)
        return
      }

      try {
        const pathResponse = await api.get<{
          learning_path?: Array<{
            topic_id: string
            topic_name: string
            recommended_difficulty: string
            recommendation_reason: string
            is_unlocked: boolean
            problems?: Array<{
              problem_id: string
              platform: string
              external_problem_id: string
              title: string
              problem_url: string | null
              difficulty: string
              recommendation_reason?: string
              is_preview?: boolean
              is_completed?: boolean
            }>
          }>
        }>('/learning-paths/my-path')

        const fallback = (pathResponse.data.learning_path ?? [])
          .filter((topic) => topic.is_unlocked)
          .map((topic) => ({
            topic_id: topic.topic_id,
            topic_name: topic.topic_name,
            mastery_score: 0,
            accuracy_percentage: 0,
            recent_attempts: 0,
            recent_solved: 0,
            recent_accuracy_percentage: 0,
            recommended_difficulty: topic.recommended_difficulty,
            recommendation_reason: topic.recommendation_reason,
            problems: (topic.problems ?? [])
              .filter((problem) => !problem.is_preview && !problem.is_completed)
              .map((problem) => ({
                id: problem.problem_id,
                platform: problem.platform,
                external_problem_id: problem.external_problem_id,
                title: problem.title,
                problem_url: problem.problem_url,
                difficulty: problem.difficulty,
              })),
          }))

        setRecommendations(fallback)
      } catch (fallbackError) {
        console.error('Failed to load learning-path problem fallback:', fallbackError)
        setRecommendations(personalized)
      }
    } catch (requestError) {
      console.error('Failed to load problem recommendations:', requestError)
      setError('We could not load your personalized problems. Please try again.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { void loadRecommendations() }, [loadRecommendations])

  const problems = useMemo(() => {
    const byId = new Map<string, ProblemWithTopics>()
    for (const topic of recommendations) {
      for (const problem of topic.problems ?? []) {
        const existing = byId.get(problem.id)
        if (existing) {
          if (!existing.topic_names.includes(topic.topic_name)) existing.topic_names.push(topic.topic_name)
          if (!existing.recommendation_reasons.includes(topic.recommendation_reason)) existing.recommendation_reasons.push(topic.recommendation_reason)
        } else {
          byId.set(problem.id, { ...problem, topic_names: [topic.topic_name], recommendation_reasons: [topic.recommendation_reason] })
        }
      }
    }
    return [...byId.values()]
  }, [recommendations])

  const filteredProblems = useMemo(() => {
    const query = search.trim().toLowerCase()
    return problems.filter((problem) => {
      const matchesSearch = !query || problem.title.toLowerCase().includes(query) ||
        problem.external_problem_id.toLowerCase().includes(query) ||
        problem.topic_names.some((topic) => topic.toLowerCase().includes(query))
      return matchesSearch &&
        (topicFilter === 'all' || problem.topic_names.includes(topicFilter)) &&
        (difficultyFilter === 'all' || problem.difficulty.toLowerCase() === difficultyFilter) &&
        (platformFilter === 'all' || problem.platform.toLowerCase() === platformFilter)
    })
  }, [problems, search, topicFilter, difficultyFilter, platformFilter])

  const topicsWithProblems = recommendations.filter((topic) => topic.problems.length > 0).length
  const topicOptions = [...new Set(recommendations.map((topic) => topic.topic_name))].sort()
  const platformOptions = [...new Set(problems.map((problem) => problem.platform.toLowerCase()))].sort()

  async function handleLogAttempt(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selectedProblem) return

    const count = Number(attemptCount)
    const minutes = timeTaken.trim() ? Number(timeTaken) : undefined
    if (!Number.isInteger(count) || count < 1) {
      setAttemptError('Attempts needed must be a whole number of at least 1.')
      return
    }
    if (minutes !== undefined && (!Number.isInteger(minutes) || minutes < 1)) {
      setAttemptError('Time taken must be a whole number of at least 1 minute, or left blank.')
      return
    }

    try {
      setSavingAttempt(true)
      setAttemptError('')
      await api.post('/topic-mastery/attempts', {
        problem_id: selectedProblem.id,
        is_solved: isSolved,
        attempts_count: count,
        ...(minutes === undefined ? {} : { time_taken_minutes: minutes }),
        ...(attemptNotes.trim() ? { notes: attemptNotes.trim() } : {}),
      })
      setAttemptSuccess(`Attempt for "${selectedProblem.title}" was recorded. Your topic mastery and analytics have been updated.`)
      onAttemptRecorded()
      setSelectedProblem(null)
      setAttemptCount('1')
      setTimeTaken('')
      setAttemptNotes('')
      await loadRecommendations()
    } catch (requestError) {
      console.error('Failed to record problem attempt:', requestError)
      setAttemptError('Unable to record this attempt. Please try again.')
    } finally {
      setSavingAttempt(false)
    }
  }

  function clearFilters() {
    setSearch('')
    setTopicFilter('all')
    setDifficultyFilter('all')
    setPlatformFilter('all')
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-violet-500/20 bg-gradient-to-br from-violet-600/15 to-[#111c2e] p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="flex items-center gap-2 text-sm font-medium text-violet-300"><Sparkles size={16} /> Personalized practice</p>
            <h2 className="mt-2 text-2xl font-bold">Problem Explorer</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
              Find your next coding challenge. Recommendations adapt to your topic mastery, recent performance and suggested difficulty.
            </p>
          </div>
          <button onClick={() => void loadRecommendations()} disabled={loading}
            className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 transition hover:bg-slate-800 disabled:opacity-50">
            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} /> Refresh problems
          </button>
        </div>
        <div className="mt-6 grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl bg-slate-900/50 p-4"><div className="flex items-center gap-2 text-slate-400"><BookOpen size={16} /><span className="text-xs">Available recommendations</span></div><p className="mt-2 text-2xl font-bold">{loading ? '—' : problems.length}</p></div>
          <div className="rounded-xl bg-slate-900/50 p-4"><div className="flex items-center gap-2 text-slate-400"><Layers3 size={16} /><span className="text-xs">Topics with problems</span></div><p className="mt-2 text-2xl font-bold text-cyan-400">{loading ? '—' : topicsWithProblems}</p></div>
          <div className="rounded-xl bg-slate-900/50 p-4"><div className="flex items-center gap-2 text-slate-400"><Target size={16} /><span className="text-xs">Matching your filters</span></div><p className="mt-2 text-2xl font-bold text-emerald-400">{loading ? '—' : filteredProblems.length}</p></div>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-4 sm:p-5">
        <div className="mb-4 flex items-center gap-2"><Filter size={17} className="text-violet-300" /><h3 className="font-semibold">Find a problem</h3></div>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          <label className="relative block"><span className="sr-only">Search problems</span><Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search title, ID or topic"
              className="w-full rounded-xl border border-slate-700 bg-[#0b1120] py-3 pl-9 pr-3 text-sm text-slate-200 outline-none placeholder:text-slate-600 focus:border-violet-500" />
          </label>
          <select value={topicFilter} onChange={(event) => setTopicFilter(event.target.value)} className="rounded-xl border border-slate-700 bg-[#0b1120] px-3 py-3 text-sm text-slate-200 outline-none focus:border-violet-500">
            <option value="all">All topics</option>{topicOptions.map((topic) => <option key={topic} value={topic}>{topic}</option>)}
          </select>
          <select value={difficultyFilter} onChange={(event) => setDifficultyFilter(event.target.value)} className="rounded-xl border border-slate-700 bg-[#0b1120] px-3 py-3 text-sm text-slate-200 outline-none focus:border-violet-500">
            <option value="all">All difficulties</option><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
          </select>
          <select value={platformFilter} onChange={(event) => setPlatformFilter(event.target.value)} className="rounded-xl border border-slate-700 bg-[#0b1120] px-3 py-3 text-sm text-slate-200 outline-none focus:border-violet-500">
            <option value="all">All platforms</option>{platformOptions.map((platform) => <option key={platform} value={platform}>{PLATFORM_NAMES[platform] ?? platform}</option>)}
          </select>
        </div>
        {(search || topicFilter !== 'all' || difficultyFilter !== 'all' || platformFilter !== 'all') && <button onClick={clearFilters} className="mt-3 text-xs font-semibold text-violet-300 hover:text-violet-200">Clear filters</button>}
      </section>

      {attemptSuccess && (
        <div role="status" className="flex items-start justify-between gap-3 rounded-xl border border-emerald-500/20 bg-emerald-500/5 px-4 py-3 text-sm text-emerald-300">
          <p className="flex items-start gap-2"><CheckCircle2 size={17} className="mt-0.5 shrink-0" />{attemptSuccess}</p>
          <button onClick={() => setAttemptSuccess('')} aria-label="Dismiss success message"><X size={16} /></button>
        </div>
      )}

      {selectedProblem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4" role="presentation">
          <section role="dialog" aria-modal="true" aria-labelledby="log-attempt-title" className="w-full max-w-lg rounded-2xl border border-slate-700 bg-[#111c2e] p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-medium text-violet-300">Practice record</p>
                <h3 id="log-attempt-title" className="mt-1 text-lg font-semibold">Log problem attempt</h3>
                <p className="mt-1 text-sm text-slate-400">{selectedProblem.title}</p>
              </div>
              <button onClick={() => { setSelectedProblem(null); setAttemptError('') }} aria-label="Close dialog" className="rounded-lg p-2 text-slate-400 hover:bg-slate-800"><X size={18} /></button>
            </div>
            <form onSubmit={(event) => void handleLogAttempt(event)} className="mt-5 space-y-4">
              <fieldset>
                <legend className="mb-2 text-sm font-medium text-slate-300">Result</legend>
                <div className="grid grid-cols-2 gap-2">
                  <button type="button" onClick={() => setIsSolved(true)} className={`rounded-xl border px-3 py-3 text-sm font-medium ${isSolved ? 'border-emerald-500/50 bg-emerald-500/10 text-emerald-300' : 'border-slate-700 text-slate-400 hover:bg-slate-800'}`}>Solved</button>
                  <button type="button" onClick={() => setIsSolved(false)} className={`rounded-xl border px-3 py-3 text-sm font-medium ${!isSolved ? 'border-amber-500/50 bg-amber-500/10 text-amber-300' : 'border-slate-700 text-slate-400 hover:bg-slate-800'}`}>Not solved</button>
                </div>
              </fieldset>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="block text-sm font-medium text-slate-300">Attempts needed
                  <input type="number" min={1} max={1000} step={1} required value={attemptCount} onChange={(event) => setAttemptCount(event.target.value)} className="mt-2 w-full rounded-xl border border-slate-700 bg-[#0b1120] px-3 py-3 text-sm text-slate-200 outline-none focus:border-violet-500" />
                </label>
                <label className="block text-sm font-medium text-slate-300">Time taken (minutes)
                  <input type="number" min={1} max={1440} step={1} value={timeTaken} onChange={(event) => setTimeTaken(event.target.value)} placeholder="Optional" className="mt-2 w-full rounded-xl border border-slate-700 bg-[#0b1120] px-3 py-3 text-sm text-slate-200 outline-none placeholder:text-slate-600 focus:border-violet-500" />
                </label>
              </div>
              <label className="block text-sm font-medium text-slate-300">Notes (optional)
                <textarea rows={3} maxLength={2000} value={attemptNotes} onChange={(event) => setAttemptNotes(event.target.value)} placeholder="What did you learn? What was difficult?" className="mt-2 w-full resize-y rounded-xl border border-slate-700 bg-[#0b1120] px-3 py-3 text-sm text-slate-200 outline-none placeholder:text-slate-600 focus:border-violet-500" />
              </label>
              {attemptError && <p role="alert" className="rounded-lg border border-red-500/20 bg-red-500/5 p-3 text-sm text-red-300">{attemptError}</p>}
              <div className="flex justify-end gap-2 pt-1">
                <button type="button" onClick={() => { setSelectedProblem(null); setAttemptError('') }} disabled={savingAttempt} className="rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 hover:bg-slate-800 disabled:opacity-50">Cancel</button>
                <button type="submit" disabled={savingAttempt} className="flex items-center gap-2 rounded-xl bg-violet-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-violet-500 disabled:opacity-50">
                  {savingAttempt ? <RefreshCw size={15} className="animate-spin" /> : <CheckCircle2 size={15} />}
                  {savingAttempt ? 'Saving...' : 'Save attempt'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}

      {loading ? (
        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-10 text-center"><RefreshCw size={27} className="mx-auto animate-spin text-violet-400" /><p className="mt-3 text-sm text-slate-400">Finding problems for your current skill level...</p></div>
      ) : error ? (
        <div className="rounded-2xl border border-red-500/20 bg-red-500/5 p-6"><p className="text-sm text-red-300">{error}</p><button onClick={() => void loadRecommendations()} className="mt-4 rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold hover:bg-violet-500">Try again</button></div>
      ) : filteredProblems.length === 0 ? (
        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-8 text-center"><BookOpen size={32} className="mx-auto text-slate-500" /><h3 className="mt-3 font-semibold">No matching problems found</h3>
          <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-slate-400">{problems.length === 0 ? 'There are no unattempted problems at your currently recommended difficulty. Keep your learning path and revision schedule up to date.' : 'Try changing your search or filters to see more recommended problems.'}</p>
          <button onClick={clearFilters} className="mt-4 rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 hover:bg-slate-800">Clear filters</button>
        </div>
      ) : (
        <section className="space-y-3">
          <div className="flex items-center justify-between"><h3 className="text-lg font-semibold">Recommended for you</h3><span className="text-xs text-slate-500">{filteredProblems.length} problems</span></div>
          {filteredProblems.map((problem) => (
            <article key={problem.id} className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5 transition hover:border-slate-700">
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div className="min-w-0"><h4 className="font-semibold text-slate-100">{problem.title}</h4>
                  <p className="mt-1 text-xs text-slate-500">{PLATFORM_NAMES[problem.platform.toLowerCase()] ?? problem.platform} · {problem.external_problem_id}</p>
                  <div className="mt-3 flex flex-wrap gap-2">{problem.topic_names.map((topic) => <span key={topic} className="rounded-lg bg-slate-800 px-2.5 py-1 text-xs text-slate-300">{topic}</span>)}</div>
                  <p className="mt-3 text-xs leading-5 text-slate-500">{problem.recommendation_reasons[0]}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2"><DifficultyBadge difficulty={problem.difficulty} />
                  <button onClick={() => { setSelectedProblem(problem); setAttemptError(''); setAttemptSuccess('') }} className="flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-2.5 text-xs font-semibold text-slate-300 transition hover:bg-slate-800">
                    <CheckCircle2 size={13} /> Log attempt
                  </button>
                  {problem.problem_url ? <a href={problem.problem_url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1 rounded-lg bg-violet-600 px-3 py-2.5 text-xs font-semibold text-white transition hover:bg-violet-500">Solve <ExternalLink size={13} /></a> : <span className="rounded-lg bg-slate-800 px-3 py-2.5 text-xs text-slate-400">Link unavailable</span>}
                </div>
              </div>
            </article>
          ))}
        </section>
      )}
    </div>
  )
}
