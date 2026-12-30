import { useCallback, useEffect, useState } from 'react'
import type React from 'react'
import {
  Settings,
  Plus,
  X,
  CheckCircle2,
  ExternalLink,
  RefreshCw,
  Unplug,
  UserRound,
  Copy,
} from 'lucide-react'
import api from '../lib/api'
import {
  normalizePlatformAccounts,
  getErrorMessage,
  formatDate,
} from '../lib/dashboardUtils'
import type { PlatformAccount } from '../types'
import { LearningPreferencesCard } from './LearningPreferencesCard'

const SUPPORTED_PLATFORMS = [
  'leetcode',
  'codeforces',
  'codechef',
  'hackerrank',
] as const

interface VerificationChallenge {
  account_id: string
  platform: string
  platform_username: string
  token: string
  expires_at: string
  instructions: string
}

function getProfileUrl(platform: string, username: string): string {
  const handle = encodeURIComponent(username.trim())

  switch (platform) {
    case 'leetcode':
      return 'https://leetcode.com/u/' + handle + '/'
    case 'codeforces':
      return 'https://codeforces.com/profile/' + handle
    case 'codechef':
      return 'https://www.codechef.com/users/' + handle
    default:
      return 'https://www.hackerrank.com/profile/' + handle
  }
}

export function SettingsPage({ onPreferencesSaved }: { onPreferencesSaved?: () => void }) {
  const [accounts, setAccounts] = useState<PlatformAccount[]>([])
  const [loading, setLoading] = useState(true)
  const [connecting, setConnecting] = useState(false)
  const [syncingAccountId, setSyncingAccountId] = useState<string | null>(null)
  const [disconnectingAccountId, setDisconnectingAccountId] = useState<string | null>(null)

  const [platform, setPlatform] = useState('leetcode')
  const [username, setUsername] = useState('')
  const [profileUrl, setProfileUrl] = useState('')

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [verificationChallenge, setVerificationChallenge] = useState<VerificationChallenge | null>(null)
  const [requestingVerificationAccountId, setRequestingVerificationAccountId] = useState<string | null>(null)
  const [verifyingAccountId, setVerifyingAccountId] = useState<string | null>(null)

  const loadAccounts = useCallback(async () => {
    try {
      setLoading(true)
      setError('')
      const response = await api.get<unknown>('/users/me/platform-accounts')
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
  }, [])

  useEffect(() => {
    void loadAccounts()
  }, [loadAccounts])

  useEffect(() => {
    setProfileUrl(username.trim() ? getProfileUrl(platform, username) : '')
  }, [platform, username])

  async function handleConnect(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const cleanUsername = username.trim()
    const cleanProfileUrl = profileUrl.trim()

    if (!cleanUsername) {
      setError('Please enter your platform username.')
      return
    }

    if (!cleanProfileUrl) {
      setError('Please enter your coding-platform profile URL.')
      return
    }

    const alreadyConnected = accounts.some(
      (account) =>
        account.platform.toLowerCase() === platform &&
        account.platform_username.toLowerCase() === cleanUsername.toLowerCase() &&
        account.is_active,
    )

    if (alreadyConnected) {
      setError('This platform account is already connected.')
      return
    }

    const existingPlatform = accounts.find(
      (account) =>
        account.platform.toLowerCase() === platform && account.is_active,
    )

    if (existingPlatform) {
      setError(
        'You already have an active ' + platform +
        ' account connected. Disconnect it before connecting another account.',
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
        profile_url: cleanProfileUrl,
      })

      setUsername('')
      setProfileUrl('')
      setSuccess(platform + ' profile linked successfully.')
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
    const selectedPlatform = account.platform.toLowerCase()

    if (!['leetcode', 'codeforces', 'codechef', 'hackerrank'].includes(selectedPlatform)) {
      setError('This platform is not supported by the current synchronization service.')
      return
    }

    try {
      setSyncingAccountId(account.id)
      setError('')
      setSuccess('')

      const response = await api.post(
        '/integrations/' + selectedPlatform + '/' + account.id + '/sync',
      )

      const message =
        typeof response.data?.message === 'string'
          ? response.data.message
          : account.platform + ' synchronization completed.'

      setSuccess(message)
      await loadAccounts()
    } catch (requestError) {
      console.error('Failed to sync platform account:', requestError)
      setError(
        getErrorMessage(
          requestError,
          'Unable to synchronize your ' + account.platform + ' account.',
        ),
      )
    } finally {
      setSyncingAccountId(null)
    }
  }

  async function handleDisconnect(account: PlatformAccount) {
    const confirmed = window.confirm(
      'Are you sure you want to disconnect ' +
      account.platform_username + ' from ' + account.platform + '?',
    )

    if (!confirmed) return

    try {
      setDisconnectingAccountId(account.id)
      setError('')
      setSuccess('')

      await api.delete('/users/me/platform-accounts/' + account.id)

      setSuccess(account.platform + ' profile disconnected successfully.')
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

  async function handleRequestVerification(account: PlatformAccount) {
    try {
      setRequestingVerificationAccountId(account.id)
      setError('')
      setSuccess('')
      const response = await api.post<VerificationChallenge>(
        '/users/me/platform-accounts/' + account.id + '/verification-challenge',
      )
      setVerificationChallenge(response.data)
      setSuccess('Verification challenge generated. Add the token to your public profile, then verify it here.')
    } catch (requestError) {
      console.error('Failed to request platform verification:', requestError)
      setError(
        getErrorMessage(
          requestError,
          'Unable to generate a platform ownership challenge.',
        ),
      )
    } finally {
      setRequestingVerificationAccountId(null)
    }
  }

  async function handleCopyVerificationToken() {
    if (!verificationChallenge) return
    try {
      await navigator.clipboard.writeText(verificationChallenge.token)
      setSuccess('Verification token copied.')
    } catch {
      setError('Clipboard access is unavailable. Select and copy the token manually.')
    }
  }

  async function handleVerifyOwnership(account: PlatformAccount) {
    try {
      setVerifyingAccountId(account.id)
      setError('')
      setSuccess('')
      await api.post(
        '/users/me/platform-accounts/' + account.id + '/verify',
      )
      setVerificationChallenge(null)
      setSuccess(account.platform + ' ownership verified successfully.')
      await loadAccounts()
    } catch (requestError) {
      console.error('Failed to verify platform ownership:', requestError)
      setError(
        getErrorMessage(
          requestError,
          'Unable to verify this platform account. Confirm that the token is visible on the public profile.',
        ),
      )
    } finally {
      setVerifyingAccountId(null)
    }
  }

  const platformDetails: Record<
    string,
    { name: string; color: string; initials: string }
  > = {
    leetcode: {
      name: 'LeetCode',
      color: 'bg-amber-500/10 text-amber-400',
      initials: 'LC',
    },
    codeforces: {
      name: 'Codeforces',
      color: 'bg-blue-500/10 text-blue-400',
      initials: 'CF',
    },
    codechef: {
      name: 'CodeChef',
      color: 'bg-orange-500/10 text-orange-400',
      initials: 'CC',
    },
    hackerrank: {
      name: 'HackerRank',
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
              Link public coding profiles and synchronize available statistics.
              Profile linking does not independently prove ownership of a
              third-party coding account.
            </p>
          </div>
        </div>
      </section>

      <LearningPreferencesCard onSaved={onPreferencesSaved} />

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
              Public profiles associated with your APR account.
            </p>
          </div>
          <button
            onClick={() => void loadAccounts()}
            disabled={loading}
            className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
          >
            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
            Refresh accounts
          </button>
        </div>

        {loading ? (
          <div className="py-12 text-center">
            <RefreshCw size={27} className="mx-auto animate-spin text-violet-400" />
            <p className="mt-3 text-sm text-slate-400">
              Loading connected accounts...
            </p>
          </div>
        ) : accounts.length === 0 ? (
          <div className="mt-6 rounded-xl border border-dashed border-slate-700 bg-slate-900/30 px-5 py-10 text-center">
            <Unplug size={30} className="mx-auto text-slate-500" />
            <h4 className="mt-3 font-semibold">No profiles connected</h4>
            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-400">
              Add a public coding profile below to start tracking its available
              statistics.
            </p>
          </div>
        ) : (
          <div className="mt-6 space-y-3">
            {accounts.map((account) => {
              const details = platformDetails[account.platform.toLowerCase()] || {
                name: account.platform,
                color: 'bg-violet-500/10 text-violet-300',
                initials: account.platform.slice(0, 2).toUpperCase(),
              }
              const isSyncing = syncingAccountId === account.id
              const isDisconnecting = disconnectingAccountId === account.id
              const canSync = ['leetcode', 'codeforces', 'codechef', 'hackerrank'].includes(
                account.platform.toLowerCase(),
              )

              return (
                <article
                  key={account.id}
                  className="rounded-xl border border-slate-800 bg-slate-900/40 p-4 sm:p-5"
                >
                  <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
                    <div className="flex min-w-0 items-start gap-4">
                      <div
                        className={
                          'flex h-12 w-12 shrink-0 items-center justify-center rounded-xl text-sm font-bold ' +
                          details.color
                        }
                      >
                        {details.initials}
                      </div>

                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <h4 className="font-semibold">{details.name}</h4>
                          {account.is_active ? (
                            <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs font-medium text-emerald-400">
                              Connected
                            </span>
                          ) : (
                            <span className="rounded-full bg-slate-700 px-2.5 py-1 text-xs text-slate-400">
                              Disconnected
                            </span>
                          )}
                          {account.is_verified ? (
                            <span className="flex items-center gap-1 rounded-full bg-cyan-500/10 px-2.5 py-1 text-xs text-cyan-400">
                              <CheckCircle2 size={12} />
                              Ownership verified
                            </span>
                          ) : (
                            <span className="rounded-full bg-slate-700/70 px-2.5 py-1 text-xs text-slate-400">
                              Public profile linked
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
                      {canSync && account.is_active && (
                        <button
                          onClick={() => void handleSync(account)}
                          disabled={isSyncing || isDisconnecting}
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
                        disabled={isDisconnecting || isSyncing || !account.is_active}
                        className="flex items-center justify-center gap-2 rounded-lg border border-red-500/20 px-3 py-2.5 text-xs font-semibold text-red-300 transition hover:bg-red-500/10 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        <Unplug size={14} />
                        {isDisconnecting ? 'Disconnecting...' : 'Disconnect'}
                      </button>
                    </div>
                  </div>

                  {account.is_active &&
                    !account.is_verified &&
                    ['leetcode', 'codeforces'].includes(account.platform.toLowerCase()) && (
                      <div className="mt-4 rounded-xl border border-cyan-500/15 bg-cyan-500/5 p-4">
                        <p className="text-sm font-medium text-cyan-200">
                          Verify profile ownership
                        </p>
                        <p className="mt-1 text-xs leading-5 text-slate-400">
                          Add a temporary APR token to your public profile. Verified per-problem history can then be considered by your personal AI model.
                        </p>

                        {verificationChallenge?.account_id === account.id ? (
                          <div className="mt-3 space-y-3">
                            <p className="text-xs leading-5 text-slate-300">
                              {verificationChallenge.instructions}
                            </p>
                            <div className="flex flex-wrap items-center gap-2">
                              <code className="min-w-0 flex-1 break-all rounded-lg bg-slate-950 px-3 py-2 text-xs text-cyan-200">
                                {verificationChallenge.token}
                              </code>
                              <button
                                type="button"
                                onClick={() => void handleCopyVerificationToken()}
                                className="flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-200 hover:bg-slate-800"
                              >
                                <Copy size={13} />
                                Copy token
                              </button>
                            </div>
                            <p className="text-xs text-slate-500">
                              Expires: {formatDate(verificationChallenge.expires_at)}
                            </p>
                            <button
                              type="button"
                              onClick={() => void handleVerifyOwnership(account)}
                              disabled={verifyingAccountId === account.id}
                              className="rounded-lg bg-cyan-700 px-3 py-2 text-xs font-semibold text-white hover:bg-cyan-600 disabled:opacity-50"
                            >
                              {verifyingAccountId === account.id ? 'Checking profile...' : 'Verify ownership'}
                            </button>
                            <button
                              type="button"
                              onClick={() => void handleRequestVerification(account)}
                              disabled={requestingVerificationAccountId === account.id}
                              className="ml-2 rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300 hover:bg-slate-800 disabled:opacity-50"
                            >
                              {requestingVerificationAccountId === account.id ? 'Generating...' : 'Generate a new token'}
                            </button>
                          </div>
                        ) : (
                          <button
                            type="button"
                            onClick={() => void handleRequestVerification(account)}
                            disabled={requestingVerificationAccountId === account.id}
                            className="mt-3 rounded-lg border border-cyan-500/30 px-3 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/10 disabled:opacity-50"
                          >
                            {requestingVerificationAccountId === account.id ? 'Generating token...' : 'Generate verification token'}
                          </button>
                        )}
                      </div>
                    )}
                </article>
              )
            })}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-6">
        <div className="mb-5">
          <h3 className="text-lg font-semibold">Connect a Coding Profile</h3>
          <p className="mt-1 text-sm text-slate-400">
            Enter the username and public profile URL you want APR to track.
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
              {SUPPORTED_PLATFORMS.map((item) => (
                <option key={item} value={item}>
                  {item === 'leetcode'
                    ? 'LeetCode'
                    : item === 'codeforces'
                      ? 'Codeforces'
                      : item === 'codechef'
                        ? 'CodeChef'
                        : 'HackerRank'}
                </option>
              ))}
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
              placeholder="Enter your platform username"
              required
              className="w-full rounded-xl border border-slate-700 bg-[#0b1120] px-4 py-3 text-sm text-slate-200 outline-none transition placeholder:text-slate-600 focus:border-violet-500"
            />
          </div>

          <div>
            <label
              htmlFor="platformProfileUrl"
              className="mb-2 block text-sm font-medium text-slate-300"
            >
              Public Profile URL
            </label>
            <input
              id="platformProfileUrl"
              type="url"
              value={profileUrl}
              onChange={(event) => setProfileUrl(event.target.value)}
              maxLength={500}
              required
              placeholder="https://..."
              className="w-full rounded-xl border border-slate-700 bg-[#0b1120] px-4 py-3 text-sm text-slate-200 outline-none transition placeholder:text-slate-600 focus:border-violet-500"
            />
            <p className="mt-1 text-xs text-slate-500">
              We suggest a URL from your username. You can edit it if your
              platform uses a different public profile URL.
            </p>
          </div>

          <button
            type="submit"
            disabled={connecting || !username.trim() || !profileUrl.trim()}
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
                Connect Profile
              </>
            )}
          </button>
        </form>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#111c2e] p-5">
        <h3 className="font-semibold">About profile linking and synchronization</h3>
        <p className="mt-2 text-sm leading-6 text-slate-400">
          Email/password sign-in authenticates your APR account.
          Adding a coding username and URL links a public profile for tracking;
          it does not prove that you own that third-party profile. LeetCode and
          Codeforces public statistics can be synchronized without profile
          editing. CodeChef and HackerRank profiles can be linked, while their
          synchronization remains subject to the availability of supported
          integrations.
        </p>
      </section>
    </div>
  )
}
