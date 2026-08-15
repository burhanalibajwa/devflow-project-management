import apiClient, { clearTokens, setTokens } from "./apiClient";

export async function registerUser({ name, username, email, password, passwordConfirm }) {
  const { data } = await apiClient.post("/auth/register/", {
    name,
    username,
    email,
    password,
    password_confirm: passwordConfirm,
  });
  setTokens({ access: data.access, refresh: data.refresh });
  return data.user;
}

export async function loginUser({ email, password }) {
  const { data } = await apiClient.post("/auth/login/", { email, password });
  setTokens({ access: data.access, refresh: data.refresh });
  return data.user;
}

export async function logoutUser() {
  const refresh = localStorage.getItem("devflow_refresh_token");
  try {
    if (refresh) {
      await apiClient.post("/auth/logout/", { refresh });
    }
  } finally {
    clearTokens();
  }
}

export async function fetchProfile() {
  const { data } = await apiClient.get("/auth/me/");
  return data;
}

export async function updateProfile(payload) {
  const { data } = await apiClient.patch("/auth/me/", payload);
  return data;
}

export async function changePassword({ currentPassword, newPassword, newPasswordConfirm }) {
  const { data } = await apiClient.post("/auth/password/change/", {
    current_password: currentPassword,
    new_password: newPassword,
    new_password_confirm: newPasswordConfirm,
  });
  return data;
}

export async function forgotPassword(email) {
  const { data } = await apiClient.post("/auth/password/forgot/", { email });
  return data;
}

export async function resetPassword({ token, newPassword, newPasswordConfirm }) {
  const { data } = await apiClient.post("/auth/password/reset/", {
    token,
    new_password: newPassword,
    new_password_confirm: newPasswordConfirm,
  });
  return data;
}
