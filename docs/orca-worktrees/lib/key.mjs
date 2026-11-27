// Normaliza o nome da worktree (geralmente já é o basename da pasta, ex.:
// "feat-usuario-x-empreendimento-migracao") para algo seguro como nome de container Docker e
// como alias de rede (hostname), que só aceita [a-z0-9-].
export function sanitizeKey(rawKey) {
  return rawKey
    .toLowerCase()
    .replace(/[^a-z0-9-]+/g, "-")
    .replace(/^-+|-+$/g, "");
}
