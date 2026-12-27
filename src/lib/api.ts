export const API_BASE_URL = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') ?? '';

export type ApiError = { detail?: string };
export async function apiRequest<T>(path: string, accessToken?: string, init: RequestInit = {}): Promise<T> {
  if (!API_BASE_URL) throw new Error('Backend URL is not configured. Set VITE_API_URL in the frontend environment.');
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      ...init.headers,
    },
  });
  const data = await response.json().catch(() => ({})) as ApiError;
  if (!response.ok) throw new Error(data.detail ?? `API request failed (${response.status})`);
  return data as T;
}

export type Plant = { id:string; name:string; site_code?:string|null; timezone?:string };
export type EquipmentAsset = { id:string; name:string; asset_type:string; location?:string|null; serial_number?:string|null; plant_id?:string|null; temperature_limit_c?:number; vibration_limit_mm_s?:number };
export const industrialApi = {
  health: () => apiRequest<{ status: string; database_configured: boolean; auth_configured: boolean }>('/api/health'),
  me: (token: string) => apiRequest<{ id: string; email?: string; full_name?: string; role: string; plant_id?: string | null }>('/api/v1/me', token),
  equipment: (token: string, plantId?: string) => apiRequest<EquipmentAsset[]>(`/api/v1/equipment${plantId ? `?plant_id=${encodeURIComponent(plantId)}` : ''}`, token),
  createEquipment: (token: string, payload: {name:string;asset_type:string;plant_id?:string;location?:string;serial_number?:string;temperature_limit_c?:number;vibration_limit_mm_s?:number}) => apiRequest<EquipmentAsset>('/api/v1/equipment', token, {method:'POST',body:JSON.stringify(payload)}),
  plants: (token: string) => apiRequest<Plant[]>('/api/v1/plants', token),
  createPlant: (token: string, payload: {name:string;site_code?:string;timezone?:string}) => apiRequest<Plant>('/api/v1/plants', token, {method:'POST',body:JSON.stringify(payload)}),
  snapshot: (token: string, plantId?: string) => apiRequest<Array<{ id: string; name: string; asset_type: string; location?: string; temperature_limit_c?: number; vibration_limit_mm_s?: number; latest_telemetry: { temperature_c: number; vibration_mm_s: number; current_a?: number | null; voltage_v?: number | null; recorded_at: string; source?: string } | null }>>(`/api/v1/monitoring/snapshot${plantId ? `?plant_id=${encodeURIComponent(plantId)}` : ''}`, token),
  alerts: (token: string) => apiRequest<unknown[]>('/api/v1/alerts', token),
  maintenance: (token: string) => apiRequest<unknown[]>('/api/v1/maintenance', token),
  summary: (token: string) => apiRequest<Record<string, number>>('/api/v1/analytics/summary', token),
};
