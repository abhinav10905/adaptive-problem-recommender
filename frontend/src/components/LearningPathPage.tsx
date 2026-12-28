import { DifficultyBadge } from './DifficultyBadge'
import { useState } from 'react'
import {
  BookOpen,
  ChevronDown,
  Lock,
  CheckCircle2,
  Circle,
  ExternalLink,
  RefreshCw
} from 'lucide-react'
import type { LearningPathResponse } from '../types'
import { topicColors } from '../lib/dashboardUtils'

export function LearningPathPage({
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

                          {problem.is_preview ? (
                            <span className="rounded-lg bg-slate-700 px-3 py-2 text-xs font-medium text-slate-400">
                              Locked preview
                            </span>
                          ) : problem.problem_url ? (
                            <a
                              href={problem.problem_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              onClick={(event) => event.stopPropagation()}
                              className="flex items-center gap-1 rounded-lg bg-violet-600 px-3 py-2 text-xs font-semibold text-white hover:bg-violet-500"
                            >
                              Open <ExternalLink size={13} />
                            </a>
                          ) : (
                            <span className="rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-500">
                              Link unavailable
                            </span>
                          )}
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

/* -------------------------------------------------------------------------- */
/*                              DAILY PLANNER                                 */
/* -------------------------------------------------------------------------- */
