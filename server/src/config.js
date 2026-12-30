import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

const envFile = fileURLToPath(new URL("../../.env", import.meta.url));
if (existsSync(envFile)) process.loadEnvFile(envFile);

function need(name) {
  const value = process.env[name];
  if (!value) throw new Error(`Set ${name} in the .env file (see .env.example).`);
  return value;
}

export const config = {
  port: Number(process.env.PORT || 5000),
  mongoUri: need("MONGODB_URI"),
  jwtSecret: need("JWT_SECRET"),
  mlUrl: need("ML_URL").replace(/\/$/, ""),
  mlKey: need("ML_API_KEY"),
  production: process.env.NODE_ENV === "production",
};
if (config.jwtSecret.length < 32) throw new Error("JWT_SECRET must be at least 32 characters.");
