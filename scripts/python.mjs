import { existsSync } from "node:fs";
import path from "node:path";

/** The Python made by setup. The hosted version sets PYTHON instead. */
export function venvPython(root) {
  const venv = path.join(root, "ml-service", ".venv");
  return process.platform === "win32" ? path.join(venv, "Scripts", "python.exe") : path.join(venv, "bin", "python");
}

export function findRuntime(root) {
  if (process.env.PYTHON) return process.env.PYTHON;
  const python = venvPython(root);
  return existsSync(python) ? python : null;
}
