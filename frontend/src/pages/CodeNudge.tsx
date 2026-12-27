
import { useState, type FormEvent } from 'react'
import {
  Bot,
  Bug,
  Code2,
  ExternalLink,
  Lightbulb,
  LoaderCircle,
  MessageSquare,
  Send,
  Sparkles,
  Video,
} from 'lucide-react'
import api from '../lib/api'
import { getErrorMessage } from '../lib/dashboardUtils'

type Action = 'hint' | 'videos' | 'debug' | 'generate'

type Language = 'Python' | 'C' | 'C++' | 'Java' | 'JavaScript'

type ProblemDetails = {
  platform: string
  problem_identifier: string
  title: string
  problem_statement: string
  problem_url: string
}

type AIResponse = {
  response: string
}

type VideoResponse = {
  platform: string
  problem_identifier: string
  search_query: string
  youtube_search_url: string
}

type ChatMessage = {
  id: number
  role: 'user' | 'assistant'
  content: string
  url?: string
  type?: 'video'
}

const languages: Language[] = [
  'Python',
  'C',
  'C++',
  'Java',
  'JavaScript',
]

const actionOptions: {
  id: Action
  title: string
  description: string
  icon: typeof Lightbulb
}[] = [
  {
    id: 'hint',
    title: 'Get a Hint',
    description: 'Receive progressive hints without revealing the full solution.',
    icon: Lightbulb,
  },
  {
    id: 'videos',
    title: 'Video Solutions',
    description: 'Find YouTube explanations and walkthroughs.',
    icon: Video,
  },
  {
    id: 'debug',
    title: 'Debug My Code',
    description: 'Find mistakes and understand why your code is not working.',
    icon: Bug,
  },
  {
    id: 'generate',
    title: 'Generate Solution',
    description: 'Get an explained solution in your selected language.',
    icon: Code2,
  },
]

export default function CodeNudge() {
  const [problemUrl, setProblemUrl] = useState('')
  const [problem, setProblem] = useState<ProblemDetails | null>(null)
  const [selectedAction, setSelectedAction] = useState<Action>('hint')
  const [hintLevel, setHintLevel] = useState(1)
  const [language, setLanguage] = useState<Language>('Python')

  const [code, setCode] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [expectedOutput, setExpectedOutput] = useState('')
  const [actualOutput, setActualOutput] = useState('')

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 1,
      role: 'assistant',
      content:
        "Hi! I'm CodeNudge, your personal coding mentor. Paste a problem link from LeetCode, Codeforces, CodeChef, or HackerRank. I'll retrieve the problem statement and help you solve it.",
    },
  ])

  const [loadingProblem, setLoadingProblem] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const addMessage = (
    role: ChatMessage['role'],
    content: string,
    type?: ChatMessage['type'],
    url?: string,
  ) => {
    setMessages((previous) => [
      ...previous,
      {
        id: Date.now() + Math.random(),
        role,
        content,
        type,
        url,
      },
    ])
  }

  const retrieveProblem = async () => {
    setError('')
    setProblem(null)

    if (!problemUrl.trim()) {
      setError('Please paste the official problem URL.')
      return
    }

    setLoadingProblem(true)

    try {
      const response = await api.post<ProblemDetails>(
        '/codenudge/problem',
        {
          problem_url: problemUrl.trim(),
        },
      )

      setProblem(response.data)

      addMessage(
        'assistant',
        `Problem retrieved successfully!\n\nPlatform: ${response.data.platform}\nProblem: ${response.data.title}\nIdentifier: ${response.data.problem_identifier}\n\nYou can now choose an action below.`,
      )
    } catch (err) {
      const message = getErrorMessage(
        err,
        'Unable to retrieve the problem. Please check the URL.',
      )

      setError(message)
      addMessage('assistant', `I couldn't retrieve this problem: ${message}`)
    } finally {
      setLoadingProblem(false)
    }
  }

  const handleProblemSubmit = async (
    event: FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault()
    await retrieveProblem()
  }

  const handleAction = async (
    event: FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault()
    setError('')

    if (!problem) {
      setError('Please retrieve a problem before selecting an action.')
      return
    }

    if (selectedAction === 'debug' && !code.trim()) {
      setError('Please paste your code before requesting debugging help.')
      return
    }

    const actionTitle =
      actionOptions.find((item) => item.id === selectedAction)?.title ??
      'CodeNudge'

    let userMessage = `${actionTitle}: ${problem.title}`

    if (selectedAction === 'hint') {
      userMessage += ` (Hint level ${hintLevel})`
    }

    if (selectedAction === 'debug' || selectedAction === 'generate') {
      userMessage += ` using ${language}`
    }

    addMessage('user', userMessage)
    setLoading(true)

    try {
      const problemData = {
        problem_url: problem.problem_url,
      }

      if (selectedAction === 'hint') {
        const response = await api.post<AIResponse>(
          '/codenudge/hint',
          {
            ...problemData,
            hint_level: hintLevel,
          },
        )

        addMessage('assistant', response.data.response)
      }

      if (selectedAction === 'videos') {
        const response = await api.post<VideoResponse>(
          '/codenudge/videos',
          problemData,
        )

        addMessage(
          'assistant',
          `Here is a YouTube search for ${problem.title}.\n\nSearch query: ${response.data.search_query}`,
          'video',
          response.data.youtube_search_url,
        )
      }

      if (selectedAction === 'debug') {
        const response = await api.post<AIResponse>(
          '/codenudge/debug',
          {
            ...problemData,
            language,
            code: code.trim(),
            error_message: errorMessage.trim() || null,
            expected_output: expectedOutput.trim() || null,
            actual_output: actualOutput.trim() || null,
          },
        )

        addMessage('assistant', response.data.response)
      }

      if (selectedAction === 'generate') {
        const response = await api.post<AIResponse>(
          '/codenudge/generate',
          {
            ...problemData,
            language,
          },
        )

        addMessage('assistant', response.data.response)
      }
    } catch (err) {
      const message = getErrorMessage(
        err,
        'Something went wrong while contacting CodeNudge.',
      )

      setError(message)
      addMessage('assistant', `I couldn't complete your request: ${message}`)
    } finally {
      setLoading(false)
    }
  }

  const clearChat = () => {
    setMessages([
      {
        id: Date.now(),
        role: 'assistant',
        content:
          "Chat cleared! Paste a problem link whenever you're ready.",
      },
    ])
    setError('')
  }

  const resetProblem = () => {
    setProblem(null)
    setProblemUrl('')
    setError('')
  }

  return (
    <div className="min-h-screen space-y-6 text-white">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <div className="rounded-xl bg-violet-500/15 p-2">
              <Bot className="h-6 w-6 text-violet-400" />
            </div>
            <h1 className="text-2xl font-bold">CodeNudge</h1>
          </div>
          <p className="text-sm text-slate-400">
            Your personal AI coding mentor. Paste a problem link and get
            personalized help.
          </p>
        </div>

        <button
          type="button"
          onClick={clearChat}
          disabled={loading || loadingProblem}
          className="rounded-xl border border-slate-700 px-4 py-2 text-sm text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
        >
          Clear Chat
        </button>
      </div>

      {/* Problem URL */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-4 flex items-center gap-2">
          <MessageSquare className="h-5 w-5 text-violet-400" />
          <h2 className="font-semibold">Enter Problem Link</h2>
        </div>

        <form onSubmit={handleProblemSubmit}>
          <label className="mb-2 block text-sm font-medium text-slate-300">
            Official Problem URL
          </label>

          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              type="url"
              value={problemUrl}
              onChange={(event) => {
                setProblemUrl(event.target.value)
                setProblem(null)
                setError('')
              }}
              placeholder="https://leetcode.com/problems/two-sum/"
              className="min-w-0 flex-1 rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-white outline-none transition placeholder:text-slate-600 focus:border-violet-500"
              required
            />

            <button
              type="submit"
              disabled={loadingProblem || !problemUrl.trim()}
              className="flex items-center justify-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loadingProblem ? (
                <>
                  <LoaderCircle className="h-4 w-4 animate-spin" />
                  Retrieving...
                </>
              ) : (
                <>
                  <Send className="h-4 w-4" />
                  Fetch Problem
                </>
              )}
            </button>
          </div>
        </form>

        <p className="mt-3 text-xs text-slate-500">
          Supported platforms: LeetCode, Codeforces, CodeChef, and HackerRank.
          The platform is detected automatically from the URL.
        </p>

        {error && (
          <div className="mt-4 rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {problem && (
          <div className="mt-5 rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <span className="flex items-center gap-2 text-sm font-semibold text-emerald-300">
                <Sparkles className="h-4 w-4" />
                Problem retrieved successfully
              </span>

              <button
                type="button"
                onClick={resetProblem}
                className="text-xs text-slate-400 transition hover:text-white"
              >
                Change problem
              </button>
            </div>

            <h3 className="text-lg font-semibold">{problem.title}</h3>

            <p className="mt-1 text-xs text-slate-400">
              {problem.platform} · {problem.problem_identifier}
            </p>

            <a
              href={problem.problem_url}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-3 inline-flex items-center gap-2 text-xs text-violet-300 hover:text-violet-200"
            >
              Open original problem
              <ExternalLink className="h-3 w-3" />
            </a>

            <details className="mt-4">
              <summary className="cursor-pointer text-sm text-slate-300 hover:text-white">
                Preview retrieved problem statement
              </summary>
              <div className="mt-3 max-h-64 overflow-y-auto whitespace-pre-wrap rounded-lg bg-slate-950 p-4 text-sm leading-6 text-slate-300">
                {problem.problem_statement}
              </div>
            </details>
          </div>
        )}
      </div>

      {/* Actions */}
      <div
        className={`rounded-2xl border border-slate-800 bg-slate-900/70 p-5 ${
          !problem ? 'opacity-60' : ''
        }`}
      >
        <div className="mb-4 flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-violet-400" />
          <h2 className="font-semibold">What do you need help with?</h2>
        </div>

        {!problem && (
          <p className="mb-4 text-xs text-amber-300">
            Fetch a problem first to unlock these actions.
          </p>
        )}

        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {actionOptions.map((action) => {
            const Icon = action.icon
            const active = selectedAction === action.id

            return (
              <button
                key={action.id}
                type="button"
                disabled={!problem || loading || loadingProblem}
                onClick={() => {
                  setSelectedAction(action.id)
                  setError('')
                }}
                className={`rounded-xl border p-4 text-left transition disabled:cursor-not-allowed ${
                  active
                    ? 'border-violet-500 bg-violet-500/10'
                    : 'border-slate-800 bg-slate-950/50 hover:border-slate-600'
                }`}
              >
                <Icon
                  className={`mb-3 h-5 w-5 ${
                    active ? 'text-violet-400' : 'text-slate-400'
                  }`}
                />
                <p className="mb-1 text-sm font-semibold">{action.title}</p>
                <p className="text-xs leading-relaxed text-slate-500">
                  {action.description}
                </p>
              </button>
            )
          })}
        </div>

        {selectedAction === 'hint' && (
          <div className="mt-5">
            <label className="mb-2 block text-sm font-medium text-slate-300">
              Hint Level
            </label>

            <div className="grid grid-cols-3 gap-2">
              {[1, 2, 3].map((level) => (
                <button
                  key={level}
                  type="button"
                  disabled={!problem || loading}
                  onClick={() => setHintLevel(level)}
                  className={`rounded-xl border px-3 py-3 text-sm transition disabled:cursor-not-allowed ${
                    hintLevel === level
                      ? 'border-violet-500 bg-violet-500/10 text-violet-300'
                      : 'border-slate-700 bg-slate-950 text-slate-400 hover:border-slate-500'
                  }`}
                >
                  <span className="block font-semibold">Level {level}</span>
                  <span className="mt-1 block text-xs text-slate-500">
                    {level === 1
                      ? 'Small nudge'
                      : level === 2
                        ? 'Approach'
                        : 'Detailed guidance'}
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}

        {(selectedAction === 'debug' ||
          selectedAction === 'generate') && (
          <div className="mt-5">
            <label className="mb-2 block text-sm font-medium text-slate-300">
              Programming Language
            </label>

            <select
              value={language}
              onChange={(event) =>
                setLanguage(event.target.value as Language)
              }
              disabled={!problem || loading}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-white outline-none focus:border-violet-500 sm:max-w-xs"
            >
              {languages.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
        )}

        {selectedAction === 'debug' && (
          <div className="mt-5 space-y-4">
            <div>
              <label className="mb-2 block text-sm font-medium text-slate-300">
                Your Code
              </label>
              <textarea
                value={code}
                onChange={(event) => setCode(event.target.value)}
                placeholder="Paste your code here..."
                rows={9}
                maxLength={20000}
                className="w-full resize-y rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 font-mono text-sm text-white outline-none placeholder:text-slate-600 focus:border-violet-500"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-slate-300">
                Error Message <span className="text-slate-500">(Optional)</span>
              </label>
              <textarea
                value={errorMessage}
                onChange={(event) => setErrorMessage(event.target.value)}
                placeholder="Paste any compiler or runtime error..."
                rows={2}
                maxLength={5000}
                className="w-full resize-y rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-white outline-none placeholder:text-slate-600 focus:border-violet-500"
              />
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm font-medium text-slate-300">
                  Expected Output
                </label>
                <textarea
                  value={expectedOutput}
                  onChange={(event) => setExpectedOutput(event.target.value)}
                  placeholder="Expected output..."
                  rows={2}
                  maxLength={3000}
                  className="w-full resize-y rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-white outline-none placeholder:text-slate-600 focus:border-violet-500"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-slate-300">
                  Actual Output
                </label>
                <textarea
                  value={actualOutput}
                  onChange={(event) => setActualOutput(event.target.value)}
                  placeholder="Your program's output..."
                  rows={2}
                  maxLength={3000}
                  className="w-full resize-y rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-white outline-none placeholder:text-slate-600 focus:border-violet-500"
                />
              </div>
            </div>
          </div>
        )}

        <form onSubmit={handleAction}>
          <button
            type="submit"
            disabled={!problem || loading || loadingProblem}
            className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
          >
            {loading ? (
              <>
                <LoaderCircle className="h-4 w-4 animate-spin" />
                CodeNudge is thinking...
              </>
            ) : (
              <>
                <Send className="h-4 w-4" />
                Send to CodeNudge
              </>
            )}
          </button>
        </form>
      </div>

      {/* Conversation */}
      <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/70">
        <div className="flex items-center gap-3 border-b border-slate-800 px-5 py-4">
          <div className="rounded-xl bg-violet-500/15 p-2">
            <Bot className="h-5 w-5 text-violet-400" />
          </div>

          <div>
            <h2 className="text-sm font-semibold">
              CodeNudge Assistant
            </h2>
            <p className="text-xs text-slate-500">
              Your coding conversation
            </p>
          </div>

          <div className="ml-auto flex items-center gap-2 text-xs text-emerald-400">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            Ready
          </div>
        </div>

        <div className="max-h-[600px] min-h-[260px] space-y-5 overflow-y-auto p-5">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex gap-3 ${
                message.role === 'user' ? 'flex-row-reverse' : ''
              }`}
            >
              <div
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
                  message.role === 'assistant'
                    ? 'bg-violet-500/15 text-violet-400'
                    : 'bg-slate-700 text-slate-200'
                }`}
              >
                {message.role === 'assistant' ? (
                  <Bot className="h-5 w-5" />
                ) : (
                  <MessageSquare className="h-5 w-5" />
                )}
              </div>

              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 ${
                  message.role === 'assistant'
                    ? 'rounded-tl-sm border border-slate-800 bg-slate-950 text-slate-200'
                    : 'rounded-tr-sm bg-violet-600 text-white'
                }`}
              >
                <p className="whitespace-pre-wrap break-words text-sm leading-7">
                  {message.content}
                </p>

                {message.type === 'video' && message.url && (
                  <a
                    href={message.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="mt-4 inline-flex items-center gap-2 rounded-lg bg-red-500/15 px-4 py-2 text-sm font-medium text-red-300 transition hover:bg-red-500/25"
                  >
                    <Video className="h-4 w-4" />
                    Search on YouTube
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                )}
              </div>
            </div>
          ))}

          {(loading || loadingProblem) && (
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-500/15">
                <Bot className="h-5 w-5 text-violet-400" />
              </div>

              <div className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-950 px-4 py-3 text-sm text-slate-400">
                <LoaderCircle className="h-4 w-4 animate-spin" />
                {loadingProblem
                  ? 'Retrieving problem statement...'
                  : 'Preparing your response...'}
              </div>
            </div>
          )}
        </div>

        <div className="border-t border-slate-800 px-5 py-3">
          <p className="text-center text-xs text-slate-500">
            CodeNudge is an AI assistant. Always test generated code and
            verify explanations before submitting.
          </p>
        </div>
      </div>
    </div>
  )
}
