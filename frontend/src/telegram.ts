interface TelegramThemeParams {
  bg_color?: string
  secondary_bg_color?: string
  text_color?: string
  hint_color?: string
  link_color?: string
  button_color?: string
  button_text_color?: string
  destructive_text_color?: string
  section_bg_color?: string
  header_bg_color?: string
}

interface TelegramWebApp {
  initData: string
  initDataUnsafe?: Record<string, unknown>
  colorScheme?: 'light' | 'dark'
  themeParams?: TelegramThemeParams
  ready: () => void
  expand: () => void
  onEvent?: (event: string, handler: () => void) => void
  HapticFeedback?: {
    impactOccurred: (style: 'light' | 'medium' | 'heavy' | 'rigid' | 'soft') => void
    notificationOccurred: (type: 'error' | 'success' | 'warning') => void
  }
}

declare global {
  interface Window {
    Telegram?: {
      WebApp?: TelegramWebApp
    }
  }
}

export function getWebApp(): TelegramWebApp | undefined {
  return window.Telegram?.WebApp
}

export function getInitData(): string {
  return getWebApp()?.initData ?? ''
}

export function getTelegramUserId(): number | null {
  const unsafe = getWebApp()?.initDataUnsafe as { user?: { id?: number } } | undefined
  return typeof unsafe?.user?.id === 'number' ? unsafe.user.id : null
}

function applyTheme(webApp: TelegramWebApp): void {
  const root = document.documentElement
  const theme = webApp.themeParams ?? {}
  const fallbackDark = webApp.colorScheme === 'dark'
  const setVar = (name: string, value: string | undefined, fallback: string) => {
    root.style.setProperty(name, value || fallback)
  }
  setVar('--tg-bg', theme.bg_color, fallbackDark ? '#0f1115' : '#f3f4f6')
  setVar('--tg-secondary-bg', theme.secondary_bg_color, fallbackDark ? '#171a21' : '#ffffff')
  setVar('--tg-text', theme.text_color, fallbackDark ? '#f3f4f6' : '#111827')
  setVar('--tg-hint', theme.hint_color, fallbackDark ? '#9ca3af' : '#6b7280')
  setVar('--tg-link', theme.link_color ?? theme.button_color, fallbackDark ? '#60a5fa' : '#2563eb')
  setVar('--tg-button', theme.button_color, fallbackDark ? '#3b82f6' : '#2563eb')
  setVar('--tg-button-text', theme.button_text_color, '#ffffff')
  setVar('--tg-destructive', theme.destructive_text_color, fallbackDark ? '#f87171' : '#dc2626')
  setVar('--tg-section-bg', theme.section_bg_color ?? theme.secondary_bg_color, fallbackDark ? '#171a21' : '#ffffff')
  setVar('--tg-header-bg', theme.header_bg_color ?? theme.bg_color, fallbackDark ? '#0f1115' : '#f3f4f6')
  root.dataset.theme = webApp.colorScheme === 'dark' ? 'dark' : 'light'
}

export function initTelegram(): void {
  const webApp = getWebApp()
  if (!webApp) return
  webApp.ready()
  webApp.expand()
  applyTheme(webApp)
  webApp.onEvent?.('themeChanged', () => applyTheme(webApp))
}

export function hapticImpact(style: 'light' | 'medium' | 'heavy' | 'rigid' | 'soft' = 'light'): void {
  getWebApp()?.HapticFeedback?.impactOccurred(style)
}

export function hapticNotify(type: 'error' | 'success' | 'warning' = 'success'): void {
  getWebApp()?.HapticFeedback?.notificationOccurred(type)
}
