import { ZodError } from "zod";

/** An error whose message is safe and useful to show to the student. */
export class AppError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export function errorHandler(err, _req, res, _next) {
  if (err instanceof ZodError) {
    const fields = Object.fromEntries(err.issues.map((i) => [i.path.join("."), i.message]));
    return res.status(400).json({ error: err.issues[0].message, fields });
  }
  if (err instanceof AppError) return res.status(err.status).json({ error: err.message });
  if (err.type === "entity.parse.failed") return res.status(400).json({ error: "The request is not valid JSON." });
  if (err.type === "entity.too.large") return res.status(413).json({ error: "The text is too long." });
  console.error(err);
  return res.status(500).json({ error: "Something went wrong on the server. Please try again." });
}
