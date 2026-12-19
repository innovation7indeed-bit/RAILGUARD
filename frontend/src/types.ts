export type Role = 'ADMINISTRATOR' | 'RPF_OFFICER' | 'INSPECTION_OPERATOR'

export interface User { id: number; email: string; full_name: string; role: Role; is_active: boolean }
export interface Station { id: number; code: string; name: string; city: string; latitude: number; longitude: number; is_demo_location: boolean }
export interface Device {
  id: number; device_code: string; name: string; device_type: 'HANDHELD' | 'QUADRUPED'; station_id: number | null
  station_name?: string | null; operational_status: string; communication_status: string; battery_percent: number; sensor_health: number
  position_x: number; position_y: number; heading: number; current_scenario: string; mission_status: string; mission_progress: number
  last_seen_at: string | null; created_at?: string; updated_at?: string
}
export interface Reading { id: number; captured_at: string; chemical_response: number; temperature: number; humidity: number; sensitivity: number; confidence: number; health: number; classification: string }
export interface Alert { id: number; alert_code: string; device_id: number; device_code: string; device_type: string; category: string; priority: string; classification: string; station_name: string | null; created_at: string; acknowledged_at: string | null; simulation_scenario: string; reading_snapshot: Record<string, number> }
export interface Incident { id: number; incident_code: string; status: string; remarks: string | null; created_at: string; updated_at: string; alert: Alert }
export interface Scenario { id: number; code: string; name: string; description: string; config: Record<string, unknown>; is_active: boolean }
export interface Dashboard { metrics: Record<string, number>; alerts: Alert[]; devices: Device[]; activity: { when: string; action: string; detail: Record<string, unknown> }[] }

