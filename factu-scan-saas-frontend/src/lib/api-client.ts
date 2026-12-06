import axios from "axios";

const configuredUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const baseUrl = `${configuredUrl.replace(/\/$/, "").replace(/\/api\/v1$/, "")}/api/v1`;

export function apiUrl(path: string): string {
  return `${baseUrl}${path}`;
}

export function apiDocumentationUrl(): string {
  return baseUrl.replace(/\/api\/v1$/, "/docs");
}

export function organizationQuery(organizationId: string): string {
  return `organization_id=${encodeURIComponent(organizationId)}`;
}

export async function apiUpload<T>(path: string, body: FormData, onProgress?: (percent: number) => void): Promise<T> {
  try {
    const response = await axios.post<T>(apiUrl(path), body, {
      withCredentials: true,
      onUploadProgress: (event) => {
        if (event.total) onProgress?.(Math.round(event.loaded * 100 / event.total));
      },
    });
    return response.data;
  } catch (error) {
    if (axios.isAxiosError(error)) {
      throw new ApiError(error.response?.status ?? 0, error.response?.data?.error?.code ?? "upload_failed",
        error.response?.data?.error?.message ?? "Envoi du document impossible. Vérifiez la connexion au serveur.");
    }
    throw error;
  }
}

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string, public fields: string[] = []) {
    super(message);
    this.name = "ApiError";
  }
}

export async function apiDownload(path: string): Promise<Blob> {
  let response: Response;
  try {
    response = await fetch(apiUrl(path), { credentials: "include", cache: "no-store" });
  } catch {
    throw new ApiError(0, "network_error", "Connexion au serveur impossible.");
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new ApiError(response.status, payload?.error?.code ?? "download_failed", payload?.error?.message ?? "Téléchargement impossible.");
  }
  return response.blob();
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${baseUrl}${path}`, {
      ...options, credentials: "include", cache: "no-store",
      headers: { ...(options.body && !(options.body instanceof FormData) ? { "Content-Type": "application/json" } : {}), ...options.headers },
    });
  } catch {
    throw new ApiError(0, "network_error", "Connexion au serveur impossible. Vérifiez que le backend est démarré.");
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new ApiError(response.status, payload?.error?.code ?? "request_failed",
      payload?.error?.message ?? "Une erreur est survenue. Veuillez réessayer.", payload?.error?.fields ?? []);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

