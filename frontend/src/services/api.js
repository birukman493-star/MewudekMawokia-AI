const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

async function request(path, { method = 'GET', body } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('token');
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed.');
  }
  return data;
}

// Auth
export const register = (payload) =>
  request('/auth/register', { method: 'POST', body: payload });

export const login = (email, password) =>
  request('/auth/login', { method: 'POST', body: { email, password } });

export const getMe = () => request('/auth/me');

// Dashboards
export const getDashboard = (role) => request(`/${role}/dashboard`);

// Patient
export const startMonitoring = () => request('/monitor/start', { method: 'POST' });
export const stopMonitoring = () => request('/monitor/stop', { method: 'POST' });
export const getMyFalls = () => request('/patient/falls');

// Live status: a patient omits patientId; a caregiver or admin passes the patient's id
export const getMonitorStatus = (patientId) =>
  request(patientId ? `/monitor/status?patient_id=${patientId}` : '/monitor/status');

// Caregiver
export const getAssignedPatients = () => request('/caregiver/patients');
export const getPatientFalls = (patientId) =>
  request(`/caregiver/patients/${patientId}/falls`);
export const acknowledgeFall = (fallId) =>
  request(`/caregiver/falls/${fallId}/acknowledge`, { method: 'POST' });

// Admin
export const getAdminOverview = () => request('/admin/overview');
export const getAdminUsers = () => request('/admin/users');
export const getAssignments = () => request('/admin/assignments');
export const createAssignment = (caregiverId, patientId) =>
  request('/admin/assignments', {
    method: 'POST',
    body: { caregiver_id: caregiverId, patient_id: patientId },
  });