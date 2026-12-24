import { useEffect, useState } from 'react'
import { api } from '../api'
import { useApi } from '../hooks/useApi'
import { hapticNotify, hapticImpact } from '../telegram'
import { formatDateTime, makeIdempotencyKey } from '../utils'
import { artifactLabel, channelLabel, StatusBadge } from './StatusBadge'

interface Props {
  id: number
  refreshKey: number
  onBack: () => void
  onChanged: () => void
}

export function ApprovalDetail({ id, refreshKey, onBack, onChanged }: Props) {
  const { data, loading, error, reload } = useApi(() => api.approval(id), [id, refreshKey])
  const [selectedArtifactId, setSelectedArtifactId] = useState<number | null>(null)
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  const activeArtifact =
    data?.artifacts.find((artifact) => artifact.id === selectedArtifactId) ?? data?.artifacts[0] ?? null

  useEffect(() => {
    if (activeArtifact) setDraft(activeArtifact.content)
  }, [activeArtifact?.id, activeArtifact?.version])

  if (loading && !data) return <div className="loading">Загрузка пакета…</div>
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

  const isPending = data.status === 'pending'

  const runAction = async (key: string, action: () => Promise<void>) => {
    setBusy(key)
    setActionError(null)
    setNotice(null)
    try {
      await action()
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Неизвестная ошибка')
      hapticNotify('error')
    } finally {
      setBusy(null)
    }
  }

  const handleSave = () =>
    runAction('save', async () => {
      if (!activeArtifact) return
      if (!draft.trim()) throw new Error('Текст не может быть пустым')
      const updated = await api.editArtifact(id, activeArtifact.id, draft, activeArtifact.version)
      setNotice(`Сохранено, версия ${updated.version}`)
      hapticNotify('success')
      onChanged()
    })

  const handleDecision = (decision: 'approve' | 'regenerate' | 'skip') =>
    runAction(decision, async () => {
      const response = await api.decide(id, {
        decision,
        artifact_version: data.artifact_version,
        idempotency_key: makeIdempotencyKey(),
        comment: '',
      })
      hapticImpact(decision === 'approve' ? 'medium' : 'light')
      hapticNotify(decision === 'skip' ? 'warning' : 'success')
      if (decision === 'approve') {
        setNotice(
          response.message === 'Action recorded in simulated mode'
            ? 'Одобрено. Действие записано в симулированном режиме.'
            : 'Одобрено. Действие поставлено в очередь.',
        )
      } else if (decision === 'skip') {
        setNotice('Пакет отклонён.')
      } else {
        setNotice('Артефакты перегенерированы.')
      }
      onChanged()
    })

  return (
    <div className="stack">
      <div className="detail-topbar">
        <button type="button" className="button button--ghost" onClick={onBack}>
          ← К очереди
        </button>
        <StatusBadge status={data.status} />
      </div>

      {(notice || actionError) && (
        <div className={actionError ? 'error-banner' : 'notice-banner'}>
          <span>{actionError ?? notice}</span>
        </div>
      )}

      <section className="card">
        <h1 className="detail-title">{data.vacancy_title}</h1>
        <p className="detail-company">{data.company}</p>
        <div className="row row--wrap row--gap-xs">
          <span className="chip">Канал: {channelLabel(data.channel)}</span>
          <span className="chip">Версия: {data.artifact_version}</span>
          <span className="chip">Score: {data.score}</span>
          <span className="chip">{formatDateTime(data.created_at)}</span>
        </div>
        {data.risk_flags.length > 0 && (
          <div className="risk-list">
            {data.risk_flags.map((flag) => (
              <div key={flag} className="risk-item">
                <span aria-hidden="true">!</span> {flag}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="card">
        <h3>Контакт</h3>
        {data.contact ? (
          <div className="stack stack--xs">
            <strong>{data.contact.name}</strong>
            <span className="muted small">{data.contact.role}</span>
            <div className="contact-links">
              {data.contact.email && (
                <a href={`mailto:${data.contact.email}`} className="link">
                  {data.contact.email}
                </a>
              )}
              {data.contact.telegram && (
                <a
                  href={`https://t.me/${data.contact.telegram.replace(/^@/, '')}`}
                  target="_blank"
                  rel="noreferrer"
                  className="link"
                >
                  {data.contact.telegram}
                </a>
              )}
            </div>
            <span className="muted small">
              {data.contact.source} · confidence {Math.round(data.contact.confidence * 100)}% ·{' '}
              {data.contact.verified ? 'проверен' : 'не проверен'}
            </span>
          </div>
        ) : (
          <p className="muted small">Прямого контакта нет. Будет использована форма отклика.</p>
        )}
        <a href={data.vacancy.url} target="_blank" rel="noreferrer" className="link small">
          Открыть вакансию ↗
        </a>
      </section>

      <section className="card">
        <div className="row row--between">
          <h3>Артефакты</h3>
          {activeArtifact && <span className="chip">v{activeArtifact.version}</span>}
        </div>

        {data.artifacts.length === 0 && <div className="empty-state">Артефактов нет.</div>}

        {data.artifacts.length > 0 && (
          <>
            <div className="tabs">
              {data.artifacts.map((artifact) => (
                <button
                  key={artifact.id}
                  type="button"
                  className={`tab ${activeArtifact?.id === artifact.id ? 'is-active' : ''}`}
                  onClick={() => setSelectedArtifactId(artifact.id)}
                >
                  {artifactLabel(artifact.type)}
                </button>
              ))}
            </div>

            {activeArtifact && isPending ? (
              <>
                <textarea
                  className="textarea"
                  rows={12}
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                />
                <button
                  type="button"
                  className="button button--secondary"
                  disabled={busy !== null || draft === activeArtifact.content || !draft.trim()}
                  onClick={handleSave}
                >
                  {busy === 'save' ? 'Сохранение…' : 'Сохранить правку'}
                </button>
              </>
            ) : (
              activeArtifact && <pre className="artifact-preview">{activeArtifact.content}</pre>
            )}
          </>
        )}
      </section>

      {isPending && (
        <div className="action-bar">
          <button
            type="button"
            className="button button--primary button--grow"
            disabled={busy !== null}
            onClick={() => handleDecision('approve')}
          >
            {busy === 'approve' ? 'Отправка…' : 'Approve'}
          </button>
          <button
            type="button"
            className="button button--secondary"
            disabled={busy !== null}
            onClick={() => handleDecision('regenerate')}
          >
            {busy === 'regenerate' ? '…' : 'Regenerate'}
          </button>
          <button
            type="button"
            className="button button--danger-ghost"
            disabled={busy !== null}
            onClick={() => handleDecision('skip')}
          >
            {busy === 'skip' ? '…' : 'Skip'}
          </button>
        </div>
      )}
    </div>
  )
}
