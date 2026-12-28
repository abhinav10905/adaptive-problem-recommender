import { useEffect, useRef, useState } from 'react'

type GoogleCredentialResponse = {
  credential?: string
}

type GoogleIdentityApi = {
  initialize: (options: {
    client_id: string
    callback: (response: GoogleCredentialResponse) => void
    auto_select?: boolean
    cancel_on_tap_outside?: boolean
  }) => void
  renderButton: (
    parent: HTMLElement,
    options: {
      theme: 'outline'
      size: 'large'
      text: 'continue_with'
      shape: 'rectangular'
      width: number
    },
  ) => void
}

declare global {
  interface Window {
    google?: {
      accounts: {
        id: GoogleIdentityApi
      }
    }
  }
}

interface GoogleSignInButtonProps {
  onCredential: (credential: string) => void | Promise<void>
}

export function GoogleSignInButton({
  onCredential,
}: GoogleSignInButtonProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const callbackRef = useRef(onCredential)
  const [status, setStatus] = useState('')

  useEffect(() => {
    callbackRef.current = onCredential
  }, [onCredential])

  useEffect(() => {
    const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID as
      | string
      | undefined

    if (!clientId) {
      setStatus('Google sign-in will be available after setup is completed.')
      return
    }

    // Capture a definitely defined value for the asynchronous callback below.
    const configuredClientId: string = clientId

    let cancelled = false
    let script: HTMLScriptElement | null = null

    function renderGoogleButton() {
      if (
        cancelled ||
        !containerRef.current ||
        !window.google?.accounts?.id
      ) {
        return
      }

      window.google.accounts.id.initialize({
        client_id: configuredClientId,
        callback: (response) => {
          if (response.credential) {
            void callbackRef.current(response.credential)
          } else {
            setStatus('Google did not return an authentication credential.')
          }
        },
        auto_select: false,
        cancel_on_tap_outside: true,
      })

      containerRef.current.replaceChildren()
      window.google.accounts.id.renderButton(containerRef.current, {
        theme: 'outline',
        size: 'large',
        text: 'continue_with',
        shape: 'rectangular',
        width: Math.min(
          Math.max(containerRef.current.clientWidth, 240),
          360,
        ),
      })
      setStatus('')
    }

    if (window.google?.accounts?.id) {
      renderGoogleButton()
      return () => {
        cancelled = true
      }
    }

    script = document.querySelector(
      'script[data-apr-google-identity]',
    ) as HTMLScriptElement | null

    if (!script) {
      script = document.createElement('script')
      script.src = 'https://accounts.google.com/gsi/client'
      script.async = true
      script.defer = true
      script.dataset.aprGoogleIdentity = 'true'
    }

    script.addEventListener('load', renderGoogleButton)
    script.addEventListener('error', () => {
      if (!cancelled) {
        setStatus('Unable to load Google sign-in. Please try again later.')
      }
    })

    if (!script.isConnected) {
      document.head.appendChild(script)
    }

    return () => {
      cancelled = true
      script?.removeEventListener('load', renderGoogleButton)
    }
  }, [])

  return (
    <div className="space-y-2">
      <div
        ref={containerRef}
        className="flex min-h-10 w-full justify-center"
      />
      {status && (
        <p className="text-center text-xs text-slate-500" role="status">
          {status}
        </p>
      )}
    </div>
  )
}
