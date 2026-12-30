
import type { PlatformAccount } from '../types'
import {
  LayoutDashboard,
  BookOpen,
  Code2,
  CalendarDays,
  Brain,
  BarChart3,
  Bot,
} from 'lucide-react'

export const navigation = [
  { label: 'Dashboard', icon: LayoutDashboard },
  { label: 'Learning Path', icon: BookOpen },
  { label: 'Problems', icon: Code2 },
  { label: 'CodeNudge', icon: Bot },
  { label: 'AI Agent', icon: Brain },
  { label: 'Daily Planner', icon: CalendarDays },
  { label: 'Revision', icon: Brain },
  { label: 'Analytics', icon: BarChart3 },
]

export const chartData = [
  { day: 'Mon', solved: 2 },
  { day: 'Tue', solved: 4 },
  { day: 'Wed', solved: 3 },
  { day: 'Thu', solved: 6 },
  { day: 'Fri', solved: 5 },
  { day: 'Sat', solved: 8 },
  { day: 'Sun', solved: 7 },
]

export const activities = [
  { title: 'Maximum Subarray', topic: 'Arrays', difficulty: 'Medium', time: 'Sample' },
  { title: 'Two Sum', topic: 'Arrays', difficulty: 'Easy', time: 'Sample' },
  { title: 'Valid Anagram', topic: 'Strings', difficulty: 'Easy', time: 'Sample' },
]

export const topicColors: Record<string, string> = {
  Arrays: 'bg-violet-500',
  Strings: 'bg-cyan-500',
  'Linked Lists': 'bg-emerald-500',
  Trees: 'bg-amber-500',
  'Dynamic Programming': 'bg-pink-500',
  'Binary Search': 'bg-sky-500',
  Recursion: 'bg-orange-500',
  'Stack and Queue': 'bg-indigo-500',
  Graph: 'bg-teal-500',
}

export function normalizePlatformAccounts(data: unknown): PlatformAccount[] {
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

export function formatDate(dateString: string | null | undefined) {
  if (!dateString) return 'Not available'

  const date = new Date(dateString)

  if (Number.isNaN(date.getTime())) return 'Not available'

  return date.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

export function getErrorMessage(error: unknown, fallback: string): string {
  if (
    typeof error === 'object' &&
    error !== null &&
    'response' in error
  ) {
    const apiError = error as {
      response?: {
        data?: {
          detail?: string | { msg?: string }[]
          message?: string
        }
      }
    }

    const detail = apiError.response?.data?.detail

    if (typeof detail === 'string') return detail

    if (Array.isArray(detail)) {
      return detail.map((item) => item.msg || 'Invalid input').join(', ')
    }

    if (apiError.response?.data?.message) {
      return apiError.response.data.message
    }
  }

  return fallback
}
