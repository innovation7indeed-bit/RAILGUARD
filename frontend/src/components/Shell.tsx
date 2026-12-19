import { Activity, BarChart3, Bot, ClipboardList, Cpu, FileDown, LayoutDashboard, Map, Menu, RadioTower, Settings, ShieldAlert, Users, X } from 'lucide-react'
import { type ReactNode, useState } from 'react'
import { User } from '../types'
const NAV = [
  ['dashboard', 'Command Centre', LayoutDashboard], ['operations', 'Live Operations', Activity], ['devices', 'Device Management', Cpu],
  ['handheld', 'Handheld Simulator', RadioTower], ['quadruped', 'Quadruped Simulator', Bot], ['map', 'Railway Map', Map], ['threats', 'Threat Detection', ShieldAlert],
  ['incidents', 'Incident Management', ShieldAlert], ['analytics', 'Analytics', BarChart3], ['reports', 'Reports', FileDown],
  ['users', 'User Management', Users], ['settings', 'Settings', Settings],
] as const
export type Page = typeof NAV[number][0]

export function Shell({ page, setPage, user, onLogout, children, alertCount }: { page: Page; setPage: (page: Page) => void; user: User; onLogout: () => void; children: ReactNode; alertCount: number }) {
  const [open, setOpen] = useState(false)
  return <div className="app-shell">
    <aside className={open ? 'sidebar open' : 'sidebar'}>
      <div className="brand"><span className="brand-mark">RG</span><div><b>RAILGUARD</b><small>SECURITY OPERATIONS</small></div><button className="mobile-only icon-button" onClick={() => setOpen(false)} aria-label="Close navigation"><X /></button></div>
      <nav>{NAV.map(([key, label, Icon]) => <button key={key} className={page === key ? 'nav-item active' : 'nav-item'} onClick={() => { setPage(key); setOpen(false) }}><Icon size={18} />{label}{key === 'incidents' && alertCount > 0 && <em>{alertCount}</em>}</button>)}</nav>
      <div className="sidebar-foot">SOFTWARE-ONLY DEMONSTRATOR<br />v0.1 · India Standard Time</div>
    </aside>
    <main><header className="topbar"><button className="mobile-only icon-button" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu /></button><div className="connect"><i /> SYSTEM CONNECTED</div><div className="topbar-spacer" /><div className="clock">{new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'medium', timeZone: 'Asia/Kolkata' }).format(new Date())}</div><div className="profile"><span>{user.full_name.split(' ').map(x => x[0]).join('').slice(0, 2)}</span><div><b>{user.full_name}</b><small>{user.role.replace('_', ' ')}</small></div></div><button className="text-button" onClick={onLogout}>Sign out</button></header><div className="page-content">{children}</div></main>
  </div>
}

