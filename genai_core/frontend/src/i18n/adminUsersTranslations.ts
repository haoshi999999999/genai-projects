import type { Language } from './language'

export const adminUsersTranslations = {
  en: {
    title: 'User Management',
    description: 'Manage registered accounts and their access roles.',
    name: 'Name',
    email: 'Email',
    role: 'Role',
    status: 'Status',
    statusCreated: 'Created',
    statusFound: 'Found',
    statusUpdated: 'Updated',
    accountStatus: 'Account Status',

    // External identity status
    identityLinked: 'Identity Linked',
    identityNotLinked: 'Not Linked',
    identityLinkMissingWarning:
      'SSO identity is not linked. Allow password login to restore access.',

    // Authentication method
    ssoAccess: 'Authentication',
    enableSSO: 'Require SSO',
    disableSSO: 'Allow Password Login',
    ssoUpdateSuccess:
      'Successfully updated the authentication method for {email}: {status}.',
    ssoUpdateError: 'Failed to update the authentication method.',
    ssoDisableConfirm:
      'Are you sure you want to allow password login for {email}? This account will no longer require SSO.',
    ssoRequired: 'SSO Required',
    passwordLoginAllowed: 'Password Login Allowed',

    active: 'Active',
    disabled: 'Disabled',
    allAccountStatuses: 'All account statuses',
    enableAccount: 'Enable',
    disableAccount: 'Disable',
    updating: 'Updating...',
    disableConfirm:
      'Are you sure you want to disable {email}? This user will lose access to the application.',
    accountStatusUpdateSuccess:
      'Successfully updated the account status for {email}: {status}.',
    accountStatusUpdateError: 'Failed to update account status.',
    cannotChangeOwnStatus: 'You cannot disable your own account.',
    actions: 'Actions',
    user: 'User',
    admin: 'Admin',
    save: 'Save',
    saving: 'Saving...',
    delete: 'Delete',
    deleting: 'Deleting...',
    loading: 'Loading users...',
    loadError: 'Failed to load users.',
    noUsers: 'No users found.',
    filterName: 'Filter name',
    filterEmail: 'Filter email',
    allRoles: 'All roles',
    allStatuses: 'All statuses',
    noMatchingUsers: 'No matching users found.',
    clearFilters: 'Clear filters',
    deleteConfirm:
      'Are you sure you want to permanently delete the account for {email}? The GenAI Core user account, linked SSO identity, MFA settings, recovery codes, chat sessions, messages, and private documents will be removed. The user’s Keycloak account will NOT be deleted. This action cannot be undone.',
    deleteSuccess: 'Successfully deleted {email}.',
    deleteError: 'Failed to delete user.',
    roleUpdateSuccess: 'Successfully updated {email} to {role}.',
    roleUpdateError: 'Failed to update user role.',
    resetMFA: 'Reset MFA',
    mfaResetting: 'Resetting...',
    mfaResetConfirm:
      'Are you sure you want to reset MFA for {email}? Their authenticator and recovery codes will become invalid.',
    mfaResetSuccess: 'Successfully reset MFA for {email}.',
    mfaResetError: 'Failed to reset user MFA.',
    mfaResetSelf: 'You cannot reset your own MFA here.',
  },

  'zh-CN': {
    title: '用户管理',
    description: '管理已注册账户及其访问角色。',
    name: '姓名',
    email: '电子邮箱',
    role: '角色',
    status: '状态',
    statusCreated: '已创建',
    statusFound: '已找到',
    statusUpdated: '已更新',
    accountStatus: '账户状态',

    // External identity status
    identityLinked: '身份已关联',
    identityNotLinked: '未关联',
    identityLinkMissingWarning:
      'SSO 身份尚未关联。请允许密码登录以恢复访问。',

    // Authentication method
    ssoAccess: '身份验证方式',
    enableSSO: '要求使用 SSO',
    disableSSO: '允许密码登录',
    ssoUpdateSuccess: '已成功更新 {email} 的身份验证方式：{status}。',
    ssoUpdateError: '更新身份验证方式失败。',
    ssoDisableConfirm:
      '确定要允许 {email} 使用密码登录吗？该账户将不再强制要求使用 SSO。',
    ssoRequired: '必须使用 SSO',
    passwordLoginAllowed: '允许密码登录',

    active: '启用',
    disabled: '已停用',
    allAccountStatuses: '所有账户状态',
    enableAccount: '启用',
    disableAccount: '停用',
    updating: '更新中...',
    disableConfirm:
      '确定要停用 {email} 吗？该用户将无法继续访问此应用。',
    accountStatusUpdateSuccess:
      '已成功将 {email} 的账户状态更新为：{status}。',
    accountStatusUpdateError: '更新账户状态失败。',
    cannotChangeOwnStatus: '不能停用自己的账户。',
    actions: '操作',
    user: '普通用户',
    admin: '管理员',
    save: '保存',
    saving: '正在保存...',
    delete: '删除',
    deleting: '正在删除...',
    loading: '正在加载用户...',
    loadError: '加载用户失败。',
    noUsers: '没有找到用户。',
    filterName: '筛选姓名',
    filterEmail: '筛选邮箱',
    allRoles: '所有角色',
    allStatuses: '所有状态',
    noMatchingUsers: '没有找到符合条件的用户。',
    clearFilters: '清除筛选',
    deleteConfirm:
      '确定要永久删除 {email} 的账户吗？该用户在 GenAI Core 中的账户、关联的 SSO 身份、多重身份验证设置、恢复代码、聊天会话、消息和私人文档都将被删除。该用户的 Keycloak 账户不会被删除。此操作无法撤销。',
    deleteSuccess: '已成功删除 {email}。',
    deleteError: '删除用户失败。',
    roleUpdateSuccess: '已成功将 {email} 的角色更新为 {role}。',
    roleUpdateError: '更新用户角色失败。',
    resetMFA: '重置多重身份验证',
    mfaResetting: '正在重置...',
    mfaResetConfirm:
      '确定要重置 {email} 的多重身份验证吗？其身份验证器和恢复代码将失效。',
    mfaResetSuccess: '已成功重置 {email} 的多重身份验证。',
    mfaResetError: '重置用户多重身份验证失败。',
    mfaResetSelf: '您不能在此处重置自己的多重身份验证。',
  },

  'zh-TW': {
    title: '使用者管理',
    description: '管理已註冊帳戶及其存取角色。',
    name: '姓名',
    email: '電子郵件',
    role: '角色',
    status: '狀態',
    statusCreated: '已建立',
    statusFound: '已找到',
    statusUpdated: '已更新',
    accountStatus: '帳戶狀態',

    // External identity status
    identityLinked: '身分已連結',
    identityNotLinked: '未連結',
    identityLinkMissingWarning:
      'SSO 身分尚未連結。請允許密碼登入以恢復存取權限。',

    // Authentication method
    ssoAccess: '身分驗證方式',
    enableSSO: '要求使用 SSO',
    disableSSO: '允許密碼登入',
    ssoUpdateSuccess: '已成功更新 {email} 的身分驗證方式：{status}。',
    ssoUpdateError: '更新身分驗證方式失敗。',
    ssoDisableConfirm:
      '確定要允許 {email} 使用密碼登入嗎？此帳戶將不再強制要求使用 SSO。',
    ssoRequired: '必須使用 SSO',
    passwordLoginAllowed: '允許密碼登入',

    active: '啟用',
    disabled: '已停用',
    allAccountStatuses: '所有帳戶狀態',
    enableAccount: '啟用',
    disableAccount: '停用',
    updating: '更新中...',
    disableConfirm:
      '確定要停用 {email} 嗎？該使用者將無法繼續存取此應用程式。',
    accountStatusUpdateSuccess:
      '已成功將 {email} 的帳戶狀態更新為：{status}。',
    accountStatusUpdateError: '更新帳戶狀態失敗。',
    cannotChangeOwnStatus: '不能停用自己的帳戶。',
    actions: '操作',
    user: '一般使用者',
    admin: '管理員',
    save: '儲存',
    saving: '儲存中...',
    delete: '刪除',
    deleting: '正在刪除...',
    loading: '正在載入使用者...',
    loadError: '載入使用者失敗。',
    noUsers: '找不到使用者。',
    filterName: '篩選姓名',
    filterEmail: '篩選電子郵件',
    allRoles: '所有角色',
    allStatuses: '所有狀態',
    noMatchingUsers: '找不到符合條件的使用者。',
    clearFilters: '清除篩選',
    deleteConfirm:
      '確定要永久刪除 {email} 的帳戶嗎？該使用者在 GenAI Core 中的帳戶、關聯的 SSO 身分、多重要素驗證設定、復原代碼、聊天工作階段、訊息及私人文件都將被刪除。該使用者的 Keycloak 帳戶不會被刪除。此操作無法復原。',
    deleteSuccess: '已成功刪除 {email}。',
    deleteError: '刪除使用者失敗。',
    roleUpdateSuccess: '已成功將 {email} 的角色更新為 {role}。',
    roleUpdateError: '更新使用者角色失敗。',
    resetMFA: '重設多重要素驗證',
    mfaResetting: '正在重設...',
    mfaResetConfirm:
      '確定要重設 {email} 的多重要素驗證嗎？其驗證器和復原代碼將失效。',
    mfaResetSuccess: '已成功重設 {email} 的多重要素驗證。',
    mfaResetError: '重設使用者多重要素驗證失敗。',
    mfaResetSelf: '您不能在此處重設自己的多重要素驗證。',
  },

  de: {
    title: 'Benutzerverwaltung',
    description: 'Verwalten Sie registrierte Konten und deren Zugriffsrollen.',
    name: 'Name',
    email: 'E-Mail',
    role: 'Rolle',
    status: 'Status',
    statusCreated: 'Erstellt',
    statusFound: 'Gefunden',
    statusUpdated: 'Aktualisiert',
    accountStatus: 'Kontostatus',

    // External identity status
    identityLinked: 'Identität verknüpft',
    identityNotLinked: 'Nicht verknüpft',
    identityLinkMissingWarning:
      'Keine SSO-Identität verknüpft. Erlauben Sie die Passwortanmeldung, um den Zugriff wiederherzustellen.',

    // Authentication method
    ssoAccess: 'Authentifizierung',
    enableSSO: 'SSO erforderlich machen',
    disableSSO: 'Passwortanmeldung erlauben',
    ssoUpdateSuccess:
      'Die Authentifizierungsmethode für {email} wurde erfolgreich geändert: {status}.',
    ssoUpdateError:
      'Die Authentifizierungsmethode konnte nicht aktualisiert werden.',
    ssoDisableConfirm:
      'Möchten Sie die Passwortanmeldung für {email} wirklich erlauben? Für dieses Konto ist dann keine SSO-Anmeldung mehr erforderlich.',
    ssoRequired: 'SSO erforderlich',
    passwordLoginAllowed: 'Passwortanmeldung erlaubt',

    active: 'Aktiv',
    disabled: 'Deaktiviert',
    allAccountStatuses: 'Alle Kontostatus',
    enableAccount: 'Aktivieren',
    disableAccount: 'Deaktivieren',
    updating: 'Wird aktualisiert...',
    disableConfirm:
      'Möchten Sie {email} wirklich deaktivieren? Der Benutzer verliert den Zugriff auf die Anwendung.',
    accountStatusUpdateSuccess:
      'Der Kontostatus von {email} wurde erfolgreich geändert: {status}.',
    accountStatusUpdateError: 'Kontostatus konnte nicht aktualisiert werden.',
    cannotChangeOwnStatus: 'Sie können Ihr eigenes Konto nicht deaktivieren.',
    actions: 'Aktionen',
    user: 'Benutzer',
    admin: 'Administrator',
    save: 'Speichern',
    saving: 'Wird gespeichert...',
    delete: 'Löschen',
    deleting: 'Wird gelöscht...',
    loading: 'Benutzer werden geladen...',
    loadError: 'Benutzer konnten nicht geladen werden.',
    noUsers: 'Keine Benutzer gefunden.',
    filterName: 'Name filtern',
    filterEmail: 'E-Mail filtern',
    allRoles: 'Alle Rollen',
    allStatuses: 'Alle Status',
    noMatchingUsers: 'Keine passenden Benutzer gefunden.',
    clearFilters: 'Filter zurücksetzen',
    deleteConfirm:
      'Möchten Sie das Konto von {email} wirklich dauerhaft löschen? Das GenAI Core-Benutzerkonto, die verknüpfte SSO-Identität, MFA-Einstellungen, Wiederherstellungscodes, Chatsitzungen, Nachrichten und privaten Dokumente werden entfernt. Das Keycloak-Konto des Benutzers wird NICHT gelöscht. Diese Aktion kann nicht rückgängig gemacht werden.',
    deleteSuccess: '{email} wurde erfolgreich gelöscht.',
    deleteError: 'Benutzer konnte nicht gelöscht werden.',
    roleUpdateSuccess:
      'Die Rolle von {email} wurde erfolgreich auf {role} geändert.',
    roleUpdateError: 'Benutzerrolle konnte nicht aktualisiert werden.',
    resetMFA: 'MFA zurücksetzen',
    mfaResetting: 'Wird zurückgesetzt...',
    mfaResetConfirm:
      'Möchten Sie die MFA für {email} wirklich zurücksetzen? Authenticator und Wiederherstellungscodes werden ungültig.',
    mfaResetSuccess: 'MFA für {email} wurde erfolgreich zurückgesetzt.',
    mfaResetError: 'MFA des Benutzers konnte nicht zurückgesetzt werden.',
    mfaResetSelf: 'Sie können Ihre eigene MFA hier nicht zurücksetzen.',
  },

  fr: {
    title: 'Gestion des utilisateurs',
    description: 'Gérez les comptes enregistrés et leurs rôles d’accès.',
    name: 'Nom',
    email: 'E-mail',
    role: 'Rôle',
    status: 'Statut',
    statusCreated: 'Créé',
    statusFound: 'Trouvé',
    statusUpdated: 'Mis à jour',
    accountStatus: 'État du compte',

    // External identity status
    identityLinked: 'Identité liée',
    identityNotLinked: 'Non liée',
    identityLinkMissingWarning:
      'Aucune identité SSO liée. Autorisez la connexion par mot de passe pour rétablir l’accès.',

    // Authentication method
    ssoAccess: 'Authentification',
    enableSSO: 'Exiger le SSO',
    disableSSO: 'Autoriser la connexion par mot de passe',
    ssoUpdateSuccess:
      'La méthode d’authentification de {email} a été mise à jour : {status}.',
    ssoUpdateError:
      'Impossible de mettre à jour la méthode d’authentification.',
    ssoDisableConfirm:
      'Voulez-vous vraiment autoriser {email} à se connecter avec un mot de passe ? Le SSO ne sera plus obligatoire pour ce compte.',
    ssoRequired: 'SSO obligatoire',
    passwordLoginAllowed: 'Connexion par mot de passe autorisée',

    active: 'Actif',
    disabled: 'Désactivé',
    allAccountStatuses: 'Tous les états du compte',
    enableAccount: 'Activer',
    disableAccount: 'Désactiver',
    updating: 'Mise à jour...',
    disableConfirm:
      'Voulez-vous vraiment désactiver {email} ? Cet utilisateur perdra l’accès à l’application.',
    accountStatusUpdateSuccess:
      'L’état du compte de {email} a été mis à jour : {status}.',
    accountStatusUpdateError:
      'Impossible de mettre à jour l’état du compte.',
    cannotChangeOwnStatus: 'Vous ne pouvez pas désactiver votre propre compte.',
    actions: 'Actions',
    user: 'Utilisateur',
    admin: 'Administrateur',
    save: 'Enregistrer',
    saving: 'Enregistrement...',
    delete: 'Supprimer',
    deleting: 'Suppression...',
    loading: 'Chargement des utilisateurs...',
    loadError: 'Impossible de charger les utilisateurs.',
    noUsers: 'Aucun utilisateur trouvé.',
    filterName: 'Filtrer par nom',
    filterEmail: 'Filtrer par e-mail',
    allRoles: 'Tous les rôles',
    allStatuses: 'Tous les statuts',
    noMatchingUsers: 'Aucun utilisateur correspondant trouvé.',
    clearFilters: 'Effacer les filtres',
    deleteConfirm:
      'Voulez-vous vraiment supprimer définitivement le compte de {email} ? Le compte GenAI Core, l’identité SSO associée, les paramètres MFA, les codes de récupération, les sessions de chat, les messages et les documents privés seront supprimés. Le compte Keycloak de cet utilisateur ne sera PAS supprimé. Cette action est irréversible.',
    deleteSuccess: '{email} a été supprimé avec succès.',
    deleteError: 'Impossible de supprimer l’utilisateur.',
    roleUpdateSuccess:
      'Le rôle de {email} a été changé en {role} avec succès.',
    roleUpdateError:
      'Impossible de mettre à jour le rôle de l’utilisateur.',
    resetMFA: 'Réinitialiser la MFA',
    mfaResetting: 'Réinitialisation...',
    mfaResetConfirm:
      'Voulez-vous vraiment réinitialiser la MFA de {email} ? Son application d’authentification et ses codes de récupération seront invalidés.',
    mfaResetSuccess: 'La MFA de {email} a été réinitialisée avec succès.',
    mfaResetError: 'Impossible de réinitialiser la MFA de cet utilisateur.',
    mfaResetSelf: 'Vous ne pouvez pas réinitialiser votre propre MFA ici.',
  },

  ru: {
    title: 'Управление пользователями',
    description:
      'Управление зарегистрированными учетными записями и их ролями доступа.',
    name: 'Имя',
    email: 'Электронная почта',
    role: 'Роль',
    status: 'Статус',
    statusCreated: 'Создан',
    statusFound: 'Найден',
    statusUpdated: 'Обновлён',
    accountStatus: 'Статус учётной записи',

    // External identity status
    identityLinked: 'Идентификатор связан',
    identityNotLinked: 'Не связан',
    identityLinkMissingWarning:
      'Идентификатор SSO не связан. Разрешите вход по паролю, чтобы восстановить доступ.',

    // Authentication method
    ssoAccess: 'Способ аутентификации',
    enableSSO: 'Обязательный вход через SSO',
    disableSSO: 'Разрешить вход по паролю',
    ssoUpdateSuccess:
      'Способ аутентификации для {email} успешно обновлён: {status}.',
    ssoUpdateError: 'Не удалось обновить способ аутентификации.',
    ssoDisableConfirm:
      'Вы действительно хотите разрешить {email} вход по паролю? Для этой учётной записи вход через SSO больше не будет обязательным.',
    ssoRequired: 'Требуется вход через SSO',
    passwordLoginAllowed: 'Вход по паролю разрешён',

    active: 'Активна',
    disabled: 'Отключена',
    allAccountStatuses: 'Все статусы учётных записей',
    enableAccount: 'Включить',
    disableAccount: 'Отключить',
    updating: 'Обновление...',
    disableConfirm:
      'Вы действительно хотите отключить {email}? Пользователь потеряет доступ к приложению.',
    accountStatusUpdateSuccess:
      'Статус учётной записи {email} обновлён: {status}.',
    accountStatusUpdateError:
      'Не удалось обновить статус учётной записи.',
    cannotChangeOwnStatus:
      'Нельзя отключить собственную учётную запись.',
    actions: 'Действия',
    user: 'Пользователь',
    admin: 'Администратор',
    save: 'Сохранить',
    saving: 'Сохранение...',
    delete: 'Удалить',
    deleting: 'Удаление...',
    loading: 'Загрузка пользователей...',
    loadError: 'Не удалось загрузить пользователей.',
    noUsers: 'Пользователи не найдены.',
    filterName: 'Фильтр по имени',
    filterEmail: 'Фильтр по почте',
    allRoles: 'Все роли',
    allStatuses: 'Все статусы',
    noMatchingUsers: 'Подходящие пользователи не найдены.',
    clearFilters: 'Сбросить фильтры',
    deleteConfirm:
      'Вы действительно хотите навсегда удалить учётную запись пользователя {email}? Учётная запись GenAI Core, связанная идентификация SSO, настройки MFA, резервные коды, сеансы чата, сообщения и личные документы будут удалены. Учётная запись пользователя в Keycloak НЕ будет удалена. Это действие нельзя отменить.',
    deleteSuccess: '{email} успешно удален.',
    deleteError: 'Не удалось удалить пользователя.',
    roleUpdateSuccess:
      'Роль пользователя {email} успешно изменена на {role}.',
    roleUpdateError: 'Не удалось обновить роль пользователя.',
    resetMFA: 'Сбросить MFA',
    mfaResetting: 'Сброс...',
    mfaResetConfirm:
      'Вы действительно хотите сбросить MFA для {email}? Приложение-аутентификатор и резервные коды станут недействительными.',
    mfaResetSuccess: 'MFA для {email} успешно сброшена.',
    mfaResetError: 'Не удалось сбросить MFA пользователя.',
    mfaResetSelf: 'Здесь нельзя сбросить собственную MFA.',
  },
} satisfies Record<Language, Record<string, string>>