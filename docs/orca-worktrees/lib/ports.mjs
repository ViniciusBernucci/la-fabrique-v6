import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const DIR = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const CONFIG_PATH = path.join(DIR, "config.json");
const REGISTRY_PATH = path.join(DIR, "ports-registry.json");
const LOCK_PATH = REGISTRY_PATH + ".lock";

function sleepSync(ms) {
  const sab = new SharedArrayBuffer(4);
  const view = new Int32Array(sab);
  Atomics.wait(view, 0, 0, ms);
}

function acquireLock() {
  for (let i = 0; i < 50; i++) {
    try {
      fs.writeFileSync(LOCK_PATH, String(process.pid), { flag: "wx" });
      return;
    } catch (err) {
      if (err.code !== "EEXIST") throw err;
      sleepSync(100);
    }
  }
  throw new Error(`Timeout esperando lock em ${LOCK_PATH}`);
}

function releaseLock() {
  fs.rmSync(LOCK_PATH, { force: true });
}

async function withLock(fn) {
  acquireLock();
  try {
    return await fn();
  } finally {
    releaseLock();
  }
}

function readConfig() {
  return JSON.parse(fs.readFileSync(CONFIG_PATH, "utf8"));
}

function readRegistry() {
  if (!fs.existsSync(REGISTRY_PATH)) return {};
  const raw = fs.readFileSync(REGISTRY_PATH, "utf8").trim();
  return raw ? JSON.parse(raw) : {};
}

function writeRegistry(reg) {
  const tmp = REGISTRY_PATH + ".tmp";
  fs.writeFileSync(tmp, JSON.stringify(reg, null, 2) + "\n");
  fs.renameSync(tmp, REGISTRY_PATH);
}

function isPortFreeOnHost(port) {
  return new Promise((resolve) => {
    const srv = net.createServer();
    srv.once("error", () => resolve(false));
    srv.listen(port, "0.0.0.0", () => srv.close(() => resolve(true)));
  });
}

// Complementa o registry e o bind de teste: lê as portas HOST realmente publicadas por QUALQUER
// container (`docker ps`), não só as de worktrees conhecidas. Cobre o caso de uma entrada sumir
// do registry (ex.: pruneStale em corrida) enquanto o container dela continua rodando — sem isso
// o allocate() podia devolver uma porta já ocupada e o container novo nascia sem conseguir subir
// (bind already in use) ou, pior, com o encaminhamento de porta do Docker Desktop em estado
// inconsistente entre IPv4 e IPv6.
function dockerPublishedHostPorts() {
  try {
    const out = execFileSync("docker", ["ps", "--format", "{{.Ports}}"], { encoding: "utf8" });
    const ports = new Set();
    for (const match of out.matchAll(/:(\d+)->/g)) {
      ports.add(Number(match[1]));
    }
    return ports;
  } catch {
    // Docker CLI indisponível no momento da checagem: não bloqueia a alocação, só perde essa
    // camada extra de proteção (o bind de teste e o registry continuam valendo).
    return new Set();
  }
}

function pruneStale(reg) {
  for (const key of Object.keys(reg)) {
    const entry = reg[key];
    const paths = [entry.backendWorktreePath, entry.frontendWorktreePath].filter(Boolean);
    const anyAlive = paths.some((p) => fs.existsSync(p));
    if (paths.length > 0 && !anyAlive) {
      delete reg[key];
    }
  }
  return reg;
}

async function allocate(key, kind, worktreePath) {
  const config = readConfig();
  const field = kind === "frontend" ? "frontendPort" : "backendPort";
  const pathField = kind === "frontend" ? "frontendWorktreePath" : "backendWorktreePath";
  const pool = kind === "frontend" ? config.frontendPool : config.backendPool;

  return withLock(async () => {
    const reg = pruneStale(readRegistry());
    reg[key] ??= {};

    const already = reg[key][field];
    if (already) {
      // Uma vez atribuída, a porta é mantida pra sempre (até a entrada ser podada) — não
      // reverificamos liveness via bind de socket aqui: no Windows, o encaminhamento de porta
      // do Docker Desktop (WSL2) pode não aparecer como "ocupado" para um bind de teste feito
      // por um processo nativo, o que já causou troca indevida de porta em uso real.
      reg[key][pathField] = worktreePath;
      writeRegistry(reg);
      return already;
    }

    const taken = new Set(Object.values(reg).map((e) => e[field]).filter(Boolean));
    const published = dockerPublishedHostPorts();
    for (let p = pool.start; p <= pool.end; p++) {
      if (taken.has(p) || published.has(p)) continue;
      if (!(await isPortFreeOnHost(p))) continue;
      reg[key][field] = p;
      reg[key][pathField] = worktreePath;
      writeRegistry(reg);
      return p;
    }
    throw new Error(`Pool de portas '${kind}' esgotado (${pool.start}-${pool.end})`);
  });
}

async function release(key) {
  return withLock(async () => {
    const reg = readRegistry();
    delete reg[key];
    writeRegistry(reg);
  });
}

async function prune() {
  return withLock(async () => {
    const reg = pruneStale(readRegistry());
    writeRegistry(reg);
    return reg;
  });
}

function get(key) {
  const reg = readRegistry();
  return reg[key] ?? null;
}

async function setFields(key, fields) {
  return withLock(async () => {
    const reg = readRegistry();
    reg[key] ??= {};
    Object.assign(reg[key], fields);
    writeRegistry(reg);
    return reg[key];
  });
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const args = {};
  for (let i = 0; i < rest.length; i += 2) {
    args[rest[i].replace(/^--/, "")] = rest[i + 1];
  }

  if (cmd === "allocate") {
    const port = await allocate(args.key, args.kind, args.path);
    console.log(port);
    return;
  }
  if (cmd === "release") {
    await release(args.key);
    return;
  }
  if (cmd === "prune") {
    const reg = await prune();
    console.log(JSON.stringify(reg, null, 2));
    return;
  }
  if (cmd === "get") {
    console.log(JSON.stringify(get(args.key)));
    return;
  }
  if (cmd === "set-field") {
    const { key, field, value, ...rest } = args;
    await setFields(key, { [field]: value, ...rest });
    return;
  }
  if (cmd === "list") {
    const reg = readRegistry();
    const keys = Object.keys(reg);
    if (keys.length === 0) {
      console.log("Nenhuma worktree com porta alocada no momento.");
      return;
    }
    for (const key of keys) {
      const e = reg[key];
      console.log(`\n${key}`);
      if (e.frontendPort) console.log(`  frontend: http://localhost:${e.frontendPort}`);
      if (e.backendPort) console.log(`  backend:  http://localhost:${e.backendPort}`);
    }
    return;
  }

  console.error("Uso: node ports.mjs <allocate|release|prune|get|list> --key <nome> [--kind frontend|backend] [--path <caminho>]");
  process.exit(1);
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  main().catch((err) => {
    console.error(err.message);
    process.exit(1);
  });
}

export { allocate, release, prune, get, setFields, readRegistry, isPortFreeOnHost };
