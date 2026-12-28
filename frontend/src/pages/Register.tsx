import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Code2, Loader2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { GoogleSignInButton } from '../components/GoogleSignInButton'
import { registerUser } from '../lib/auth'

export default function Register() {
  const navigate = useNavigate()
  const { googleLogin } = useAuth()

  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setSubmitting(true)

    try {
      await registerUser({ username, email, password })
      navigate('/login', { replace: true })
    } catch {
      setError(
        'Registration failed. This email or username may already be in use.',
      )
    } finally {
      setSubmitting(false)
    }
  }

  async function handleGoogleCredential(credential: string) {
    setError('')
    setSubmitting(true)

    try {
      await googleLogin(credential)
      navigate('/', { replace: true })
    } catch (requestError) {
      const message =
        requestError instanceof Error
          ? requestError.message
          : 'Google sign-in failed. Please try again.'
      setError(message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#0b1120] px-4 py-10">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mb-4 inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-500/15 text-indigo-400">
            <Code2 size={30} />
          </div>
          <h1 className="text-2xl font-bold text-white">
            Adaptive Problem Recommender
          </h1>
          <p className="mt-2 text-slate-400">
            Build better coding habits with personalized recommendations.
          </p>
        </div>

        <div className="space-y-5 rounded-2xl border border-slate-800 bg-[#111a2e] p-8">
          <div>
            <h2 className="text-xl font-semibold text-white">Create account</h2>
            <p className="mt-1 text-sm text-slate-400">
              Start with Google or create an account using email and password.
            </p>
          </div>

          {error && (
            <div
              className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-400"
              role="alert"
            >
              {error}
            </div>
          )}

          <GoogleSignInButton onCredential={handleGoogleCredential} />

          <div className="flex items-center gap-3">
            <div className="h-px flex-1 bg-slate-800" />
            <span className="text-xs text-slate-500">OR USE EMAIL</span>
            <div className="h-px flex-1 bg-slate-800" />
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label
                htmlFor="register-username"
                className="mb-2 block text-sm text-slate-300"
              >
                Username
              </label>
              <input
                id="register-username"
                type="text"
                required
                minLength={3}
                maxLength={50}
                autoComplete="username"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                placeholder="Choose a username"
                className="w-full rounded-lg border border-slate-700 bg-[#0b1120] px-4 py-3 text-white outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label
                htmlFor="register-email"
                className="mb-2 block text-sm text-slate-300"
              >
                Email address
              </label>
              <input
                id="register-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-lg border border-slate-700 bg-[#0b1120] px-4 py-3 text-white outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label
                htmlFor="register-password"
                className="mb-2 block text-sm text-slate-300"
              >
                Password
              </label>
              <input
                id="register-password"
                type="password"
                required
                minLength={8}
                maxLength={128}
                autoComplete="new-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="At least 8 characters"
                className="w-full rounded-lg border border-slate-700 bg-[#0b1120] px-4 py-3 text-white outline-none focus:border-indigo-500"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 py-3 font-medium text-white transition-colors hover:bg-indigo-500 disabled:opacity-60"
            >
              {submitting && <Loader2 size={18} className="animate-spin" />}
              {submitting ? 'Creating account...' : 'Create account with email'}
            </button>
          </form>

          <p className="text-center text-sm text-slate-400">
            Already have an account?{' '}
            <Link
              to="/login"
              className="text-indigo-400 hover:text-indigo-300"
            >
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
