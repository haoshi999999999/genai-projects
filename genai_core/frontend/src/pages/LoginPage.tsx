import { useState, useEffect, type FormEvent } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'

import {
  loginUser,
  loginMFA,
  isSSOEnabled,
  startSSOLogin,
} from '../services/api'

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
    login: 'Login',
    register: 'Create an account',
    registrationSuccess: 'Registration successful. You can now log in.',
    darkMode: 'Dark Mode',
    lightMode: 'Light Mode',
    language: 'Language',

    mfaTitle: 'Multi-Factor Authentication',
    mfaDescription: 'Enter the verification code from your authenticator app or use a recovery code.',
    mfaCode: 'Verification Code',
    mfaPlaceholder: 'Enter authenticator or recovery code',
    verifyMFA: 'Verify and Login',
    backToLogin: 'Back to Login',
    mfaVerificationFailed: 'MFA verification failed. Please try again.',
  },

  'zh-CN': {
    title: '生成式 AI 助手',
    subtitle: '您的工作与学习智能助手。',
    email: '邮箱',
    password: '密码',
    emailPlaceholder: '请输入邮箱',
    passwordPlaceholder: '请输入密码',
    login: '登录',
    register: '创建账户',
    registrationSuccess: '注册成功！现在可以登录了。',
    darkMode: '深色模式',
    lightMode: '浅色模式',
    language: '语言',

    mfaTitle: '多重身份验证',
    mfaDescription: '请输入身份验证器应用中的验证码，或使用恢复代码。',
    mfaCode: '验证码',
    mfaPlaceholder: '请输入验证码或恢复代码',
    verifyMFA: '验证并登录',
    backToLogin: '返回登录',
    mfaVerificationFailed: '多重身份验证失败，请重试。',
  },

  'zh-TW': {
    title: '生成式 AI 助理',
    subtitle: '您的工作與學習智慧助理。',
    email: '電子郵件',
    password: '密碼',
    emailPlaceholder: '請輸入電子郵件',
    passwordPlaceholder: '請輸入密碼',
    login: '登入',
    register: '建立帳戶',
    registrationSuccess: '註冊成功！現在可以登入了。',
    darkMode: '深色模式',
    lightMode: '淺色模式',
    language: '語言',

    mfaTitle: '多重身分驗證',
    mfaDescription: '請輸入驗證器應用程式中的驗證碼，或使用復原代碼。',
    mfaCode: '驗證碼',
    mfaPlaceholder: '請輸入驗證碼或復原代碼',
    verifyMFA: '驗證並登入',
    backToLogin: '返回登入',
    mfaVerificationFailed: '多重身分驗證失敗，請重試。',
  },

  de: {
    title: 'GenAI-Assistent',
    subtitle: 'Ihr intelligenter Assistent für Arbeit und Lernen.',
    email: 'E-Mail',
    password: 'Passwort',
    emailPlaceholder: 'E-Mail eingeben',
    passwordPlaceholder: 'Passwort eingeben',
    login: 'Anmelden',
    register: 'Konto erstellen',
    registrationSuccess: 'Registrierung erfolgreich. Sie können sich jetzt anmelden.',
    darkMode: 'Dunkelmodus',
    lightMode: 'Hellmodus',
    language: 'Sprache',

    mfaTitle: 'Mehrstufige Authentifizierung',
    mfaDescription: 'Geben Sie den Code aus Ihrer Authenticator-App oder einen Wiederherstellungscode ein.',
    mfaCode: 'Bestätigungscode',
    mfaPlaceholder: 'Authentifizierungscode oder Wiederherstellungscode eingeben',
    verifyMFA: 'Bestätigen und anmelden',
    backToLogin: 'Zurück zur Anmeldung',
    mfaVerificationFailed: 'Authentifizierung fehlgeschlagen. Bitte versuchen Sie es erneut.',
  },

  fr: {
    title: 'Assistant GenAI',
    subtitle: 'Votre assistant intelligent pour le travail et l’apprentissage.',
    email: 'E-mail',
    password: 'Mot de passe',
    emailPlaceholder: 'Entrez votre e-mail',
    passwordPlaceholder: 'Entrez votre mot de passe',
    login: 'Connexion',
    register: 'Créer un compte',
    registrationSuccess: 'Inscription réussie. Vous pouvez maintenant vous connecter.',
    darkMode: 'Mode sombre',
    lightMode: 'Mode clair',
    language: 'Langue',

    mfaTitle: 'Authentification multifacteur',
    mfaDescription: 'Saisissez le code de votre application d’authentification ou un code de récupération.',
    mfaCode: 'Code de vérification',
    mfaPlaceholder: 'Saisissez le code ou le code de récupération',
    verifyMFA: 'Vérifier et se connecter',
    backToLogin: 'Retour à la connexion',
    mfaVerificationFailed: 'Échec de la vérification. Veuillez réessayer.',
  },

  ru: {
    title: 'GenAI Ассистент',
    subtitle: 'Ваш интеллектуальный помощник для работы и обучения.',
    email: 'Электронная почта',
    password: 'Пароль',
    emailPlaceholder: 'Введите электронную почту',
    passwordPlaceholder: 'Введите пароль',
    login: 'Войти',
    register: 'Создать аккаунт',
    registrationSuccess: 'Регистрация прошла успешно. Теперь вы можете войти.',
    darkMode: 'Темный режим',
    lightMode: 'Светлый режим',
    language: 'Язык',

    mfaTitle: 'Многофакторная аутентификация',
    mfaDescription: 'Введите код из приложения-аутентификатора или код восстановления.',
    mfaCode: 'Код подтверждения',
    mfaPlaceholder: 'Введите код или код восстановления',
    verifyMFA: 'Подтвердить и войти',
    backToLogin: 'Вернуться ко входу',
    mfaVerificationFailed: 'Ошибка проверки. Пожалуйста, попробуйте снова.',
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

  const [isLoading, setIsLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')

  // MFA challenge state
  const [challengeToken, setChallengeToken] = useState('')
  const [verificationCode, setVerificationCode] = useState('')

  const navigate = useNavigate()
  const location = useLocation()

  // Read registration success message from RegisterPage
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

  // First authentication step: email and password
  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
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

        console.log('Login successful!')

        navigate('/chat')
        return
      }

      // MFA login: password verified, but MFA is still required.
      // Keep the challenge token in component state only.
      sessionStorage.removeItem('access_token')

      setChallengeToken(result.challenge_token)
      setVerificationCode('')
      setPassword('')

    } catch (error) {
      sessionStorage.removeItem('access_token')

      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'An unexpected error occurred.'
      )
    } finally {
      setIsLoading(false)
    }
  }

  // Second authentication step: authenticator or recovery code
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

      console.log('MFA login successful!')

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

  // Return to the password login screen
  const handleBackToLogin = () => {
    setChallengeToken('')
    setVerificationCode('')
    setErrorMessage('')
  }

  return (
    <div className={`login-container ${isDarkMode ? 'dark' : ''}`}>
      {/* Right login panel */}
      <div className="login-box">

        {/* Top toolbar */}
        <div className="login-toolbar">

          {/* Language selector */}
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

          {/* Dark mode toggle */}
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

        {/* Subtitle */}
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
          /* First step: email and password */
          <>
            <form onSubmit={handleSubmit}>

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
                  required
                  disabled={isLoading}
                />
              </div>

              <div className="form-group">
                <label htmlFor="password">
                  {t.password}
                </label>

                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder={t.passwordPlaceholder}
                  autoComplete="current-password"
                  required
                  disabled={isLoading}
                />
              </div>

              <button
                type="submit"
                className="login-button"
                disabled={isLoading}
              >
                {isLoading ? 'Logging in...' : t.login}
              </button>

            </form>

            {isSSOEnabled && (
              <>
                <div className="sso-divider">
                  <span>OR</span>
                </div>

                <button
                  type="button"
                  className="sso-button"
                  onClick={startSSOLogin}
                  disabled={isLoading}
                >
                  Continue with SSO
                </button>
              </>
            )}

            <button
              type="button"
              className="register-link"
              onClick={() => navigate('/register')}
            >
              {t.register}
            </button>
          </>
        ) : (
          /* Second step: MFA verification */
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
                disabled={isLoading || verificationCode.trim().length < 6}
              >
                {isLoading ? 'Verifying...' : t.verifyMFA}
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