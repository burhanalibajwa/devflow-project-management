import apiClient from "./apiClient";

export async function listOrganizations() {
  const { data } = await apiClient.get("/organizations/");
  return data;
}

export async function createOrganization({ name, description }) {
  const { data } = await apiClient.post("/organizations/", { name, description });
  return data;
}

export async function getOrganization(orgId) {
  const { data } = await apiClient.get(`/organizations/${orgId}/`);
  return data;
}

export async function updateOrganization(orgId, payload) {
  const { data } = await apiClient.patch(`/organizations/${orgId}/`, payload);
  return data;
}

export async function deleteOrganization(orgId) {
  await apiClient.delete(`/organizations/${orgId}/`);
}

export async function listOrganizationMembers(orgId) {
  const { data } = await apiClient.get(`/organizations/${orgId}/members/`);
  return data;
}

export async function addOrganizationMember(orgId, { email, role }) {
  const { data } = await apiClient.post(`/organizations/${orgId}/members/`, { email, role });
  return data;
}

export async function updateOrganizationMemberRole(orgId, memberId, role) {
  const { data } = await apiClient.patch(`/organizations/${orgId}/members/${memberId}/`, { role });
  return data;
}

export async function removeOrganizationMember(orgId, memberId) {
  await apiClient.delete(`/organizations/${orgId}/members/${memberId}/`);
}
