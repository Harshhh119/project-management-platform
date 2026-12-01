const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(message, status, details = null) {
    super(message);
    this.status = status;
    this.details = details;
  }
}

export function getStoredToken() {
  return localStorage.getItem("taskflow_token");
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem("taskflow_token", token);
  } else {
    localStorage.removeItem("taskflow_token");
  }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const payload = await response.json().catch(() => null);

  if (!response.ok) {
    const message =
      payload?.error?.message ||
      payload?.detail ||
      `Request failed with status ${response.status}`;
    throw new ApiError(message, response.status, payload?.error?.details || null);
  }

  return payload;
}

export const api = {
  // Auth
  register: (data) => request("/auth/register", { method: "POST", body: JSON.stringify(data) }),
  login: (data) => request("/auth/login", { method: "POST", body: JSON.stringify(data) }),
  logout: () => request("/auth/logout", { method: "POST" }),
  me: () => request("/auth/me"),

  // Dashboard & Users
  getDashboardStats: () => request("/dashboard/stats"),
  searchUsers: (q = "") => request(`/users${q ? `?q=${encodeURIComponent(q)}` : ""}`),

  // Projects
  listProjects: (page = 1, pageSize = 20) =>
    request(`/projects?page=${page}&page_size=${pageSize}`),
  createProject: (data) => request("/projects", { method: "POST", body: JSON.stringify(data) }),
  getProject: (id) => request(`/projects/${id}`),
  updateProject: (id, data) =>
    request(`/projects/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteProject: (id) => request(`/projects/${id}`, { method: "DELETE" }),
  addProjectMember: (projectId, userId) =>
    request(`/projects/${projectId}/members`, {
      method: "POST",
      body: JSON.stringify({ user_id: userId }),
    }),
  removeProjectMember: (projectId, userId) =>
    request(`/projects/${projectId}/members/${userId}`, { method: "DELETE" }),

  // Tasks
  listProjectTasks: (projectId, params = {}) => {
    const qs = new URLSearchParams();
    if (params.status) qs.set("status", params.status);
    if (params.priority) qs.set("priority", params.priority);
    if (params.search) qs.set("search", params.search);
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    const query = qs.toString();
    return request(`/projects/${projectId}/tasks${query ? `?${query}` : ""}`);
  },
  createTask: (projectId, data) =>
    request(`/projects/${projectId}/tasks`, { method: "POST", body: JSON.stringify(data) }),
  getTask: (taskId) => request(`/tasks/${taskId}`),
  updateTask: (taskId, data) =>
    request(`/tasks/${taskId}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteTask: (taskId) => request(`/tasks/${taskId}`, { method: "DELETE" }),
};
