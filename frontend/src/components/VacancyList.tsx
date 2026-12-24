import { useState } from 'react'
import { api } from '../api'
import { useApi } from '../hooks/useApi'
import type { VacancySummary } from '../types'
import { StatusBadge, statusLabel } from './StatusBadge'

interface Props {
  refreshKey: number
  onSelect: (id: number) => void
}

const FILTER_STATUSES = [
  'found',
  'matched',
  'enriched',
  'draft_ready',
  'sent',
  'replied',
  'interview',
  'skipped',
]

function VacancyCard({ vacancy, onSelect }: { vacancy: VacancySummary; onSelect: (id: number) => void }) {
  return (
    <button type="button" className="vacancy-card" onClick={() => onSelect(vacancy.id)}>
      <div className="row row--between row--start">
        <div className="vacancy-card__title">
          <strong>{vacancy.title}</strong>
          <span className="muted small">{vacancy.company}</span>
        </div>
        <span className="score" title="Оценка соответствия">{vacancy.score}</span>
      </div>
      <div className="row row--wrap row--gap-xs">
        <StatusBadge status={vacancy.status} size="sm" />
        <span className="chip">{vacancy.source}</span>
        {vacancy.location && <span className="chip">{vacancy.location}</span>}
      </div>
      {vacancy.salary && <span className="small muted">{vacancy.salary}</span>}
    </button>
  )
}

export function VacancyList({ refreshKey, onSelect }: Props) {
  const [status, setStatus] = useState('')
  const [source, setSource] = useState('')
  const [query, setQuery] = useState('')
  const [limit, setLimit] = useState(20)

  const { data, loading, error, reload } = useApi(
    () => api.vacancies({ status: status || undefined, source: source || undefined, q: query || undefined, limit, offset: 0 }),
    [refreshKey, status, source, query, limit],
  )

  return (
    <div className="stack">
      <header className="page-header">
        <div>
          <p className="eyebrow">Воронка</p>
          <h1>Вакансии</h1>
        </div>
        {data && <span className="muted small">{data.total} шт.</span>}
      </header>

      <div className="filters">
        <input
          className="input"
          type="search"
          placeholder="Поиск по должности или компании"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <div className="filters__row">
          <select className="input" value={status} onChange={(event) => setStatus(event.target.value)}>
            <option value="">Все статусы</option>
            {FILTER_STATUSES.map((value) => (
              <option key={value} value={value}>
                {statusLabel(value)}
              </option>
            ))}
          </select>
          <input
            className="input"
            type="text"
            placeholder="Источник (hh.kz)"
            value={source}
            onChange={(event) => setSource(event.target.value)}
          />
        </div>
      </div>

      {error && (
        <div className="error-banner">
          <span>{error}</span>
          <button type="button" className="button button--ghost" onClick={reload}>
            Повторить
          </button>
        </div>
      )}

      {loading && !data && <div className="loading">Загрузка вакансий…</div>}

      {data && data.items.length === 0 && (
        <div className="empty-state">По этим фильтрам вакансий нет.</div>
      )}

      {data && data.items.length > 0 && (
        <div className="list">
          {data.items.map((vacancy) => (
            <VacancyCard key={vacancy.id} vacancy={vacancy} onSelect={onSelect} />
          ))}
        </div>
      )}

      {data && data.items.length < data.total && (
        <button type="button" className="button button--secondary" onClick={() => setLimit((value) => value + 20)}>
          Показать ещё
        </button>
      )}
    </div>
  )
}
