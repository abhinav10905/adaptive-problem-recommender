
import { useEffect, useState, type FormEvent } from 'react'
import {
  CheckCircle2,
  CircleAlert,
  ExternalLink,
  Link2,
  LoaderCircle,
  Plus,
  RefreshCw,
  Trash2,
  Unplug,
} from 'lucide-react'

import api from '../lib/api'

interface PlatformAccount {
  id: string
  platform: string
  platform_username: string
  external_user_id: string | null
  profile_url: string | null
  is_verified: boolean
  is_active: boolean
  last_synced_at: string | null
  created_at: string
}

interface LeetCodeSyncResponse {
  message: string
  statistics: Record<string, unknown>
}

type Platform = 'leetcode' | 'codeforces'

function getErrorMessage(error: unknown): string {
  if (
    typeof error === 'object' &&
    error !== null &&
    'response' in error
  ) {
    const response = (
      error as {
        response?: {
          data?: {
            detail?: unknown
            message?: unknown
          }
        }
      }
    ).response

    const detail = response?.data?.detail
    const message = response?.data?.message

    if (typeof detail === 'string') return detail
    if (typeof message === 'string') return message

    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          if (
            typeof item === 'object' &&
            item !== null &&
            'msg' in item
          ) {
            return String(item.msg)
          }

          return String(item)
        })
        .join(', ')
    }
  }

  if (error instanceof Error) return error.message

  return 'Something went wrong. Please try again.'
}

function getProfileUrl(platform: Platform, username: string): string {
  const cleanUsername = username.trim()

  if (platform === 'leetcode') {
    return `https://leetcode.com/u/${cleanUsername}/`
  }

  return `https://codeforces.com/profile/${cleanUsername}`
}

function formatDate(value: string | null): string {
  if (!value) return 'Never'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Not available'

  return date.toLocaleString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

export default function Settings() {
  const [accounts, setAccounts] = useState<PlatformAccount[]>([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [syncingAccountId, setSyncingAccountId] = useState<string | null>(null)
  const [disconnectingAccountId, setDisconnectingAccountId] = useState<string | null>(null)

  const [platform, setPlatform] = useState<Platform>('leetcode')
  const [username, setUsername] = useState('')

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function loadAccounts() {
    try {
      setLoading(true)
      setError('')

      const response = await api.get<PlatformAccount[]>(
        '/users/me/platform-accounts',
      )

      setAccounts(Array.isArray(response.data) ? response.data : [])
    } catch (requestError) {
      console.error('Failed to load platform accounts:', requestError)
      setError(getErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadAccounts()
  }, [])

  async function handleConnect(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const cleanUsername = username.trim()

    if (!cleanUsername) {
      setError('Please enter your platform username.')
      return
    }

    try {
      setSubmitting(true)
      setError('')
      setSuccess('')

      await api.post('/users/me/platform-accounts', {
        platform,
        platform_username: cleanUsername,
        profile_url: getProfileUrl(platform, cleanUsername),
      })

      setUsername('')
      setSuccess(
        `${platform === 'leetcode' ? 'LeetCode' : 'Codeforces'} account connected successfully.`,
      )

      await loadAccounts()
    } catch (requestError) {
      console.error('Failed to connect platform account:', requestError)
      setError(getErrorMessage(requestError))
    } finally {
      setSubmitting(false)
    }
  }

  async function handleSync(account: PlatformAccount) {
    if (account.platform.toLowerCase() !== 'leetcode') {
      setError('Synchronization is currently available only for LeetCode.')
      return
    }

    try {
      setSyncingAccountId(account.id)
      setError('')
      setSuccess('')

      const response = await api.post<LeetCodeSyncResponse>(
        `/integrations/leetcode/${account.id}/sync`,
      )

      setSuccess(
        response.data?.message || 'LeetCode statistics synchronized successfully.',
      )

      await loadAccounts()
    } catch (requestError) {
      console.error('Failed to sync LeetCode account:', requestError)
      setError(getErrorMessage(requestError))
    } finally {
      setSyncingAccountId(null)
    }
  }

  async function handleDisconnect(account: PlatformAccount) {
    const confirmed = window.confirm(
      `Disconnect ${account.platform_username} from ${
        account.platform === 'leetcode' ? 'LeetCode' : account.platform
      }?`,
    )

    if (!confirmed) return

    try {
      setDisconnectingAccountId(account.id)
      setError('')
      setSuccess('')

      await api.delete(`/users/me/platform-accounts/${account.id}`)

      setSuccess(
        `${account.platform === 'leetcode' ? 'LeetCode' : account.platform} account disconnected.`,
      )

      await loadAccounts()
    } catch (requestError) {
      console.error('Failed to disconnect platform account:', requestError)
      setError(getErrorMessage(requestError))
    } finally {
      setDisconnectingAccountId(null)
    }
  }

  const leetcodeCount = accounts.filter(
    (account) => account.platform.toLowerCase() === 'leetcode',
  ).length

  const codeforcesCount = accounts.filter(
    (account) => account.platform.toLowerCase() === 'codeforces',
  ).length

  return (
    <div className="space-y-6">
      <section>
        <h3 className="text-xl font-bold">Account Settings</h3>
        <p className="mt-2 text-sm text-slate-400">
          Manage your coding-platform connections and synchronization.
        </p>
      </section>

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/5 p-4 text-sm text-red-300">
          <CircleAlert size={18} className="mt-0.5 shrink-0" />
          <p>{error}</p>
        </div>
      )}

      {success && (
        <div className="flex items-start gap-3 rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4 text-sm text-emerald-300">
          <CheckCircle2 size={18} className="mt-0.5 shrink-0" />
          <p>{success}</p>
        </div>
      )}

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-6">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-violet-500/10 text-violet-300">
            <Plus size={22} />
          </div>
          <div>
            <h4 className="font-semibold">Connect a Platform</h4>
            <p className="mt-1 text-xs text-slate-400">
              Add your coding-platform username.
            </p>
          </div>
        </div>

        <form onSubmit={handleConnect} className="mt-6 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="platform"
                className="mb-2 block text-sm font-medium text-slate-300"
              >
                Platform
              </label>
              <select
                id="platform"
                value={platform}
                onChange={(event) =>
                  setPlatform(event.target.value as Platform)
                }
                className="w-full rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm text-slate-200 outline-none transition focus:border-violet-500"
              >
                <option value="leetcode">LeetCode</option>
                <option value="codeforces">Codeforces</option>
              </select>
            </div>

            <div>
              <label
                htmlFor="platformUsername"
                className="mb-2 block text-sm font-medium text-slate-300"
              >
                Username
              </label>
              <input
                id="platformUsername"
                type="text"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                placeholder={
                  platform === 'leetcode'
                    ? 'Your LeetCode username'
                    : 'Your Codeforces handle'
                }
                maxLength={100}
                required
                className="w-full rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm text-slate-200 outline-none transition placeholder:text-slate-600 focus:border-violet-500"
              />
            </div>
          </div>

          <p className="text-xs text-slate-500">
            Profile URL will be generated automatically from your username.
          </p>

          <button
            type="submit"
            disabled={submitting}
            className="flex items-center justify-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? (
              <LoaderCircle size={17} className="animate-spin" />
            ) : (
              <Link2 size={17} />
            )}
            {submitting ? 'Connecting...' : 'Connect Account'}
          </button>
        </form>
      </section>

      <section className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
          <p className="text-sm text-slate-400">LeetCode Accounts</p>
          <p className="mt-2 text-3xl font-bold text-violet-400">
            {leetcodeCount}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
          <p className="text-sm text-slate-400">Codeforces Accounts</p>
          <p className="mt-2 text-3xl font-bold text-cyan-400">
            {codeforcesCount}
          </p>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-6">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h4 className="font-semibold">Connected Platforms</h4>
            <p className="mt-1 text-xs text-slate-400">
              Accounts associated with your profile.
            </p>
          </div>

          <button
            onClick={() => void loadAccounts()}
            disabled={loading}
            className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
          >
            <RefreshCw
              size={15}
              className={loading ? 'animate-spin' : ''}
            />
            Refresh
          </button>
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-3 py-12 text-sm text-slate-400">
            <LoaderCircle size={19} className="animate-spin text-violet-400" />
            Loading connected accounts...
          </div>
        ) : accounts.length === 0 ? (
          <div className="py-12 text-center">
            <Unplug size={30} className="mx-auto text-slate-500" />
            <p className="mt-3 font-semibold">No connected platforms</p>
            <p className="mt-1 text-sm text-slate-400">
              Connect your LeetCode or Codeforces account to get started.
            </p>
          </div>
        ) : (
          <div className="mt-5 space-y-3">
            {accounts.map((account) => {
              const isLeetCode =
                account.platform.toLowerCase() === 'leetcode'

              const isSyncing = syncingAccountId === account.id
              const isDisconnecting =
                disconnectingAccountId === account.id

              return (
                <article
                  key={account.id}
                  className="rounded-xl border border-slate-800 bg-slate-900/50 p-4"
                >
                  <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
                    <div className="flex min-w-0 items-start gap-3">
                      <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-slate-800 text-lg font-bold text-violet-300">
                        {isLeetCode ? 'L' : account.platform.charAt(0).toUpperCase()}
                      </div>

                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <h5 className="font-semibold">
                            {account.platform === 'leetcode'
                              ? 'LeetCode'
                              : account.platform.charAt(0).toUpperCase() +
                                account.platform.slice(1)}
                          </h5>

                          {account.is_active ? (
                            <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs text-emerald-400">
                              Active
                            </span>
                          ) : (
                            <span className="rounded-full bg-slate-700 px-2.5 py-1 text-xs text-slate-400">
                              Inactive
                            </span>
                          )}

                          {account.is_verified && (
                            <span className="rounded-full bg-cyan-500/10 px-2.5 py-1 text-xs text-cyan-400">
                              Verified
                            </span>
                          )}
                        </div>

                        <p className="mt-1 truncate text-sm text-slate-300">
                          {account.platform_username}
                        </p>

                        <p className="mt-1 text-xs text-slate-500">
                          Last synced: {formatDate(account.last_synced_at)}
                        </p>

                        {account.profile_url && (
                          <a
                            href={account.profile_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-2 inline-flex items-center gap-1 text-xs text-violet-400 hover:text-violet-300"
                          >
                            View profile <ExternalLink size={12} />
                          </a>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      {isLeetCode && account.is_active && (
                        <button
                          onClick={() => void handleSync(account)}
                          disabled={isSyncing || isDisconnecting}
                          className="flex items-center gap-2 rounded-lg bg-violet-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-violet-500 disabled:opacity-50"
                        >
                          <RefreshCw
                            size={14}
                            className={isSyncing ? 'animate-spin' : ''}
                          />
                          {isSyncing ? 'Syncing...' : 'Sync Now'}
                        </button>
                      )}

                      <button
                        onClick={() => void handleDisconnect(account)}
                        disabled={isDisconnecting || isSyncing}
                        className="flex items-center gap-2 rounded-lg border border-red-500/20 px-3 py-2 text-xs font-semibold text-red-300 transition hover:bg-red-500/10 disabled:opacity-50"
                      >
                        {isDisconnecting ? (
                          <LoaderCircle size={14} className="animate-spin" />
                        ) : (
                          <Trash2 size={14} />
                        )}
                        {isDisconnecting ? 'Disconnecting...' : 'Disconnect'}
                      </button>
                    </div>
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
        <div className="flex items-start gap-3">
          <CircleAlert size={18} className="mt-0.5 shrink-0 text-amber-400" />
          <div>
            <h4 className="text-sm font-semibold">Synchronization information</h4>
            <p className="mt-1 text-xs leading-6 text-slate-400">
              LeetCode statistics can be synchronized from this page. Codeforces
              account connection is supported, but its synchronization action
              will be added after its backend endpoint is confirmed.
            </p>
          </div>
        </div>
      </section>
    </div>
  )
}
