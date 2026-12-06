import { apiRequest } from "@/lib/api-client";
import type { AuthSession, LoginInput, RegisterInput } from "../types";

export const authApi = {
  me: () => apiRequest<AuthSession>("/auth/me"),
  login: (input: LoginInput) => apiRequest<AuthSession>("/auth/login", { method: "POST", body: JSON.stringify(input) }),
  register: (input: RegisterInput) => apiRequest<AuthSession>("/auth/register", { method: "POST", body: JSON.stringify(input) }),
  logout: () => apiRequest<void>("/auth/logout", { method: "POST" }),
};
