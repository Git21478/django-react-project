import axios from "axios";
import { backendBaseURL } from "./constants";

const getCookie = (name) => {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(";").shift();
  return null;
};

const api = axios.create({
  baseURL: backendBaseURL,
  withCredentials: true,
  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",
});

api.interceptors.request.use(
  (config) => {
    const csrfToken = getCookie("csrftoken");
    if (csrfToken) {
      config.headers["X-CSRFToken"] = csrfToken;
    }
    return config;
  },
  (error) => Promise.reject(error),
);

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const url = error.config?.url ?? "";
    const publicUrls = [
      "user/me",
      "login/",
      "registration/",
      "password-reset/",
    ];
    const isPublicRequest = publicUrls.some((path) => url.includes(path));
    const detail = JSON.stringify(error.response?.data?.detail ?? "");
    const isAuthError =
      status === 401 ||
      (status === 403 && /credential|учетн|authenticat/i.test(detail));

    if (isAuthError && !isPublicRequest) {
      window.location.href = "/login";
    }

    return Promise.reject(error);
  },
);

export default api;
