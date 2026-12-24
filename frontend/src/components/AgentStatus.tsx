import { api } from '../api'
import { useApi } from '../hooks/useApi'
import { formatDateTime } from '../utils'
import { StatusBadge } from './StatusBadge'

interface Props {
  refreshKey: number
}

export function AgentStatus({ refreshKey }: Props) {
  const { data, loading, error, reload } = useApi(
    () => Promise.all([api.runs(), api.sources(), api.channels()]),
    [refreshKey],
  )

  if (loading && !data) return <div className="loading">Загрузка статусов агента…</div>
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
  if (!data) return null

  const [runs, sources, channels] = data

  return (
    <div className="stack">
      <header className="page-header">
        <div>
          <p className="eyebrow">Мониторинг</p>
          <h1>Агент</h1>
        </div>
      </header>

      <section className="card">
        <h3>Лимиты каналов</h3>
        <div className="stack stack--sm">
          {channels.items.map((channel) => {
            const percent = channel.daily_limit > 0 ? Math.min(100, (channel.used_today / channel.daily_limit) * 100) : 100
            return (
              <div key={channel.id} className="channel-row">
                <div className="row row--between">
                  <strong>{channel.name}</strong>
                  <StatusBadge status={channel.status} size="sm" />
                </div>
                <div className="progress" aria-label={`Использовано ${channel.used_today} из ${channel.daily_limit}`}>
                  <span className={`progress__bar ${percent >= 100 ? 'progress__bar--danger' : ''}`} style={{ width: `${percent}%` }} />
                </div>
                <span className="muted small">
                  {channel.used_today} / {channel.daily_limit} сегодня
                </span>
              </div>
            )
          })}
        </div>
      </section>

      <section className="card">
        <h3>Источники</h3>
        <div className="stack stack--sm">
          {sources.items.map((source) => (
            <div key={source.id} className="row row--between row--start source-row">
              <div>
                <strong>{source.name}</strong>
                <div className="muted small">{source.detail}</div>
                <div className="muted small">{formatDateTime(source.last_sync_at)}</div>
              </div>
              <StatusBadge status={source.status} size="sm" />
            </div>
          ))}
        </div>
      </section>

      <section className="card">
        <h3>Последние запуски</h3>
        <div className="stack stack--sm">
          {runs.items.map((run) => (
            <div key={run.id} className="run-row">
              <div className="row row--between">
                <StatusBadge status={run.status} size="sm" />
                <span className="muted small">
                  {formatDateTime(run.started_at)} → {formatDateTime(run.finished_at)}
                </span>
              </div>
              <p className="small">{run.summary}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
