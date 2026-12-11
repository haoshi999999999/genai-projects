import { useEffect, useState } from 'react'

import {
  getAllUsers,
  getMyAccount,
  updateUserRole,
  deleteUser,
  resetUserMFA,
  updateUserStatus,
  type UserResponse,
} from '../services/api'

import PageNavigation from '../components/PageNavigation'

import './AdminUsersPage.css'

import { getSavedLanguage } from '../i18n/language'
import { adminUsersTranslations } from '../i18n/adminUsersTranslations'


function AdminUsersPage() {
  const [users, setUsers] = useState<UserResponse[]>([])
  const [currentUserId, setCurrentUserId] = useState<string | null>(null)

  // Filter values
  const [nameFilter, setNameFilter] = useState('')
  const [emailFilter, setEmailFilter] = useState('')

  const [roleFilter, setRoleFilter] = useState<
    'all' | 'user' | 'admin'
  >('all')

  const [statusFilter, setStatusFilter] = useState<
    'all' | 'created' | 'found' | 'updated'
  >('all')

  // Filter by application account status
  const [accountStatusFilter, setAccountStatusFilter] = useState<
    'all' | 'active' | 'disabled'
  >('all')

  const [roleChanges, setRoleChanges] = useState<
    Record<string, 'user' | 'admin'>
  >({})

  const [loading, setLoading] = useState(true)
  const [savingUserId, setSavingUserId] = useState<string | null>(null)
  const [resettingUserId, setResettingUserId] = useState<string | null>(null)
  const [updatingStatusUserId, setUpdatingStatusUserId] = useState<string | null>(null)

  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  const language = getSavedLanguage()
  const t = adminUsersTranslations[language]

  // Load all users and identify the authenticated administrator
  useEffect(() => {
    async function loadUsers() {
      try {
        const [usersData, currentUser] = await Promise.all([
          getAllUsers(),
          getMyAccount(),
        ])

        setUsers(usersData)
        setCurrentUserId(currentUser.user_id)

        const initialRoles: Record<string, 'user' | 'admin'> = {}

        usersData.forEach((user) => {
          initialRoles[user.user_id] = user.role
        })

        setRoleChanges(initialRoles)

      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : t.loadError
        )
      } finally {
        setLoading(false)
      }
    }

    void loadUsers()
  }, [t])

  // Handle role dropdown changes
  const handleRoleChange = (
    userId: string,
    newRole: 'user' | 'admin'
  ) => {
    setRoleChanges((previous) => ({
      ...previous,
      [userId]: newRole,
    }))

    setError(null)
    setSuccess(null)
  }

  // Save a user's new role
  const handleSaveRole = async (user: UserResponse) => {
    const newRole = roleChanges[user.user_id]

    if (newRole === user.role) {
      return
    }

    try {
      setSavingUserId(user.user_id)
      setError(null)
      setSuccess(null)

      const updatedUser = await updateUserRole(
        user.user_id,
        newRole
      )

      setUsers((previous) =>
        previous.map((item) =>
          item.user_id === updatedUser.user_id
            ? updatedUser
            : item
        )
      )

      setRoleChanges((previous) => ({
        ...previous,
        [updatedUser.user_id]: updatedUser.role,
      }))

      setSuccess(
        t.roleUpdateSuccess
          .replace('{email}', updatedUser.email)
          .replace(
            '{role}',
            updatedUser.role === 'admin' ? t.admin : t.user
          )
      )

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : t.roleUpdateError
      )
    } finally {
      setSavingUserId(null)
    }
  }

  // Enable or disable a user's application account
  const handleUpdateAccountStatus = async (user: UserResponse) => {
    if (user.user_id === currentUserId) {
      return
    }

    const newIsActive = !user.is_active

    if (!newIsActive) {
      const confirmed = window.confirm(
        t.disableConfirm.replace('{email}', user.email)
      )

      if (!confirmed) {
        return
      }
    }

    try {
      setUpdatingStatusUserId(user.user_id)
      setError(null)
      setSuccess(null)

      const updatedUser = await updateUserStatus(
        user.user_id,
        newIsActive
      )

      setUsers((previous) =>
        previous.map((item) =>
          item.user_id === updatedUser.user_id
            ? updatedUser
            : item
        )
      )

      setSuccess(
        t.accountStatusUpdateSuccess
          .replace('{email}', updatedUser.email)
          .replace(
            '{status}',
            updatedUser.is_active ? t.active : t.disabled
          )
      )
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : t.accountStatusUpdateError
      )
    } finally {
      setUpdatingStatusUserId(null)
    }
  }

  // Delete a user account
  const handleDeleteUser = async (user: UserResponse) => {
    const confirmed = window.confirm(
      t.deleteConfirm.replace('{email}', user.email)
    )

    if (!confirmed) {
      return
    }

    try {
      setError(null)
      setSuccess(null)

      await deleteUser(user.user_id)

      setUsers((previous) =>
        previous.filter((item) => item.user_id !== user.user_id)
      )

      setRoleChanges((previous) => {
        const updated = { ...previous }
        delete updated[user.user_id]
        return updated
      })

      setSuccess(
        t.deleteSuccess.replace('{email}', user.email)
      )

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : t.deleteError
      )
    }
  }

  // Reset another user's MFA
  const handleResetMFA = async (user: UserResponse) => {
    // Do not reset MFA if the user has not enabled it.
    if (!user.mfa_enabled) {
      return
    }

    // Prevent administrators from resetting their own MFA.
    if (user.user_id === currentUserId) {
      return
    }

    const confirmed = window.confirm(
      t.mfaResetConfirm.replace('{email}', user.email)
    )

    if (!confirmed) {
      return
    }

    try {
      setResettingUserId(user.user_id)
      setError(null)
      setSuccess(null)

      // Perform MFA reset
      await resetUserMFA(user.user_id)

      // Immediately update the local user state
      setUsers((previous) =>
        previous.map((item) =>
          item.user_id === user.user_id
            ? { ...item, mfa_enabled: false }
            : item
        )
      )

      setSuccess(
        t.mfaResetSuccess.replace('{email}', user.email)
      )

      // Refresh the user list separately
      try {
        const refreshedUsers = await getAllUsers()
        setUsers(refreshedUsers)
      } catch {
        console.warn(
          'MFA reset succeeded, but refreshing the user list failed.'
        )
      }

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : t.mfaResetError
      )
    } finally {
      setResettingUserId(null)
    }
  }

  // Apply filters to the user list
  const filteredUsers = users.filter((user) => {
    const fullName = [
      user.first_name,
      user.last_name,
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase()

    const matchesName = fullName.includes(
      nameFilter.toLowerCase()
    )

    const matchesEmail = user.email
      .toLowerCase()
      .includes(emailFilter.toLowerCase())

    const matchesRole =
      roleFilter === 'all' || user.role === roleFilter

    // Provisioning status: created, found, or updated.
    const matchesStatus =
      statusFilter === 'all' || user.status === statusFilter

    // Application account status: active or disabled.
    const matchesAccountStatus =
      accountStatusFilter === 'all' ||
      (accountStatusFilter === 'active' && user.is_active) ||
      (accountStatusFilter === 'disabled' && !user.is_active)

    return (
      matchesName &&
      matchesEmail &&
      matchesRole &&
      matchesStatus &&
      matchesAccountStatus
    )
  })

  return (
    <>
      <PageNavigation />

      <main className="admin-users-page">
        <h1>{t.title}</h1>

        <p className="admin-users-description">
          {t.description}
        </p>

        {loading && <p>{t.loading}</p>}

        {error && (
          <p className="admin-users-error" role="alert">
            {error}
          </p>
        )}

        {success && (
          <p className="admin-users-success" role="status">
            {success}
          </p>
        )}

        {!loading && (
          <div className="admin-users-table-container">
            <table className="admin-users-table">
              <thead>
                {/* Column headings */}
                <tr>
                  <th>{t.name}</th>
                  <th>{t.email}</th>
                  <th>{t.role}</th>
                  <th>{t.status}</th>
                  <th>{t.accountStatus}</th>
                  <th>{t.actions}</th>
                </tr>

                {/* Filter controls */}
                <tr className="admin-users-filter-row">
                  <th>
                    <input
                      type="search"
                      value={nameFilter}
                      onChange={(event) =>
                        setNameFilter(event.target.value)
                      }
                      placeholder={t.filterName}
                      aria-label={t.filterName}
                    />
                  </th>

                  <th>
                    <input
                      type="search"
                      value={emailFilter}
                      onChange={(event) =>
                        setEmailFilter(event.target.value)
                      }
                      placeholder={t.filterEmail}
                      aria-label={t.filterEmail}
                    />
                  </th>

                  <th>
                    <select
                      value={roleFilter}
                      onChange={(event) =>
                        setRoleFilter(
                          event.target.value as 'all' | 'user' | 'admin'
                        )
                      }
                      aria-label={t.role}
                    >
                      <option value="all">{t.allRoles}</option>
                      <option value="user">{t.user}</option>
                      <option value="admin">{t.admin}</option>
                    </select>
                  </th>

                  <th>
                    <select
                      value={statusFilter}
                      onChange={(event) =>
                        setStatusFilter(
                          event.target.value as
                            | 'all'
                            | 'created'
                            | 'found'
                            | 'updated'
                        )
                      }
                      aria-label={t.status}
                    >
                      <option value="all">{t.allStatuses}</option>
                      <option value="created">{t.statusCreated}</option>
                      <option value="found">{t.statusFound}</option>
                      <option value="updated">{t.statusUpdated}</option>
                    </select>
                  </th>

                  <th>
                    <select
                      value={accountStatusFilter}
                      onChange={(event) =>
                        setAccountStatusFilter(
                          event.target.value as
                            | 'all'
                            | 'active'
                            | 'disabled'
                        )
                      }
                      aria-label={t.accountStatus}
                    >
                      <option value="all">{t.allAccountStatuses}</option>
                      <option value="active">{t.active}</option>
                      <option value="disabled">{t.disabled}</option>
                    </select>
                  </th>

                  <th></th>
                </tr>
              </thead>

              <tbody>
                {filteredUsers.map((user) => {
                  const selectedRole = roleChanges[user.user_id]

                  const roleChanged = selectedRole !== user.role

                  const isSaving = savingUserId === user.user_id
                  const isResetting = resettingUserId === user.user_id
                  const isUpdatingStatus =
                    updatingStatusUserId === user.user_id

                  const isCurrentUser =
                    user.user_id === currentUserId

                  return (
                    <tr key={user.user_id}>
                      <td>
                        {[user.first_name, user.last_name]
                          .filter(Boolean)
                          .join(' ') || '—'}
                      </td>

                      <td>{user.email}</td>

                      <td>
                        <select
                          value={selectedRole ?? user.role}
                          onChange={(event) =>
                            handleRoleChange(
                              user.user_id,
                              event.target.value as 'user' | 'admin'
                            )
                          }
                          disabled={
                            isSaving || isResetting || isUpdatingStatus
                          }
                        >
                          <option value="user">{t.user}</option>
                          <option value="admin">{t.admin}</option>
                        </select>
                      </td>

                      <td>
                        {{
                          created: t.statusCreated,
                          found: t.statusFound,
                          updated: t.statusUpdated,
                        }[user.status] ?? user.status}
                      </td>

                      <td>
                        {user.is_active ? t.active : t.disabled}
                      </td>

                      <td>
                        <div className="admin-user-actions">

                          {/* Enable / Disable account */}
                          <button
                            type="button"
                            onClick={() => void handleUpdateAccountStatus(user)}
                            disabled={
                              isCurrentUser ||
                              isUpdatingStatus ||
                              isSaving ||
                              isResetting
                            }
                            title={
                              isCurrentUser
                                ? t.cannotChangeOwnStatus
                                : undefined
                            }
                          >
                            {isUpdatingStatus
                              ? t.updating
                              : user.is_active
                                ? t.disableAccount
                                : t.enableAccount}
                          </button>

                          {/* Save role */}
                          <button
                            type="button"
                            onClick={() => void handleSaveRole(user)}
                            disabled={
                              !roleChanged ||
                              isSaving ||
                              isResetting ||
                              isUpdatingStatus
                            }
                          >
                            {isSaving ? t.saving : t.save}
                          </button>

                          {/* Reset MFA */}
                          <button
                            type="button"
                            onClick={() => void handleResetMFA(user)}
                            disabled={
                              !user.mfa_enabled ||
                              isCurrentUser ||
                              isResetting ||
                              isSaving ||
                              isUpdatingStatus
                            }
                            title={
                              !user.mfa_enabled
                                ? 'MFA is not enabled for this user'
                                : isCurrentUser
                                  ? t.mfaResetSelf
                                  : undefined
                            }
                          >
                            {isResetting
                              ? t.mfaResetting
                              : t.resetMFA}
                          </button>

                          {/* Delete user */}
                          <button
                            type="button"
                            onClick={() => void handleDeleteUser(user)}
                            disabled={
                              isCurrentUser ||
                              isSaving ||
                              isResetting ||
                              isUpdatingStatus
                            }
                          >
                            {t.delete}
                          </button>

                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>

            {/* Clear filters */}
            <button
              type="button"
              onClick={() => {
                setNameFilter('')
                setEmailFilter('')
                setRoleFilter('all')
                setStatusFilter('all')
                setAccountStatusFilter('all')
              }}
              disabled={
                !nameFilter &&
                !emailFilter &&
                roleFilter === 'all' &&
                statusFilter === 'all' &&
                accountStatusFilter === 'all'
              }
            >
              {t.clearFilters}
            </button>

            {/* Empty-state message */}
            {filteredUsers.length === 0 && (
              <p>
                {users.length === 0
                  ? t.noUsers
                  : t.noMatchingUsers}
              </p>
            )}
          </div>
        )}
      </main>
    </>
  )
}

export default AdminUsersPage