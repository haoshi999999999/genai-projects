// FastAPI backend URL from environment configuration
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL

if (!API_BASE_URL) {
  throw new Error('VITE_API_BASE_URL is not configured')
}

// ==================================================
// Request / Response Interfaces
// ==================================================

// Supported languages
export type SupportedLanguage =
  | 'en'
  | 'zh-CN'
  | 'zh-TW'
  | 'de'
  | 'fr'
  | 'ru'


// Login request structure
export interface LoginRequest {
  email: string
  password: string
}

// Normal login response when MFA is disabled
export interface LoginAccessTokenResponse {
  status: string
  access_token: string
  token_type: string
}

// Login response when MFA is enabled
export interface MFAChallengeResponse {
  status: string
  mfa_required: true
  challenge_token: string
  token_type: string
}

// Login can return either response
export type LoginResponse =
  | LoginAccessTokenResponse
  | MFAChallengeResponse

export interface LoginPolicyResponse {
  sso_required: boolean
  sso_available: boolean
  password_available: boolean
  passkey_available: boolean
}

// Request to complete MFA login
export interface MFALoginRequest {
  challenge_token: string
  code: string
}

// Successful MFA login response
export interface MFAAccessTokenResponse {
  status: string
  access_token: string
  token_type: string
}

// SSO one-time exchange response. The backend issues the
// GenAI Core token, never the Keycloak token.
export interface SSOExchangeResponse {
  status: 'authenticated' | 'mfa_required'
  mfa_required: boolean
  token_type: 'bearer'
  access_token?: string | null
  challenge_token?: string | null
}

// Register request structure
export interface RegisterRequest {
  email: string
  password: string
  first_name: string
  last_name: string
}

// Register response structure
export interface RegisterResponse {
  status: string
}

// Chat session structure
export interface SessionInfo {
  title: string
  persona: string
  last_activity: string | null
}

// Message structure
export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
}

// Create session response
export interface CreateSessionResponse {
  session_id: string
}

// Send message response
export interface SendMessageResponse {
  reply: string
}

// Translation response
export interface TranslateResponse {
  original_text: string
  translated_text: string
  target_language: SupportedLanguage
}

// ==================================================
// User Account Interfaces
// ==================================================

export interface UserResponse {
  user_id: string
  email: string
  first_name: string | null
  last_name: string | null
  role: 'user' | 'admin'
  status: string
  is_active: boolean
  mfa_enabled: boolean
  sso_access_allowed: boolean
  sso_required: boolean
  password_configured: boolean
  identity_linked: boolean
}

export interface UpdateUserRequest {
  first_name?: string
  last_name?: string
  password?: string
}

export interface DeleteUserResponse {
  email: string
  status: string
}

// Admin user management request
export interface UpdateUserRoleRequest {
  role: 'user' | 'admin'
}

// Admin user management response
export interface AdminUserListResponse extends Array<UserResponse> {}


export interface PasswordSetupLinkResponse {
  setup_url: string
  expires_at: string
}

export interface PasswordSetupCompleteResponse {
  message: string
}

// ==================================================
// Multi-Factor Authentication Interfaces
// ==================================================

export interface MFAStatusResponse {
  mfa_enabled: boolean
}

export interface MFAEnrollmentResponse {
  provisioning_uri: string
  expires_at: string
}

export interface MFAEnrollmentStatusResponse {
  status: string
  message: string
}

export interface RecoveryCodesResponse {
  recovery_codes: string[]
}

export interface PasskeySummary {
  passkey_id: string
  name: string
  created_at: string
  last_used_at: string | null
}

export interface PasskeyOptionsResponse {
  challenge_id: string
  options: Record<string, unknown>
}

export interface PasskeyListResponse {
  passkeys: PasskeySummary[]
}

export interface PasskeyCreatedResponse {
  status: string
  passkey: PasskeySummary
}

export interface PasskeyLoginResponse {
  status: string
  access_token: string
  token_type: string
}


// ==================================================
// Document Interfaces
// ==================================================

// Document upload request
export interface UploadDocumentRequest {
  file: File
  document_name?: string
  document_version?: string
  effective_date?: string
  authority?: string
  owner_department?: string
}

// Document upload response
export interface UploadDocumentResponse {
  status: string
  filename: string
  size: number

  metadata: {
    document_name: string
    document_version: string | null
    effective_date: string | null
    authority: string | null
    upload_date: string
    owner_department: string | null
  }

  message: string
}

// Individual document version
export interface DocumentVersion {
  version_id: string
  source: string | null
  document_name: string | null
  document_version: string
  version_status: string
  is_current: boolean
  effective_date: string | null
  authority: string | null
  owner_department: string | null
  file_hash: string | null
  upload_date: string | null
  chunks: number
}

// Logical document containing one or more versions
export interface DocumentInfo {
  document_id: string
  document_name: string
  store_type: 'shared' | 'private'
  is_shared: boolean
  versions: DocumentVersion[]
}

// Document list API response
export interface DocumentListResponse {
  status: string
  count: number
  documents: DocumentInfo[]
}

// ==================================================
// Helper Functions
// ==================================================

// Get JWT token from browser session
function getAuthHeaders(): HeadersInit {

  const token = sessionStorage.getItem('access_token')

  if (!token) {
    throw new Error('Authentication required. Please log in again.')
  }

  return {
    Authorization: `Bearer ${token}`,
  }
}


// ==================================================
// Login API
// ==================================================

export async function loginUser(
  credentials: LoginRequest
): Promise<LoginResponse> {

  const response = await fetch(`${API_BASE_URL}/login`, {
    method: 'POST',

    headers: {
      'Content-Type': 'application/json',
    },

    body: JSON.stringify(credentials),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Login failed. Please try again.'
    )
  }

  const data: LoginResponse = await response.json()

  return data
}

// Look up the authentication policy before displaying login options.
export async function getLoginPolicy(
  email: string
): Promise<LoginPolicyResponse> {

  const response = await fetch(
    `${API_BASE_URL}/auth/login-policy`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email }),
    }
  )

  if (!response.ok) {
    throw new Error('Unable to determine login options.')
  }

  return response.json()
}

// Complete MFA login using an authenticator or recovery code
export async function loginMFA(
  request: MFALoginRequest
): Promise<MFAAccessTokenResponse> {

  const response = await fetch(`${API_BASE_URL}/login/mfa`, {
    method: 'POST',

    headers: {
      'Content-Type': 'application/json',
    },

    body: JSON.stringify(request),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'MFA verification failed. Please try again.'
    )
  }

  return await response.json()
}

// ==================================================
// Single Sign-On API
// ==================================================

export const isSSOEnabled =
  import.meta.env.VITE_SSO_ENABLED === 'true'

// Start normal SSO using a browser navigation.
// Keycloak may reuse the existing authenticated session.
export function startSSOLogin(): void {
  // Clear the previous GenAI Core session before authenticating
  // a potentially different SSO identity.
  sessionStorage.removeItem('access_token')

  window.location.assign(`${API_BASE_URL}/auth/sso/login`)
}

// Exchange the backend's short-lived, one-time code for a
// GenAI Core access token or an MFA challenge.
export async function exchangeSSOCode(
  code: string
): Promise<SSOExchangeResponse> {
  const response = await fetch(`${API_BASE_URL}/auth/sso/exchange`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ code }),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(
      errorData?.detail || 'SSO authentication failed. Please try again.'
    )
  }

  return await response.json()
}


// Start linking the authenticated GenAI Core account to an SSO identity.
export async function startSSOLink(): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/auth/sso/link`, {
    method: 'POST',
    headers: getAuthHeaders(),
    credentials: 'include',
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(
      errorData?.detail || 'Failed to start SSO account linking.'
    )
  }

  const result: { authorization_url: string } = await response.json()

  if (!result.authorization_url) {
    throw new Error('The SSO response did not contain an authorization URL.')
  }

  // Preserve the existing GenAI Core access token.
  window.location.assign(result.authorization_url)
}


// ==================================================
// Register API
// ==================================================
export async function registerUser(
  user: RegisterRequest
): Promise<RegisterResponse> {

  const response = await fetch(`${API_BASE_URL}/register`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(user),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    let message = 'Registration failed. Please try again.'

    if (typeof errorData?.detail === 'string') {
      message = errorData.detail
    } else if (Array.isArray(errorData?.detail)) {
      message = errorData.detail
        .map((item: { msg?: string; loc?: (string | number)[] }) => {
          const field = item.loc?.at(-1)
          return field ? `${field}: ${item.msg}` : item.msg
        })
        .filter(Boolean)
        .join('; ')
    }

    throw new Error(message)
  }

  return await response.json()
}

// ==================================================
// Get Chat Sessions
// ==================================================

export async function getSessions(): Promise<Record<string, SessionInfo>> {

  const response = await fetch(`${API_BASE_URL}/session/list`, {
    method: 'GET',

    headers: getAuthHeaders(),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to retrieve chat sessions.'
    )
  }

  return await response.json()
}


// ==================================================
// Create New Chat Session
// ==================================================

export async function createSession(
  persona: string = 'default',
  title: string = 'New Chat'
): Promise<CreateSessionResponse> {

  const response = await fetch(`${API_BASE_URL}/session/create`, {
    method: 'POST',

    headers: {
      ...getAuthHeaders(),
      'Content-Type': 'application/json',
    },

    body: JSON.stringify({
      persona,
      title,
    }),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to create a new chat.'
    )
  }

  return await response.json()
}


// ==================================================
// Get Messages for a Chat Session
// ==================================================

export async function getMessages(
  sessionId: string
): Promise<ChatMessage[]> {

  const response = await fetch(
    `${API_BASE_URL}/messages/${sessionId}`,
    {
      method: 'GET',

      headers: getAuthHeaders(),
    }
  )

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to retrieve messages.'
    )
  }

  return await response.json()
}


// ==================================================
// Send Message to AI
// ==================================================

export async function sendMessage(
  sessionId: string,
  content: string
): Promise<SendMessageResponse> {

  const response = await fetch(`${API_BASE_URL}/message/send`, {
    method: 'POST',

    headers: {
      ...getAuthHeaders(),
      'Content-Type': 'application/json',
    },

    body: JSON.stringify({
      session_id: sessionId,
      content,
    }),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to send message.'
    )
  }

  return await response.json()
}


// ==================================================
// Upload Document
// ==================================================

export async function uploadDocument(
  request: UploadDocumentRequest
): Promise<UploadDocumentResponse> {

  const formData = new FormData()

  // Required file
  formData.append('file', request.file)

  // Optional document metadata
  if (request.document_name) {
    formData.append('document_name', request.document_name)
  }

  if (request.document_version) {
    formData.append('document_version', request.document_version)
  }

  if (request.effective_date) {
    formData.append('effective_date', request.effective_date)
  }

  if (request.authority) {
    formData.append('authority', request.authority)
  }

  if (request.owner_department) {
    formData.append('owner_department', request.owner_department)
  }

  const response = await fetch(`${API_BASE_URL}/documents/upload`, {
    method: 'POST',

    headers: getAuthHeaders(),

    body: formData,
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to upload document.'
    )
  }

  return await response.json()
}


// ==================================================
// Get Uploaded Documents
// ==================================================

export async function getDocuments(): Promise<DocumentListResponse> {

  const response = await fetch(`${API_BASE_URL}/documents/list`, {
    method: 'GET',

    headers: getAuthHeaders(),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to retrieve documents.'
    )
  }

  return await response.json()
}


// ==================================================
// Translate Text
// ==================================================

export async function translateText(
  text: string,
  targetLanguage: SupportedLanguage
): Promise<TranslateResponse> {

  // No API call is necessary when the target language is English
  if (targetLanguage === 'en') {
    return {
      original_text: text,
      translated_text: text,
      target_language: targetLanguage,
    }
  }

  const response = await fetch(`${API_BASE_URL}/translate`, {
    method: 'POST',

    headers: {
      ...getAuthHeaders(),
      'Content-Type': 'application/json',
    },

    body: JSON.stringify({
      text,
      target_language: targetLanguage,
    }),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to translate text.'
    )
  }

  return await response.json()
}

// ==================================================
// User Account APIs
// ==================================================

// Get authenticated user's account
export async function getMyAccount(): Promise<UserResponse> {

  const response = await fetch(`${API_BASE_URL}/users/me`, {
    method: 'GET',

    headers: getAuthHeaders(),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to retrieve account information.'
    )
  }

  return await response.json()
}


// Update authenticated user's password
export async function updateMyAccount(
  request: UpdateUserRequest
): Promise<UserResponse> {

  const response = await fetch(`${API_BASE_URL}/users/me`, {
    method: 'PATCH',

    headers: {
      ...getAuthHeaders(),
      'Content-Type': 'application/json',
    },

    body: JSON.stringify(request),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to update password.'
    )
  }

  return await response.json()
}


// Delete authenticated user's account
export async function deleteMyAccount(): Promise<DeleteUserResponse> {

  const response = await fetch(`${API_BASE_URL}/users/me`, {
    method: 'DELETE',

    headers: getAuthHeaders(),
  })

  if (!response.ok) {

    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to delete account.'
    )
  }

  return await response.json()
}

// Retrieve all users
export async function getAllUsers(): Promise<UserResponse[]> {

  const response = await fetch(`${API_BASE_URL}/users/`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to retrieve users.'
    )
  }

  return await response.json()
}

// change a user's role
export async function updateUserRole(
  userId: string,
  role: 'user' | 'admin'
): Promise<UserResponse> {

  const response = await fetch(
    `${API_BASE_URL}/users/${userId}/role`,
    {
      method: 'PATCH',
      headers: {
        ...getAuthHeaders(),
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ role }),
    }
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to update user role.'
    )
  }

  return await response.json()
}

// Update another user's account status (administrator only)
export async function updateUserStatus(
  userId: string,
  isActive: boolean
): Promise<UserResponse> {

  const response = await fetch(
    `${API_BASE_URL}/users/${userId}/status`,
    {
      method: 'PATCH',
      headers: {
        ...getAuthHeaders(),
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ is_active: isActive }),
    }
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to update user account status.'
    )
  }

  return await response.json()
}

// Update SSO access and requirement independently (administrator only)
export async function updateUserSSO(
  userId: string,
  ssoAccessAllowed: boolean,
  ssoRequired: boolean
): Promise<UserResponse> {

  const response = await fetch(
    `${API_BASE_URL}/users/${userId}/sso`,
    {
      method: 'PATCH',
      headers: {
        ...getAuthHeaders(),
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        sso_access_allowed: ssoAccessAllowed,
        sso_required: ssoRequired,
      }),
    }
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to update user SSO access.'
    )
  }

  return await response.json()
}

// delete another user's account
export async function deleteUser(
  userId: string
): Promise<DeleteUserResponse> {

  const response = await fetch(
    `${API_BASE_URL}/users/${userId}`,
    {
      method: 'DELETE',
      headers: getAuthHeaders(),
    }
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to delete user.'
    )
  }

  return await response.json()
}

// ==================================================
// Multi-Factor Authentication APIs
// ==================================================

// Get MFA status for the authenticated user
export async function getMFAStatus(): Promise<MFAStatusResponse> {
  const response = await fetch(`${API_BASE_URL}/mfa/status`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to retrieve MFA status.'
    )
  }

  return await response.json()
}

// Start MFA enrollment
export async function startMFAEnrollment(): Promise<MFAEnrollmentResponse> {
  const response = await fetch(`${API_BASE_URL}/mfa/enroll`, {
    method: 'POST',
    headers: getAuthHeaders(),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to start MFA enrollment.'
    )
  }

  return await response.json()
}

// Confirm MFA enrollment with a TOTP code
export async function confirmMFAEnrollment(
  code: string
): Promise<MFAEnrollmentStatusResponse> {
  const response = await fetch(`${API_BASE_URL}/mfa/confirm-enrollment`, {
    method: 'POST',
    headers: {
      ...getAuthHeaders(),
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ code }),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to confirm MFA enrollment.'
    )
  }

  return await response.json()
}

// Disable MFA using a fresh TOTP code
export async function disableMFA(
  code: string
): Promise<MFAEnrollmentStatusResponse> {
  const response = await fetch(`${API_BASE_URL}/mfa/disable`, {
    method: 'POST',
    headers: {
      ...getAuthHeaders(),
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ code }),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to disable MFA.'
    )
  }

  return await response.json()
}

// Regenerate recovery codes using a fresh TOTP code
export async function regenerateRecoveryCodes(
  code: string
): Promise<RecoveryCodesResponse> {
  const response = await fetch(
    `${API_BASE_URL}/mfa/recovery-codes/regenerate`,
    {
      method: 'POST',
      headers: {
        ...getAuthHeaders(),
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ code }),
    }
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to regenerate recovery codes.'
    )
  }

  return await response.json()
}

// Reset another user's MFA (administrator only)
export async function resetUserMFA(
  userId: string
): Promise<MFAEnrollmentStatusResponse> {
  const response = await fetch(
    `${API_BASE_URL}/mfa/admin-reset/${userId}`,
    {
      method: 'POST',
      headers: getAuthHeaders(),
    }
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to reset user MFA.'
    )
  }

  return await response.json()
}

// ==================================================
// Passkey / WebAuthn APIs
// ==================================================

export async function getPasskeys(): Promise<PasskeyListResponse> {
  const response = await fetch(`${API_BASE_URL}/passkeys`, {
    method: 'GET',
    headers: getAuthHeaders(),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(errorData?.detail || 'Failed to load passkeys.')
  }

  return await response.json()
}

export async function getPasskeyRegistrationOptions(): Promise<PasskeyOptionsResponse> {
  const response = await fetch(`${API_BASE_URL}/passkeys/registration/options`, {
    method: 'POST',
    headers: getAuthHeaders(),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(errorData?.detail || 'Could not start passkey setup.')
  }

  return await response.json()
}

export async function registerPasskey(
  request: {
    challenge_id: string
    credential: Record<string, unknown>
    name: string
  }
): Promise<PasskeyCreatedResponse> {
  const response = await fetch(`${API_BASE_URL}/passkeys/registration/verify`, {
    method: 'POST',
    headers: {
      ...getAuthHeaders(),
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(errorData?.detail || 'Could not register this passkey.')
  }

  return await response.json()
}

export async function getPasskeyAuthenticationOptions(
  email: string
): Promise<PasskeyOptionsResponse> {
  const response = await fetch(`${API_BASE_URL}/passkeys/authentication/options`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email }),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(errorData?.detail || 'Could not start passkey sign-in.')
  }

  return await response.json()
}

export async function authenticateWithPasskey(
  request: {
    challenge_id: string
    credential: Record<string, unknown>
  }
): Promise<PasskeyLoginResponse> {
  const response = await fetch(`${API_BASE_URL}/passkeys/authentication/verify`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(errorData?.detail || 'Passkey sign-in failed.')
  }

  return await response.json()
}

export async function deletePasskey(passkeyId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/passkeys/${passkeyId}`, {
    method: 'DELETE',
    headers: getAuthHeaders(),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(errorData?.detail || 'Could not remove this passkey.')
  }
}

// ==================================================
// Administrator Password Setup
// ==================================================

export async function createPasswordSetupLink(
  userId: string
): Promise<PasswordSetupLinkResponse> {
  const response = await fetch(
    `${API_BASE_URL}/users/${userId}/password-setup`,
    {
      method: 'POST',
      headers: getAuthHeaders(),
    }
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(
      errorData?.detail || 'Failed to generate password setup link.'
    )
  }

  return await response.json()
}

// Public one-time password setup completion. Intentionally unauthenticated.
export async function completePasswordSetup(
  token: string,
  password: string
): Promise<PasswordSetupCompleteResponse> {
  const response = await fetch(
    `${API_BASE_URL}/auth/password-setup/complete`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ token, password }),
    }
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(
      errorData?.detail || 'Failed to complete password setup.'
    )
  }

  return await response.json()
}

export async function createPasswordResetLink(
  userId: string
): Promise<PasswordSetupLinkResponse> {
  const response = await fetch(
    `${API_BASE_URL}/users/${userId}/password-reset`,
    {
      method: 'POST',
      headers: getAuthHeaders(),
    }
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)
    throw new Error(
      errorData?.detail || 'Failed to generate password reset link.'
    )
  }

  return await response.json()
}