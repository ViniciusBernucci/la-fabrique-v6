import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { allocate, get, setFields } from "./lib/ports.mjs";
import { findSiblingBackend } from "./lib/discover-pair.mjs";
import { sanitizeKey } from "./lib/key.mjs";

const DIR = path.dirname(fileURLToPath(import.meta.url));
const LOGS_DIR = path.join(DIR, "logs");

const FALLBACK_BACKEND_PORT = 9080; // backend do stack principal (checkout da branch main)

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

function isContainerRunning(containerName) {
  try {
    const out = execFileSync("docker", ["inspect", "-f", "{{.State.Running}}", containerName], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    });
    return out.trim() === "true";
  } catch {
    return false;
  }
}

function ensureBackendStackUp(rawKey, backendWorktreePath) {
  const safeKey = sanitizeKey(rawKey);
  if (isContainerRunning(`intranet-${safeKey}-app`)) {
    console.log(`[setup-frontend] stack de backend da worktree "${rawKey}" já está de pé.`);
    return;
  }
  console.log(`[setup-frontend] subindo stack de backend da worktree "${rawKey}" (ainda não estava rodando)...`);
  execFileSync(
    "node",
    [path.join(DIR, "setup-backend-worktree.mjs"), "--key", rawKey, "--path", backendWorktreePath],
    { stdio: "inherit" }
  );
}

function generateProxyConf(frontendWorktreePath, backendPort) {
  // 127.0.0.1, não "localhost": o Node do ng serve resolve "localhost" preferindo IPv6, e o
  // encaminhamento de porta do Docker Desktop (WSL2) já ficou com rota IPv6 obsoleta apontando
  // para um container antigo depois de uma porta ser reciclada — IPv4 direto evita essa armadilha.
  const proxyConf = {
    "/intranet": { target: "http://127.0.0.1", secure: false, changeOrigin: true },
    "/api": { target: `http://127.0.0.1:${backendPort}`, secure: false, changeOrigin: true },
  };
  const proxyPath = path.join(frontendWorktreePath, "proxy.conf.json");
  fs.writeFileSync(proxyPath, JSON.stringify(proxyConf, null, 2) + "\n");
  return proxyPath;
}

function startNgServe(rawKey, frontendWorktreePath, frontendPort) {
  const logPath = path.join(LOGS_DIR, `${sanitizeKey(rawKey)}-ng-serve.log`).replace(/\\/g, "/");
  fs.mkdirSync(LOGS_DIR, { recursive: true });
  const scriptPath = path.join(DIR, "start-ng-serve.ps1");
  const out = execFileSync(
    "powershell.exe",
    [
      "-NoProfile",
      "-ExecutionPolicy", "Bypass",
      "-File", scriptPath,
      "-WorktreePath", frontendWorktreePath,
      "-Port", String(frontendPort),
      "-LogPath", logPath,
    ],
    { encoding: "utf8" }
  );
  const pid = out.trim();
  console.log(`[setup-frontend] ng serve disparado (PID launcher=${pid}), log em ${logPath}`);
  return { pid, logPath };
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  // Sem --path/--key: assume que está rodando como hook de setup do ORCA (cwd = raiz da worktree).
  const worktreePathArg = args.path ?? process.cwd();
  const rawKey = args.key ?? path.basename(worktreePathArg);
  const frontendWorktreePath = path.resolve(worktreePathArg).replace(/\\/g, "/");

  console.log(`[setup-frontend] worktree="${rawKey}" path=${frontendWorktreePath}`);

  if (args.reattach) {
    const existing = get(rawKey);
    if (existing?.ngServePid) {
      console.log(`[setup-frontend] --reattach: encerrando ng serve anterior (PID ${existing.ngServePid})...`);
      try {
        execFileSync("taskkill", ["/PID", existing.ngServePid, "/T", "/F"], { stdio: "inherit" });
      } catch (err) {
        console.warn(`[setup-frontend] aviso: não foi possível encerrar PID anterior (${err.message}) — seguindo mesmo assim.`);
      }
    }
  }

  const frontendPort = await allocate(rawKey, "frontend", frontendWorktreePath);
  console.log(`[setup-frontend] porta alocada: ${frontendPort}`);

  const backendWorktreePath = findSiblingBackend(rawKey);
  let backendPort = FALLBACK_BACKEND_PORT;

  if (backendWorktreePath) {
    console.log(`[setup-frontend] worktree de backend irmã encontrada: ${backendWorktreePath}`);
    ensureBackendStackUp(rawKey, backendWorktreePath);
    const entry = get(rawKey);
    backendPort = entry?.backendPort ?? FALLBACK_BACKEND_PORT;
  } else {
    console.log(`[setup-frontend] nenhuma worktree de backend irmã encontrada — usando backend principal (porta ${FALLBACK_BACKEND_PORT}).`);
  }

  const proxyPath = generateProxyConf(frontendWorktreePath, backendPort);
  console.log(`[setup-frontend] proxy.conf.json gerado em ${proxyPath} -> /api => http://localhost:${backendPort}`);

  const { pid, logPath } = startNgServe(rawKey, frontendWorktreePath, frontendPort);
  await setFields(rawKey, { ngServePid: pid, ngServeLogPath: logPath });

  console.log(`[setup-frontend] concluído. Frontend da worktree "${rawKey}" deve subir em http://localhost:${frontendPort} (ver log em caso de erro).`);
}

main().catch((err) => {
  console.error("[setup-frontend] erro:", err.message);
  process.exit(1);
});
