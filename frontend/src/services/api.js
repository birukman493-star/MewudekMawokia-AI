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
export const startMonitoring = (position) =>
  request('/monitor/start', { method: 'POST', body: position || {} });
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
  // Profile
export const getProfile = () => request('/profile');
export const savePhone = (phone) =>
  request('/profile/phone', { method: 'PUT', body: { phone } });

// Patient: caregiver contact and assistance
export const getMyCaregivers = () => request('/patient/caregivers');
export const requestAssistance = (position) =>
  request('/patient/assistance-requests', { method: 'POST', body: position || {} });
export const getLatestAssistance = () =>
  request('/patient/assistance-requests/latest');

// Caregiver: patient contacts and assistance
export const getCaregiverContacts = () => request('/caregiver/contacts');
export const getOpenAssistance = () => request('/caregiver/assistance-requests');
export const acknowledgeAssistance = (requestId) =>
  request(`/caregiver/assistance-requests/${requestId}/acknowledge`, { method: 'POST' });
export async function getSpeechAudio(language, kind) {
  const token = localStorage.getItem('token');
  const params = new URLSearchParams({ language, kind });

  const res = await fetch(`${BASE_URL}/speak?${params.toString()}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });

  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Voice not ready.');
  }
  return res.blob();
}