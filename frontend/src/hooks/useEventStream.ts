import { useEffect, useRef, useState } from 'react'
import { getInitData } from '../telegram'

// ADR: docs/adr/0009-003-frontend-e2e-sse-reconnect-last-event-id.md
export function useEventStream(onEvent: () => void): boolean {
  const [connected, setConnected] = useState(false)
  const onEventRef = useRef(onEvent)
  const connectedRef = useRef(false)
  onEventRef.current = onEvent

  useEffect(() => {
    let stopped = false
    let controller: AbortController | null = null
    let reconnectTimer: number | null = null
    let lastEventId = 0

    const updateConnected = (value: boolean) => {
      connectedRef.current = value
      setConnected(value)
    }

    const scheduleReconnect = () => {
      if (stopped) return
      updateConnected(false)
      reconnectTimer = window.setTimeout(() => {
        void connect()
      }, 5000)
    }

    const connect = async () => {
      if (stopped) return
      controller = new AbortController()
      const headers: Record<string, string> = { Accept: 'text/event-stream' }
      const initData = getInitData()
      if (initData) headers['X-Telegram-Init-Data'] = initData
      if (lastEventId > 0) headers['Last-Event-ID'] = String(lastEventId)
      try {
        const response = await fetch('/api/v1/events/stream', {
          headers,
          signal: controller.signal,
        })
        if (!response.ok || !response.body) {
          throw new Error(`SSE failed with ${response.status}`)
        }
        updateConnected(true)
        const reader = response.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        while (!stopped) {
          const { done, value } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })
          let separator = buffer.indexOf('\n\n')
          while (separator >= 0) {
            const chunk = buffer.slice(0, separator)
            buffer = buffer.slice(separator + 2)
            separator = buffer.indexOf('\n\n')
            if (!chunk.includes('event:')) continue
            const idMatch = chunk.match(/^id:\s*(\d+)/m)
            if (idMatch) {
              const eventId = Number(idMatch[1])
              if (eventId <= lastEventId) continue
              lastEventId = eventId
            }
            if (chunk.includes('event: stream.connected')) continue
            onEventRef.current()
          }
        }
        scheduleReconnect()
      } catch {
        if (!stopped) scheduleReconnect()
      }
    }

    void connect()

    const pollTimer = window.setInterval(() => {
      if (!connectedRef.current) onEventRef.current()
    }, 10000)

    return () => {
      stopped = true
      controller?.abort()
      if (reconnectTimer !== null) window.clearTimeout(reconnectTimer)
      window.clearInterval(pollTimer)
    }
  }, [])

  return connected
}
