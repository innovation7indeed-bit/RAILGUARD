import { FormEvent, useEffect, useState } from 'react'
import { LockKeyhole, ShieldCheck } from 'lucide-react'
import { api, ApiError } from '../services/api'
import { User } from '../types'

export function LoginPage({ onLogin }: { onLogin: (token: string, user: User) => void }) {
  const [setup, setSetup] = useState(false), [loading, setLoading] = useState(false), [error, setError] = useState('')
  const [form, setForm] = useState({ email: '', password: '', full_name: '' })
  useEffect(() => { api<{ setup_required: boolean }>('/auth/bootstrap-status').then(x => setSetup(x.setup_required)).catch(() => setError('Unable to connect to the RAILGUARD API. Confirm that the backend is running.')) }, [])
  async function submit(event: FormEvent) {
    event.preventDefault(); setLoading(true); setError('')
    try {
      const route = setup ? '/auth/bootstrap' : '/auth/login'
      const body = setup ? form : { email: form.email, password: form.password }
      const response = await api<{ access_token: string; user: User }>(route, { method: 'POST', body: JSON.stringify(body) })
      onLogin(response.access_token, response.user)
    } catch (e) { setError(e instanceof ApiError ? e.message : 'Sign-in failed.') } finally { setLoading(false) }
  }
  async function enterDemo() { setLoading(true); setError(''); try { const response = await api<{ access_token: string; user: User }>('/auth/demo', { method: 'POST' }); onLogin(response.access_token, response.user) } catch (e) { setError(e instanceof ApiError ? e.message : 'Local demonstration access is unavailable.') } finally { setLoading(false) } }
  return <div className="login-page"><div className="login-grid" /><section className="login-card"><div className="login-logo"><span>RG</span><div><b>RAILGUARD</b><small>INTELLIGENT RAIL SECURITY</small></div></div><div className="login-heading"><ShieldCheck /><h1>{setup ? 'Initialize command access' : 'Command centre access'}</h1><p>{setup ? 'Create the first administrator account. This secure one-time setup is disabled after completion.' : 'Use an authorized RAILGUARD account to enter the operations platform.'}</p></div>{error && <div className="form-error">{error}</div>}<form onSubmit={submit}>{setup && <label>Full name<input required minLength={2} value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} /></label>}<label>Official email<input required type="email" autoComplete="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} /></label><label>Passphrase<input required type="password" minLength={setup ? 12 : 1} autoComplete={setup ? 'new-password' : 'current-password'} value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} /></label><button className="primary-button" disabled={loading}><LockKeyhole size={17} />{loading ? 'Authorizing…' : setup ? 'Create administrator account' : 'Enter command centre'}</button></form><div className="demo-entry"><span>LOCAL TESTING</span><button className="secondary-button" disabled={loading} onClick={enterDemo}>Enter local demo without signing in</button></div><p className="login-note">This is a software-only training simulator. It does not validate real chemical signatures.</p></section></div>
}

