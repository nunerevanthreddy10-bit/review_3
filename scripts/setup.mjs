// One-time setup:  npm run setup
// Installs everything, builds the website and writes the private .env file.
import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { createInterface } from "node:readline/promises";
import { fileURLToPath } from "node:url";
import { venvPython } from "./python.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const at = (...parts) => path.join(root, ...parts);

function run(title, command, args, cwd = root) {
  console.log(`\n> ${title}`);
  // npm is a .cmd file on Windows, which only starts through a shell
  const result = spawnSync(command, args, { cwd, stdio: "inherit", shell: process.platform === "win32" && command === "npm" });
  if (result.status !== 0) {
    console.error(`\nThis step failed: ${title}`);
    process.exit(1);
  }
}

function findPython() {
  const choices = process.platform === "win32"
    ? [["py", "-3.12"], ["py", "-3.13"], ["py", "-3.11"], ["python"]]
    : [["python3.12"], ["python3.13"], ["python3.11"], ["python3"]];
  for (const [command, ...args] of choices) {
    const r = spawnSync(command, [...args, "-c", "import sys; print(sys.version_info >= (3, 11))"], { encoding: "utf8" });
    if (r.status === 0 && r.stdout.trim() === "True") return [command, ...args];
  }
  console.error("Python 3.11 or newer was not found. Install Python 3.12 from https://www.python.org and run this again.");
  process.exit(1);
}

async function askForDatabase() {
  const input = createInterface({ input: process.stdin, output: process.stdout });
  console.log("\nPaste your MongoDB connection string. Atlas shows it under Connect > Drivers.");
  let uri = (await input.question("Or press Enter to use MongoDB on this computer: ")).trim();
  if (!uri) uri = "mongodb://127.0.0.1:27017/admitai";
  if (uri.includes("<db_password>")) {
    const password = (await input.question("Database password: ")).trim();
    uri = uri.replace("<db_password>", encodeURIComponent(password));
  }
  input.close();
  const url = new URL(uri);
  if (url.pathname.length < 2) url.pathname = "/admitai"; // the name of the database to use
  return url.href;
}

if (!existsSync(at(".env"))) {
  const uri = await askForDatabase();
  const secret = () => randomBytes(32).toString("hex");
  writeFileSync(at(".env"), readFileSync(at(".env.example"), "utf8")
    .replace(/^MONGODB_URI=.*$/m, () => `MONGODB_URI=${uri}`)
    .replace(/^JWT_SECRET=.*$/m, `JWT_SECRET=${secret()}`)
    .replace(/^ML_API_KEY=.*$/m, `ML_API_KEY=${secret()}`));
  console.log("Saved your settings in .env. Keep this file private.");
}

const python = venvPython(root);
if (!existsSync(python)) {
  const [command, ...args] = findPython();
  run("Creating the Python environment", command, [...args, "-m", "venv", at("ml-service", ".venv")]);
}
run("Installing the Python packages", python, ["-m", "pip", "install", "-q", "-r", at("ml-service", "requirements.txt")]);
run("Installing the server packages", "npm", ["ci", "--no-audit", "--no-fund"], at("server"));
run("Installing the website packages", "npm", ["ci", "--no-audit", "--no-fund"], at("client"));
run("Building the website", "npm", ["run", "build"], at("client"));
console.log("\nReady. Start the app with:  npm start");
