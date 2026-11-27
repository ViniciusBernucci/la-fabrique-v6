import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const DIR = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const CONFIG_PATH = path.join(DIR, "config.json");

function readConfig() {
  return JSON.parse(fs.readFileSync(CONFIG_PATH, "utf8"));
}

function findInRoots(roots, key) {
  for (const root of roots) {
    const candidate = path.join(root, key);
    if (fs.existsSync(candidate)) return candidate;
  }
  return null;
}

export function findSiblingBackend(key) {
  const config = readConfig();
  return findInRoots(config.backendWorkspaceRoots, key);
}

export function findSiblingFrontend(key) {
  const config = readConfig();
  return findInRoots(config.frontendWorkspaceRoots, key);
}
