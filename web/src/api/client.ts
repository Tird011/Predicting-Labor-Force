const BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");
const PREFIX = "/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function get<T>(path: string, params?: Record<string, string | number>): Promise<T> {
  const query = params ? "?" + new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)])) : "";
  let response: Response;
  try {
    response = await fetch(`${BASE}${PREFIX}${path}${query}`);
  } catch {
    throw new ApiError("The prediction server is not reachable. Start it with: uvicorn api.main:app --port 8000", 0);
  }
  if (!response.ok) {
    let detail = response.statusText;
    try {
      detail = (await response.json()).detail ?? detail;
    } catch {
      /* body was not JSON */
    }
    throw new ApiError(typeof detail === "string" ? detail : "The request was refused.", response.status);
  }
  return response.json() as Promise<T>;
}
