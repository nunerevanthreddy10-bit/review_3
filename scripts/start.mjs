// Starts the model service and the web server together:  npm start
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { findRuntime } from "./python.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
if (existsSync(path.join(root, ".env"))) process.loadEnvFile(path.join(root, ".env"));
const python = findRuntime(root);
if (!python || !process.env.ML_API_KEY) {
  console.error("Run this first:  npm run setup");
  process.exit(1);
}
const mlPort = new URL(process.env.ML_URL ??= "http://127.0.0.1:8000").port || "8000";

const children = [
  spawn(python, ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", mlPort], { cwd: path.join(root, "ml-service"), stdio: "inherit" }),
  spawn(process.execPath, ["src/index.js"], { cwd: path.join(root, "server"), stdio: "inherit" }),
];
let stopping = false;
function stop(code) {
  if (stopping) return;
  stopping = true;
  for (const child of children) child.kill();
  process.exitCode = code;
}
// If either part stops, stop the other, so a host can restart the whole app.
for (const child of children) {
  child.on("exit", (code) => stop(code ?? 1));
  child.on("error", (err) => { console.error(err.message); stop(1); });
}
for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => stop(0));
