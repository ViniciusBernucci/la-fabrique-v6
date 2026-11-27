# Worktrees da Intranet: como backend e frontend sobem, se conversam e são destruídos

Documento de referência do mecanismo que existe **hoje** nesta máquina (levantado em 2026-11-27 a
partir dos scripts, do `docker-compose.worktree.yml`, do `ports-registry.json`, dos hooks
registrados no Orca e dos containers em execução).

Tudo mora em `C:\Users\vinicius.silva\Documents\Documentos\00 - Dev\docker-intranet\orca-worktrees\`.

---

## 1. Visão geral em uma página

Cada worktree do Orca vira um **ambiente completo e isolado** da Intranet:

```
                       worktree "fix-co-comercial-obras"
                       (o nome da pasta é a CHAVE de tudo)
                                      │
        ┌─────────────────────────────┴──────────────────────────────┐
        │                                                            │
  BACKEND (repo BackIntranet)                          FRONTEND (repo intranetNova)
  …/orca/app/fix-co-comercial-obras                    …/orca/intranetNova/fix-co-comercial-obras
        │                                                            │
  2 containers Docker                                  1 processo ng serve no Windows
  intranet-<key>-app   (php-fpm, image back_intranet)  npx ng serve --port 4202
  intranet-<key>-web   (nginx, publica 9081:80)        --proxy-config proxy.conf.json
        │                                                            │
        └──────────► http://localhost:9081 ◄──────── /api  ──────────┘
                              │
                  rede externa laravel_network
                              │
            bancos compartilhados do stack principal
            (intranet_sqlserver :1434, intranet_mysql :3307)
```

Três pilares:

1. **A chave (`key`)** é o `basename` da pasta da worktree. O backend e o frontend de uma mesma
   entrega usam **o mesmo nome de branch/pasta** — é exatamente isso que permite que um ache o
   outro automaticamente. Sem nomes iguais, o pareamento não acontece.
2. **O registro de portas** (`ports-registry.json`) é a única fonte da verdade sobre qual porta
   pertence a qual worktree.
3. **Os hooks do Orca** (`setup` e `archive`, registrados por projeto) disparam os scripts sem
   nenhuma intervenção manual.

---

## 2. Os hooks registrados no Orca

Conferível com `orca repo show --repo name:BackIntranet --json`.

| Projeto | Hook `setup` (ao criar a worktree) | Hook `archive` (ao arquivar) |
| --- | --- | --- |
| **BackIntranet** (`docker-intranet\app`) | `npm install && node "…\orca-worktrees\setup-backend-worktree.mjs"` | `node "…\orca-worktrees\teardown-worktree.mjs"` |
| **intranetNova** | `npm install && node "…\orca-worktrees\setup-frontend-worktree.mjs"` | `node "…\orca-worktrees\teardown-worktree.mjs"` |

Ambos com `mode: auto`, `setupRunPolicy: run-by-default` e
`setupAgentStartupPolicy: start-immediately` — ou seja, criar a worktree na interface do Orca já
roda tudo e já sobe o agente.

O Orca executa o script com **`cwd` = raiz da worktree**. Por isso nenhum script exige argumentos:
quando `--path`/`--key` não vêm, ele usa `process.cwd()` e o `basename` dela.

> O hook `archive` roda **antes** da remoção física da pasta — é o que permite ao teardown ainda
> ler o caminho da worktree.

---

## 3. Backend: `setup-backend-worktree.mjs`

Sequência exata:

1. **Resolve a chave.** `rawKey = basename(cwd)`; `safeKey = sanitizeKey(rawKey)` (minúsculas,
   tudo que não for `[a-z0-9-]` vira `-`) — necessário porque o valor vira nome de container e
   alias de rede (hostname).
2. **Aloca a porta do backend** no pool `9081–9090` (ver §5).
3. **Descobre a rede do stack principal:** `docker network ls` filtrando por `laravel_network`.
   Hoje resolve para `docker-intranet_laravel_network`. Se houver **zero ou mais de uma**
   candidata, o script aborta — é proposital, para não plugar a worktree na rede errada.
4. **Gera o nginx da worktree** em `generated/<safeKey>.nginx.conf`. É um vhost padrão Laravel,
   com uma única particularidade:

   ```nginx
   fastcgi_pass app-<safeKey>:9000;
   ```

   Ou seja, o nginx desta worktree fala com o php-fpm **desta** worktree, pelo alias de rede.
5. **Gera `env/<safeKey>.env`** — o arquivo que parametriza o compose:

   ```env
   WORKTREE_KEY=fix-co-comercial-obras
   BACKEND_WORKTREE_PATH=C:/…/orca/app/fix-co-comercial-obras
   BACKEND_PORT=9081
   MAIN_NETWORK_NAME=docker-intranet_laravel_network
   NGINX_CONF_PATH=C:/…/orca-worktrees/generated/fix-co-comercial-obras.nginx.conf
   PHP_FPM_CONF_PATH=C:/…/docker-intranet/php-fpm-local.conf
   COMPOSE_PROJECT_NAME=intranet-fix-co-comercial-obras
   ```
6. **Garante o `.env` do Laravel na worktree.** Se já existe, não toca. Se não existe, copia o
   `app/.env` do checkout principal e troca só o `APP_URL` para `http://localhost:<BACKEND_PORT>`.
   É por isso que a worktree usa **os mesmos bancos** do ambiente principal: as credenciais vêm
   coladas de lá.
7. **Sobe o stack:**
   `docker compose --env-file env/<key>.env -f docker-compose.worktree.yml up -d`
8. **Roda `composer install --no-interaction` dentro do container `app`.**

Final: `http://localhost:<BACKEND_PORT>` responde a API daquela branch.

### Os dois containers (`docker-compose.worktree.yml`)

| Serviço | Container | Imagem | Portas | Volumes |
| --- | --- | --- | --- | --- |
| `app` | `intranet-<key>-app` | `back_intranet` (**reaproveitada**, não é buildada aqui) | nenhuma publicada (9000 interna) | worktree → `/var/www`; `php-fpm-local.conf` → `zz-local.conf` (ro) |
| `web` | `intranet-<key>-web` | `nginx:latest` | `${BACKEND_PORT}:80` | worktree → `/var/www`; conf gerada → `default.conf` |

Detalhes que importam:

- **A imagem `back_intranet` não é construída pela worktree.** Ela vem do
  `docker-compose.yml` principal (`build: context: .`). Se essa imagem não existir na máquina,
  nenhuma worktree sobe — é preciso ter subido o stack principal pelo menos uma vez.
- **Rede:** `laravel_network` é declarada como `external: true` com nome vindo de
  `MAIN_NETWORK_NAME`. A worktree **entra na rede do stack principal**, e é assim que alcança
  `intranet_sqlserver`, `intranet_mysql` e `intranet_adminer` sem subir cópias de banco.
- **Alias de rede:** o `app` ganha o alias `app-<key>`, que é o hostname usado no `fastcgi_pass`.
- **`restart: unless-stopped` no `web` é intencional:** o nginx resolve `app-<key>` uma única vez
  na subida (fastcgi_pass estático). Se o `app` ainda não registrou o alias naquele instante, o
  nginx morre; o restart faz ele tentar de novo.
- **`COMPOSER_PROCESS_TIMEOUT: 1800`:** bind mount do Windows é lento para muitos arquivos
  pequenos, e o default de 300s estourava descompactando pacotes grandes (ex.: `aws/aws-sdk-php`).
- **Isolamento de código, não de dados.** Cada worktree tem seu próprio código, `vendor/` e
  `.env`; o **banco é compartilhado**. Migration rodada numa worktree afeta todo mundo.

---

## 4. Frontend: `setup-frontend-worktree.mjs` — e como ele acha "aquele" backend

O frontend **não roda em container**. Ele sobe um `ng serve` nativo no Windows e usa o
`proxy.conf.json` do Angular para apontar para o backend certo.

Sequência:

1. **Chave** = `basename(cwd)`, igual ao backend.
2. **Aloca a porta do frontend** no pool `4201–4210`.
3. **Procura a worktree irmã do backend** (`lib/discover-pair.mjs`): testa
   `<root>/<key>` em cada caminho de `config.json → backendWorkspaceRoots`:
   - `C:\Users\vinicius.silva\Documents\Documentos\00 - Dev\orca\app`
   - `C:\Users\vinicius.silva\orca\workspaces\app`
   - `D:\Documentos\00 - Dev\orca\app` *(legado, não existe nesta máquina)*

   **O pareamento é por nome de pasta idêntico. É só isso.** Não há banco de dados, metadado nem
   referência cruzada — por isso a regra "mesmo nome de branch nos dois repositórios" é obrigatória.
4. **Garante o backend de pé:** se achou a irmã, checa
   `docker inspect intranet-<key>-app`. Se não estiver rodando, **chama o próprio
   `setup-backend-worktree.mjs`** com `--key`/`--path`. Depois lê `backendPort` do registry.
   - Se **não** achou worktree de backend irmã, usa o **fallback `9080`** — o backend do stack
     principal (branch main).
5. **Gera `proxy.conf.json` dentro da worktree do frontend** (sobrescreve sempre):

   ```json
   {
     "/intranet": { "target": "http://127.0.0.1",      "secure": false, "changeOrigin": true },
     "/api":      { "target": "http://127.0.0.1:9081", "secure": false, "changeOrigin": true }
   }
   ```

   **`127.0.0.1` e não `localhost` é deliberado:** o Node do `ng serve` resolve `localhost`
   preferindo IPv6, e o encaminhamento de porta do Docker Desktop (WSL2) já ficou com rota IPv6
   obsoleta apontando para um container antigo depois de uma porta ser reciclada. IPv4 direto
   evita a armadilha.

   **É aqui que o frontend "conhece" o backend daquela worktree** — a única amarração entre as
   duas camadas é essa linha `/api`.
6. **Dispara o `ng serve`** via `start-ng-serve.ps1`:
   - `Start-Process cmd.exe /c "node scripts/set-version.js && npx ng serve --port <porta> --proxy-config proxy.conf.json > log 2>&1"`, janela oculta, `-PassThru` para capturar o PID.
   - O redirecionamento é feito pelo próprio `cmd.exe`, **não** por `-RedirectStandardOutput`:
     esses parâmetros fazem o PowerShell esperar o filho terminar, o que travaria o hook de setup
     para sempre num dev server.
   - `node scripts/set-version.js` é chamado explicitamente porque `ng serve` direto pula o
     lifecycle `prestart` do npm, e sem ele o build quebra com
     `Cannot find module '../../version'`.
   - Log: `logs/<key>-ng-serve.log`.
7. **Grava `ngServePid` e `ngServeLogPath` no registry** — é o que o teardown usa depois.

Flag útil: `--reattach` mata o `ng serve` anterior registrado antes de subir um novo.

---

## 5. Portas: alocação, persistência e reciclagem (`lib/ports.mjs`)

**Pools** (`config.json`):

| Camada | Faixa | Capacidade |
| --- | --- | --- |
| Frontend (`ng serve`) | `4201–4210` | 10 worktrees |
| Backend (nginx publicado) | `9081–9090` | 10 worktrees |

Fora dos pools, fixos: `9080` backend principal, `8080` adminer, `3307` mysql, `1434` sqlserver.

**Registro:** `ports-registry.json`, uma entrada por chave:

```json
"fix-co-comercial-obras": {
  "backendPort": 9081,
  "backendWorktreePath": "C:/…/orca/app/fix-co-comercial-obras",
  "frontendPort": 4202,
  "frontendWorktreePath": "C:/…/orca/intranetNova/fix-co-comercial-obras",
  "ngServePid": "27616",
  "ngServeLogPath": "C:/…/orca-worktrees/logs/fix-co-comercial-obras-ng-serve.log"
}
```

**Como `allocate(key, kind, path)` decide:**

1. Pega um **lock de arquivo** (`ports-registry.json.lock`, criado com flag `wx`; até 50
   tentativas de 100 ms). Dois setups simultâneos não se atropelam.
2. **Poda entradas mortas** (`pruneStale`): remove a entrada se **nenhum** dos caminhos de
   worktree registrados existir mais no disco.
3. **Se a chave já tem porta daquele tipo, devolve a mesma.** A porta é *sticky* — não há
   reverificação por bind. Motivo documentado no código: no Windows, o encaminhamento do Docker
   Desktop (WSL2) pode não aparecer como "ocupado" para um bind de teste nativo, o que já causou
   troca indevida de porta em uso real.
4. Senão, varre o pool do início ao fim e pega a primeira porta que passe nas **três** barreiras:
   - não está em uso por outra entrada do registry;
   - não aparece em `docker ps --format {{.Ports}}` (pega container vivo cuja entrada sumiu do
     registry);
   - um `net.createServer().listen(p, "0.0.0.0")` de teste consegue subir.
5. Pool esgotado → erro `Pool de portas '<kind>' esgotado`.

Escrita é atômica (`.tmp` + `rename`).

**CLI do registro** (rodar de `orca-worktrees\`):

```bash
node lib/ports.mjs list                  # lista worktrees e URLs
node lib/ports.mjs get   --key <nome>    # JSON de uma entrada
node lib/ports.mjs prune                 # remove entradas cujas pastas sumiram
node lib/ports.mjs release --key <nome>  # libera a porta à força
```

---

## 6. Destruição: `teardown-worktree.mjs`

Disparado pelo hook **`archive`** dos **dois** projetos (mesmo script nos dois), com `cwd` = raiz
da worktree, **antes** de a pasta ser removida.

Passos:

1. `rawKey = basename(cwd)`; lê a entrada do registry.
   **Se não houver entrada, encerra sem fazer nada.**
2. **Derruba o stack Docker:** se `env/<key>.env` existir,
   `docker compose --env-file env/<key>.env -f docker-compose.worktree.yml down`
   → remove `intranet-<key>-app` e `intranet-<key>-web`.
3. **Mata o `ng serve`:** `taskkill /PID <ngServePid> /T /F` (`/T` derruba a árvore — o `cmd.exe`
   e o Node filho).
4. **Apaga os arquivos gerados:** `generated/<key>.nginx.conf` e `env/<key>.env`.
5. **Libera o registro:** `release(key)` remove a entrada inteira, devolvendo ambas as portas aos
   pools.

Cada passo é embrulhado em `tryExec`: falha vira aviso e o teardown continua — nunca deixa o
arquivamento da worktree travado.

### O que o teardown **não** remove (de propósito)

- A imagem `back_intranet` — é compartilhada com o stack principal e com as outras worktrees.
- A rede `laravel_network` — é `external`, pertence ao stack principal.
- Os bancos e seus volumes (`sqlserver_data`, `mysql_data`).
- `logs/<key>-ng-serve.log` — fica para post-mortem.
- `vendor/`, `node_modules/` e o `.env` da worktree — somem junto com a pasta, removida pelo Orca
  logo depois.

### ⚠️ Armadilha de ordem: quem arquivar primeiro leva tudo

O script é o mesmo nos dois projetos e a chave é a mesma. Então, **arquivar qualquer um dos lados
derruba o ambiente inteiro**: o teardown disparado pela worktree do frontend também roda
`docker compose down` do backend (o `env/<key>.env` está lá), e o disparado pelo backend também
mata o `ng serve` (o `ngServePid` está na mesma entrada).

Consequência prática: **o segundo arquivamento não faz nada**, porque o primeiro já apagou a
entrada do registry e o `.env`. Se você arquivar o backend primeiro e o frontend depois ficar
órfão, o `ng serve` dele já foi morto junto — mas o inverso também vale, e a pasta sobrevivente
fica com um `proxy.conf.json` apontando para uma porta que não existe mais.

**Recomendação:** arquive os dois lados da entrega em sequência, e depois confira com
`node lib/ports.mjs list` + `docker ps`.

---

## 7. Operação manual (sem o Orca)

Rodar de `C:\…\docker-intranet\orca-worktrees\`.

```bash
# Subir/ressubir o backend de uma worktree
node setup-backend-worktree.mjs --key <nome> --path "C:/…/orca/app/<nome>"

# Subir/ressubir o frontend (sobe o backend irmão se estiver parado)
node setup-frontend-worktree.mjs --key <nome> --path "C:/…/orca/intranetNova/<nome>"

# Reiniciar só o ng serve, matando o anterior
node setup-frontend-worktree.mjs --key <nome> --path "C:/…/orca/intranetNova/<nome>" --reattach

# Destruir tudo de uma worktree
node teardown-worktree.mjs --key <nome>

# Inventário
node lib/ports.mjs list
docker ps --format "{{.Names}}\t{{.Ports}}"
```

Comandos Docker úteis por worktree (o projeto compose é `intranet-<key>`):

```bash
docker compose --env-file env/<key>.env -f docker-compose.worktree.yml logs -f web
docker compose --env-file env/<key>.env -f docker-compose.worktree.yml exec app php artisan migrate
docker compose --env-file env/<key>.env -f docker-compose.worktree.yml restart web
```

Log do frontend: `logs/<key>-ng-serve.log`.

---

## 8. Diagnóstico rápido

| Sintoma | Causa provável | O que fazer |
| --- | --- | --- |
| `Pool de portas esgotado` | entradas velhas segurando portas | `node lib/ports.mjs prune`; se a pasta ainda existe mas o ambiente morreu, `release --key <nome>` |
| `Rede do stack principal não encontrada ou ambígua` | stack principal nunca subiu, ou há >1 rede com `laravel_network` no nome | `docker network ls`; subir o `docker-compose.yml` principal |
| Container `web` reiniciando em loop | nginx subiu antes do alias `app-<key>` existir | esperar (o `unless-stopped` resolve) ou `restart web`; se persistir, o `app` não subiu — ver `logs app` |
| Frontend abre mas `/api` dá 502/ECONNREFUSED | `proxy.conf.json` aponta para porta de um backend derrubado, ou caiu no fallback 9080 | conferir `proxy.conf.json` contra `node lib/ports.mjs get --key <nome>`; rodar o setup do frontend de novo |
| Frontend usa o backend errado (o principal) | não existe worktree de backend com **o mesmo nome** | criar a worktree do backend com nome idêntico e rodar o setup do frontend de novo |
| `Cannot find module '../../version'` | `scripts/set-version.js` não rodou | subir pelo `start-ng-serve.ps1` (ou rodar `node scripts/set-version.js` antes do `ng serve`) |
| `composer install` estourando timeout | I/O lento do bind mount no Windows | já mitigado por `COMPOSER_PROCESS_TIMEOUT=1800`; aumentar se necessário |
| Porta reciclada aponta para container antigo | rota IPv6 obsoleta do Docker Desktop | usar `127.0.0.1` (já é o padrão do proxy gerado); em último caso, reiniciar o Docker Desktop |

---

## 9. Limitações conhecidas do desenho atual

- **10 worktrees simultâneas por camada**, limite dos pools.
- **Banco compartilhado:** worktrees isolam código, não dados. Migrations e seeds vazam entre
  ambientes.
- **Entradas obsoletas seguram portas:** `pruneStale` só remove a entrada quando **nenhuma** pasta
  de worktree existe mais. Worktree viva com containers derrubados mantém a porta reservada —
  hoje o registry tem várias entradas nessa situação (ex.: `9082`–`9086` reservadas sem container
  correspondente rodando).
- **PID do `ng serve` pode ficar velho:** se o processo morrer sozinho, o registry continua
  apontando para ele; `--reattach` só tenta matar e segue em caso de erro.
- **Nenhuma verificação de saúde pós-subida:** o setup termina sem confirmar que
  `http://localhost:<porta>` responde — por isso o log do `ng serve` e o `docker ps` são a
  verificação real.
- **Dependência da imagem `back_intranet`:** nenhuma worktree constrói a imagem; o stack principal
  precisa ter sido buildado antes.

---

## 10. Mapa de arquivos

```
orca-worktrees/
├── config.json                      pools de portas + raízes onde procurar a worktree irmã
├── ports-registry.json              estado: porta/caminho/PID por worktree (+ .lock, .tmp)
├── docker-compose.worktree.yml      template dos 2 containers, parametrizado por env
├── setup-backend-worktree.mjs       hook de setup do projeto BackIntranet
├── setup-frontend-worktree.mjs      hook de setup do projeto intranetNova
├── teardown-worktree.mjs            hook de archive dos DOIS projetos
├── start-ng-serve.ps1               dispara o ng serve destacado e devolve o PID
├── lib/
│   ├── key.mjs                      sanitiza o nome da worktree p/ container/hostname
│   ├── ports.mjs                    alocação de portas com lock + CLI (list/get/prune/release)
│   └── discover-pair.mjs            acha a worktree irmã pelo nome idêntico
├── env/<key>.env                    gerado — variáveis do compose daquela worktree
├── generated/<key>.nginx.conf       gerado — vhost com fastcgi_pass app-<key>:9000
└── logs/<key>-ng-serve.log          log do ng serve
```
