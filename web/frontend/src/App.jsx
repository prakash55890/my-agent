import { useState } from 'react'
import { api } from './api.js'
import Chat from './Chat.jsx'
import Tasks from './Tasks.jsx'

export default function App() {
  const [password, setPassword] = useState('')
  const [typed, setTyped] = useState('')
  const [tasks, setTasks] = useState([])
  const [error, setError] = useState('')
  const owner = password !== ''

  async function run(path, options, pass = password) {
    try {
      setTasks(await api(path, { ...options, password: pass }))
      setError('')
      return true
    } catch (e) {
      setError(e.message)
      return false
    }
  }

  async function login(e) {
    e.preventDefault()
    if (await run('/tasks', {}, typed)) setPassword(typed)
    setTyped('')
  }

  return (
    <main>
      <header>
        <h1>🤖 Prakash ka Agent</h1>
        {owner ? (
          <button onClick={() => { setPassword(''); setTasks([]) }}>Logout</button>
        ) : (
          <form onSubmit={login}>
            <input type="password" value={typed} onChange={(e) => setTyped(e.target.value)}
              placeholder="Owner password" />
            <button>Login</button>
          </form>
        )}
      </header>
      {error && <p className="error">{error}</p>}
      <div className={owner ? 'layout two' : 'layout'}>
        {/* key: a fresh chat on login and logout */}
        <Chat key={owner ? 'owner' : 'guest'} password={password}
          onReply={owner ? () => run('/tasks') : undefined} />
        {owner && (
          <Tasks tasks={tasks}
            onAdd={(body) => run('/tasks', { method: 'POST', body })}
            onToggle={(t) => run(`/tasks/${t.id}`, { method: 'PATCH', body: { done: !t.done } })}
            onDelete={(t) => run(`/tasks/${t.id}`, { method: 'DELETE' })} />
        )}
      </div>
    </main>
  )
}
