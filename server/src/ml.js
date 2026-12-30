import { config } from "./config.js";
import { AppError } from "./errors.js";

/** Calls the Python model service. Free hosting can take about a minute to wake up. */
export async function ml(path, body) {
  let response;
  try {
    response = await fetch(config.mlUrl + path, {
      method: body ? "POST" : "GET",
      headers: { "X-API-Key": config.mlKey, ...(body && { "Content-Type": "application/json" }) },
      body: body && JSON.stringify(body),
      signal: AbortSignal.timeout(90_000),
    });
  } catch (err) {
    console.error("Model service unreachable:", err.message);
    throw new AppError(503, "The prediction service is starting up. Please try again in a minute.");
  }
  const data = await response.json().catch(() => null);
  if (response.ok && data) return data;
  if (response.status === 422 && typeof data?.detail === "string") throw new AppError(422, data.detail);
  console.error("Model service error:", response.status, JSON.stringify(data));
  throw new AppError(503, "The prediction service is not available right now. Please try again in a minute.");
}
