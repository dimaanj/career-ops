const STATUS_LABELS: Record<string, string> = {
  found: 'Найдена',
  matched: 'Подходит',
  enriched: 'Контакт найден',
  draft_ready: 'Ждёт апрува',
  approved: 'Одобрена',
  sending: 'Отправляется',
  sent: 'Отправлено',
  failed: 'Ошибка',
  replied: 'Ответ',
  interview: 'Интервью',
  rejected: 'Отказ',
  no_response: 'Нет ответа',
  skipped: 'Пропущена',
  archived: 'Архив',
  pending: 'Ждёт апрува',
  ok: 'OK',
  rate_limited: 'Лимит',
  limit_reached: 'Лимит',
  paused: 'Пауза',
  error: 'Ошибка',
  success: 'Успех',
  partial: 'Частично',
  queued: 'В очереди',
  running: 'Выполняется',
  queued_run: 'В очереди',
}

const STATUS_GROUPS: Record<string, string> = {
  found: 'neutral',
  matched: 'info',
  enriched: 'info',
  draft_ready: 'warning',
  pending: 'warning',
  approved: 'accent',
  sending: 'warning',
  sent: 'success',
  replied: 'success',
  interview: 'success',
  success: 'success',
  ok: 'success',
  skipped: 'neutral',
  archived: 'neutral',
  rejected: 'neutral',
  no_response: 'neutral',
  failed: 'danger',
  error: 'danger',
  limit_reached: 'danger',
  rate_limited: 'warning',
  paused: 'warning',
  partial: 'warning',
  queued: 'neutral',
  running: 'info',
}

export function statusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status
}

interface Props {
  status: string
  size?: 'sm' | 'md'
}

export function StatusBadge({ status, size = 'md' }: Props) {
  const group = STATUS_GROUPS[status] ?? 'neutral'
  return (
    <span className={`status-badge status-badge--${group} status-badge--${size}`}>
      <span className="status-badge__dot" aria-hidden="true" />
      {statusLabel(status)}
    </span>
  )
}

const CHANNEL_LABELS: Record<string, string> = {
  email: 'Email',
  telegram: 'Telegram',
  form: 'Форма',
  linkedin: 'LinkedIn',
}

export function channelLabel(channel: string | null | undefined): string {
  if (!channel) return '—'
  return CHANNEL_LABELS[channel] ?? channel
}

const ARTIFACT_LABELS: Record<string, string> = {
  cover_letter: 'Сопроводительное письмо',
  email: 'Письмо',
  telegram_dm: 'Сообщение в Telegram',
  cv_diff: 'CV-diff',
  form_answers: 'Ответы формы',
}

export function artifactLabel(type: string): string {
  return ARTIFACT_LABELS[type] ?? type
}
