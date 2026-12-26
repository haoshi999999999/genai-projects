import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { completePasswordSetup, type SupportedLanguage } from '../services/api'
import { getSavedLanguage } from '../i18n/language'
import { passwordSetupTranslations } from '../i18n/passwordSetupTranslations'
import {
  MAX_PASSWORD_LENGTH,
  MIN_PASSWORD_LENGTH,
} from '../services/passwordPolicy'
import './PasswordSetupPage.css'

function PasswordSetupPage() {
  const [token] = useState(
    () => new URLSearchParams(window.location.search).get('token') ?? ''
  )

  const [isReset] = useState(
    () => new URLSearchParams(window.location.search).get('mode') === 'reset'
  )

  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [success, setSuccess] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const language = getSavedLanguage() as SupportedLanguage
  const t = passwordSetupTranslations[language] ?? passwordSetupTranslations.en

  const pageTitle = isReset ? t.resetPageTitle : t.pageTitle
  const pageDescription = isReset ? t.resetPageDescription : t.pageDescription
  const successTitle = isReset ? t.resetSuccessTitle : t.successTitle
  const submitLabel = isReset ? t.resetSubmit : t.submit
  const submittingLabel = isReset ? t.resetSubmitting : t.submitting

  // Keep the token only in component memory, not in the visible URL/history.
  useEffect(() => {
    if (window.location.search.includes('token=')) {
      window.history.replaceState(
        {},
        document.title,
        `${window.location.pathname}${window.location.hash}`
      )
    }
  }, [])

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError(null)

    if (!token) {
      setError(t.missingToken)
      return
    }

    if (!password) {
      setError(t.passwordRequired)
      return
    }

    if (password !== confirmPassword) {
      setError(t.passwordMismatch)
      return
    }

    setSubmitting(true)

    try {
      await completePasswordSetup(token, password)
      setSuccess(true)
      setPassword('')
      setConfirmPassword('')
    } catch (err) {
      setError(err instanceof Error ? err.message : t.setupError)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="password-setup-page">
      <section className="password-setup-card">
        <h1>{success ? successTitle : pageTitle}</h1>

        {success ? (
          <>
            <p>{successTitle}</p>
            <p className="password-setup-note">{t.ssoNote}</p>
            <Link className="password-setup-submit" to="/">
              {t.loginLink}
            </Link>
          </>
        ) : (
          <>
            <p>{pageDescription}</p>

            {!token ? (
              <p className="password-setup-error">{t.missingToken}</p>
            ) : (
              <form onSubmit={(event) => void handleSubmit(event)}>
                <label htmlFor="setup-password">{t.password}</label>
                <input
                  id="setup-password"
                  type="password"
                  autoComplete="new-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  minLength={MIN_PASSWORD_LENGTH}
                  maxLength={MAX_PASSWORD_LENGTH}
                  required
                />
                <small>{t.passwordPolicy}</small>

                <label htmlFor="setup-confirm-password">
                  {t.confirmPassword}
                </label>
                <input
                  id="setup-confirm-password"
                  type="password"
                  autoComplete="new-password"
                  value={confirmPassword}
                  onChange={(event) =>
                    setConfirmPassword(event.target.value)
                  }
                  minLength={MIN_PASSWORD_LENGTH}
                  maxLength={MAX_PASSWORD_LENGTH}
                  required
                />

                {error && (
                  <p className="password-setup-error" role="alert">
                    {error}
                  </p>
                )}

                <button
                  className="password-setup-submit"
                  type="submit"
                  disabled={submitting}
                >
                  {submitting ? submittingLabel : submitLabel}
                </button>
              </form>
            )}

            <Link className="password-setup-login-link" to="/">
              {t.loginLink}
            </Link>
          </>
        )}
      </section>
    </main>
  )
}

export default PasswordSetupPage