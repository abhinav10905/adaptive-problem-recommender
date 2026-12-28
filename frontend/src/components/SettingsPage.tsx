import { useEffect, useState } from 'react'
import type React from 'react'
import {
  Settings,
  Plus,
  X,
  CheckCircle2,
  ExternalLink,
  RefreshCw,
  Link2,
  Unplug,
  UserRound
} from 'lucide-react'
import api from '../lib/api'
import { normalizePlatformAccounts, getErrorMessage, formatDate } from '../lib/dashboardUtils'
import type { PlatformAccount } from '../types'

export function SettingsPage() {
  const [accounts, setAccounts] = useState<PlatformAccount[]>([])
  const [loading, setLoading] = useState(true)
  const [connecting, setConnecting] = useState(false)
  const [syncingAccountId, setSyncingAccountId] = useState<string | null>(null)
  const [disconnectingAccountId, setDisconnectingAccountId] = useState<string | null>(null)
  const [verificationBusyId, setVerificationBusyId] = useState<string | null>(null)
  const [challengeByAccount, setChallengeByAccount] = useState<Record<string, { token: string; instructions: string; expires_at: string }>>({})

  const [platform, setPlatform] = useState('leetcode')
  const [username, setUsername] = useState('')

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function loadAccounts() {
    try {
      setLoading(true)
      setError('')

      const response = await api.get<unknown>(
        '/users/me/platform-accounts',
      )

      setAccounts(normalizePlatformAccounts(response.data))
    } catch (requestError) {
      console.error('Failed to load platform accounts:', requestError)
      setError(
        getErrorMessage(
          requestError,
          'Unable to load connected platforms. Please try again.',
        ),
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadAccounts()
  }, [])

  function getProfileUrl(selectedPlatform: string, selectedUsername: string) {
    const cleanUsername = selectedUsername.trim()

    if (selectedPlatform === 'leetcode') {
      return `https://leetcode.com/u/${encodeURIComponent(cleanUsername)}/`
    }

    if (selectedPlatform === 'codeforces') {
      return `https://codeforces.com/profile/${encodeURIComponent(cleanUsername)}`
    }

    if (selectedPlatform === 'codechef') {
      return `https://www.codechef.com/users/${encodeURIComponent(cleanUsername)}`
    }

    return `https://www.hackerrank.com/profile/${encodeURIComponent(cleanUsername)}`
  }

  async function handleConnect(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const cleanUsername = username.trim()

    if (!cleanUsername) {
      setError('Please enter your platform username.')
      return
    }

    const alreadyConnected = accounts.some(
      (account) =>
        account.platform.toLowerCase() === platform.toLowerCase() &&
        account.platform_username.toLowerCase() === cleanUsername.toLowerCase(),
    )

    if (alreadyConnected) {
      setError('This platform account is already connected.')
      return
    }

    const existingPlatform = accounts.find(
      (account) =>
        account.platform.toLowerCase() === platform.toLowerCase() &&
        account.is_active,
    )

    if (existingPlatform) {
      setError(
        `You already have an active ${platform} account connected. Disconnect it before connecting another account.`,
      )
      return
    }

    try {
      setConnecting(true)
      setError('')
      setSuccess('')

      await api.post('/users/me/platform-accounts', {
        platform,
        platform_username: cleanUsername,
        profile_url: getProfileUrl(platform, cleanUsername),
      })

      setUsername('')
      setSuccess(`${platform} account connected successfully.`)

      await loadAccounts()
    } catch (requestError) {
      console.error('Failed to connect platform:', requestError)
      setError(
        getErrorMessage(
          requestError,
          'Unable to connect this platform account.',
        ),
      )
    } finally {
      setConnecting(false)
    }
  }

  async function handleSync(account: PlatformAccount) {
    if (!['leetcode', 'codeforces'].includes(account.platform.toLowerCase())) {
      setError('Synchronization is not currently available for this platform.')
      return
    }

    try {
      setSyncingAccountId(account.id)
      setError('')
      setSuccess('')

      const response = await api.post(
        `/integrations/${account.platform.toLowerCase()}/${account.id}/sync`,
      )

      const message =
        typeof response.data?.message === 'string'
          ? response.data.message
          : `${account.platform} synchronization completed.`

      setSuccess(message)

      await loadAccounts()
    } catch (requestError) {
      console.error('Failed to sync platform account:', requestError)
      setError(
        getErrorMessage(
          requestError,
          `Unable to synchronize your ${account.platform} account.`,
        ),
      )
    } finally {
      setSyncingAccountId(null)
    }
  }

  async function handleGenerateChallenge(account: PlatformAccount) {
    try {
      setVerificationBusyId(account.id)
      setError('')
      setSuccess('')
      const response = await api.post(
        `/users/me/platform-accounts/${account.id}/verification-challenge`,
      )
      setChallengeByAccount((current) => ({
        ...current,
        [account.id]: response.data,
      }))
      setSuccess('Verification challenge generated. Add the token to your public profile field, then verify ownership.')
    } catch (requestError) {
      setError(getErrorMessage(requestError, 'Unable to generate a verification challenge.'))
    } finally {
      setVerificationBusyId(null)
    }
  }

  async function handleVerifyOwnership(account: PlatformAccount) {
    try {
      setVerificationBusyId(account.id)
      setError('')
      setSuccess('')
      const response = await api.post(
        `/users/me/platform-accounts/${account.id}/verify`,
      )
      setSuccess(
        typeof response.data?.message === 'string'
          ? response.data.message
          : 'Platform ownership verified successfully.',
      )
      setChallengeByAccount((current) => {
        const next = { ...current }
        delete next[account.id]
        return next
      })
      await loadAccounts()
    } catch (requestError) {
      setError(getErrorMessage(requestError, 'Unable to verify platform ownership.'))
    } finally {
      setVerificationBusyId(null)
    }
  }

  async function handleDisconnect(account: PlatformAccount) {
    const confirmed = window.confirm(
      `Are you sure you want to disconnect ${account.platform_username} from ${account.platform}?`,
    )

    if (!confirmed) return

    try {
      setDisconnectingAccountId(account.id)
      setError('')
      setSuccess('')

      await api.delete(
        `/users/me/platform-accounts/${account.id}`,
      )

      setSuccess(`${account.platform} account disconnected successfully.`)

      await loadAccounts()
    } catch (requestError) {
      console.error('Failed to disconnect platform:', requestError)
      setError(
        getErrorMessage(
          requestError,
          'Unable to disconnect this platform account.',
        ),
      )
    } finally {
      setDisconnectingAccountId(null)
    }
  }

  const platformDetails: Record<
    string,
    { name: string; description: string; color: string; initials: string }
  > = {
    leetcode: {
      name: 'LeetCode',
      description: 'Connect your LeetCode profile to import your coding statistics.',
      color: 'bg-amber-500/10 text-amber-400',
      initials: 'LC',
    },
    codeforces: {
      name: 'Codeforces',
      description: 'Connect your Codeforces profile to associate your account.',
      color: 'bg-blue-500/10 text-blue-400',
      initials: 'CF',
    },
    codechef: {
      name: 'CodeChef',
      description: 'Connect your CodeChef profile.',
      color: 'bg-orange-500/10 text-orange-400',
      initials: 'CC',
    },
    hackerrank: {
      name: 'HackerRank',
      description: 'Connect your HackerRank profile.',
      color: 'bg-emerald-500/10 text-emerald-400',
      initials: 'HR',
    },
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-violet-500/20 bg-gradient-to-br from-violet-600/15 to-[#111c2e] p-6">
        <div className="flex items-start gap-4">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-violet-500/15 text-violet-300">
            <Settings size={23} />
          </div>

          <div>
            <p className="text-sm font-medium text-violet-300">
              Account preferences
            </p>
            <h2 className="mt-1 text-2xl font-bold">Settings</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
              Manage your coding platform accounts and synchronize your
              problem-solving statistics with Adaptive Problem Recommender.
            </p>
          </div>
        </div>
      </section>

      {error && (
        <div className="flex items-start justify-between gap-3 rounded-xl border border-red-500/20 bg-red-500/5 px-4 py-3 text-sm text-red-300">
          <p>{error}</p>
          <button
            onClick={() => setError('')}
            className="text-red-300 hover:text-white"
            aria-label="Dismiss error"
          >
            <X size={17} />
          </button>
        </div>
      )}

      {success && (
        <div className="flex items-start justify-between gap-3 rounded-xl border border-emerald-500/20 bg-emerald-500/5 px-4 py-3 text-sm text-emerald-300">
          <p>{success}</p>
          <button
            onClick={() => setSuccess('')}
            className="text-emerald-300 hover:text-white"
            aria-label="Dismiss success message"
          >
            <X size={17} />
          </button>
        </div>
      )}

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-6">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h3 className="text-lg font-semibold">Connected Platforms</h3>
            <p className="mt-1 text-sm text-slate-400">
              Manage the coding accounts associated with your profile.
            </p>
          </div>

          <button
            onClick={() => void loadAccounts()}
            disabled={loading}
            className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={loading ? 'animate-spin' : ''}
            />
            Refresh accounts
          </button>
        </div>

        {loading ? (
          <div className="py-12 text-center">
            <RefreshCw
              size={27}
              className="mx-auto animate-spin text-violet-400"
            />
            <p className="mt-3 text-sm text-slate-400">
              Loading connected accounts...
            </p>
          </div>
        ) : accounts.length === 0 ? (
          <div className="mt-6 rounded-xl border border-dashed border-slate-700 bg-slate-900/30 px-5 py-10 text-center">
            <Unplug size={30} className="mx-auto text-slate-500" />
            <h4 className="mt-3 font-semibold">No platforms connected</h4>
            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-400">
              Connect your LeetCode or Codeforces account to associate your
              coding profile with your workspace.
            </p>
          </div>
        ) : (
          <div className="mt-6 space-y-3">
            {accounts.map((account) => {
              const details =
                platformDetails[account.platform.toLowerCase()] || {
                  name: account.platform,
                  description: 'Connected coding platform.',
                  color: 'bg-violet-500/10 text-violet-300',
                  initials: account.platform.slice(0, 2).toUpperCase(),
                }

              const isSyncing = syncingAccountId === account.id
              const isDisconnecting =
                disconnectingAccountId === account.id

              return (
                <article
                  key={account.id}
                  className="rounded-xl border border-slate-800 bg-slate-900/40 p-4 sm:p-5"
                >
                  <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
                    <div className="flex min-w-0 items-start gap-4">
                      <div
                        className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl text-sm font-bold ${details.color}`}
                      >
                        {details.initials}
                      </div>

                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <h4 className="font-semibold">{details.name}</h4>

                          {account.is_active ? (
                            <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs font-medium text-emerald-400">
                              Active
                            </span>
                          ) : (
                            <span className="rounded-full bg-slate-700 px-2.5 py-1 text-xs text-slate-400">
                              Inactive
                            </span>
                          )}

                          {account.is_verified && (
                            <span className="flex items-center gap-1 rounded-full bg-cyan-500/10 px-2.5 py-1 text-xs text-cyan-400">
                              <CheckCircle2 size={12} />
                              Verified
                            </span>
                          )}
                        </div>

                        <p className="mt-1 flex items-center gap-2 text-sm text-slate-300">
                          <UserRound size={14} className="text-slate-500" />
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
                            View profile
                            <ExternalLink size={12} />
                          </a>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      {['leetcode', 'codeforces'].includes(account.platform.toLowerCase()) && !account.is_verified && (
                        <button
                          onClick={() => void handleGenerateChallenge(account)}
                          disabled={verificationBusyId === account.id || isSyncing || isDisconnecting || !account.is_active}
                          className="rounded-lg border border-cyan-500/30 px-3 py-2.5 text-xs font-semibold text-cyan-300 hover:bg-cyan-500/10 disabled:opacity-50"
                        >
                          {verificationBusyId === account.id ? 'Working...' : 'Generate verification token'}
                        </button>
                      )}

                      {challengeByAccount[account.id] && (
                        <div className="basis-full rounded-lg border border-cyan-500/20 bg-cyan-500/5 p-3 text-xs text-slate-300">
                          <p>{challengeByAccount[account.id].instructions}</p>
                          <code className="mt-2 block break-all rounded bg-slate-950 p-2 text-cyan-300">{challengeByAccount[account.id].token}</code>
                          <p className="mt-1 text-slate-500">Expires: {formatDate(challengeByAccount[account.id].expires_at)}</p>
                          <button
                            onClick={() => void navigator.clipboard.writeText(challengeByAccount[account.id].token)}
                            className="mt-2 rounded border border-slate-700 px-2 py-1 hover:bg-slate-800"
                          >Copy token</button>
                          <button
                            onClick={() => void handleVerifyOwnership(account)}
                            disabled={verificationBusyId === account.id}
                            className="ml-2 rounded bg-cyan-600 px-2 py-1 font-semibold text-white hover:bg-cyan-500 disabled:opacity-50"
                          >Verify ownership</button>
                        </div>
                      )}

                      {account.is_verified && ['leetcode', 'codeforces'].includes(account.platform.toLowerCase()) && (
                        <button
                          onClick={() => void handleSync(account)}
                          disabled={
                            isSyncing ||
                            isDisconnecting ||
                            !account.is_active
                          }
                          className="flex items-center justify-center gap-2 rounded-lg bg-violet-600 px-3 py-2.5 text-xs font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          <RefreshCw
                            size={14}
                            className={isSyncing ? 'animate-spin' : ''}
                          />
                          {isSyncing ? 'Syncing...' : 'Sync now'}
                        </button>
                      )}

                      <button
                        onClick={() => void handleDisconnect(account)}
                        disabled={isDisconnecting || isSyncing}
                        className="flex items-center justify-center gap-2 rounded-lg border border-red-500/20 px-3 py-2.5 text-xs font-semibold text-red-300 transition hover:bg-red-500/10 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        <Unplug size={14} />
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

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-6">
        <div className="mb-5">
          <h3 className="text-lg font-semibold">Connect a Platform</h3>
          <p className="mt-1 text-sm text-slate-400">
            Add a coding platform account using your public username.
          </p>
        </div>

        <form onSubmit={handleConnect} className="space-y-5">
          <div>
            <label
              htmlFor="platform"
              className="mb-2 block text-sm font-medium text-slate-300"
            >
              Coding Platform
            </label>

            <select
              id="platform"
              value={platform}
              onChange={(event) => setPlatform(event.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-[#0b1120] px-4 py-3 text-sm text-slate-200 outline-none transition focus:border-violet-500"
            >
              <option value="leetcode">LeetCode</option>
              <option value="codeforces">Codeforces</option>
              <option value="codechef">CodeChef</option>
              <option value="hackerrank">HackerRank</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="platformUsername"
              className="mb-2 block text-sm font-medium text-slate-300"
            >
              Platform Username
            </label>

            <input
              id="platformUsername"
              type="text"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              maxLength={100}
              placeholder={
                platform === 'leetcode'
                  ? 'e.g. abhinav10905'
                  : platform === 'codeforces'
                    ? 'e.g. tourist'
                    : 'Enter your username'
              }
              className="w-full rounded-xl border border-slate-700 bg-[#0b1120] px-4 py-3 text-sm text-slate-200 outline-none transition placeholder:text-slate-600 focus:border-violet-500"
            />
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
            <div className="flex items-start gap-3">
              <Link2 size={18} className="mt-0.5 shrink-0 text-violet-400" />
              <div>
                <p className="text-sm font-medium text-slate-300">
                  Profile URL
                </p>
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  Your profile URL will be generated automatically from the
                  selected platform and username.
                </p>
              </div>
            </div>
          </div>

          <button
            type="submit"
            disabled={connecting || !username.trim()}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
          >
            {connecting ? (
              <>
                <RefreshCw size={16} className="animate-spin" />
                Connecting...
              </>
            ) : (
              <>
                <Plus size={17} />
                Connect Account
              </>
            )}
          </button>
        </form>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
        <h3 className="font-semibold">About platform synchronization</h3>
        <p className="mt-2 text-sm leading-6 text-slate-400">
          Connecting an account associates its platform username with your
          Adaptive Problem Recommender profile. LeetCode synchronization is
          currently available through the backend integration. Other
          platforms can be connected, but their synchronization actions will
          appear once their backend integrations are available.
        </p>
      </section>
    </div>
  )
}

/* -------------------------------------------------------------------------- */
/*                              LEARNING PATH                                 */
/* -------------------------------------------------------------------------- */
