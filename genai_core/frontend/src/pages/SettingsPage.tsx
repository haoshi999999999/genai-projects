import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { QRCodeSVG } from 'qrcode.react'

import PageNavigation from '../components/PageNavigation'

import {
  getMyAccount,
  updateMyAccount,
  deleteMyAccount,
  getMFAStatus,
  startMFAEnrollment,
  confirmMFAEnrollment,
  disableMFA,
  regenerateRecoveryCodes,
  getPasskeys,
  getPasskeyRegistrationOptions,
  registerPasskey,
  deletePasskey,
  startSSOLink,
  isSSOEnabled,
  type PasskeySummary,
} from '../services/api'

import { createPasskeyCredential } from '../services/webauthn'

import { getSavedLanguage } from '../i18n/language'
import { settingsTranslations } from '../i18n/settingsTranslations'
import {
  MAX_PASSWORD_LENGTH,
  MIN_PASSWORD_LENGTH,
} from '../services/passwordPolicy'

import './SettingsPage.css'

function SettingsPage() {
  const navigate = useNavigate()
  const location = useLocation()

  // Load saved language preference
  const language = getSavedLanguage()
  const t = settingsTranslations[language]

  // Account information
  const [email, setEmail] = useState('')
  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [isSavingProfile, setIsSavingProfile] = useState(false)

  // Authentication and password availability
  const [passwordConfigured, setPasswordConfigured] = useState(false)
  const [ssoRequired, setSsoRequired] = useState(false)

  // SSO identity linking
  const [identityLinked, setIdentityLinked] = useState(false)
  const [isLinkingSSO, setIsLinkingSSO] = useState(false)

  // Password form
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [isUpdating, setIsUpdating] = useState(false)

// Multi-Factor Authentication
const [mfaEnabled, setMfaEnabled] = useState(false)
const [isLoadingMFA, setIsLoadingMFA] = useState(true)
const [isStartingMFA, setIsStartingMFA] = useState(false)
const [isConfirmingMFA, setIsConfirmingMFA] = useState(false)

const [provisioningUri, setProvisioningUri] = useState('')
const [verificationCode, setVerificationCode] = useState('')

// MFA management
const [mfaActionCode, setMfaActionCode] = useState('')
const [isDisablingMFA, setIsDisablingMFA] = useState(false)
const [isGeneratingRecoveryCodes, setIsGeneratingRecoveryCodes] = useState(false)
const [recoveryCodes, setRecoveryCodes] = useState<string[]>([])

// Passkey management
const [passkeys, setPasskeys] = useState<PasskeySummary[]>([])
const [passkeyName, setPasskeyName] = useState('')
const [isLoadingPasskeys, setIsLoadingPasskeys] = useState(true)
const [isRegisteringPasskey, setIsRegisteringPasskey] = useState(false)

  // Account deletion
  const [isDeleting, setIsDeleting] = useState(false)

  // Feedback
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  // Load authenticated user's account information
  useEffect(() => {
    const loadAccount = async () => {
      try {
        setIsLoading(true)
        setErrorMessage('')

        const result = await getMyAccount()

        setEmail(result.email)
        setFirstName(result.first_name ?? '')
        setLastName(result.last_name ?? '')
        setPasswordConfigured(result.password_configured)
        setSsoRequired(result.sso_required)
        setIdentityLinked(result.identity_linked)
      } catch (error) {
        setErrorMessage(
          error instanceof Error
            ? error.message
            : t.loadError
        )
      } finally {
        setIsLoading(false)
      }
    }

    void loadAccount()
  }, [])

  // Display success after returning from the SSO identity-link callback.
  useEffect(() => {
    if (location.state?.ssoLinkSuccess) {
      setSuccessMessage(t.ssoLinkSuccess)

      // Clear navigation state to prevent repeated messages on refresh.
      navigate(location.pathname, {
        replace: true,
        state: null,
      })
    }
  }, [location, navigate, t])

  // Load passkeys for this signed-in account.
  useEffect(() => {
    const loadPasskeys = async () => {
      try {
        const result = await getPasskeys()
        setPasskeys(result.passkeys)
      } catch (error) {
        setErrorMessage(
          error instanceof Error ? error.message : t.passkeyError
        )
      } finally {
        setIsLoadingPasskeys(false)
      }
    }

    void loadPasskeys()
  }, [])

  const handleAddPasskey = async () => {
    if (isRegisteringPasskey || isDeleting || !passkeyName.trim()) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    try {
      setIsRegisteringPasskey(true)
      const options = await getPasskeyRegistrationOptions()
      const credential = await createPasskeyCredential(options)
      const result = await registerPasskey({
        challenge_id: options.challenge_id,
        credential,
        name: passkeyName.trim(),
      })
      setPasskeys((current) => [...current, result.passkey])
      setPasskeyName('')
      setSuccessMessage(t.passkeyAdded)
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : t.passkeyError
      )
    } finally {
      setIsRegisteringPasskey(false)
    }
  }

  const handleDeletePasskey = async (passkey: PasskeySummary) => {
    if (isDeleting || !window.confirm(t.removePasskeyConfirm)) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    try {
      await deletePasskey(passkey.passkey_id)
      setPasskeys((current) =>
        current.filter((item) => item.passkey_id !== passkey.passkey_id)
      )
      setSuccessMessage(t.passkeyRemoved)
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : t.passkeyError
      )
    }
  }

  // Load MFA status independently from account information
  useEffect(() => {
    const loadMFAStatus = async () => {
      try {
        setIsLoadingMFA(true)

        const result = await getMFAStatus()

        setMfaEnabled(result.mfa_enabled)
      } catch (error) {
        setErrorMessage(
          error instanceof Error
            ? error.message
            : t.mfaError
        )
      } finally {
        setIsLoadingMFA(false)
      }
    }

    void loadMFAStatus()
  }, [])

  // Start MFA enrollment
  const handleStartMFAEnrollment = async () => {
    if (isStartingMFA || isConfirmingMFA || isDeleting) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    try {
      setIsStartingMFA(true)

      const result = await startMFAEnrollment()

      setProvisioningUri(result.provisioning_uri)
      setVerificationCode('')
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.mfaError
      )
    } finally {
      setIsStartingMFA(false)
    }
  }

  // Confirm MFA enrollment using a TOTP code
  const handleConfirmMFAEnrollment = async (
    event: React.FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault()

    if (isConfirmingMFA || isDeleting) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    const normalizedCode = verificationCode.trim()

    if (!/^\d{6}$/.test(normalizedCode)) {
      setErrorMessage(t.invalidCode)
      return
    }

    try {
      setIsConfirmingMFA(true)

      await confirmMFAEnrollment(normalizedCode)

      // Update local MFA state after backend confirmation
      setMfaEnabled(true)

      // Clear enrollment data from component state
      setProvisioningUri('')
      setVerificationCode('')

      setSuccessMessage(t.mfaUpdated)
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.mfaError
      )
    } finally {
      setIsConfirmingMFA(false)
    }
  }

  // Cancel the enrollment display
  const handleCancelMFAEnrollment = () => {
    setProvisioningUri('')
    setVerificationCode('')
    setErrorMessage('')
  }

  // Disable MFA after verifying the user's current TOTP code
  const handleDisableMFA = async (
    event: React.FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault()

    if (isDisablingMFA || isGeneratingRecoveryCodes || isDeleting) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    const normalizedCode = mfaActionCode.trim()

    if (!/^\d{6}$/.test(normalizedCode)) {
      setErrorMessage(t.invalidCode)
      return
    }

    // Ask for confirmation before disabling MFA
    if (!window.confirm(t.confirmDisableMFA)) {
      return
    }

    try {
      setIsDisablingMFA(true)

      await disableMFA(normalizedCode)

      // Update local MFA state after successful backend response
      setMfaEnabled(false)
      setMfaActionCode('')
      setRecoveryCodes([])
      setProvisioningUri('')
      setVerificationCode('')

      setSuccessMessage(t.mfaUpdated)
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.mfaError
      )
    } finally {
      setIsDisablingMFA(false)
    }
  }

  // Generate or regenerate one-time recovery codes
  const handleGenerateRecoveryCodes = async (
    event: React.FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault()

    if (isGeneratingRecoveryCodes || isDisablingMFA || isDeleting) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    const normalizedCode = mfaActionCode.trim()

    if (!/^\d{6}$/.test(normalizedCode)) {
      setErrorMessage(t.invalidCode)
      return
    }

    // Confirm before invalidating previously generated recovery codes
    if (
      recoveryCodes.length > 0 &&
      !window.confirm(t.confirmRegenerateRecoveryCodes)
    ) {
      return
    }

    try {
      setIsGeneratingRecoveryCodes(true)

      const result = await regenerateRecoveryCodes(normalizedCode)

      // Recovery codes are returned only once.
      setRecoveryCodes(result.recovery_codes)

      setMfaActionCode('')
      setSuccessMessage(t.mfaUpdated)
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.mfaError
      )
    } finally {
      setIsGeneratingRecoveryCodes(false)
    }
  }
  // Update profile information
  const handleProfileUpdate = async (
    event: React.FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault()

    if (isSavingProfile || isUpdating || isDeleting) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    const normalizedFirstName = firstName.trim()
    const normalizedLastName = lastName.trim()

    if (!normalizedFirstName || !normalizedLastName) {
      setErrorMessage(t.nameRequired)
      return
    }

    if (
      normalizedFirstName.length > 100 ||
      normalizedLastName.length > 100
    ) {
      setErrorMessage(t.nameTooLong)
      return
    }

    try {
      setIsSavingProfile(true)

      const result = await updateMyAccount({
        first_name: normalizedFirstName,
        last_name: normalizedLastName,
      })

      setFirstName(result.first_name ?? '')
      setLastName(result.last_name ?? '')

      setSuccessMessage(t.profileUpdated)
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.profileUpdateError
      )
    } finally {
      setIsSavingProfile(false)
    }
  }

  // Update password
  const handlePasswordUpdate = async (
    event: React.FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault()

    if (isUpdating || isDeleting || isSavingProfile) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    if (!newPassword.trim()) {
      setErrorMessage(t.passwordRequired)
      return
    }

    if (newPassword !== confirmPassword) {
      setErrorMessage(t.passwordMismatch)
      return
    }

    try {
      setIsUpdating(true)

      await updateMyAccount({
        password: newPassword,
      })

      setNewPassword('')
      setConfirmPassword('')

      setSuccessMessage(t.passwordUpdated)
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.passwordUpdateError
      )
    } finally {
      setIsUpdating(false)
    }
  }

  // Start linking the current GenAI Core account to an SSO identity.
  const handleLinkSSO = async () => {
    if (isLinkingSSO || isDeleting) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    try {
      setIsLinkingSSO(true)

      // Uses the current GenAI Core access token.
      // The API redirects the browser to the SSO provider.
      await startSSOLink()
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.ssoLinkError
      )

      setIsLinkingSSO(false)
    }
  }

  // Permanently delete account
  const handleAccountDeletion = async () => {
    if (
      isDeleting ||
      isUpdating ||
      isSavingProfile ||
      isStartingMFA ||
      isConfirmingMFA ||
      isDisablingMFA ||
      isGeneratingRecoveryCodes
    ) {
      return
    }

    const confirmed = window.confirm(t.deleteConfirm)

    if (!confirmed) {
      return
    }

    setErrorMessage('')
    setSuccessMessage('')

    try {
      setIsDeleting(true)

      await deleteMyAccount()

      // Clear authentication only after backend confirms deletion.
      sessionStorage.removeItem('access_token')

      // Return to the login page.
      navigate('/', { replace: true })
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.deleteError
      )
    } finally {
      setIsDeleting(false)
    }
  }

  return (
    <>
      <PageNavigation />

      <main className="settings-container">
        <header className="settings-header">
          <h1>{t.title}</h1>
          <p>{t.description}</p>
        </header>

        {errorMessage && (
          <div className="settings-error" role="alert">
            {errorMessage}
          </div>
        )}

        {successMessage && (
          <div className="settings-success" role="status">
            {successMessage}
          </div>
        )}

        {/* Account Information */}
        <section className="settings-section">
          <h2>{t.accountSection}</h2>

          {isLoading ? (
            <p>{t.loading}</p>
          ) : (
            <form
              className="settings-account-info"
              onSubmit={handleProfileUpdate}
            >
              <div className="settings-form-group">
                <label htmlFor="account-email">
                  {t.email}
                </label>

                <input
                  id="account-email"
                  type="email"
                  value={email}
                  readOnly
                />
              </div>

              <div className="settings-form-group">
                <label htmlFor="first-name">
                  {t.firstName}
                </label>

                <input
                  id="first-name"
                  type="text"
                  value={firstName}
                  onChange={(event) =>
                    setFirstName(event.target.value)
                  }
                  maxLength={100}
                  required
                  disabled={
                    isSavingProfile || isUpdating || isDeleting
                  }
                />
              </div>

              <div className="settings-form-group">
                <label htmlFor="last-name">
                  {t.lastName}
                </label>

                <input
                  id="last-name"
                  type="text"
                  value={lastName}
                  onChange={(event) =>
                    setLastName(event.target.value)
                  }
                  maxLength={100}
                  required
                  disabled={
                    isSavingProfile || isUpdating || isDeleting
                  }
                />
              </div>

              <button
                type="submit"
                className="settings-primary-button"
                disabled={
                  isSavingProfile || isUpdating || isDeleting
                }
              >
                {isSavingProfile
                  ? t.savingProfile
                  : t.saveChanges}
              </button>
            </form>
          )}
        </section>

        {/* SSO Identity Linking */}
        {!isLoading && isSSOEnabled && (
          <section className="settings-section">
            <h2>{t.ssoSection}</h2>

            <p className="settings-description">
              {t.ssoDescription}
            </p>

            {identityLinked ? (
              <div className="settings-mfa-status">
                <strong>{t.ssoLinked}</strong>
              </div>
            ) : (
              <>
                <p className="settings-description">
                  {t.ssoNotLinked}
                </p>

                <button
                  type="button"
                  className="settings-primary-button"
                  onClick={() => void handleLinkSSO()}
                  disabled={isLinkingSSO || isDeleting}
                >
                  {isLinkingSSO
                    ? t.linkingSSO
                    : t.linkSSOAccount}
                </button>
              </>
            )}
          </section>
        )}

        {/* Change Password - only for accounts with an eligible local password */}
        {passwordConfigured && !ssoRequired && (
          <section className="settings-section">
          <h2>{t.passwordSection}</h2>

          <p className="settings-description">
            {t.passwordDescription}
          </p>

          <form onSubmit={handlePasswordUpdate}>
            <div className="settings-form-group">
              <label htmlFor="new-password">
                {t.newPassword}
              </label>

              <input
                id="new-password"
                type="password"
                value={newPassword}
                onChange={(event) =>
                  setNewPassword(event.target.value)
                }
                autoComplete="new-password"
                minLength={MIN_PASSWORD_LENGTH}
                maxLength={MAX_PASSWORD_LENGTH}
                required
                disabled={
                  isUpdating || isDeleting || isSavingProfile
                }
              />
              <small>{t.passwordPolicy}</small>
            </div>

            <div className="settings-form-group">
              <label htmlFor="confirm-password">
                {t.confirmPassword}
              </label>

              <input
                id="confirm-password"
                type="password"
                value={confirmPassword}
                onChange={(event) =>
                  setConfirmPassword(event.target.value)
                }
                autoComplete="new-password"
                minLength={MIN_PASSWORD_LENGTH}
                maxLength={MAX_PASSWORD_LENGTH}
                required
                disabled={
                  isUpdating || isDeleting || isSavingProfile
                }
              />
            </div>

            <button
              type="submit"
              className="settings-primary-button"
              disabled={
                isUpdating || isDeleting || isSavingProfile
              }
            >
              {isUpdating ? t.updating : t.updatePassword}
            </button>
          </form>
          </section>
        )}

        {!isLoading && !ssoRequired && (
          <section className="settings-section">
            <h2>{t.passkeysSection}</h2>
            <p className="settings-description">
              {t.passkeysDescription}
            </p>

            {isLoadingPasskeys ? (
              <p>{t.loading}</p>
            ) : (
              <>
                {passkeys.length === 0 ? (
                  <p className="settings-description">{t.noPasskeys}</p>
                ) : (
                  <ul className="settings-passkey-list">
                    {passkeys.map((passkey) => (
                      <li key={passkey.passkey_id}>
                        <span>{passkey.name}</span>
                        <button
                          type="button"
                          className="settings-secondary-button"
                          onClick={() => void handleDeletePasskey(passkey)}
                          disabled={isDeleting || isRegisteringPasskey}
                        >
                          {t.removePasskey}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}

                <div className="settings-form-group">
                  <label htmlFor="passkey-name">{t.passkeyName}</label>
                  <input
                    id="passkey-name"
                    type="text"
                    value={passkeyName}
                    onChange={(event) => setPasskeyName(event.target.value)}
                    maxLength={80}
                    autoComplete="off"
                    disabled={isRegisteringPasskey || isDeleting}
                  />
                </div>
                <button
                  type="button"
                  className="settings-primary-button"
                  onClick={() => void handleAddPasskey()}
                  disabled={
                    isRegisteringPasskey ||
                    isDeleting ||
                    !passkeyName.trim()
                  }
                >
                  {isRegisteringPasskey ? t.addingPasskey : t.addPasskey}
                </button>
              </>
            )}
          </section>
        )}

        {/* Multi-Factor Authentication */}
        <section className="settings-section settings-mfa-section">
          <h2>{t.mfaSection}</h2>

          <p className="settings-description">
            {t.mfaDescription}
          </p>

          {isLoadingMFA ? (
            <p>{t.loading}</p>
          ) : (
            <>
              <div className="settings-mfa-status">
                <strong>
                  {mfaEnabled
                    ? t.mfaEnabled
                    : t.mfaDisabled}
                </strong>

                <p className="settings-description">
                  {mfaEnabled
                    ? t.mfaEnabledDescription
                    : t.mfaDisabledDescription}
                </p>
              </div>

              {!mfaEnabled && !provisioningUri && (
                <button
                  type="button"
                  className="settings-primary-button"
                  onClick={handleStartMFAEnrollment}
                  disabled={
                    isStartingMFA ||
                    isDeleting ||
                    isConfirmingMFA
                  }
                >
                  {isStartingMFA
                    ? t.enrollingMFA
                    : t.enableMFA}
                </button>
              )}

              {/* MFA Enrollment */}
              {!mfaEnabled && provisioningUri && (
                <div className="settings-mfa-enrollment">
                  <h3>{t.scanQRCode}</h3>

                  <p className="settings-description">
                    {t.scanQRCodeDescription}
                  </p>

                  <div className="settings-mfa-qr">
                    <QRCodeSVG
                      value={provisioningUri}
                      size={220}
                      level="M"
                      includeMargin
                    />
                  </div>

                  <form onSubmit={handleConfirmMFAEnrollment}>
                    <div className="settings-form-group">
                      <label htmlFor="mfa-verification-code">
                        {t.verificationCode}
                      </label>

                      <p className="settings-description">
                        {t.enterVerificationCode}
                      </p>

                      <input
                        id="mfa-verification-code"
                        type="text"
                        inputMode="numeric"
                        autoComplete="one-time-code"
                        value={verificationCode}
                        onChange={(event) =>
                          setVerificationCode(
                            event.target.value
                              .replace(/\D/g, '')
                              .slice(0, 6)
                          )
                        }
                        placeholder="000000"
                        maxLength={6}
                        required
                        disabled={isConfirmingMFA}
                      />
                    </div>

                    <div className="settings-mfa-actions">
                      <button
                        type="submit"
                        className="settings-primary-button"
                        disabled={
                          isConfirmingMFA ||
                          verificationCode.length !== 6
                        }
                      >
                        {isConfirmingMFA
                          ? t.updating
                          : t.confirmMFA}
                      </button>

                      <button
                        type="button"
                        className="settings-secondary-button"
                        onClick={handleCancelMFAEnrollment}
                        disabled={isConfirmingMFA}
                      >
                        {t.cancelEnrollment}
                      </button>
                    </div>
                  </form>
                </div>
              )}
                            {/* MFA Management */}
              {mfaEnabled && (
                <div className="settings-mfa-management">

                  {/* Recovery Codes */}
                  <div className="settings-mfa-enrollment">
                    <h3>{t.recoveryCodes}</h3>

                    <p className="settings-description">
                      {t.recoveryCodesDescription}
                    </p>

                    <form onSubmit={handleGenerateRecoveryCodes}>
                      <div className="settings-form-group">
                        <label htmlFor="recovery-mfa-code">
                          {t.verificationCode}
                        </label>

                        <input
                          id="recovery-mfa-code"
                          type="text"
                          inputMode="numeric"
                          autoComplete="one-time-code"
                          value={mfaActionCode}
                          onChange={(event) =>
                            setMfaActionCode(
                              event.target.value
                                .replace(/\D/g, '')
                                .slice(0, 6)
                            )
                          }
                          placeholder="000000"
                          maxLength={6}
                          required
                          disabled={
                            isGeneratingRecoveryCodes ||
                            isDisablingMFA
                          }
                        />
                      </div>

                      <button
                        type="submit"
                        className="settings-primary-button"
                        disabled={
                          isGeneratingRecoveryCodes ||
                          isDisablingMFA ||
                          mfaActionCode.length !== 6
                        }
                      >
                        {isGeneratingRecoveryCodes
                          ? t.updating
                          : recoveryCodes.length > 0
                            ? t.regenerateRecoveryCodes
                            : t.generateRecoveryCodes}
                      </button>
                    </form>

                    {/* Display newly generated recovery codes */}
                    {recoveryCodes.length > 0 && (
                      <div className="settings-recovery-codes">
                        <p className="settings-description">
                          {t.saveRecoveryCodes}
                        </p>

                        <ul>
                          {recoveryCodes.map((code) => (
                            <li key={code}>
                              <code>{code}</code>
                            </li>
                          ))}
                        </ul>

                        <button
                          type="button"
                          className="settings-secondary-button"
                          onClick={async () => {
                            try {
                              await navigator.clipboard.writeText(
                                recoveryCodes.join('\n')
                              )
                              setSuccessMessage(t.recoveryCodesCopied)
                            } catch {
                              setErrorMessage(t.mfaError)
                            }
                          }}
                        >
                          {t.copyRecoveryCodes}
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Disable MFA */}
                  <div className="settings-mfa-enrollment">
                    <h3>{t.disableMFA}</h3>

                    <p className="settings-description">
                      {t.disableMFAConfirmation}
                    </p>

                    <form onSubmit={handleDisableMFA}>
                      <div className="settings-form-group">
                        <label htmlFor="disable-mfa-code">
                          {t.verificationCode}
                        </label>

                        <input
                          id="disable-mfa-code"
                          type="text"
                          inputMode="numeric"
                          autoComplete="one-time-code"
                          value={mfaActionCode}
                          onChange={(event) =>
                            setMfaActionCode(
                              event.target.value
                                .replace(/\D/g, '')
                                .slice(0, 6)
                            )
                          }
                          placeholder="000000"
                          maxLength={6}
                          required
                          disabled={
                            isDisablingMFA ||
                            isGeneratingRecoveryCodes
                          }
                        />
                      </div>

                      <button
                        type="submit"
                        className="settings-danger-button"
                        disabled={
                          isDisablingMFA ||
                          isGeneratingRecoveryCodes ||
                          mfaActionCode.length !== 6
                        }
                      >
                        {isDisablingMFA
                          ? t.updating
                          : t.disableMFA}
                      </button>
                    </form>
                  </div>
                </div>
              )}
            </>
          )}
        </section>

        {/* Danger Zone */}
        <section className="settings-section settings-danger-section">
          <h2>{t.dangerSection}</h2>

          <p className="settings-description">
            {t.dangerDescription}
          </p>

          <button
            type="button"
            className="settings-danger-button"
            onClick={handleAccountDeletion}
            disabled={
                isDeleting ||
                isUpdating ||
                isSavingProfile ||
                isStartingMFA ||
                isConfirmingMFA ||
                isDisablingMFA ||
                isGeneratingRecoveryCodes
              }
          >
            {isDeleting ? t.deleting : t.deleteAccount}
          </button>
        </section>
      </main>
    </>
  )
}

export default SettingsPage
