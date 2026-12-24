import { api } from '../api'
import { useApi } from '../hooks/useApi'
import type { Contact } from '../types'
import { formatDateTime } from '../utils'
import { artifactLabel, channelLabel, StatusBadge } from './StatusBadge'

interface Props {
  id: number
  refreshKey: number
  onBack: () => void
  onOpenApproval: (id: number) => void
}

function ContactCard({ contact }: { contact: Contact }) {
  const telegramHandle = contact.telegram?.replace(/^@/, '')
  return (
    <div className="card card--compact">
      <div className="row row--between row--start">
        <div>
          <strong>{contact.name || 'Контакт не указан'}</strong>
          <div className="muted small">{contact.role}</div>
        </div>
        {contact.verified ? (
          <span className="pill pill--success">проверен</span>
        ) : (
          <span className="pill pill--warning">не проверен</span>
        )}
      </div>
      <div className="contact-links">
        {contact.email && (
          <a href={`mailto:${contact.email}`} className="link">
            {contact.email}
          </a>
        )}
        {contact.telegram && (
          <a
            href={`https://t.me/${telegramHandle}`}
            target="_blank"
            rel="noreferrer"
            className="link"
          >
            {contact.telegram}
          </a>
        )}
        {contact.linkedin_url && (
          <a href={contact.linkedin_url} target="_blank" rel="noreferrer" className="link">
            LinkedIn
          </a>
        )}
      </div>
      <div className="muted small">
        Источник: {contact.source} · confidence {Math.round(contact.confidence * 100)}%
      </div>
    </div>
  )
}

export function VacancyDetail({ id, refreshKey, onBack, onOpenApproval }: Props) {
  const { data, loading, error, reload } = useApi(() => api.vacancy(id), [id, refreshKey])

  if (loading && !data) return <div className="loading">Загрузка вакансии…</div>
  if (error) {
    return (
      <div className="stack">
        <button type="button" className="button button--ghost" onClick={onBack}>
          ← Назад
        </button>
        <div className="error-banner">
          <span>{error}</span>
          <button type="button" className="button button--ghost" onClick={reload}>
            Повторить
          </button>
        </div>
      </div>
    )
  }
  if (!data) return null

  return (
    <div className="stack">
      <div className="detail-topbar">
        <button type="button" className="button button--ghost" onClick={onBack}>
          ← Назад
        </button>
        <span className="score score--lg" title="Оценка соответствия">{data.score}</span>
      </div>

      <section className="card">
        <div className="row row--wrap row--gap-xs row--between">
          <StatusBadge status={data.status} />
          <span className="chip">{data.source}</span>
        </div>
        <h1 className="detail-title">{data.title}</h1>
        <p className="detail-company">{data.company}</p>
        <div className="meta-list">
          {data.salary && <span>{data.salary}</span>}
          {data.location && <span>{data.location}</span>}
          {data.channel && <span>Канал: {channelLabel(data.channel)}</span>}
        </div>
        <a href={data.url} target="_blank" rel="noreferrer" className="button button--secondary">
          Открыть вакансию ↗
        </a>
      </section>

      {data.approval && (
        <section className="card">
          <div className="row row--between">
            <div>
              <h3>Пакет апрува</h3>
              <p className="muted small">
                Статус: {data.approval.status} · версия {data.approval.artifact_version}
              </p>
            </div>
            <button
              type="button"
              className="button button--primary"
              onClick={() => onOpenApproval(data.approval!.id)}
            >
              Открыть
            </button>
          </div>
        </section>
      )}

      <section className="card">
        <h3>Описание</h3>
        <p className="pre-wrap">{data.description}</p>
      </section>

      <section className="stack stack--sm">
        <h3 className="section-title">Контакты</h3>
        {data.contacts.length === 0 ? (
          <div className="empty-state">Контакты не найдены.</div>
        ) : (
          data.contacts.map((contact) => <ContactCard key={contact.id} contact={contact} />)
        )}
      </section>

      {data.artifacts.length > 0 && (
        <section className="stack stack--sm">
          <h3 className="section-title">Артефакты</h3>
          {data.artifacts.map((artifact) => (
            <div key={artifact.id} className="card">
              <div className="row row--between">
                <strong>{artifactLabel(artifact.type)}</strong>
                <span className="chip">v{artifact.version}</span>
              </div>
              <pre className="artifact-preview">{artifact.content}</pre>
            </div>
          ))}
        </section>
      )}

      <section className="stack stack--sm">
        <h3 className="section-title">Журнал событий</h3>
        <div className="card">
          <ol className="timeline">
            {data.events.map((event) => (
              <li key={event.id} className="timeline__item">
                <span className="timeline__dot" aria-hidden="true" />
                <div>
                  <div className="timeline__message">{event.message}</div>
                  <div className="muted small">
                    {formatDateTime(event.created_at)} · {event.type}
                  </div>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </section>
    </div>
  )
}
