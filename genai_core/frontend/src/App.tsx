import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from 'react-router-dom'

import type { ReactNode } from 'react'

import LoginPage from './pages/LoginPage'
import PasswordSetupPage from './pages/PasswordSetupPage'
import SSOCallbackPage from './pages/SSOCallbackPage'
import RegisterPage from './pages/RegisterPage'
import ChatPage from './pages/ChatPage'
import DocumentsPage from './pages/DocumentsPage'
import SettingsPage from './pages/SettingsPage'

import { useEffect, useState } from 'react'
import { getMyAccount } from './services/api'
import AdminUsersPage from './pages/AdminUsersPage'

// Protect pages that require authentication
function ProtectedRoute({ children }: { children: ReactNode }) {
  const token = sessionStorage.getItem('access_token')

  if (!token) {
    return <Navigate to="/" replace />
  }

  return children
}

function AdminRoute({ children }: { children: ReactNode }) {
  const [isAdmin, setIsAdmin] = useState<boolean | null>(null)
  const [verificationFailed, setVerificationFailed] = useState(false)

  useEffect(() => {
    let active = true

    async function verifyAdmin() {
      try {
        const user = await getMyAccount()

        if (active) {
          setIsAdmin(user.role === 'admin')
        }
      } catch {
        if (active) {
          setVerificationFailed(true)
        }
      }
    }

    void verifyAdmin()

    return () => {
      active = false
    }
  }, [])

  if (verificationFailed) {
    return <Navigate to="/" replace />
  }

  if (isAdmin === null) {
    return <p>Checking administrator access...</p>
  }

  if (!isAdmin) {
    return <Navigate to="/chat" replace />
  }

  return children
}

function App() {
  return (
    <BrowserRouter>
      <Routes>

        {/* Public Login Page */}
        <Route path="/" element={<LoginPage />} />

        {/* Public SSO callback */}
        <Route path="/sso/callback" element={<SSOCallbackPage />} />

        {/* Public one-time password setup */}
        <Route path="/password-setup" element={<PasswordSetupPage />} />

        {/* Public Registration Page */}
        <Route path="/register" element={<RegisterPage />} />

        {/* Protected Chat Page */}
        <Route
          path="/chat"
          element={
            <ProtectedRoute>
              <ChatPage />
            </ProtectedRoute>
          }
        />

        {/* Protected Documents Page */}
        <Route
          path="/documents"
          element={
            <ProtectedRoute>
              <DocumentsPage />
            </ProtectedRoute>
          }
        />

        {/* Protected Settings Page */}
        <Route
          path="/settings"
          element={
            <ProtectedRoute>
              <SettingsPage />
            </ProtectedRoute>
          }
        />
                {/* Protected Admin User Management Page */}
        <Route
          path="/admin/users"
          element={
            <ProtectedRoute>
              <AdminRoute>
                <AdminUsersPage />
              </AdminRoute>
            </ProtectedRoute>
          }
        />
        {/* Redirect unknown URLs */}
        <Route path="*" element={<Navigate to="/" replace />} />

      </Routes>
    </BrowserRouter>
  )
}

export default App