import apiClient from "./apiClient";

export async function listComments(taskId) {
  const { data } = await apiClient.get(`/tasks/${taskId}/comments/`);
  return data;
}

export async function addComment(taskId, content) {
  const { data } = await apiClient.post(`/tasks/${taskId}/comments/`, { content });
  return data;
}

export async function updateComment(commentId, content) {
  const { data } = await apiClient.patch(`/comments/${commentId}/`, { content });
  return data;
}

export async function deleteComment(commentId) {
  await apiClient.delete(`/comments/${commentId}/`);
}
