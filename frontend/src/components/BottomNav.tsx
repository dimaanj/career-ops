export type TabKey = 'dashboard' | 'vacancies' | 'approvals' | 'agent'

interface Props {
  active: TabKey
  onChange: (tab: TabKey) => void
  approvalsCount: number
}

const TABS: Array<{ key: TabKey; label: string; icon: string }> = [
  { key: 'dashboard', label: 'Обзор', icon: '◉' },
  { key: 'vacancies', label: 'Вакансии', icon: '▤' },
  { key: 'approvals', label: 'Апрувы', icon: '✓' },
  { key: 'agent', label: 'Агент', icon: '⚙' },
]

export function BottomNav({ active, onChange, approvalsCount }: Props) {
  return (
    <nav className="bottom-nav" aria-label="Основная навигация">
      {TABS.map((tab) => (
        <button
          key={tab.key}
          type="button"
          className={`bottom-nav__item ${active === tab.key ? 'is-active' : ''}`}
          onClick={() => onChange(tab.key)}
          aria-current={active === tab.key ? 'page' : undefined}
        >
          <span className="bottom-nav__icon" aria-hidden="true">
            {tab.icon}
            {tab.key === 'approvals' && approvalsCount > 0 && (
              <span className="bottom-nav__badge">{approvalsCount}</span>
            )}
          </span>
          <span>{tab.label}</span>
        </button>
      ))}
    </nav>
  )
}
