import apiClient from "./apiClient";

export async function listProjects(params = {}) {
  const { data } = await apiClient.get("/projects/", { params });
  return data;
}

export async function createProject(payload) {
  const { data } = await apiClient.post("/projects/", payload);
  return data;
}

export async function getProject(projectId) {
  const { data } = await apiClient.get(`/projects/${projectId}/`);
  return data;
}

export async function updateProject(projectId, payload) {
  const { data } = await apiClient.patch(`/projects/${projectId}/`, payload);
  return data;
}

export async function deleteProject(projectId) {
  await apiClient.delete(`/projects/${projectId}/`);
}

export async function listProjectMembers(projectId) {
  const { data } = await apiClient.get(`/projects/${projectId}/members/`);
  return data;
}

export async function addProjectMember(projectId, email) {
  const { data } = await apiClient.post(`/projects/${projectId}/members/`, { email });
  return data;
}

export async function removeProjectMember(projectId, memberId) {
  await apiClient.delete(`/projects/${projectId}/members/${memberId}/`);
}
