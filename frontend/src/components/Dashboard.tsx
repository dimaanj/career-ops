import { api } from '../api'
import { useApi } from '../hooks/useApi'
import { formatDateTime as formatTime } from '../utils'
import type { TabKey } from './BottomNav'
import { StatusBadge } from './StatusBadge'
import type { Summary } from '../types'

const KEY_STATUSES = [
  'found',
  'matched',
  'enriched',
  'draft_ready',
  'sent',
  'replied',
  'interview',
  'skipped',
]

interface Props {
  refreshKey: number
  onNavigate: (tab: TabKey) => void
}

function SummaryView({ summary, onNavigate }: { summary: Summary; onNavigate: (tab: TabKey) => void }) {
  return (
    <div className="stack">
      <section className="hero-card">
        <div>
          <p className="eyebrow">Следующий шаг</p>
          <h2>
            {summary.approvals_pending > 0
              ? `Ждут апрува: ${summary.approvals_pending}`
              : 'Очередь апрувов пуста'}
          </h2>
          <p className="muted">
            {summary.approvals_pending > 0
              ? 'Проверьте письма и артефакты перед отправкой.'
              : 'Новые пакеты появятся здесь после генерации.'}
          </p>
        </div>
        <button
          type="button"
          className="button button--primary"
          onClick={() => onNavigate(summary.approvals_pending > 0 ? 'approvals' : 'vacancies')}
        >
          {summary.approvals_pending > 0 ? 'Открыть апрувы' : 'К вакансиям'}
        </button>
      </section>

      {summary.alerts.length > 0 && (
        <section className="card alerts-card">
          <h3>Алерты</h3>
          <ul className="alert-list">
            {summary.alerts.map((alert, index) => (
              <li key={`${alert.type}-${index}`} className="alert-item">
                <span className="alert-item__icon" aria-hidden="true">!</span>
                <span>{alert.message}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="card">
        <h3>Статусы воронки</h3>
        <div className="status-grid">
          {KEY_STATUSES.map((status) => (
            <button
              key={status}
              type="button"
              className="status-tile"
              onClick={() => onNavigate('vacancies')}
            >
              <span className="status-tile__count">{summary.counts[status] ?? 0}</span>
              <StatusBadge status={status} size="sm" />
            </button>
          ))}
        </div>
      </section>

      <section className="card">
        <h3>Последний запуск</h3>
        {summary.last_run ? (
          <div className="stack stack--xs">
            <div className="row row--between">
              <StatusBadge status={summary.last_run.status} />
              <span className="muted small">{formatTime(summary.last_run.finished_at ?? summary.last_run.started_at)}</span>
            </div>
            <p className="small">{summary.last_run.summary}</p>
          </div>
        ) : (
          <p className="muted small">Запусков пока не было.</p>
        )}
      </section>
    </div>
  )
}

export function Dashboard({ refreshKey, onNavigate }: Props) {
  const { data, loading, error, reload } = useApi(() => api.summary(), [refreshKey])

  if (loading && !data) return <div className="loading">Загрузка сводки…</div>
  if (error) {
    return (
      <div className="error-banner">
        <span>{error}</span>
        <button type="button" className="button button--ghost" onClick={reload}>
          Повторить
        </button>
      </div>
    )
  }
  if (!data) return <div className="empty-state">Нет данных</div>

  return (
    <div className="stack">
      <header className="page-header">
        <div>
          <p className="eyebrow">Статус процессов</p>
          <h1>Обзор</h1>
        </div>
      </header>
      <SummaryView summary={data} onNavigate={onNavigate} />
    </div>
  )
}
