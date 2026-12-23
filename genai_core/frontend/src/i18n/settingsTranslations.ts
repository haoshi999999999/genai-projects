import type { Language } from './language'

export const settingsTranslations = {
  en: {
    title: 'Account Settings',
    description: 'Manage your account information and security.',
    accountSection: 'Account Information',
    email: 'Email Address',
    firstName: 'First Name',
    lastName: 'Last Name',
    saveChanges: 'Save Changes',
    savingProfile: 'Saving...',
    profileUpdated: 'Profile updated successfully.',
    profileUpdateError: 'Failed to update profile.',
    nameRequired: 'First and last name are required.',
    nameTooLong: 'Names cannot exceed 100 characters.',
    loading: 'Loading account information...',
    loadError: 'Failed to load account information.',
    passwordSection: 'Change Password',
    passwordDescription: 'Enter your new password below.',
    passwordPolicy: 'Use 15–128 characters. Avoid common passwords.',
    newPassword: 'New Password',
    confirmPassword: 'Confirm New Password',
    updatePassword: 'Update Password',
    updating: 'Updating...',
    passwordRequired: 'Please enter your new password.',
    passwordMismatch: 'Passwords do not match.',
    passwordUpdated: 'Password updated successfully.',
    passwordUpdateError: 'Failed to update password.',

    // SSO Identity Linking
    ssoSection: 'SSO Identity',
    ssoDescription:
      'Link your GenAI Core account to an external SSO identity. You will be asked to authenticate with your SSO provider.',
    ssoLinked: 'Your account is linked to an SSO identity.',
    ssoNotLinked: 'No SSO identity is linked to this account.',
    linkSSOAccount: 'Link SSO Account',
    linkingSSO: 'Redirecting to your SSO provider...',
    ssoLinkSuccess: 'Your SSO identity was linked successfully.',
    ssoLinkError: 'Unable to link your SSO identity. Please try again.',

    // Multi-Factor Authentication
    passkeysSection: 'Passkeys',
    passkeysDescription:
      'Sign in without a password using Windows Hello, Face ID, Touch ID, or another device passkey.',
    passkeyName: 'Name this passkey',
    noPasskeys: 'No passkeys are registered for this account.',
    addPasskey: 'Add a passkey',
    addingPasskey: 'Waiting for your device...',
    removePasskey: 'Remove',
    removePasskeyConfirm: 'Remove this passkey from your account?',
    passkeyAdded: 'Passkey added successfully.',
    passkeyRemoved: 'Passkey removed.',
    passkeyError: 'Unable to manage passkeys.',
    mfaSection: 'Multi-Factor Authentication',
    mfaDescription:
      'Add an extra layer of security by requiring an authenticator code when signing in.',
    mfaEnabled: 'MFA is enabled',
    mfaDisabled: 'MFA is disabled',
    mfaEnabledDescription:
      'Your account is protected with an authenticator app.',
    mfaDisabledDescription:
      'Your account currently uses password-only authentication.',
    enableMFA: 'Enable MFA',
    disableMFA: 'Disable MFA',
    enrollingMFA: 'Starting enrollment...',
    scanQRCode: 'Scan this QR code',
    scanQRCodeDescription:
      'Open Microsoft Authenticator or Google Authenticator and scan this QR code.',
    verificationCode: 'Verification Code',
    enterVerificationCode:
      'Enter the 6-digit code from your authenticator app.',
    confirmMFA: 'Verify and Enable',
    cancelEnrollment: 'Cancel',
    disableMFAConfirmation:
      'Enter your authenticator code to disable MFA.',
    confirmDisableMFA: 'Confirm and Disable',
    recoveryCodes: 'Recovery Codes',
    recoveryCodesDescription:
      'Recovery codes let you sign in if you cannot access your authenticator app. Each code can only be used once.',
    generateRecoveryCodes: 'Generate Recovery Codes',
    regenerateRecoveryCodes: 'Regenerate Recovery Codes',
    confirmRegenerateRecoveryCodes:
      'Regenerating recovery codes will invalidate all previously generated codes. Continue?',
    saveRecoveryCodes:
      'Save these codes somewhere safe. They will only be displayed once.',
    copyRecoveryCodes: 'Copy Recovery Codes',
    recoveryCodesCopied: 'Recovery codes copied.',
    mfaUpdated: 'MFA settings updated successfully.',
    mfaError: 'Unable to update MFA settings.',
    invalidCode: 'Please enter a valid 6-digit code.',

    // Account deletion
    dangerSection: 'Danger Zone',
    dangerDescription:
      'Deleting your account permanently removes your account and associated data. This action cannot be undone.',
    deleteAccount: 'Delete Account',
    deleteConfirm:
      'Are you sure you want to permanently delete your GenAI Core account? Your linked SSO identity, MFA settings, recovery codes, chat sessions, messages, and private documents will also be removed from GenAI Core. Your Keycloak account will NOT be deleted. This action cannot be undone.',
    deleting: 'Deleting...',
    deleteError: 'Failed to delete account.',
  },

  'zh-CN': {
    title: '账户设置',
    description: '管理您的账户信息和安全设置。',
    accountSection: '账户信息',
    email: '电子邮箱',
    firstName: '名',
    lastName: '姓',
    saveChanges: '保存更改',
    savingProfile: '正在保存...',
    profileUpdated: '个人资料更新成功。',
    profileUpdateError: '更新个人资料失败。',
    nameRequired: '名和姓均为必填项。',
    nameTooLong: '姓名不能超过100个字符。',
    loading: '正在加载账户信息...',
    loadError: '无法加载账户信息。',
    passwordSection: '修改密码',
    passwordDescription: '请在下方输入新密码。',
    passwordPolicy: '请使用15至128个字符，避免使用常见密码。',
    newPassword: '新密码',
    confirmPassword: '确认新密码',
    updatePassword: '更新密码',
    updating: '正在更新...',
    passwordRequired: '请输入新密码。',
    passwordMismatch: '两次输入的密码不一致。',
    passwordUpdated: '密码更新成功。',
    passwordUpdateError: '密码更新失败。',

    // SSO Identity Linking
    ssoSection: '单点登录身份',
    ssoDescription:
      '将您的 GenAI Core 账户关联到外部单点登录身份。您需要通过单点登录提供商进行身份验证。',
    ssoLinked: '您的账户已关联单点登录身份。',
    ssoNotLinked: '此账户尚未关联单点登录身份。',
    linkSSOAccount: '关联单点登录账户',
    linkingSSO: '正在跳转到单点登录提供商...',
    ssoLinkSuccess: '单点登录身份关联成功。',
    ssoLinkError: '无法关联单点登录身份，请重试。',

    // Multi-Factor Authentication
    passkeysSection: '通行密钥',
    passkeysDescription: '使用 Windows Hello、Face ID、Touch ID 或其他设备通行密钥免密码登录。',
    passkeyName: '为此通行密钥命名',
    noPasskeys: '此账户尚未注册通行密钥。',
    addPasskey: '添加通行密钥',
    addingPasskey: '正在等待设备验证...',
    removePasskey: '移除',
    removePasskeyConfirm: '要从账户中移除此通行密钥吗？',
    passkeyAdded: '通行密钥已添加。',
    passkeyRemoved: '通行密钥已移除。',
    passkeyError: '无法管理通行密钥。',
    mfaSection: '多重身份验证',
    mfaDescription:
      '通过登录时要求输入身份验证器代码，为账户增加一层安全保护。',
    mfaEnabled: '多重身份验证已启用',
    mfaDisabled: '多重身份验证已禁用',
    mfaEnabledDescription: '您的账户受到身份验证器应用的保护。',
    mfaDisabledDescription: '您的账户目前仅使用密码进行身份验证。',
    enableMFA: '启用多重身份验证',
    disableMFA: '禁用多重身份验证',
    enrollingMFA: '正在开始设置...',
    scanQRCode: '扫描此二维码',
    scanQRCodeDescription:
      '打开 Microsoft Authenticator 或 Google Authenticator 并扫描此二维码。',
    verificationCode: '验证码',
    enterVerificationCode: '请输入身份验证器应用中的六位数代码。',
    confirmMFA: '验证并启用',
    cancelEnrollment: '取消',
    disableMFAConfirmation:
      '请输入身份验证器代码以禁用多重身份验证。',
    confirmDisableMFA: '确认并禁用',
    recoveryCodes: '恢复代码',
    recoveryCodesDescription:
      '如果无法访问身份验证器应用，可以使用恢复代码登录。每个代码只能使用一次。',
    generateRecoveryCodes: '生成恢复代码',
    regenerateRecoveryCodes: '重新生成恢复代码',
    confirmRegenerateRecoveryCodes:
      '重新生成恢复代码将使之前生成的所有恢复代码失效。是否继续？',
    saveRecoveryCodes:
      '请将这些代码保存在安全的位置。它们只会显示一次。',
    copyRecoveryCodes: '复制恢复代码',
    recoveryCodesCopied: '恢复代码已复制。',
    mfaUpdated: '多重身份验证设置已成功更新。',
    mfaError: '无法更新多重身份验证设置。',
    invalidCode: '请输入有效的六位数代码。',

    // Account deletion
    dangerSection: '危险操作',
    dangerDescription:
      '删除账户将永久删除您的账户及相关数据。此操作无法撤销。',
    deleteAccount: '删除账户',
    deleteConfirm:
      '确定要永久删除您的 GenAI Core 账户吗？您的关联 SSO 身份、多重身份验证设置、恢复代码、聊天会话、消息和私人文档也将从 GenAI Core 中删除。您的 Keycloak 账户不会被删除。此操作无法撤销。',
    deleting: '正在删除...',
    deleteError: '账户删除失败。',
  },

  'zh-TW': {
    title: '帳戶設定',
    description: '管理您的帳戶資訊與安全設定。',
    accountSection: '帳戶資訊',
    email: '電子郵件',
    firstName: '名字',
    lastName: '姓氏',
    saveChanges: '儲存變更',
    savingProfile: '正在儲存...',
    profileUpdated: '個人資料更新成功。',
    profileUpdateError: '更新個人資料失敗。',
    nameRequired: '名字和姓氏皆為必填欄位。',
    nameTooLong: '姓名不能超過100個字元。',
    loading: '正在載入帳戶資訊...',
    loadError: '無法載入帳戶資訊。',
    passwordSection: '變更密碼',
    passwordDescription: '請在下方輸入新密碼。',
    passwordPolicy: '請使用15至128個字元，避免使用常見密碼。',
    newPassword: '新密碼',
    confirmPassword: '確認新密碼',
    updatePassword: '更新密碼',
    updating: '正在更新...',
    passwordRequired: '請輸入新密碼。',
    passwordMismatch: '兩次輸入的密碼不一致。',
    passwordUpdated: '密碼更新成功。',
    passwordUpdateError: '密碼更新失敗。',

    // SSO Identity Linking
    ssoSection: '單一登入身分',
    ssoDescription:
      '將您的 GenAI Core 帳戶連結至外部單一登入身分。您需要透過單一登入提供者進行身分驗證。',
    ssoLinked: '您的帳戶已連結單一登入身分。',
    ssoNotLinked: '此帳戶尚未連結單一登入身分。',
    linkSSOAccount: '連結單一登入帳戶',
    linkingSSO: '正在重新導向至單一登入提供者...',
    ssoLinkSuccess: '單一登入身分連結成功。',
    ssoLinkError: '無法連結單一登入身分，請重試。',

    // Multi-Factor Authentication
    passkeysSection: '通行密鑰',
    passkeysDescription: '使用 Windows Hello、Face ID、Touch ID 或其他裝置通行密鑰免密碼登入。',
    passkeyName: '為此通行密鑰命名',
    noPasskeys: '此帳戶尚未註冊通行密鑰。',
    addPasskey: '新增通行密鑰',
    addingPasskey: '正在等待裝置驗證...',
    removePasskey: '移除',
    removePasskeyConfirm: '要從帳戶中移除此通行密鑰嗎？',
    passkeyAdded: '通行密鑰已新增。',
    passkeyRemoved: '通行密鑰已移除。',
    passkeyError: '無法管理通行密鑰。',
    mfaSection: '多重身分驗證',
    mfaDescription:
      '登入時要求輸入驗證器代碼，為您的帳戶增加一層安全保護。',
    mfaEnabled: '多重身分驗證已啟用',
    mfaDisabled: '多重身分驗證已停用',
    mfaEnabledDescription: '您的帳戶受到驗證器應用程式的保護。',
    mfaDisabledDescription: '您的帳戶目前僅使用密碼進行驗證。',
    enableMFA: '啟用多重身分驗證',
    disableMFA: '停用多重身分驗證',
    enrollingMFA: '正在開始設定...',
    scanQRCode: '掃描此 QR Code',
    scanQRCodeDescription:
      '開啟 Microsoft Authenticator 或 Google Authenticator 並掃描此 QR Code。',
    verificationCode: '驗證碼',
    enterVerificationCode: '請輸入驗證器應用程式中的六位數代碼。',
    confirmMFA: '驗證並啟用',
    cancelEnrollment: '取消',
    disableMFAConfirmation:
      '請輸入驗證器代碼以停用多重身分驗證。',
    confirmDisableMFA: '確認並停用',
    recoveryCodes: '復原代碼',
    recoveryCodesDescription:
      '如果無法使用驗證器應用程式，可以使用復原代碼登入。每組代碼只能使用一次。',
    generateRecoveryCodes: '產生復原代碼',
    regenerateRecoveryCodes: '重新產生復原代碼',
    confirmRegenerateRecoveryCodes:
      '重新產生復原碼將使先前產生的所有復原碼失效。是否繼續？',
    saveRecoveryCodes:
      '請將這些代碼保存在安全的位置。它們只會顯示一次。',
    copyRecoveryCodes: '複製復原代碼',
    recoveryCodesCopied: '復原代碼已複製。',
    mfaUpdated: '多重身分驗證設定已成功更新。',
    mfaError: '無法更新多重身分驗證設定。',
    invalidCode: '請輸入有效的六位數代碼。',

    // Account deletion
    dangerSection: '危險操作',
    dangerDescription:
      '刪除帳戶將永久刪除您的帳戶及相關資料。此操作無法復原。',
    deleteAccount: '刪除帳戶',
    deleteConfirm:
      '確定要永久刪除您的 GenAI Core 帳戶嗎？您的關聯 SSO 身分、多重身分驗證設定、復原代碼、聊天工作階段、訊息及私人文件也將從 GenAI Core 中刪除。您的 Keycloak 帳戶不會被刪除。此操作無法復原。',
    deleting: '正在刪除...',
    deleteError: '帳戶刪除失敗。',
  },

  de: {
    title: 'Kontoeinstellungen',
    description: 'Verwalten Sie Ihre Kontoinformationen und Sicherheit.',
    accountSection: 'Kontoinformationen',
    email: 'E-Mail-Adresse',
    firstName: 'Vorname',
    lastName: 'Nachname',
    saveChanges: 'Änderungen speichern',
    savingProfile: 'Wird gespeichert...',
    profileUpdated: 'Profil erfolgreich aktualisiert.',
    profileUpdateError: 'Profil konnte nicht aktualisiert werden.',
    nameRequired: 'Vor- und Nachname sind erforderlich.',
    nameTooLong: 'Namen dürfen maximal 100 Zeichen lang sein.',
    loading: 'Kontoinformationen werden geladen...',
    loadError: 'Kontoinformationen konnten nicht geladen werden.',
    passwordSection: 'Passwort ändern',
    passwordDescription: 'Geben Sie unten Ihr neues Passwort ein.',
    passwordPolicy: 'Verwenden Sie 15–128 Zeichen. Vermeiden Sie häufige Passwörter.',
    newPassword: 'Neues Passwort',
    confirmPassword: 'Neues Passwort bestätigen',
    updatePassword: 'Passwort aktualisieren',
    updating: 'Wird aktualisiert...',
    passwordRequired: 'Bitte geben Sie ein neues Passwort ein.',
    passwordMismatch: 'Die Passwörter stimmen nicht überein.',
    passwordUpdated: 'Passwort erfolgreich aktualisiert.',
    passwordUpdateError: 'Passwort konnte nicht aktualisiert werden.',

    // SSO Identity Linking
    ssoSection: 'SSO-Identität',
    ssoDescription:
      'Verknüpfen Sie Ihr GenAI Core-Konto mit einer externen SSO-Identität. Sie müssen sich bei Ihrem SSO-Anbieter authentifizieren.',
    ssoLinked: 'Ihr Konto ist mit einer SSO-Identität verknüpft.',
    ssoNotLinked: 'Mit diesem Konto ist keine SSO-Identität verknüpft.',
    linkSSOAccount: 'SSO-Konto verknüpfen',
    linkingSSO: 'Weiterleitung zu Ihrem SSO-Anbieter...',
    ssoLinkSuccess: 'Ihre SSO-Identität wurde erfolgreich verknüpft.',
    ssoLinkError: 'Die SSO-Identität konnte nicht verknüpft werden. Bitte versuchen Sie es erneut.',

    // Multi-Factor Authentication
    passkeysSection: 'Passkeys',
    passkeysDescription:
      'Melden Sie sich ohne Passwort mit Windows Hello, Face ID, Touch ID oder einem anderen Geräte-Passkey an.',
    passkeyName: 'Passkey benennen',
    noPasskeys: 'Für dieses Konto sind keine Passkeys registriert.',
    addPasskey: 'Passkey hinzufügen',
    addingPasskey: 'Warten auf Gerätebestätigung...',
    removePasskey: 'Entfernen',
    removePasskeyConfirm: 'Diesen Passkey aus Ihrem Konto entfernen?',
    passkeyAdded: 'Passkey erfolgreich hinzugefügt.',
    passkeyRemoved: 'Passkey entfernt.',
    passkeyError: 'Passkeys konnten nicht verwaltet werden.',
    mfaSection: 'Mehrstufige Authentifizierung',
    mfaDescription:
      'Erhöhen Sie die Sicherheit Ihres Kontos, indem Sie bei der Anmeldung einen Authentifizierungscode verlangen.',
    mfaEnabled: 'MFA ist aktiviert',
    mfaDisabled: 'MFA ist deaktiviert',
    mfaEnabledDescription:
      'Ihr Konto ist durch eine Authenticator-App geschützt.',
    mfaDisabledDescription:
      'Ihr Konto verwendet derzeit ausschließlich ein Passwort zur Anmeldung.',
    enableMFA: 'MFA aktivieren',
    disableMFA: 'MFA deaktivieren',
    enrollingMFA: 'Einrichtung wird gestartet...',
    scanQRCode: 'Diesen QR-Code scannen',
    scanQRCodeDescription:
      'Öffnen Sie Microsoft Authenticator oder Google Authenticator und scannen Sie diesen QR-Code.',
    verificationCode: 'Bestätigungscode',
    enterVerificationCode:
      'Geben Sie den sechsstelligen Code aus Ihrer Authenticator-App ein.',
    confirmMFA: 'Überprüfen und aktivieren',
    cancelEnrollment: 'Abbrechen',
    disableMFAConfirmation:
      'Geben Sie Ihren Authenticator-Code ein, um MFA zu deaktivieren.',
    confirmDisableMFA: 'Bestätigen und deaktivieren',
    recoveryCodes: 'Wiederherstellungscodes',
    recoveryCodesDescription:
      'Mit Wiederherstellungscodes können Sie sich anmelden, wenn Sie keinen Zugriff auf Ihre Authenticator-App haben. Jeder Code kann nur einmal verwendet werden.',
    generateRecoveryCodes: 'Wiederherstellungscodes erstellen',
    regenerateRecoveryCodes: 'Wiederherstellungscodes neu erstellen',
    confirmRegenerateRecoveryCodes:
      'Beim erneuten Generieren werden alle zuvor generierten Wiederherstellungscodes ungültig. Möchten Sie fortfahren?',
    saveRecoveryCodes:
      'Bewahren Sie diese Codes an einem sicheren Ort auf. Sie werden nur einmal angezeigt.',
    copyRecoveryCodes: 'Wiederherstellungscodes kopieren',
    recoveryCodesCopied: 'Wiederherstellungscodes kopiert.',
    mfaUpdated: 'MFA-Einstellungen erfolgreich aktualisiert.',
    mfaError: 'MFA-Einstellungen konnten nicht aktualisiert werden.',
    invalidCode: 'Bitte geben Sie einen gültigen sechsstelligen Code ein.',

    // Account deletion
    dangerSection: 'Gefahrenzone',
    dangerDescription:
      'Durch das Löschen Ihres Kontos werden Ihr Konto und die zugehörigen Daten dauerhaft entfernt. Diese Aktion kann nicht rückgängig gemacht werden.',
    deleteAccount: 'Konto löschen',
    deleteConfirm:
      'Möchten Sie Ihr GenAI Core-Konto wirklich dauerhaft löschen? Ihre verknüpfte SSO-Identität, MFA-Einstellungen, Wiederherstellungscodes, Chatsitzungen, Nachrichten und privaten Dokumente werden ebenfalls aus GenAI Core entfernt. Ihr Keycloak-Konto wird NICHT gelöscht. Diese Aktion kann nicht rückgängig gemacht werden.',
    deleting: 'Wird gelöscht...',
    deleteError: 'Konto konnte nicht gelöscht werden.',
  },

  fr: {
    title: 'Paramètres du compte',
    description: 'Gérez les informations et la sécurité de votre compte.',
    accountSection: 'Informations du compte',
    email: 'Adresse e-mail',
    firstName: 'Prénom',
    lastName: 'Nom',
    saveChanges: 'Enregistrer les modifications',
    savingProfile: 'Enregistrement...',
    profileUpdated: 'Profil mis à jour avec succès.',
    profileUpdateError: 'Impossible de mettre à jour le profil.',
    nameRequired: 'Le prénom et le nom sont obligatoires.',
    nameTooLong: 'Les noms ne peuvent pas dépasser 100 caractères.',
    loading: 'Chargement des informations du compte...',
    loadError: 'Impossible de charger les informations du compte.',
    passwordSection: 'Modifier le mot de passe',
    passwordDescription: 'Saisissez votre nouveau mot de passe ci-dessous.',
    passwordPolicy: 'Utilisez 15 à 128 caractères. Évitez les mots de passe courants.',
    newPassword: 'Nouveau mot de passe',
    confirmPassword: 'Confirmer le nouveau mot de passe',
    updatePassword: 'Mettre à jour le mot de passe',
    updating: 'Mise à jour...',
    passwordRequired: 'Veuillez saisir votre nouveau mot de passe.',
    passwordMismatch: 'Les mots de passe ne correspondent pas.',
    passwordUpdated: 'Mot de passe mis à jour avec succès.',
    passwordUpdateError: 'Impossible de mettre à jour le mot de passe.',

    // SSO Identity Linking
    ssoSection: 'Identité SSO',
    ssoDescription:
      'Associez votre compte GenAI Core à une identité SSO externe. Vous devrez vous authentifier auprès de votre fournisseur SSO.',
    ssoLinked: 'Votre compte est associé à une identité SSO.',
    ssoNotLinked: 'Aucune identité SSO n’est associée à ce compte.',
    linkSSOAccount: 'Associer un compte SSO',
    linkingSSO: 'Redirection vers votre fournisseur SSO...',
    ssoLinkSuccess: 'Votre identité SSO a été associée avec succès.',
    ssoLinkError: 'Impossible d’associer votre identité SSO. Veuillez réessayer.',

    // Multi-Factor Authentication
    passkeysSection: 'Clés d’accès',
    passkeysDescription:
      'Connectez-vous sans mot de passe avec Windows Hello, Face ID, Touch ID ou une autre clé d’accès.',
    passkeyName: 'Nom de cette clé d’accès',
    noPasskeys: 'Aucune clé d’accès n’est enregistrée pour ce compte.',
    addPasskey: 'Ajouter une clé d’accès',
    addingPasskey: 'En attente de la vérification de votre appareil...',
    removePasskey: 'Supprimer',
    removePasskeyConfirm: 'Supprimer cette clé d’accès de votre compte ?',
    passkeyAdded: 'Clé d’accès ajoutée.',
    passkeyRemoved: 'Clé d’accès supprimée.',
    passkeyError: 'Impossible de gérer les clés d’accès.',
    mfaSection: 'Authentification multifacteur',
    mfaDescription:
      'Renforcez la sécurité de votre compte en exigeant un code d’authentification lors de la connexion.',
    mfaEnabled: 'MFA est activée',
    mfaDisabled: 'MFA est désactivée',
    mfaEnabledDescription:
      'Votre compte est protégé par une application d’authentification.',
    mfaDisabledDescription:
      'Votre compte utilise actuellement uniquement un mot de passe.',
    enableMFA: 'Activer la MFA',
    disableMFA: 'Désactiver la MFA',
    enrollingMFA: 'Démarrage de la configuration...',
    scanQRCode: 'Scannez ce code QR',
    scanQRCodeDescription:
      'Ouvrez Microsoft Authenticator ou Google Authenticator et scannez ce code QR.',
    verificationCode: 'Code de vérification',
    enterVerificationCode:
      'Saisissez le code à six chiffres de votre application d’authentification.',
    confirmMFA: 'Vérifier et activer',
    cancelEnrollment: 'Annuler',
    disableMFAConfirmation:
      'Saisissez votre code d’authentification pour désactiver la MFA.',
    confirmDisableMFA: 'Confirmer et désactiver',
    recoveryCodes: 'Codes de récupération',
    recoveryCodesDescription:
      'Les codes de récupération vous permettent de vous connecter si vous ne pouvez pas accéder à votre application d’authentification. Chaque code ne peut être utilisé qu’une seule fois.',
    generateRecoveryCodes: 'Générer des codes de récupération',
    regenerateRecoveryCodes: 'Régénérer les codes de récupération',
    confirmRegenerateRecoveryCodes:
      'La régénération des codes de récupération invalidera tous les codes précédemment générés. Voulez-vous continuer ?',
    saveRecoveryCodes:
      'Conservez ces codes dans un endroit sûr. Ils ne seront affichés qu’une seule fois.',
    copyRecoveryCodes: 'Copier les codes de récupération',
    recoveryCodesCopied: 'Codes de récupération copiés.',
    mfaUpdated: 'Paramètres MFA mis à jour avec succès.',
    mfaError: 'Impossible de mettre à jour les paramètres MFA.',
    invalidCode: 'Veuillez saisir un code valide à six chiffres.',

    // Account deletion
    dangerSection: 'Zone de danger',
    dangerDescription:
      'La suppression de votre compte effacera définitivement votre compte et les données associées. Cette action est irréversible.',
    deleteAccount: 'Supprimer le compte',
    deleteConfirm:
      'Voulez-vous vraiment supprimer définitivement votre compte GenAI Core ? Votre identité SSO associée, vos paramètres MFA, vos codes de récupération, vos sessions de chat, vos messages et vos documents privés seront également supprimés de GenAI Core. Votre compte Keycloak ne sera PAS supprimé. Cette action est irréversible.',
    deleting: 'Suppression...',
    deleteError: 'Impossible de supprimer le compte.',
  },

  ru: {
    title: 'Настройки аккаунта',
    description: 'Управление информацией и безопасностью аккаунта.',
    accountSection: 'Информация об аккаунте',
    email: 'Адрес электронной почты',
    firstName: 'Имя',
    lastName: 'Фамилия',
    saveChanges: 'Сохранить изменения',
    savingProfile: 'Сохранение...',
    profileUpdated: 'Профиль успешно обновлён.',
    profileUpdateError: 'Не удалось обновить профиль.',
    nameRequired: 'Имя и фамилия обязательны.',
    nameTooLong: 'Имя и фамилия не могут превышать 100 символов.',
    loading: 'Загрузка информации об аккаунте...',
    loadError: 'Не удалось загрузить информацию об аккаунте.',
    passwordSection: 'Изменить пароль',
    passwordDescription: 'Введите новый пароль ниже.',
    passwordPolicy: 'Используйте от 15 до 128 символов. Не используйте распространённые пароли.',
    newPassword: 'Новый пароль',
    confirmPassword: 'Подтвердите новый пароль',
    updatePassword: 'Обновить пароль',
    updating: 'Обновление...',
    passwordRequired: 'Введите новый пароль.',
    passwordMismatch: 'Пароли не совпадают.',
    passwordUpdated: 'Пароль успешно обновлён.',
    passwordUpdateError: 'Не удалось обновить пароль.',

    // SSO Identity Linking
    ssoSection: 'Идентификатор SSO',
    ssoDescription:
      'Свяжите свою учетную запись GenAI Core с внешним идентификатором SSO. Вам потребуется пройти аутентификацию у поставщика SSO.',
    ssoLinked: 'Ваша учетная запись связана с идентификатором SSO.',
    ssoNotLinked: 'Эта учетная запись не связана с идентификатором SSO.',
    linkSSOAccount: 'Связать учетную запись SSO',
    linkingSSO: 'Перенаправление к поставщику SSO...',
    ssoLinkSuccess: 'Идентификатор SSO успешно связан.',
    ssoLinkError: 'Не удалось связать идентификатор SSO. Повторите попытку.',

    // Multi-Factor Authentication
    passkeysSection: 'Ключи доступа',
    passkeysDescription:
      'Входите без пароля с помощью Windows Hello, Face ID, Touch ID или другого ключа доступа.',
    passkeyName: 'Название ключа доступа',
    noPasskeys: 'Для этой учетной записи ключи доступа не зарегистрированы.',
    addPasskey: 'Добавить ключ доступа',
    addingPasskey: 'Ожидание подтверждения на устройстве...',
    removePasskey: 'Удалить',
    removePasskeyConfirm: 'Удалить этот ключ доступа из учетной записи?',
    passkeyAdded: 'Ключ доступа добавлен.',
    passkeyRemoved: 'Ключ доступа удален.',
    passkeyError: 'Не удалось управлять ключами доступа.',
    mfaSection: 'Многофакторная аутентификация',
    mfaDescription:
      'Повышает безопасность аккаунта, требуя код аутентификатора при входе.',
    mfaEnabled: 'MFA включена',
    mfaDisabled: 'MFA отключена',
    mfaEnabledDescription:
      'Ваш аккаунт защищён приложением-аутентификатором.',
    mfaDisabledDescription:
      'В настоящее время для входа в аккаунт используется только пароль.',
    enableMFA: 'Включить MFA',
    disableMFA: 'Отключить MFA',
    enrollingMFA: 'Начало настройки...',
    scanQRCode: 'Отсканируйте QR-код',
    scanQRCodeDescription:
      'Откройте Microsoft Authenticator или Google Authenticator и отсканируйте этот QR-код.',
    verificationCode: 'Код подтверждения',
    enterVerificationCode:
      'Введите шестизначный код из приложения-аутентификатора.',
    confirmMFA: 'Проверить и включить',
    cancelEnrollment: 'Отмена',
    disableMFAConfirmation:
      'Введите код аутентификатора, чтобы отключить MFA.',
    confirmDisableMFA: 'Подтвердить и отключить',
    recoveryCodes: 'Коды восстановления',
    recoveryCodesDescription:
      'Коды восстановления позволяют войти в аккаунт, если приложение-аутентификатор недоступно. Каждый код можно использовать только один раз.',
    generateRecoveryCodes: 'Создать коды восстановления',
    regenerateRecoveryCodes: 'Создать новые коды восстановления',
    confirmRegenerateRecoveryCodes:
      'При повторной генерации все ранее созданные резервные коды станут недействительными. Продолжить?',
    saveRecoveryCodes:
      'Сохраните эти коды в безопасном месте. Они будут показаны только один раз.',
    copyRecoveryCodes: 'Копировать коды восстановления',
    recoveryCodesCopied: 'Коды восстановления скопированы.',
    mfaUpdated: 'Настройки MFA успешно обновлены.',
    mfaError: 'Не удалось обновить настройки MFA.',
    invalidCode: 'Введите корректный шестизначный код.',

    // Account deletion
    dangerSection: 'Опасная зона',
    dangerDescription:
      'Удаление аккаунта навсегда удалит вашу учётную запись и связанные с ней данные. Это действие нельзя отменить.',
    deleteAccount: 'Удалить аккаунт',
    deleteConfirm:
      'Вы действительно хотите навсегда удалить свою учётную запись GenAI Core? Связанная идентификация SSO, настройки MFA, резервные коды, сеансы чата, сообщения и личные документы также будут удалены из GenAI Core. Ваша учётная запись Keycloak НЕ будет удалена. Это действие нельзя отменить.',
    deleting: 'Удаление...',
    deleteError: 'Не удалось удалить аккаунт.',
  },
} satisfies Record<Language, Record<string, string>>
