import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import cookieParser from "cookie-parser";
import express from "express";
import { rateLimit } from "express-rate-limit";
import helmet from "helmet";
import mongoose from "mongoose";
import { requireUser } from "./auth.js";
import { config } from "./config.js";
import { AppError, errorHandler } from "./errors.js";
import { ml } from "./ml.js";
import { account } from "./routes/account.js";
import { predictions } from "./routes/predictions.js";
import { examSchema, sopSchema } from "./schemas.js";

export const app = express();
if (config.production) app.set("trust proxy", 1); // the host puts one proxy in front
app.use(helmet());
app.use(express.json({ limit: "100kb" }));
app.use(cookieParser());

app.get("/api/health", (_req, res) => {
  const database = mongoose.connection.readyState === 1;
  res.status(database ? 200 : 503).json({ status: database ? "ok" : "no database" });
});

app.use("/api", rateLimit({ windowMs: 60_000, limit: 120, standardHeaders: true, legacyHeaders: false,
  message: { error: "Too many requests. Please slow down." } }));
app.use("/api/account", account);
app.use("/api/predictions", requireUser, predictions);
app.post("/api/sop", requireUser, async (req, res) => res.json(await ml("/sop", sopSchema.parse(req.body))));
app.get("/api/models", requireUser, async (_req, res) => res.json(await ml("/models")));
app.get("/api/exams", requireUser, async (_req, res) => res.json(await ml("/exams")));
app.post("/api/exams/check", requireUser, async (req, res) => res.json(await ml("/exams/check", examSchema.parse(req.body))));
app.use("/api", () => {
  throw new AppError(404, "No such API route.");
});

// The built React app is served from the same address, so there is only one website.
const client = fileURLToPath(new URL("../../client/dist", import.meta.url));
if (existsSync(client)) {
  app.use(express.static(client, { index: false, maxAge: "1h" }));
  app.get("/{*path}", (_req, res) => res.sendFile("index.html", { root: client }));
}
app.use(errorHandler);
