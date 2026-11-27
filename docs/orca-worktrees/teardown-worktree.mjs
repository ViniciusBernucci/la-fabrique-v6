import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { get, release } from "./lib/ports.mjs";
import { sanitizeKey } from "./lib/key.mjs";

const DIR = path.dirname(fileURLToPath(import.meta.url));
const GENERATED_DIR = path.join(DIR, "generated");
const ENV_DIR = path.join(DIR, "env");

function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i];
    if (!token.startsWith("--")) continue;
    const name = token.replace(/^--/, "");
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) {
      args[name] = true;
    } else {
      args[name] = next;
      i++;
    }
  }
  return args;
}

function tryExec(label, fn) {
  try {
    fn();
  } catch (err) {
    console.warn(`[teardown] aviso: ${label} falhou (${err.message}) — seguindo mesmo assim.`);
  }
}

function tearDownBackendStack(safeKey, envPath) {
  if (!fs.existsSync(envPath)) {
    console.log(`[teardown] env ${envPath} não existe — nenhum stack de backend pra derrubar.`);
    return;
  }
  const composeFile = path.join(DIR, "docker-compose.worktree.yml");
  console.log(`[teardown] derrubando stack docker da worktree (intranet-${safeKey}-*)...`);
  tryExec("docker compose down", () => {
    execFileSync("docker", ["compose", "--env-file", envPath, "-f", composeFile, "down"], { stdio: "inherit" });
  });
}

function killNgServe(ngServePid) {
  if (!ngServePid) return;
  console.log(`[teardown] encerrando ng serve (PID ${ngServePid})...`);
  tryExec("taskkill ng serve", () => {
    execFileSync("taskkill", ["/PID", String(ngServePid), "/T", "/F"], { stdio: "inherit" });
  });
}

function cleanupGeneratedFiles(safeKey) {
  const nginxConfPath = path.join(GENERATED_DIR, `${safeKey}.nginx.conf`);
  const envPath = path.join(ENV_DIR, `${safeKey}.env`);
  for (const p of [nginxConfPath, envPath]) {
    if (fs.existsSync(p)) {
      fs.rmSync(p, { force: true });
      console.log(`[teardown] removido ${p}`);
    }
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  // Sem --key: assume que está rodando como hook de archive do ORCA (cwd = raiz da worktree,
  // ainda existente nesse momento — o hook roda ANTES da remoção física).
  const rawKey = args.key ?? path.basename(process.cwd());
  const safeKey = sanitizeKey(rawKey);
  const entry = get(rawKey);

  if (!entry) {
    console.log(`[teardown] nenhuma entrada no registro para "${rawKey}" — nada pra fazer.`);
    return;
  }

  console.log(`[teardown] worktree="${rawKey}" (key=${safeKey})`);

  const envPath = path.join(ENV_DIR, `${safeKey}.env`);
  tearDownBackendStack(safeKey, envPath);
  killNgServe(entry.ngServePid);
  cleanupGeneratedFiles(safeKey);

  await release(rawKey);
  console.log(`[teardown] registro de portas liberado para "${rawKey}".`);
}

main().catch((err) => {
  console.error("[teardown] erro:", err.message);
  process.exit(1);
});
