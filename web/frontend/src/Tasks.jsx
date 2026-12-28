import { useState } from 'react'

export default function Tasks({ tasks, onAdd, onToggle, onDelete }) {
  const [title, setTitle] = useState('')
  const [due, setDue] = useState('')
  const left = tasks.filter((t) => !t.done).length

  function submit(e) {
    e.preventDefault()
    if (!title.trim()) return
    onAdd({ title, due })
    setTitle('')
    setDue('')
  }

  return (
    <aside className="card">
      <h2>Tasks ({left} left)</h2>
      <form onSubmit={submit}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="New task" maxLength={300} />
        <input type="date" value={due} onChange={(e) => setDue(e.target.value)} />
        <button>Add</button>
      </form>
      <ul>
        {tasks.map((t) => (
          <li key={t.id} className={t.done ? 'done' : ''}>
            <label>
              <input type="checkbox" checked={t.done} onChange={() => onToggle(t)} />
              <span>{t.title}{t.due && <small> · {t.due}</small>}</span>
            </label>
            <button className="chip" onClick={() => onDelete(t)} aria-label={`Delete ${t.title}`}>✕</button>
          </li>
        ))}
      </ul>
    </aside>
  )
}
