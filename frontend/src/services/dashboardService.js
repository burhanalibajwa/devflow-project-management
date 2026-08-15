import apiClient from "./apiClient";

export async function getDashboardStats(params = {}) {
  const { data } = await apiClient.get("/dashboard/", { params });
  return data;
}

export async function listSprints(projectId) {
  const { data } = await apiClient.get("/sprints/", { params: { project: projectId } });
  return data;
}

export async function createSprint(payload) {
  const { data } = await apiClient.post("/sprints/", payload);
  return data;
}

export async function updateSprint(sprintId, payload) {
  const { data } = await apiClient.patch(`/sprints/${sprintId}/`, payload);
  return data;
}

export async function deleteSprint(sprintId) {
  await apiClient.delete(`/sprints/${sprintId}/`);
}

export async function getTaskCompletionReport(params = {}) {
  const { data } = await apiClient.get("/reports/task-completion/", { params });
  return data;
}

export async function getProjectProgressReport(params = {}) {
  const { data } = await apiClient.get("/reports/project-progress/", { params });
  return data;
}

export async function getTeamProductivityReport(params = {}) {
  const { data } = await apiClient.get("/reports/team-productivity/", { params });
  return data;
}

export async function getOverdueTasksReport(params = {}) {
  const { data } = await apiClient.get("/reports/overdue-tasks/", { params });
  return data;
}

export async function getPriorityDistributionReport(params = {}) {
  const { data } = await apiClient.get("/reports/priority-distribution/", { params });
  return data;
}

export async function getStatusDistributionReport(params = {}) {
  const { data } = await apiClient.get("/reports/status-distribution/", { params });
  return data;
}
