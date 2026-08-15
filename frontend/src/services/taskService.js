import apiClient from "./apiClient";

export async function listTasks(params = {}) {
  const { data } = await apiClient.get("/tasks/", { params });
  return data;
}

export async function createTask(payload) {
  const { data } = await apiClient.post("/tasks/", payload);
  return data;
}

export async function getTask(taskId) {
  const { data } = await apiClient.get(`/tasks/${taskId}/`);
  return data;
}

export async function updateTask(taskId, payload) {
  const { data } = await apiClient.patch(`/tasks/${taskId}/`, payload);
  return data;
}

export async function deleteTask(taskId) {
  await apiClient.delete(`/tasks/${taskId}/`);
}

export async function reorderTask(taskId, { status, position }) {
  const { data } = await apiClient.post(`/tasks/${taskId}/reorder/`, { status, position });
  return data;
}

export async function listLabels(organizationId) {
  const { data } = await apiClient.get("/labels/", { params: { organization: organizationId } });
  return data;
}

export async function createLabel({ organization, name, color }) {
  const { data } = await apiClient.post("/labels/", { organization, name, color });
  return data;
}

export async function deleteLabel(labelId) {
  await apiClient.delete(`/labels/${labelId}/`);
}
