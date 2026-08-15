import apiClient from "./apiClient";

export async function listAttachments(taskId) {
  const { data } = await apiClient.get(`/tasks/${taskId}/attachments/`);
  return data;
}

export async function uploadAttachment(taskId, file, onProgress) {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await apiClient.post(`/tasks/${taskId}/attachments/`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (onProgress && event.total) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    },
  });
  return data;
}

export async function deleteAttachment(attachmentId) {
  await apiClient.delete(`/attachments/${attachmentId}/`);
}
