import apiClient from "./apiClient";

export async function listActivity(params = {}) {
  const { data } = await apiClient.get("/activity/", { params });
  return data;
}
