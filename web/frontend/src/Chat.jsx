import { useEffect, useRef, useState } from 'react'
import { api } from './api.js'

const SUGGESTIONS = ['Prakash ki skills kya hain?', 'What projects has he built?', 'Internship experience?']

export default function Chat({ password, onReply }) {
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const end = useRef(null)

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'nearest' })
  }, [messages, busy])

  async function send(message) {
    if (!message.trim() || busy) return
    const history = messages.filter((m) => !m.error).slice(-20)
    setMessages((m) => [...m, { role: 'user', text: message }])
    setText('')
    setBusy(true)
    try {
      const data = await api('/chat', { method: 'POST', body: { message, history }, password })
      setMessages((m) => [...m, { role: 'model', text: data.reply.slice(0, 4000) }])
      onReply?.()
    } catch (e) {
      setMessages((m) => [...m, { role: 'model', text: e.message, error: true }])
    }
    setBusy(false)
  }

  return (
    <section className="card chat">
      <div className="messages">
        {messages.length === 0 && (
          <div className="chips">
            {SUGGESTIONS.map((s) => (
              <button key={s} className="chip" onClick={() => send(s)}>{s}</button>
            ))}
          </div>
        )}
        {messages.map((m, i) => (
          <p key={i} className={`bubble ${m.role}`}>{m.text}</p>
        ))}
        {busy && <p className="bubble model">Soch raha hoon...</p>}
        <div ref={end} />
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(text) }}>
        <input value={text} onChange={(e) => setText(e.target.value)} maxLength={1000}
          placeholder="Ask something..." />
        <button disabled={busy}>Send</button>
      </form>
    </section>
  )
}
