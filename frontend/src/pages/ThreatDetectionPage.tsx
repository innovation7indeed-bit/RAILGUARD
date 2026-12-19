import { AlertTriangle } from 'lucide-react'
import { Alert } from '../types'
import { AlertRow, Empty } from './DashboardPage'
export function ThreatDetectionPage({ alerts, onAcknowledge }: { alerts: Alert[]; onAcknowledge: (alert: Alert) => void }) {
  const priority = alerts.filter(alert => ['SUSPICIOUS', 'CRITICAL', 'DEVICE_FAILURE', 'WARNING'].includes(alert.category))
  return <><section className="page-intro"><div><p className="eyebrow">THREAT DETECTION</p><h1>Simulated event queue</h1><p>Events are software-generated indicators only. Review each alert through the verification workflow before taking action.</p></div></section><section className="panel"><div className="panel-title"><div><p className="eyebrow">CENTRAL EVENT ENGINE</p><h2>Alert history</h2></div><AlertTriangle color="#fb7185" /></div><div className="alert-list-full">{priority.length ? priority.map(alert => <AlertRow key={alert.id} alert={alert} onAcknowledge={onAcknowledge} />) : <Empty text="No simulated warning, suspicious, or device-failure events have been generated." />}</div></section></>
}
