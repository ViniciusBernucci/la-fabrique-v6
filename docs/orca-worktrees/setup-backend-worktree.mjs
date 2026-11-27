import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { allocate } from "./lib/ports.mjs";
import { sanitizeKey } from "./lib/key.mjs";

const DIR = path.dirname(fileURLToPath(import.meta.url));
const DOCKER_INTRANET_DIR = path.dirname(DIR);
const GENERATED_DIR = path.join(DIR, "generated");
const ENV_DIR = path.join(DIR, "env");
const LOGS_DIR = path.join(DIR, "logs");

function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i += 2) {
    args[argv[i].replace(/^--/, "")] = argv[i + 1];
  }
  return args;
}

function findMainNetworkName() {
  const out = execFileSync("docker", ["network", "ls", "--format", "{{.Name}}"], { encoding: "utf8" });
  const matches = out.split(/\r?\n/).filter((n) => n.includes("laravel_network"));
  if (matches.length !== 1) {
    throw new Error(
      `Rede do stack principal não encontrada ou ambígua (candidatos: ${JSON.stringify(matches)}). ` +
        "Confirme manualmente com 'docker network ls' e ajuste o script."
    );
  }
  return matches[0];
}

function generateNginxConf(safeKey) {
  const conf = `server {
    listen 80;
    server_name localhost;
    client_max_body_size 100M;

    root /var/www/public;
    index index.php index.html;

    location / {
        try_files $uri $uri/ /index.php?$query_string;
    }

    location ~ \\.php$ {
        try_files $uri =404;
        fastcgi_split_path_info ^(.+\\.php)(/.+)$;
        fastcgi_pass app-${safeKey}:9000;
        fastcgi_index index.php;
        fastcgi_param SCRIPT_FILENAME $document_root$fastcgi_script_name;
        include fastcgi_params;
    }

    location ~ /\\.ht {
        deny all;
    }
}
`;
  fs.mkdirSync(GENERATED_DIR, { recursive: true });
  const confPath = path.join(GENERATED_DIR, `${safeKey}.nginx.conf`);
  fs.writeFileSync(confPath, conf);
  return confPath;
}

function ensureWorktreeDotEnv(worktreePath, backendPort) {
  const dotEnvPath = path.join(worktreePath, ".env");
  if (fs.existsSync(dotEnvPath)) {
    console.log(`[setup-backend] .env já existe na worktree, mantendo como está (${dotEnvPath})`);
    return;
  }
  const mainEnvPath = path.join(DOCKER_INTRANET_DIR, "app", ".env");
  if (!fs.existsSync(mainEnvPath)) {
    throw new Error(`.env do checkout principal não encontrado em ${mainEnvPath} — copie manualmente antes de continuar.`);
  }
  let content = fs.readFileSync(mainEnvPath, "utf8");
  content = content.replace(/^APP_URL=.*$/m, `APP_URL=http://localhost:${backendPort}`);
  fs.writeFileSync(dotEnvPath, content);
  console.log(`[setup-backend] .env copiado do checkout principal e ajustado (APP_URL -> porta ${backendPort})`);
}

function generateEnvFile(safeKey, vars) {
  fs.mkdirSync(ENV_DIR, { recursive: true });
  const envPath = path.join(ENV_DIR, `${safeKey}.env`);
  const content = Object.entries(vars)
    .map(([k, v]) => `${k}=${v}`)
    .join("\n") + "\n";
  fs.writeFileSync(envPath, content);
  return envPath;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  // Sem --path/--key: assume que está rodando como hook de setup do ORCA, que já inicia o
  // processo com cwd = raiz da worktree (confirmado na fonte do orcad: spawn(script, {cwd:
  // worktreePath, ...})). O nome da worktree é o basename dessa pasta.
  const worktreePathArg = args.path ?? process.cwd();
  const rawKey = args.key ?? path.basename(worktreePathArg);
  const safeKey = sanitizeKey(rawKey);
  const worktreePath = path.resolve(worktreePathArg).replace(/\\/g, "/");

  console.log(`[setup-backend] worktree="${rawKey}" (key=${safeKey}) path=${worktreePath}`);

  const backendPort = await allocate(rawKey, "backend", worktreePath);
  console.log(`[setup-backend] porta alocada: ${backendPort}`);

  const mainNetworkName = findMainNetworkName();
  console.log(`[setup-backend] rede principal detectada: ${mainNetworkName}`);

  const nginxConfPath = generateNginxConf(safeKey);
  const phpFpmConfPath = path.join(DOCKER_INTRANET_DIR, "php-fpm-local.conf").replace(/\\/g, "/");

  const envPath = generateEnvFile(safeKey, {
    WORKTREE_KEY: safeKey,
    BACKEND_WORKTREE_PATH: worktreePath,
    BACKEND_PORT: backendPort,
    MAIN_NETWORK_NAME: mainNetworkName,
    NGINX_CONF_PATH: nginxConfPath.replace(/\\/g, "/"),
    PHP_FPM_CONF_PATH: phpFpmConfPath,
    COMPOSE_PROJECT_NAME: `intranet-${safeKey}`,
  });
  console.log(`[setup-backend] env gerado em ${envPath}`);

  ensureWorktreeDotEnv(worktreePath, backendPort);

  const composeFile = path.join(DIR, "docker-compose.worktree.yml");
  const composeArgs = ["compose", "--env-file", envPath, "-f", composeFile, "up", "-d"];
  console.log(`[setup-backend] docker ${composeArgs.join(" ")}`);
  execFileSync("docker", composeArgs, { stdio: "inherit" });

  console.log("[setup-backend] rodando composer install no container...");
  execFileSync(
    "docker",
    ["compose", "--env-file", envPath, "-f", composeFile, "exec", "-T", "app", "composer", "install", "--no-interaction"],
    { stdio: "inherit" }
  );

  fs.mkdirSync(LOGS_DIR, { recursive: true });
  console.log(`[setup-backend] concluído. Backend da worktree "${rawKey}" disponível em http://localhost:${backendPort}`);
}

main().catch((err) => {
  console.error("[setup-backend] erro:", err.message);
  process.exit(1);
});
