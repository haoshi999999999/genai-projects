import { useNavigate, useLocation } from 'react-router-dom'
import { useEffect, useState } from 'react'

import { getSavedLanguage } from '../i18n/language'
import { navigationTranslations } from '../i18n/navigationTranslations'
import { getMyAccount } from '../services/api'

import './PageNavigation.css'

interface PageNavigationProps {
  logoutLabel?: string
}

function PageNavigation({ logoutLabel }: PageNavigationProps) {
  const navigate = useNavigate()
  const location = useLocation()

  const language = getSavedLanguage()
  const t = navigationTranslations[language]

  const [isAdmin, setIsAdmin] = useState(false)

  useEffect(() => {
    async function loadCurrentUser() {
      try {
        const user = await getMyAccount()
        setIsAdmin(user.role === 'admin')
      } catch {
        setIsAdmin(false)
      }
    }

    void loadCurrentUser()
  }, [])

  const translatedLogoutLabel = logoutLabel ?? t.logout

  const handleLogout = () => {
    sessionStorage.removeItem('access_token')
    navigate('/', { replace: true })
  }

  return (
    <nav className="page-navigation">
      <div className="navigation-brand">GenAI Assistant</div>

      <div className="navigation-links">
        <button
          type="button"
          className={
            location.pathname === '/chat'
              ? 'navigation-link active'
              : 'navigation-link'
          }
          onClick={() => navigate('/chat')}
        >
          {t.chat}
        </button>

        <button
          type="button"
          className={
            location.pathname === '/documents'
              ? 'navigation-link active'
              : 'navigation-link'
          }
          onClick={() => navigate('/documents')}
        >
          {t.documents}
        </button>

        <button
          type="button"
          className={
            location.pathname === '/settings'
              ? 'navigation-link active'
              : 'navigation-link'
          }
          onClick={() => navigate('/settings')}
        >
          {t.settings}
        </button>

        {isAdmin && (
          <button
            type="button"
            className={
              location.pathname === '/admin/users'
                ? 'navigation-link active'
                : 'navigation-link'
            }
            onClick={() => navigate('/admin/users')}
          >
            {t.admin}
          </button>
        )}
      </div>

      <button
        type="button"
        className="logout-button"
        onClick={handleLogout}
      >
        {translatedLogoutLabel}
      </button>
    </nav>
  )
}

export default PageNavigation