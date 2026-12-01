export interface ApiErrorBody {
  error?: {
    code?: string;
    message?: string;
  };
}

export interface ApiRequestOptions {
  sessionScope?: "tenant" | "platform";
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  accessToken?: string;
  headers?: HeadersInit;
  body?: unknown;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? "/api/v1").replace(
  /\/$/,
  "",
);

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  if (options.body !== undefined)
    headers.set("Content-Type", "application/json");
  if (options.accessToken)
    headers.set("Authorization", `Bearer ${options.accessToken}`);

  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl}${path}`, {
      method: options.method ?? "GET",
      headers,
      signal: AbortSignal.timeout(30000),
      body:
        options.body === undefined ? undefined : JSON.stringify(options.body),
    });
  } catch {
    throw new ApiError("No se pudo conectar con la API.", 0, "network_error");
  }

  if (!response.ok) {
    if (response.status === 401 && options.accessToken)
      window.dispatchEvent(
        new Event(
          options.sessionScope === "platform"
            ? "traceflow:platform-session-expired"
            : "traceflow:session-expired",
        ),
      );
    const body = (await response.json().catch(() => ({}))) as ApiErrorBody;
    throw new ApiError(
      body.error?.message ?? "La solicitud no pudo completarse.",
      response.status,
      body.error?.code,
    );
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export function apiGet<T>(path: string, accessToken?: string): Promise<T> {
  return apiRequest<T>(path, { accessToken });
}

export async function apiDownload(
  path: string,
  accessToken: string,
): Promise<Blob> {
  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl}${path}`, {
      headers: { Authorization: `Bearer ${accessToken}`, Accept: "text/csv" },
      signal: AbortSignal.timeout(120000),
    });
  } catch {
    throw new ApiError("No se pudo descargar el reporte.", 0, "network_error");
  }
  if (!response.ok) {
    if (response.status === 401)
      window.dispatchEvent(new Event("traceflow:session-expired"));
    const body = (await response.json().catch(() => ({}))) as ApiErrorBody;
    throw new ApiError(
      body.error?.message ?? "No se pudo exportar el reporte.",
      response.status,
      body.error?.code,
    );
  }
  return response.blob();
}
