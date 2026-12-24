import { api } from '../api'
import { useApi } from '../hooks/useApi'
import { formatDateTime } from '../utils'
import { channelLabel, StatusBadge } from './StatusBadge'

interface Props {
  refreshKey: number
  onSelect: (id: number) => void
}

export function ApprovalList({ refreshKey, onSelect }: Props) {
  const { data, loading, error, reload } = useApi(() => api.approvals('pending'), [refreshKey])

  return (
    <div className="stack">
      <header className="page-header">
        <div>
          <p className="eyebrow">Human-in-the-loop</p>
          <h1>Апрувы</h1>
        </div>
        {data && <span className="muted small">{data.items.length} ждут</span>}
      </header>

      {error && (
        <div className="error-banner">
          <span>{error}</span>
          <button type="button" className="button button--ghost" onClick={reload}>
            Повторить
          </button>
        </div>
      )}

      {loading && !data && <div className="loading">Загрузка очереди…</div>}

      {data && data.items.length === 0 && (
        <div className="empty-state">Очередь пуста. Все пакеты обработаны.</div>
      )}

      {data && data.items.length > 0 && (
        <div className="list">
          {data.items.map((approval) => (
            <button
              key={approval.id}
              type="button"
              className="approval-card"
              onClick={() => onSelect(approval.id)}
            >
              <div className="row row--between row--start">
                <div className="vacancy-card__title">
                  <strong>{approval.vacancy_title}</strong>
                  <span className="muted small">{approval.company}</span>
                </div>
                <span className="score">{approval.score}</span>
              </div>
              <div className="row row--wrap row--gap-xs">
                <StatusBadge status={approval.status} size="sm" />
                <span className="chip">{channelLabel(approval.channel)}</span>
                <span className="chip">v{approval.artifact_version}</span>
              </div>
              {approval.risk_flags.length > 0 && (
                <div className="row row--wrap row--gap-xs">
                  {approval.risk_flags.map((flag) => (
                    <span key={flag} className="pill pill--warning">
                      {flag}
                    </span>
                  ))}
                </div>
              )}
              <span className="muted small">{formatDateTime(approval.created_at)}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
