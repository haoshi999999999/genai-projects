import { useState, useEffect, type FormEvent } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'

import {
  loginUser,
  loginMFA,
  getLoginPolicy,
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
    continue: 'Continue',
    login: 'Sign In',
    back: 'Back',
    register: 'Create an account',
    registrationSuccess: 'Registration successful. You can now log in.',
    darkMode: 'Dark Mode',
    lightMode: 'Light Mode',
    language: 'Language',
    or: 'OR',
    ssoUnavailable: 'SSO is required for this account, but SSO login is currently unavailable. Please contact your administrator.',
    emailRequired: 'Please enter a valid email address.',
    loginOptionsError: 'Unable to determine login options. Please try again.',
    mfaTitle: 'Multi-Factor Authentication',
    mfaDescription: 'Enter the verification code from your authenticator app or use a recovery code.',
    mfaCode: 'Verification Code',
    mfaPlaceholder: 'Enter authenticator or recovery code',
    verifyMFA: 'Verify and Login',
    backToLogin: 'Back to Login',
    mfaVerificationFailed: 'MFA verification failed. Please try again.',
  },

  'zh-CN': {
    title: 'ç”Ÿæˆå¼ AI åŠ©æ‰‹',
    subtitle: 'æ‚¨çš„å·¥ä½œä¸Žå­¦ä¹ æ™ºèƒ½åŠ©æ‰‹ã€‚',
    email: 'é‚®ç®±',
    password: 'å¯†ç ',
    emailPlaceholder: 'è¯·è¾“å…¥é‚®ç®±',
    passwordPlaceholder: 'è¯·è¾“å…¥å¯†ç ',
    continue: 'ç»§ç»­',
    login: 'ç™»å½•',
    back: 'è¿”å›ž',
    register: 'åˆ›å»ºè´¦æˆ·',
    registrationSuccess: 'æ³¨å†ŒæˆåŠŸï¼çŽ°åœ¨å¯ä»¥ç™»å½•äº†ã€‚',
    darkMode: 'æ·±è‰²æ¨¡å¼',
    lightMode: 'æµ…è‰²æ¨¡å¼',
    language: 'è¯­è¨€',
    or: 'æˆ–',
    ssoUnavailable: 'æ­¤è´¦æˆ·å¿…é¡»ä½¿ç”¨å•ç‚¹ç™»å½•ï¼Œä½†å½“å‰æ— æ³•ä½¿ç”¨ SSOã€‚è¯·è”ç³»ç®¡ç†å‘˜ã€‚',
    emailRequired: 'è¯·è¾“å…¥æœ‰æ•ˆçš„ç”µå­é‚®ä»¶åœ°å€ã€‚',
    loginOptionsError: 'æ— æ³•ç¡®å®šç™»å½•æ–¹å¼ï¼Œè¯·é‡è¯•ã€‚',
    mfaTitle: 'å¤šé‡èº«ä»½éªŒè¯',
    mfaDescription: 'è¯·è¾“å…¥èº«ä»½éªŒè¯å™¨åº”ç”¨ä¸­çš„éªŒè¯ç ï¼Œæˆ–ä½¿ç”¨æ¢å¤ä»£ç ã€‚',
    mfaCode: 'éªŒè¯ç ',
    mfaPlaceholder: 'è¯·è¾“å…¥éªŒè¯ç æˆ–æ¢å¤ä»£ç ',
    verifyMFA: 'éªŒè¯å¹¶ç™»å½•',
    backToLogin: 'è¿”å›žç™»å½•',
    mfaVerificationFailed: 'å¤šé‡èº«ä»½éªŒè¯å¤±è´¥ï¼Œè¯·é‡è¯•ã€‚',
  },

  'zh-TW': {
    title: 'ç”Ÿæˆå¼ AI åŠ©ç†',
    subtitle: 'æ‚¨çš„å·¥ä½œèˆ‡å­¸ç¿’æ™ºæ…§åŠ©ç†ã€‚',
    email: 'é›»å­éƒµä»¶',
    password: 'å¯†ç¢¼',
    emailPlaceholder: 'è«‹è¼¸å…¥é›»å­éƒµä»¶',
    passwordPlaceholder: 'è«‹è¼¸å…¥å¯†ç¢¼',
    continue: 'ç¹¼çºŒ',
    login: 'ç™»å…¥',
    back: 'è¿”å›ž',
    register: 'å»ºç«‹å¸³æˆ¶',
    registrationSuccess: 'è¨»å†ŠæˆåŠŸï¼ç¾åœ¨å¯ä»¥ç™»å…¥äº†ã€‚',
    darkMode: 'æ·±è‰²æ¨¡å¼',
    lightMode: 'æ·ºè‰²æ¨¡å¼',
    language: 'èªžè¨€',
    or: 'æˆ–',
    ssoUnavailable: 'æ­¤å¸³æˆ¶å¿…é ˆä½¿ç”¨å–®ä¸€ç™»å…¥ï¼Œä½†ç›®å‰ç„¡æ³•ä½¿ç”¨ SSOã€‚è«‹è¯çµ¡ç®¡ç†å“¡ã€‚',
    emailRequired: 'è«‹è¼¸å…¥æœ‰æ•ˆçš„é›»å­éƒµä»¶åœ°å€ã€‚',
    loginOptionsError: 'ç„¡æ³•åˆ¤æ–·ç™»å…¥æ–¹å¼ï¼Œè«‹é‡è©¦ã€‚',
    mfaTitle: 'å¤šé‡èº«åˆ†é©—è­‰',
    mfaDescription: 'è«‹è¼¸å…¥é©—è­‰å™¨æ‡‰ç”¨ç¨‹å¼ä¸­çš„é©—è­‰ç¢¼ï¼Œæˆ–ä½¿ç”¨å¾©åŽŸä»£ç¢¼ã€‚',
    mfaCode: 'é©—è­‰ç¢¼',
    mfaPlaceholder: 'è«‹è¼¸å…¥é©—è­‰ç¢¼æˆ–å¾©åŽŸä»£ç¢¼',
    verifyMFA: 'é©—è­‰ä¸¦ç™»å…¥',
    backToLogin: 'è¿”å›žç™»å…¥',
    mfaVerificationFailed: 'å¤šé‡èº«åˆ†é©—è­‰å¤±æ•—ï¼Œè«‹é‡è©¦ã€‚',
  },

  de: {
    title: 'GenAI-Assistent',
    subtitle: 'Ihr intelligenter Assistent fÃ¼r Arbeit und Lernen.',
    email: 'E-Mail',
    password: 'Passwort',
    emailPlaceholder: 'E-Mail eingeben',
    passwordPlaceholder: 'Passwort eingeben',
    continue: 'Weiter',
    login: 'Anmelden',
    back: 'ZurÃ¼ck',
    register: 'Konto erstellen',
    registrationSuccess: 'Registrierung erfolgreich. Sie kÃ¶nnen sich jetzt anmelden.',
    darkMode: 'Dunkelmodus',
    lightMode: 'Hellmodus',
    language: 'Sprache',
    or: 'ODER',
    ssoUnavailable: 'FÃ¼r dieses Konto ist SSO erforderlich, aber die SSO-Anmeldung ist derzeit nicht verfÃ¼gbar. Bitte wenden Sie sich an Ihren Administrator.',
    emailRequired: 'Bitte geben Sie eine gÃ¼ltige E-Mail-Adresse ein.',
    loginOptionsError: 'Anmeldeoptionen konnten nicht ermittelt werden. Bitte versuchen Sie es erneut.',
    mfaTitle: 'Mehrstufige Authentifizierung',
    mfaDescription: 'Geben Sie den Code aus Ihrer Authenticator-App oder einen Wiederherstellungscode ein.',
    mfaCode: 'BestÃ¤tigungscode',
    mfaPlaceholder: 'Authentifizierungscode oder Wiederherstellungscode eingeben',
    verifyMFA: 'BestÃ¤tigen und anmelden',
    backToLogin: 'ZurÃ¼ck zur Anmeldung',
    mfaVerificationFailed: 'Authentifizierung fehlgeschlagen. Bitte versuchen Sie es erneut.',
  },

  fr: {
    title: 'Assistant GenAI',
    subtitle: 'Votre assistant intelligent pour le travail et lâ€™apprentissage.',
    email: 'E-mail',
    password: 'Mot de passe',
    emailPlaceholder: 'Entrez votre e-mail',
    passwordPlaceholder: 'Entrez votre mot de passe',
    continue: 'Continuer',
    login: 'Connexion',
    back: 'Retour',
    register: 'CrÃ©er un compte',
    registrationSuccess: 'Inscription rÃ©ussie. Vous pouvez maintenant vous connecter.',
    darkMode: 'Mode sombre',
    lightMode: 'Mode clair',
    language: 'Langue',
    or: 'OU',
    ssoUnavailable: 'La connexion SSO est obligatoire pour ce compte, mais elle est actuellement indisponible. Veuillez contacter votre administrateur.',
    emailRequired: 'Veuillez saisir une adresse e-mail valide.',
    loginOptionsError: 'Impossible de dÃ©terminer les options de connexion. Veuillez rÃ©essayer.',
    mfaTitle: 'Authentification multifacteur',
    mfaDescription: 'Saisissez le code de votre application dâ€™authentification ou un code de rÃ©cupÃ©ration.',
    mfaCode: 'Code de vÃ©rification',
    mfaPlaceholder: 'Saisissez le code ou le code de rÃ©cupÃ©ration',
    verifyMFA: 'VÃ©rifier et se connecter',
    backToLogin: 'Retour Ã  la connexion',
    mfaVerificationFailed: 'Ã‰chec de la vÃ©rification. Veuillez rÃ©essayer.',
  },

  ru: {
    title: 'GenAI ÐÑÑÐ¸ÑÑ‚ÐµÐ½Ñ‚',
    subtitle: 'Ð’Ð°Ñˆ Ð¸Ð½Ñ‚ÐµÐ»Ð»ÐµÐºÑ‚ÑƒÐ°Ð»ÑŒÐ½Ñ‹Ð¹ Ð¿Ð¾Ð¼Ð¾Ñ‰Ð½Ð¸Ðº Ð´Ð»Ñ Ñ€Ð°Ð±Ð¾Ñ‚Ñ‹ Ð¸ Ð¾Ð±ÑƒÑ‡ÐµÐ½Ð¸Ñ.',
    email: 'Ð­Ð»ÐµÐºÑ‚Ñ€Ð¾Ð½Ð½Ð°Ñ Ð¿Ð¾Ñ‡Ñ‚Ð°',
    password: 'ÐŸÐ°Ñ€Ð¾Ð»ÑŒ',
    emailPlaceholder: 'Ð’Ð²ÐµÐ´Ð¸Ñ‚Ðµ ÑÐ»ÐµÐºÑ‚Ñ€Ð¾Ð½Ð½ÑƒÑŽ Ð¿Ð¾Ñ‡Ñ‚Ñƒ',
    passwordPlaceholder: 'Ð’Ð²ÐµÐ´Ð¸Ñ‚Ðµ Ð¿Ð°Ñ€Ð¾Ð»ÑŒ',
    continue: 'ÐŸÑ€Ð¾Ð´Ð¾Ð»Ð¶Ð¸Ñ‚ÑŒ',
    login: 'Ð’Ð¾Ð¹Ñ‚Ð¸',
    back: 'ÐÐ°Ð·Ð°Ð´',
    register: 'Ð¡Ð¾Ð·Ð´Ð°Ñ‚ÑŒ Ð°ÐºÐºÐ°ÑƒÐ½Ñ‚',
    registrationSuccess: 'Ð ÐµÐ³Ð¸ÑÑ‚Ñ€Ð°Ñ†Ð¸Ñ Ð¿Ñ€Ð¾ÑˆÐ»Ð° ÑƒÑÐ¿ÐµÑˆÐ½Ð¾. Ð¢ÐµÐ¿ÐµÑ€ÑŒ Ð²Ñ‹ Ð¼Ð¾Ð¶ÐµÑ‚Ðµ Ð²Ð¾Ð¹Ñ‚Ð¸.',
    darkMode: 'Ð¢ÐµÐ¼Ð½Ñ‹Ð¹ Ñ€ÐµÐ¶Ð¸Ð¼',
    lightMode: 'Ð¡Ð²ÐµÑ‚Ð»Ñ‹Ð¹ Ñ€ÐµÐ¶Ð¸Ð¼',
    language: 'Ð¯Ð·Ñ‹Ðº',
    or: 'Ð˜Ð›Ð˜',
    ssoUnavailable: 'Ð”Ð»Ñ ÑÑ‚Ð¾Ð¹ ÑƒÑ‡ÐµÑ‚Ð½Ð¾Ð¹ Ð·Ð°Ð¿Ð¸ÑÐ¸ Ñ‚Ñ€ÐµÐ±ÑƒÐµÑ‚ÑÑ SSO, Ð½Ð¾ Ð²Ñ…Ð¾Ð´ Ñ‡ÐµÑ€ÐµÐ· SSO ÑÐµÐ¹Ñ‡Ð°Ñ Ð½ÐµÐ´Ð¾ÑÑ‚ÑƒÐ¿ÐµÐ½. ÐžÐ±Ñ€Ð°Ñ‚Ð¸Ñ‚ÐµÑÑŒ Ðº Ð°Ð´Ð¼Ð¸Ð½Ð¸ÑÑ‚Ñ€Ð°Ñ‚Ð¾Ñ€Ñƒ.',
    emailRequired: 'Ð’Ð²ÐµÐ´Ð¸Ñ‚Ðµ Ð´ÐµÐ¹ÑÑ‚Ð²Ð¸Ñ‚ÐµÐ»ÑŒÐ½Ñ‹Ð¹ Ð°Ð´Ñ€ÐµÑ ÑÐ»ÐµÐºÑ‚Ñ€Ð¾Ð½Ð½Ð¾Ð¹ Ð¿Ð¾Ñ‡Ñ‚Ñ‹.',
    loginOptionsError: 'ÐÐµ ÑƒÐ´Ð°Ð»Ð¾ÑÑŒ Ð¾Ð¿Ñ€ÐµÐ´ÐµÐ»Ð¸Ñ‚ÑŒ ÑÐ¿Ð¾ÑÐ¾Ð± Ð²Ñ…Ð¾Ð´Ð°. ÐŸÐ¾Ð¿Ñ€Ð¾Ð±ÑƒÐ¹Ñ‚Ðµ ÐµÑ‰Ðµ Ñ€Ð°Ð·.',
    mfaTitle: 'ÐœÐ½Ð¾Ð³Ð¾Ñ„Ð°ÐºÑ‚Ð¾Ñ€Ð½Ð°Ñ Ð°ÑƒÑ‚ÐµÐ½Ñ‚Ð¸Ñ„Ð¸ÐºÐ°Ñ†Ð¸Ñ',
    mfaDescription: 'Ð’Ð²ÐµÐ´Ð¸Ñ‚Ðµ ÐºÐ¾Ð´ Ð¸Ð· Ð¿Ñ€Ð¸Ð»Ð¾Ð¶ÐµÐ½Ð¸Ñ-Ð°ÑƒÑ‚ÐµÐ½Ñ‚Ð¸Ñ„Ð¸ÐºÐ°Ñ‚Ð¾Ñ€Ð° Ð¸Ð»Ð¸ ÐºÐ¾Ð´ Ð²Ð¾ÑÑÑ‚Ð°Ð½Ð¾Ð²Ð»ÐµÐ½Ð¸Ñ.',
    mfaCode: 'ÐšÐ¾Ð´ Ð¿Ð¾Ð´Ñ‚Ð²ÐµÑ€Ð¶Ð´ÐµÐ½Ð¸Ñ',
    mfaPlaceholder: 'Ð’Ð²ÐµÐ´Ð¸Ñ‚Ðµ ÐºÐ¾Ð´ Ð¸Ð»Ð¸ ÐºÐ¾Ð´ Ð²Ð¾ÑÑÑ‚Ð°Ð½Ð¾Ð²Ð»ÐµÐ½Ð¸Ñ',
    verifyMFA: 'ÐŸÐ¾Ð´Ñ‚Ð²ÐµÑ€Ð´Ð¸Ñ‚ÑŒ Ð¸ Ð²Ð¾Ð¹Ñ‚Ð¸',
    backToLogin: 'Ð’ÐµÑ€Ð½ÑƒÑ‚ÑŒÑÑ ÐºÐ¾ Ð²Ñ…Ð¾Ð´Ñƒ',
    mfaVerificationFailed: 'ÐžÑˆÐ¸Ð±ÐºÐ° Ð¿Ñ€Ð¾Ð²ÐµÑ€ÐºÐ¸. ÐŸÐ¾Ð¶Ð°Ð»ÑƒÐ¹ÑÑ‚Ð°, Ð¿Ð¾Ð¿Ñ€Ð¾Ð±ÑƒÐ¹Ñ‚Ðµ ÑÐ½Ð¾Ð²Ð°.',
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

  const [isLoading, setIsLoading] = useState(false)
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

    setErrorMessage('')
    setIsLoading(true)

    try {
      const policy = await getLoginPolicy(normalizedEmail)

      setEmail(normalizedEmail)
      setSsoRequired(policy.sso_required)
      setSsoAvailable(policy.sso_available)
      setEmailVerified(true)
      setPassword('')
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

        console.log('Login successful!')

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
          : 'An unexpected error occurred.'
      )
    } finally {
      setIsLoading(false)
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

  // Return to the email step.
  const handleBackToEmail = () => {
    setEmailVerified(false)
    setSsoRequired(false)
    setSsoAvailable(false)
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
              <option value="zh-CN">ç®€ä½“ä¸­æ–‡</option>
              <option value="zh-TW">ç¹é«”ä¸­æ–‡</option>
              <option value="de">Deutsch</option>
              <option value="fr">FranÃ§ais</option>
              <option value="ru">Ð ÑƒÑÑÐºÐ¸Ð¹</option>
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
                    {isLoading ? 'Checking...' : t.continue}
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

                {!ssoRequired && (

                  /* Password authentication is allowed */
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
                      {isLoading ? 'Signing in...' : t.login}
                    </button>

                  </form>
                )}

                {/* SSO login is available when permitted by backend policy. */}
                {isSSOEnabled && ssoAvailable && (
                  <button
                    type="button"
                    className="sso-button"
                    onClick={startSSOLogin}
                    disabled={isLoading}
                  >
                    Continue with SSO
                  </button>
                )}

                {/* SSO is mandatory but unavailable for this account */}
                {ssoRequired && !ssoAvailable && (
                  <div className="error-message" role="alert">
                    {t.ssoUnavailable}
                  </div>
                )}

                <button
                  type="button"
                  className="register-link"
                  onClick={handleBackToEmail}
                  disabled={isLoading}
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