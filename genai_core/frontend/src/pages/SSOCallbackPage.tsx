import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { exchangeSSOCode } from '../services/api'

function SSOCallbackPage() {
  const navigate = useNavigate()
  const started = useRef(false)
  const [errorMessage, setErrorMessage] = useState('')

  useEffect(() => {
    // Prevent duplicate processing during React StrictMode.
    if (started.current) {
      return
    }

    started.current = true

    async function completeSSOCallback() {
      const params = new URLSearchParams(window.location.search)

      const code = params.get('code')
      const linked = params.get('linked') === 'true'
      const providerError = params.get('error')

      // Remove callback parameters from the address bar.
      window.history.replaceState(
        {},
        document.title,
        window.location.pathname
      )

      if (providerError) {
        setErrorMessage(
          'SSO authentication was cancelled or unsuccessful.'
        )
        return
      }

      // Identity linking does not require an exchange code.
      // Preserve the user's existing GenAI Core access token.
      if (linked) {
        navigate('/settings', {
          replace: true,
          state: {
            ssoLinkSuccess: true,
          },
        })
        return
      }

      // Normal SSO login requires an exchange code.
      if (!code) {
        setErrorMessage(
          'The SSO callback did not contain an exchange code.'
        )
        return
      }

      try {
        const result = await exchangeSSOCode(code)

        if (result.mfa_required) {
          if (!result.challenge_token) {
            throw new Error(
              'The SSO response did not contain an MFA challenge.'
            )
          }

          sessionStorage.removeItem('access_token')

          navigate('/', {
            replace: true,
            state: {
              ssoChallengeToken: result.challenge_token,
            },
          })

          return
        }

        if (!result.access_token) {
          throw new Error(
            'The SSO response did not contain an access token.'
          )
        }

        // This is the GenAI Core JWT, not a Keycloak token.
        sessionStorage.setItem(
          'access_token',
          result.access_token
        )

        navigate('/chat', { replace: true })
      } catch (error) {
        setErrorMessage(
          error instanceof Error
            ? error.message
            : 'SSO authentication failed. Please try again.'
        )
      }
    }

    void completeSSOCallback()
  }, [navigate])

  return (
    <div className="login-container">
      <div className="login-box">
        <h1>GenAI Assistant</h1>

        {errorMessage ? (
          <>
            <div className="error-message" role="alert">
              {errorMessage}
            </div>

            <button
              type="button"
              className="login-button"
              onClick={() => navigate('/', { replace: true })}
            >
              Return to Login
            </button>
          </>
        ) : (
          <p role="status">
            Completing SSO authentication...
          </p>
        )}
      </div>
    </div>
  )
}

export default SSOCallbackPage