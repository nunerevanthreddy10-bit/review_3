export class ApiError extends Error {
  constructor(status, data) {
    super(data?.error ?? "The server could not be reached. Check your connection and try again.");
    this.status = status;
    this.fields = data?.fields ?? {};
  }
}

export async function api(path, { method = "GET", body } = {}) {
  let response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body && { "Content-Type": "application/json" },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0);
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/account")) window.dispatchEvent(new Event("signed-out"));
    throw new ApiError(response.status, data);
  }
  return data;
}
