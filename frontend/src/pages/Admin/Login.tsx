import { useState, type FormEvent } from 'react'
import { errorText, login } from '../../api/admin'

/** Tek şifreyle yönetici girişi (K3-06). Şifre backend'deki `.env` içindeki `ADMIN_PASSWORD`. */
export default function Login({ expired, onSuccess }: { expired: boolean; onSuccess: () => void }) {
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await login(password)
      onSuccess()
    } catch (cause) {
      setError(errorText(cause))
      setBusy(false)
    }
  }

  return (
    <section className="narrow">
      <h1>Yönetici girişi</h1>
      <p className="muted">Kuralları, sınıfları ve ders programını değiştirmek için giriş yapın.</p>
      {expired && !error && (
        <p className="alert" role="status">
          Oturum sona erdi; son değişiklik kaydedilmedi. Yeniden giriş yapın.
        </p>
      )}
      <form className="panel" onSubmit={(event) => void submit(event)}>
        <label className="field">
          Şifre
          <input
            type="password"
            autoComplete="current-password"
            autoFocus
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>
        {error && (
          <p className="alert" role="alert">
            {error}
          </p>
        )}
        <button className="button" type="submit" disabled={busy || !password}>
          {busy ? 'Giriş yapılıyor…' : 'Giriş yap'}
        </button>
      </form>
    </section>
  )
}
