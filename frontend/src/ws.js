// WebSocket tới /ws (Nginx chia tải về 2 BE; sự kiện đi qua Redis Pub/Sub nên BE nào cũng phát được).
import { token } from './api'

export function moWebSocket(rooms, onEvent, onStatus = () => {}) {
  let ws
  let dong = false
  let ping
  let thuLai = 1000
  const ketNoi = () => {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    ws = new WebSocket(`${proto}://${location.host}/ws?token=${encodeURIComponent(token.get() || '')}`)
    ws.onopen = () => {
      thuLai = 1000
      onStatus(true)
      rooms.forEach((room) => ws.send(JSON.stringify({ type: 'join', room })))
      ping = setInterval(() => ws.readyState === 1 && ws.send(JSON.stringify({ type: 'ping' })), 10000)
    }
    ws.onmessage = (e) => {
      const { event, data } = JSON.parse(e.data)
      if (event !== 'pong' && event !== 'da-vao') onEvent(event, data)
    }
    ws.onclose = () => {
      clearInterval(ping)
      onStatus(false)
      if (!dong) setTimeout(ketNoi, (thuLai = Math.min(thuLai * 2, 10000)))
    }
  }
  ketNoi()
  return () => {
    dong = true
    clearInterval(ping)
    ws?.close()
  }
}
