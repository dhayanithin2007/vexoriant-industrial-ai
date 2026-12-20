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

export const industrialApi = {
  health: () => apiRequest<{ status: string; database_configured: boolean; auth_configured: boolean }>('/api/health'),
  me: (token: string) => apiRequest<{ id: string; email?: string; role: string }>('/api/v1/me', token),
  equipment: (token: string) => apiRequest<unknown[]>('/api/v1/equipment', token),
  alerts: (token: string) => apiRequest<unknown[]>('/api/v1/alerts', token),
  maintenance: (token: string) => apiRequest<unknown[]>('/api/v1/maintenance', token),
  summary: (token: string) => apiRequest<Record<string, number>>('/api/v1/analytics/summary', token),
};
