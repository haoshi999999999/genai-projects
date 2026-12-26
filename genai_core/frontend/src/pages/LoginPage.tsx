import { useState, useEffect, type FormEvent } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'

import {
  loginUser,
  loginMFA,
  getLoginPolicy,
  isSSOEnabled,
  startSSOLogin,
  getPasskeyAuthenticationOptions,
  authenticateWithPasskey,
} from '../services/api'
import { getPasskeyAssertion } from '../services/webauthn'

import './LoginPage.css'

type Language = 'en' | 'zh-CN' | 'zh-TW' | 'de' | 'fr' | 'ru'

const translations = {
  en: {
    title: 'GenAI Assistant',
    subtitle: 'Your intelligent assistant for work and learning.',
    email: 'Email',
    password: 'Password',
    emailPlaceholder: 'Enter your email',
    passwordPlaceholder: 'Enter your password',
    continue: 'Continue',
    checking: 'Checking...',
    login: 'Sign In',
    signingIn: 'Signing in...',
    back: 'Back',
    register: 'Create an account',
    registrationSuccess: 'Registration successful. You can now log in.',
    darkMode: 'Dark Mode',
    lightMode: 'Light Mode',
    language: 'Language',
    or: 'OR',
    continueWithSSO: 'Continue with SSO',
    ssoUnavailable:
      'SSO is required for this account, but SSO login is currently unavailable. Please contact your administrator.',
    emailRequired: 'Please enter a valid email address.',
    loginOptionsError:
      'Unable to determine login options. Please try again.',
    unexpectedError: 'An unexpected error occurred.',
    mfaTitle: 'Multi-Factor Authentication',
    mfaDescription:
      'Enter the verification code from your authenticator app or use a recovery code.',
    mfaCode: 'Verification Code',
    mfaPlaceholder: 'Enter authenticator or recovery code',
    verifyMFA: 'Verify and Login',
    verifying: 'Verifying...',
    backToLogin: 'Back to Login',
    mfaVerificationFailed:
      'MFA verification failed. Please try again.',
    passwordUnavailable:
      'No local password is configured for this account. Please contact your administrator.',
    signInWithPasskey: 'Sign in with a passkey',
    signingInWithPasskey: 'Waiting for your device...',
  },

  'zh-CN': {
    title: 'GenAI 智能助手',
    subtitle: '您的工作与学习智能助手。',
    email: '电子邮箱',
    password: '密码',
    emailPlaceholder: '请输入电子邮箱',
    passwordPlaceholder: '请输入密码',
    continue: '继续',
    checking: '正在检查...',
    login: '登录',
    signingIn: '正在登录...',
    back: '返回',
    register: '创建账户',
    registrationSuccess: '注册成功！现在可以登录了。',
    darkMode: '深色模式',
    lightMode: '浅色模式',
    language: '语言',
    or: '或',
    continueWithSSO: '使用单点登录继续',
    ssoUnavailable:
      '此账户必须使用单点登录，但目前无法使用 SSO。请联系管理员。',
    emailRequired: '请输入有效的电子邮箱地址。',
    loginOptionsError: '无法确定登录方式，请重试。',
    unexpectedError: '发生意外错误。',
    mfaTitle: '多重身份验证',
    mfaDescription:
      '请输入身份验证器应用中的验证码，或使用恢复代码。',
    mfaCode: '验证码',
    mfaPlaceholder: '请输入验证码或恢复代码',
    verifyMFA: '验证并登录',
    verifying: '正在验证...',
    backToLogin: '返回登录',
    mfaVerificationFailed: '多重身份验证失败，请重试。',
    passwordUnavailable:
      '此账户尚未设置本地密码。请联系管理员。',
    signInWithPasskey: '使用通行密钥登录',
    signingInWithPasskey: '正在等待设备验证...',
  },

  'zh-TW': {
    title: 'GenAI 智慧助理',
    subtitle: '您的工作與學習智慧助理。',
    email: '電子郵件',
    password: '密碼',
    emailPlaceholder: '請輸入電子郵件',
    passwordPlaceholder: '請輸入密碼',
    continue: '繼續',
    checking: '正在檢查...',
    login: '登入',
    signingIn: '正在登入...',
    back: '返回',
    register: '建立帳戶',
    registrationSuccess: '註冊成功！現在可以登入了。',
    darkMode: '深色模式',
    lightMode: '淺色模式',
    language: '語言',
    or: '或',
    continueWithSSO: '使用單一登入繼續',
    ssoUnavailable:
      '此帳戶必須使用單一登入，但目前無法使用 SSO。請聯絡管理員。',
    emailRequired: '請輸入有效的電子郵件地址。',
    loginOptionsError: '無法判斷登入方式，請重試。',
    unexpectedError: '發生非預期的錯誤。',
    mfaTitle: '多重要素驗證',
    mfaDescription:
      '請輸入驗證器應用程式中的驗證碼，或使用復原代碼。',
    mfaCode: '驗證碼',
    mfaPlaceholder: '請輸入驗證碼或復原代碼',
    verifyMFA: '驗證並登入',
    verifying: '正在驗證...',
    backToLogin: '返回登入',
    mfaVerificationFailed: '多重要素驗證失敗，請重試。',
    passwordUnavailable:
      '此帳戶尚未設定本機密碼。請聯絡管理員。',
    signInWithPasskey: '使用通行密鑰登入',
    signingInWithPasskey: '正在等待裝置驗證...',
  },

  de: {
    title: 'GenAI-Assistent',
    subtitle: 'Ihr intelligenter Assistent für Arbeit und Lernen.',
    email: 'E-Mail',
    password: 'Passwort',
    emailPlaceholder: 'E-Mail eingeben',
    passwordPlaceholder: 'Passwort eingeben',
    continue: 'Weiter',
    checking: 'Wird überprüft...',
    login: 'Anmelden',
    signingIn: 'Anmeldung läuft...',
    back: 'Zurück',
    register: 'Konto erstellen',
    registrationSuccess:
      'Registrierung erfolgreich. Sie können sich jetzt anmelden.',
    darkMode: 'Dunkelmodus',
    lightMode: 'Hellmodus',
    language: 'Sprache',
    or: 'ODER',
    continueWithSSO: 'Mit SSO fortfahren',
    ssoUnavailable:
      'Für dieses Konto ist SSO erforderlich, aber die SSO-Anmeldung ist derzeit nicht verfügbar. Bitte wenden Sie sich an Ihren Administrator.',
    emailRequired: 'Bitte geben Sie eine gültige E-Mail-Adresse ein.',
    loginOptionsError:
      'Anmeldeoptionen konnten nicht ermittelt werden. Bitte versuchen Sie es erneut.',
    unexpectedError: 'Ein unerwarteter Fehler ist aufgetreten.',
    mfaTitle: 'Mehrstufige Authentifizierung',
    mfaDescription:
      'Geben Sie den Code aus Ihrer Authenticator-App oder einen Wiederherstellungscode ein.',
    mfaCode: 'Bestätigungscode',
    mfaPlaceholder:
      'Authentifizierungscode oder Wiederherstellungscode eingeben',
    verifyMFA: 'Bestätigen und anmelden',
    verifying: 'Wird überprüft...',
    backToLogin: 'Zurück zur Anmeldung',
    mfaVerificationFailed:
      'Authentifizierung fehlgeschlagen. Bitte versuchen Sie es erneut.',
    passwordUnavailable:
      'Für dieses Konto ist kein lokales Passwort eingerichtet. Bitte wenden Sie sich an Ihren Administrator.',
    signInWithPasskey: 'Mit Passkey anmelden',
    signingInWithPasskey: 'Warten auf Gerätebestätigung...',
  },

  fr: {
    title: 'Assistant GenAI',
    subtitle: 'Votre assistant intelligent pour le travail et l’apprentissage.',
    email: 'E-mail',
    password: 'Mot de passe',
    emailPlaceholder: 'Entrez votre e-mail',
    passwordPlaceholder: 'Entrez votre mot de passe',
    continue: 'Continuer',
    checking: 'Vérification...',
    login: 'Connexion',
    signingIn: 'Connexion en cours...',
    back: 'Retour',
    register: 'Créer un compte',
    registrationSuccess:
      'Inscription réussie. Vous pouvez maintenant vous connecter.',
    darkMode: 'Mode sombre',
    lightMode: 'Mode clair',
    language: 'Langue',
    or: 'OU',
    continueWithSSO: 'Continuer avec SSO',
    ssoUnavailable:
      'La connexion SSO est obligatoire pour ce compte, mais elle est actuellement indisponible. Veuillez contacter votre administrateur.',
    emailRequired: 'Veuillez saisir une adresse e-mail valide.',
    loginOptionsError:
      'Impossible de déterminer les options de connexion. Veuillez réessayer.',
    unexpectedError: 'Une erreur inattendue est survenue.',
    mfaTitle: 'Authentification multifacteur',
    mfaDescription:
      'Saisissez le code de votre application d’authentification ou un code de récupération.',
    mfaCode: 'Code de vérification',
    mfaPlaceholder:
      'Saisissez le code ou le code de récupération',
    verifyMFA: 'Vérifier et se connecter',
    verifying: 'Vérification en cours...',
    backToLogin: 'Retour à la connexion',
    mfaVerificationFailed:
      'Échec de la vérification. Veuillez réessayer.',
    passwordUnavailable:
      'Aucun mot de passe local n’est configuré pour ce compte. Veuillez contacter votre administrateur.',
    signInWithPasskey: 'Se connecter avec une clé d’accès',
    signingInWithPasskey: 'En attente de la vérification de votre appareil...',
  },

  ru: {
    title: 'GenAI Ассистент',
    subtitle: 'Ваш интеллектуальный помощник для работы и обучения.',
    email: 'Электронная почта',
    password: 'Пароль',
    emailPlaceholder: 'Введите адрес электронной почты',
    passwordPlaceholder: 'Введите пароль',
    continue: 'Продолжить',
    checking: 'Проверка...',
    login: 'Войти',
    signingIn: 'Выполняется вход...',
    back: 'Назад',
    register: 'Создать учетную запись',
    registrationSuccess:
      'Регистрация прошла успешно. Теперь вы можете войти.',
    darkMode: 'Темный режим',
    lightMode: 'Светлый режим',
    language: 'Язык',
    or: 'ИЛИ',
    continueWithSSO: 'Продолжить через SSO',
    ssoUnavailable:
      'Для этой учетной записи требуется SSO, но вход через SSO сейчас недоступен. Обратитесь к администратору.',
    emailRequired: 'Введите действительный адрес электронной почты.',
    loginOptionsError:
      'Не удалось определить способ входа. Попробуйте еще раз.',
    unexpectedError: 'Произошла непредвиденная ошибка.',
    mfaTitle: 'Многофакторная аутентификация',
    mfaDescription:
      'Введите код из приложения-аутентификатора или код восстановления.',
    mfaCode: 'Код подтверждения',
    mfaPlaceholder: 'Введите код или код восстановления',
    verifyMFA: 'Подтвердить и войти',
    verifying: 'Проверка...',
    backToLogin: 'Вернуться ко входу',
    mfaVerificationFailed:
      'Ошибка проверки. Пожалуйста, попробуйте снова.',
    passwordUnavailable:
      'Для этой учетной записи не настроен локальный пароль. Обратитесь к администратору.',
    signInWithPasskey: 'Войти с помощью ключа доступа',
    signingInWithPasskey: 'Ожидание подтверждения на устройстве...',
  },
}

const supportedLanguages: Language[] = [
  'en',
  'zh-CN',
  'zh-TW',
  'de',
  'fr',
  'ru',
]

function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  // Login policy state
  const [emailVerified, setEmailVerified] = useState(false)
  const [ssoRequired, setSsoRequired] = useState(false)
  const [ssoAvailable, setSsoAvailable] = useState(false)
  const [passwordAvailable, setPasswordAvailable] = useState(false)
  const [passkeyAvailable, setPasskeyAvailable] = useState(false)

  const [isLoading, setIsLoading] = useState(false)
  const [isPasskeyLoading, setIsPasskeyLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')

  // MFA challenge state
  const [challengeToken, setChallengeToken] = useState('')
  const [verificationCode, setVerificationCode] = useState('')

  const navigate = useNavigate()
  const location = useLocation()

  // Registration success message
  const [registrationSuccess, setRegistrationSuccess] = useState('')

  // Load saved theme preference
  const [isDarkMode, setIsDarkMode] = useState(() => {
    return localStorage.getItem('theme') === 'dark'
  })

  // Load saved language preference
  const [language, setLanguage] = useState<Language>(() => {
    const savedLanguage = localStorage.getItem('language')

    if (
      savedLanguage &&
      supportedLanguages.includes(savedLanguage as Language)
    ) {
      return savedLanguage as Language
    }

    return 'en'
  })

  // Save theme preference and apply it application-wide
  useEffect(() => {
    const theme = isDarkMode ? 'dark' : 'light'

    localStorage.setItem('theme', theme)
    document.documentElement.dataset.theme = theme
  }, [isDarkMode])

  // Save language preference
  useEffect(() => {
    localStorage.setItem('language', language)
  }, [language])

  // Read messages and MFA state passed from other authentication flows.
  useEffect(() => {
    const state = location.state as {
      registrationSuccess?: string
      ssoChallengeToken?: string
      ssoError?: string
    } | null

    if (!state) {
      return
    }

    if (state.registrationSuccess) {
      setRegistrationSuccess(state.registrationSuccess)
    }

    if (state.ssoChallengeToken) {
      setChallengeToken(state.ssoChallengeToken)
      setVerificationCode('')
      setPassword('')
      sessionStorage.removeItem('access_token')
    }

    if (state.ssoError) {
      setErrorMessage(state.ssoError)
    }

    if (
      state.registrationSuccess ||
      state.ssoChallengeToken ||
      state.ssoError
    ) {
      navigate('/', {
        replace: true,
        state: null,
      })
    }
  }, [location.state, navigate])

  const t = translations[language]

  // Step 1: Determine the account's authentication policy.
  const handleEmailSubmit = async (
    event: FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault()

    const normalizedEmail = email.trim().toLowerCase()

    if (!normalizedEmail) {
      setErrorMessage(t.emailRequired)
      return
    }

    // Clear any previous policy before checking the new email.
    setErrorMessage('')
    setEmailVerified(false)
    setSsoRequired(false)
    setSsoAvailable(false)
    setPasswordAvailable(false)
    setPassword('')
    setPasskeyAvailable(false)
    setIsLoading(true)

    try {
      const policy = await getLoginPolicy(normalizedEmail)

      setEmail(normalizedEmail)
      setSsoRequired(policy.sso_required)
      setSsoAvailable(policy.sso_available)
      setPasswordAvailable(policy.password_available)
      setPasskeyAvailable(policy.passkey_available)
      setEmailVerified(true)
    } catch {
      setErrorMessage(t.loginOptionsError)
    } finally {
      setIsLoading(false)
    }
  }

  // Step 2: Password authentication.
  const handleSubmit = async (
    event: FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault()

    setErrorMessage('')
    setIsLoading(true)

    try {
      const result = await loginUser({
        email,
        password,
      })

      // Normal login: response contains an access token.
      if ('access_token' in result) {
        sessionStorage.setItem('access_token', result.access_token)

        navigate('/chat')
        return
      }

      // MFA login: password verified, but MFA is still required.
      sessionStorage.removeItem('access_token')

      setChallengeToken(result.challenge_token)
      setVerificationCode('')
      setPassword('')
    } catch (error) {
      sessionStorage.removeItem('access_token')

      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.unexpectedError
      )
    } finally {
      setIsLoading(false)
    }
  }

  // Sign in with a passkey without a password.
  // User verification is required.
  const handlePasskeySignIn = async () => {
    if (
      !emailVerified ||
      ssoRequired ||
      isLoading ||
      isPasskeyLoading
    ) {
      return
    }

    setErrorMessage('')
    setIsPasskeyLoading(true)

    try {
      const options = await getPasskeyAuthenticationOptions(email)
      const credential = await getPasskeyAssertion(options)

      const result = await authenticateWithPasskey({
        challenge_id: options.challenge_id,
        credential,
      })

      sessionStorage.setItem('access_token', result.access_token)
      navigate('/chat')
    } catch (error) {
      // Do not clear an existing access token when passkey authentication fails.
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.unexpectedError
      )
    } finally {
      setIsPasskeyLoading(false)
    }
  }

  // Step 3: Authenticator or recovery code.
  const handleMFASubmit = async (
    event: FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault()

    if (!challengeToken) {
      setErrorMessage(t.mfaVerificationFailed)
      return
    }

    setErrorMessage('')
    setIsLoading(true)

    try {
      const result = await loginMFA({
        challenge_token: challengeToken,
        code: verificationCode.trim(),
      })

      // Only the final access token is stored.
      sessionStorage.setItem('access_token', result.access_token)

      // Clear temporary MFA challenge information.
      setChallengeToken('')
      setVerificationCode('')

      navigate('/chat')
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : t.mfaVerificationFailed
      )
    } finally {
      setIsLoading(false)
    }
  }

  // Return to the email step.
  const handleBackToEmail = () => {
    setEmailVerified(false)
    setSsoRequired(false)
    setSsoAvailable(false)
    setPasswordAvailable(false)
    setPassword('')
    setErrorMessage('')
  }

  // Return to the login page from MFA.
  const handleBackToLogin = () => {
    setChallengeToken('')
    setVerificationCode('')
    setPassword('')
    setErrorMessage('')
    setEmailVerified(false)
    setSsoRequired(false)
    setSsoAvailable(false)
    setPasswordAvailable(false)
  }

  return (
    <div className={`login-container ${isDarkMode ? 'dark' : ''}`}>
      <div className="login-box">

        {/* Top toolbar */}
        <div className="login-toolbar">

          <div className="language-control">
            <label htmlFor="language-select">
              {t.language}
            </label>

            <select
              id="language-select"
              className="language-select"
              value={language}
              onChange={(event) =>
                setLanguage(event.target.value as Language)
              }
            >
              <option value="en">English</option>
              <option value="zh-CN">简体中文</option>
              <option value="zh-TW">繁體中文</option>
              <option value="de">Deutsch</option>
              <option value="fr">Français</option>
              <option value="ru">Русский</option>
            </select>
          </div>

          <button
            type="button"
            className="theme-toggle"
            onClick={() => setIsDarkMode((prev) => !prev)}
          >
            {isDarkMode ? t.lightMode : t.darkMode}
          </button>

        </div>

        {/* Page title */}
        <h1>{t.title}</h1>

        <p>{t.subtitle}</p>

        {/* Registration success message */}
        {registrationSuccess && (
          <div className="success-message" role="status">
            {registrationSuccess}
          </div>
        )}

        {/* Error message */}
        {errorMessage && (
          <div className="error-message" role="alert">
            {errorMessage}
          </div>
        )}

        {!challengeToken ? (
          <>
            {!emailVerified ? (

              /* STEP 1: Email */
              <>
                <form onSubmit={handleEmailSubmit}>

                  <div className="form-group">
                    <label htmlFor="email">
                      {t.email}
                    </label>

                    <input
                      id="email"
                      type="email"
                      value={email}
                      onChange={(event) => setEmail(event.target.value)}
                      placeholder={t.emailPlaceholder}
                      autoComplete="email"
                      autoFocus
                      required
                      disabled={isLoading}
                    />
                  </div>

                  <button
                    type="submit"
                    className="login-button"
                    disabled={isLoading || !email.trim()}
                  >
                    {isLoading ? t.checking : t.continue}
                  </button>

                </form>

                <button
                  type="button"
                  className="register-link"
                  onClick={() => navigate('/register')}
                >
                  {t.register}
                </button>
              </>

            ) : (

              /* STEP 2: Authentication options */
              <>
                <div className="form-group">
                  <label htmlFor="login-email">
                    {t.email}
                  </label>

                  <input
                    id="login-email"
                    type="email"
                    value={email}
                    disabled
                  />
                </div>

                {/* Password authentication */}
                {passwordAvailable && !ssoRequired && (
                  <form onSubmit={handleSubmit}>

                    <div className="form-group">
                      <label htmlFor="password">
                        {t.password}
                      </label>

                      <input
                        id="password"
                        type="password"
                        value={password}
                        onChange={(event) =>
                          setPassword(event.target.value)
                        }
                        placeholder={t.passwordPlaceholder}
                        autoComplete="current-password"
                        autoFocus
                        required
                        disabled={isLoading}
                      />
                    </div>

                    <button
                      type="submit"
                      className="login-button"
                      disabled={isLoading || !password}
                    >
                      {isLoading ? t.signingIn : t.login}
                    </button>

                  </form>
                )}

                {/* Passkey authentication */}
                {passkeyAvailable && !ssoRequired && (
                  <button
                    type="button"
                    className="passkey-button"
                    onClick={() => void handlePasskeySignIn()}
                    disabled={isLoading || isPasskeyLoading}
                  >
                    {isPasskeyLoading
                      ? t.signingInWithPasskey
                      : t.signInWithPasskey}
                  </button>
                )}

                {/* Divider between authentication methods */}
                {!ssoRequired && ssoAvailable && isSSOEnabled && (
                  <div
                    className="sso-divider"
                    role="separator"
                    aria-label={t.or}
                  >
                    {t.or}
                  </div>
                )}

                {/* Explain why password login is unavailable */}
                {!ssoRequired && !passwordAvailable && (
                  <div className="info-message" role="status">
                    {t.passwordUnavailable}
                  </div>
                )}

                {/* SSO authentication */}
                {isSSOEnabled && ssoAvailable && (
                  <button
                    type="button"
                    className="sso-button"
                    onClick={startSSOLogin}
                    disabled={isLoading || isPasskeyLoading}
                  >
                    {t.continueWithSSO}
                  </button>
                )}

                {/* SSO is mandatory but unavailable */}
                {ssoRequired && !ssoAvailable && (
                  <div className="error-message" role="alert">
                    {t.ssoUnavailable}
                  </div>
                )}

                <button
                  type="button"
                  className="register-link"
                  onClick={handleBackToEmail}
                  disabled={isLoading || isPasskeyLoading}
                >
                  {t.back}
                </button>

              </>
            )}

          </>
        ) : (

          /* STEP 3: MFA verification */
          <>
            <h2>{t.mfaTitle}</h2>

            <p>{t.mfaDescription}</p>

            <form onSubmit={handleMFASubmit}>

              <div className="form-group">
                <label htmlFor="mfa-code">
                  {t.mfaCode}
                </label>

                <input
                  id="mfa-code"
                  type="text"
                  value={verificationCode}
                  onChange={(event) =>
                    setVerificationCode(
                      event.target.value
                        .replace(/[^a-zA-Z0-9-]/g, '')
                        .slice(0, 32)
                    )
                  }
                  placeholder={t.mfaPlaceholder}
                  autoComplete="one-time-code"
                  autoFocus
                  required
                  disabled={isLoading}
                />
              </div>

              <button
                type="submit"
                className="login-button"
                disabled={
                  isLoading ||
                  verificationCode.trim().length < 6
                }
              >
                {isLoading ? t.verifying : t.verifyMFA}
              </button>

            </form>

            <button
              type="button"
              className="register-link"
              onClick={handleBackToLogin}
              disabled={isLoading}
            >
              {t.backToLogin}
            </button>
          </>
        )}

      </div>
    </div>
  )
}

export default LoginPage
