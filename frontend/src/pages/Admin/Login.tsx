import { useState, type FormEvent } from 'react'
import { errorText, login } from '../../api/admin'
import { t } from '../../i18n'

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
    <section className="login">
      <img src="/favicon.svg" alt="" width="56" height="56" />
      <h1>{t('Yönetici girişi', 'Admin login')}</h1>
      <p className="muted">{t('Kuralları, sınıfları ve ders programını değiştirmek için giriş yapın.', 'Log in to change the rules, rooms and schedule.', 'Kuralları, odaları ve toplantı takvimini değiştirmek için giriş yapın.', 'Log in to change the rules, rooms and meetings.')}</p>
      {expired && !error && (
        <p className="alert" role="status">
          {t('Oturum sona erdi; son değişiklik kaydedilmedi. Yeniden giriş yapın.', 'Your session ended; the last change was not saved. Please log in again.')}
        </p>
      )}
      <form className="panel" onSubmit={(event) => void submit(event)}>
        <label className="field">
          {t('Şifre', 'Password')}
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
          {busy ? t('Giriş yapılıyor…', 'Logging in…') : t('Giriş yap', 'Log in')}
        </button>
      </form>
    </section>
  )
}
