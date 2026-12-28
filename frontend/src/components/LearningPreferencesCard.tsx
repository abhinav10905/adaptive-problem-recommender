import { useEffect, useState } from 'react'
import { BookOpen, CheckCircle2, Clock3, RefreshCw, Save } from 'lucide-react'
import api from '../lib/api'

interface UserPreferences {
  id: string
  daily_goal_minutes: number
  preferred_language: string
}

const LANGUAGES = ['Python', 'C++', 'Java', 'JavaScript', 'TypeScript', 'C', 'C#', 'Go', 'Rust', 'Kotlin']

export function LearningPreferencesCard({ onSaved }: { onSaved?: () => void }) {
  const [dailyGoal, setDailyGoal] = useState('60')
  const [language, setLanguage] = useState('Python')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    let cancelled = false
    async function loadPreferences() {
      try {
        setLoading(true)
        setError('')
        const response = await api.get<UserPreferences>('/users/me/preferences')
        if (cancelled) return
        setDailyGoal(String(response.data.daily_goal_minutes))
        setLanguage(response.data.preferred_language)
      } catch (requestError) {
        console.error('Failed to load learning preferences:', requestError)
        if (!cancelled) setError('Unable to load your learning preferences.')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    void loadPreferences()
    return () => { cancelled = true }
  }, [])

  async function savePreferences() {
    const minutes = Number(dailyGoal)
    if (!Number.isInteger(minutes) || minutes < 5 || minutes > 600) {
      setError('Daily goal must be a whole number between 5 and 600 minutes.')
      return
    }
    if (!language.trim()) {
      setError('Please select your preferred programming language.')
      return
    }

    try {
      setSaving(true)
      setError('')
      setSuccess('')
      const response = await api.put<UserPreferences>('/users/me/preferences', {
        daily_goal_minutes: minutes,
        preferred_language: language.trim(),
      })
      setDailyGoal(String(response.data.daily_goal_minutes))
      setLanguage(response.data.preferred_language)
      setSuccess('Your learning preferences have been saved.')
      onSaved?.()
    } catch (requestError) {
      console.error('Failed to save learning preferences:', requestError)
      setError('Unable to save your preferences. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-6">
      <div className="flex items-start gap-3">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-violet-500/10 text-violet-300">
          <BookOpen size={21} />
        </div>
        <div>
          <h3 className="text-lg font-semibold">Learning Preferences</h3>
          <p className="mt-1 text-sm leading-6 text-slate-400">
            Set a realistic daily practice goal and choose the language you prefer to use while learning.
          </p>
        </div>
      </div>

      {loading ? (
        <div className="mt-6 flex items-center gap-2 text-sm text-slate-400">
          <RefreshCw size={16} className="animate-spin" /> Loading preferences...
        </div>
      ) : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="mb-2 flex items-center gap-2 text-sm font-medium text-slate-300">
              <Clock3 size={15} className="text-slate-500" /> Daily goal (minutes)
            </span>
            <input
              type="number"
              min={5}
              max={600}
              step={5}
              value={dailyGoal}
              onChange={(event) => setDailyGoal(event.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-[#0b1120] px-4 py-3 text-sm text-slate-200 outline-none focus:border-violet-500"
            />
            <span className="mt-1 block text-xs text-slate-500">Choose between 5 and 600 minutes per day.</span>
          </label>

          <label className="block">
            <span className="mb-2 block text-sm font-medium text-slate-300">Preferred programming language</span>
            <select
              value={language}
              onChange={(event) => setLanguage(event.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-[#0b1120] px-4 py-3 text-sm text-slate-200 outline-none focus:border-violet-500"
            >
              {!LANGUAGES.includes(language) && <option value={language}>{language}</option>}
              {LANGUAGES.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
            <span className="mt-1 block text-xs text-slate-500">Used as your preferred language setting across APR.</span>
          </label>
        </div>
      )}

      {error && <p role="alert" className="mt-4 rounded-xl border border-red-500/20 bg-red-500/5 px-4 py-3 text-sm text-red-300">{error}</p>}
      {success && <p role="status" className="mt-4 flex items-center gap-2 rounded-xl border border-emerald-500/20 bg-emerald-500/5 px-4 py-3 text-sm text-emerald-300"><CheckCircle2 size={16} />{success}</p>}

      <button
        onClick={() => void savePreferences()}
        disabled={loading || saving}
        className="mt-5 flex items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
      >
        <Save size={16} /> {saving ? 'Saving...' : 'Save preferences'}
      </button>
    </section>
  )
}
