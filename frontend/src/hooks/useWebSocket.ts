import { useEffect, useRef, useCallback } from 'react'

export function useWebSocket(
  url: string,
  onMessage: (data: any) => void,
  token?: string | null,
) {
  const wsRef = useRef<WebSocket | null>(null)

  const connect = useCallback(() => {
    if (!token) return
    const fullUrl = `${url}?token=${token}`
    const ws = new WebSocket(fullUrl)
    wsRef.current = ws

    ws.onopen = () => {
      // connected
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        onMessage(data)
      } catch {}
    }

    ws.onclose = () => {
      // reconnect after 3 seconds
      setTimeout(connect, 3000)
    }
  }, [url, token, onMessage])

  useEffect(() => {
    connect()
    return () => {
      wsRef.current?.close()
    }
  }, [connect])

  const send = useCallback((data: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])

  return { send }
}
