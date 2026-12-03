import type { Language } from './language'

export const navigationTranslations = {
  en: {
    chat: 'Chat',
    documents: 'Documents',
    settings: 'Settings',
    admin: 'Admin',
    logout: 'Logout',
  },

  'zh-CN': {
    chat: '聊天',
    documents: '文档',
    settings: '设置',
    admin: '管理',
    logout: '退出登录',
  },

  'zh-TW': {
    chat: '聊天',
    documents: '文件',
    settings: '設定',
    admin: '管理',
    logout: '登出',
  },

  de: {
    chat: 'Chat',
    documents: 'Dokumente',
    settings: 'Einstellungen',
    admin: 'Administration',
    logout: 'Abmelden',
  },

  fr: {
    chat: 'Discussion',
    documents: 'Documents',
    settings: 'Paramètres',
    admin: 'Administration',
    logout: 'Déconnexion',
  },

  ru: {
    chat: 'Чат',
    documents: 'Документы',
    settings: 'Настройки',
    admin: 'Администрирование',
    logout: 'Выйти',
  },
} satisfies Record<Language, Record<string, string>>