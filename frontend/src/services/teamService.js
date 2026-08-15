import apiClient from "./apiClient";

export async function listTeams(organizationId) {
  const { data } = await apiClient.get("/teams/", { params: { organization: organizationId } });
  return data;
}

export async function createTeam({ organization, name, description }) {
  const { data } = await apiClient.post("/teams/", { organization, name, description });
  return data;
}

export async function getTeam(teamId) {
  const { data } = await apiClient.get(`/teams/${teamId}/`);
  return data;
}

export async function updateTeam(teamId, payload) {
  const { data } = await apiClient.patch(`/teams/${teamId}/`, payload);
  return data;
}

export async function deleteTeam(teamId) {
  await apiClient.delete(`/teams/${teamId}/`);
}

export async function listTeamMembers(teamId) {
  const { data } = await apiClient.get(`/teams/${teamId}/members/`);
  return data;
}

export async function addTeamMember(teamId, email) {
  const { data } = await apiClient.post(`/teams/${teamId}/members/`, { email });
  return data;
}

export async function removeTeamMember(teamId, memberId) {
  await apiClient.delete(`/teams/${teamId}/members/${memberId}/`);
}
