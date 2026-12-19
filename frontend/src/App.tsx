import { type ReactNode, useCallback, useEffect, useState } from 'react'
import { Shell, Page } from './components/Shell'
import { SimulatedBanner } from './components/SimulatedBanner'
import { useRealtime } from './hooks/useRealtime'
import { api, ApiError, download } from './services/api'
import { Alert, Dashboard, Device, Incident, Reading, Scenario, Station, User } from './types'
import { LoginPage } from './pages/LoginPage'
import { DashboardPage } from './pages/DashboardPage'
import { DevicesPage } from './pages/DevicesPage'
import { HandheldPage } from './pages/HandheldPage'
import { QuadrupedPage } from './pages/QuadrupedPage'
import { MapPage } from './pages/MapPage'
import { IncidentsPage } from './pages/IncidentsPage'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { ReportsPage } from './pages/ReportsPage'
import { SettingsPage } from './pages/SettingsPage'
import { UsersPage } from './pages/UsersPage'
import { ThreatDetectionPage } from './pages/ThreatDetectionPage'

function App() {
  const [user, setUser] = useState<User | null>(() => { const stored = sessionStorage.getItem('railguard_user'); return stored ? JSON.parse(stored) : null })
  const [soundEnabled, setSoundEnabled] = useState(() => localStorage.getItem('railguard_alert_sound') !== 'off')
  const [page, setPage] = useState<Page>('dashboard'), [dashboard, setDashboard] = useState<Dashboard | null>(null)
  const [devices, setDevices] = useState<Device[]>([]), [stations, setStations] = useState<Station[]>([]), [scenarios, setScenarios] = useState<Scenario[]>([]), [alerts, setAlerts] = useState<Alert[]>([]), [incidents, setIncidents] = useState<Incident[]>([]), [analytics, setAnalytics] = useState<any>(null), [users, setUsers] = useState<User[]>([]), [notice, setNotice] = useState('')
  const notify = (message: string) => { setNotice(message); window.setTimeout(() => setNotice(''), 4500) }
  const load = useCallback(async () => {
    if (!sessionStorage.getItem('railguard_token')) return
    try {
      const [dash, list, stationList, scenarioList, alertList, incidentList, analytic] = await Promise.all([api<Dashboard>('/dashboard'), api<Device[]>('/devices'), api<Station[]>('/stations'), api<Scenario[]>('/scenarios'), api<Alert[]>('/alerts'), api<Incident[]>('/incidents'), api<any>('/analytics/overview')])
      setDashboard(dash); setDevices(list); setStations(stationList); setScenarios(scenarioList); setAlerts(alertList); setIncidents(incidentList); setAnalytics(analytic)
      if (user?.role === 'ADMINISTRATOR') api<User[]>('/users').then(setUsers).catch(() => {})
    } catch (error) { if (error instanceof ApiError && error.status === 401) logout(); else notify(error instanceof Error ? error.message : 'Unable to update operations data') }
  }, [user?.role])
  useEffect(() => { load() }, [load])
  useRealtime((type, payload) => {
    if (type === 'device.update') { setDevices(old => old.map(d => d.id === payload.id ? { ...d, ...payload } : d)); setDashboard(old => old ? { ...old, devices: old.devices.map(d => d.id === payload.id ? { ...d, ...payload } : d) } : old) }
    if (type === 'alert.created') { setAlerts(old => [payload, ...old]); notify(`New simulated alert: ${payload.classification}`); if (soundEnabled) { try { const ctx = new AudioContext(); const oscillator = ctx.createOscillator(); const gain = ctx.createGain(); oscillator.frequency.value = 880; gain.gain.value = .04; oscillator.connect(gain); gain.connect(ctx.destination); oscillator.start(); oscillator.stop(ctx.currentTime + .14) } catch { /* Browser may require a prior user interaction. */ } } load() }
    if (type.startsWith('incident.')) { load() }
  })
  function login(token: string, signedIn: User) { sessionStorage.setItem('railguard_token', token); sessionStorage.setItem('railguard_user', JSON.stringify(signedIn)); setUser(signedIn); setPage('dashboard') }
  function logout() { sessionStorage.removeItem('railguard_token'); sessionStorage.removeItem('railguard_user'); setUser(null); setDashboard(null); setDevices([]) }
  async function command(id: number, action: string, extras: any = {}) { try { await api(`/devices/${id}/commands`, { method: 'POST', body: JSON.stringify({ action, ...extras }) }); await load(); notify(`${action.replaceAll('_', ' ')} accepted`) } catch (e) { notify(e instanceof Error ? e.message : 'Command failed') } }
  async function createDevice(payload: any) { await api('/devices', { method: 'POST', body: JSON.stringify(payload) }); await load(); notify('Device registered') }
  async function createUser(payload: any) { await api('/users', { method: 'POST', body: JSON.stringify(payload) }); await load(); notify('User account created') }
  async function getReadings(id: number) { return api<Reading[]>(`/devices/${id}/readings`) }
  async function acknowledge(alert: Alert) { try { await api(`/alerts/${alert.id}/acknowledge`, { method: 'POST' }); await load(); notify('Alert acknowledged') } catch (e) { notify(e instanceof Error ? e.message : 'Could not acknowledge alert') } }
  async function updateIncident(id: number, status: string, remarks: string) { try { await api(`/incidents/${id}`, { method: 'PATCH', body: JSON.stringify({ status, remarks }) }); await load(); notify('Incident record updated') } catch (e) { notify(e instanceof Error ? e.message : 'Could not update incident') } }
  async function report(format: string) { try { await download(`/reports/inspections?format=${format}`, `railguard-inspections.${format}`); notify('Report download started') } catch (e) { notify(e instanceof Error ? e.message : 'Could not create report') } }
  function setAlertSound(enabled: boolean) { setSoundEnabled(enabled); localStorage.setItem('railguard_alert_sound', enabled ? 'on' : 'off') }
  if (!user) return <LoginPage onLogin={login} />
  const common = { devices, stations, scenarios, onCommand: command }
  let view: ReactNode = <DashboardPage data={dashboard} onNavigate={setPage} onAcknowledge={acknowledge} />
  if (page === 'operations') view = <DashboardPage data={dashboard} onNavigate={setPage} onAcknowledge={acknowledge} />
  if (page === 'devices') view = <DevicesPage devices={devices} stations={stations} user={user} onCreate={createDevice} onSelect={device => setPage(device.device_type === 'HANDHELD' ? 'handheld' : 'quadruped')} />
  if (page === 'handheld') view = <HandheldPage {...common} loadReadings={getReadings} />
  if (page === 'quadruped') view = <QuadrupedPage {...common} />
  if (page === 'map') view = <MapPage stations={stations} devices={devices} incidents={incidents} />
  if (page === 'threats') view = <ThreatDetectionPage alerts={alerts} onAcknowledge={acknowledge} />
  if (page === 'incidents') view = <IncidentsPage incidents={incidents} onUpdate={updateIncident} />
  if (page === 'analytics') view = <AnalyticsPage analytics={analytics} />
  if (page === 'reports') view = <ReportsPage onDownload={report} />
  if (page === 'users') view = <UsersPage users={users} current={user} onCreate={createUser} />
  if (page === 'settings') view = <SettingsPage soundEnabled={soundEnabled} onSoundChange={setAlertSound} />
  return <Shell page={page} setPage={setPage} user={user} onLogout={logout} alertCount={incidents.filter(i => ['PENDING_VERIFICATION', 'UNDER_INVESTIGATION'].includes(i.status)).length}><SimulatedBanner />{notice && <div className="toast">{notice}</div>}{view}</Shell>
}
export default App
