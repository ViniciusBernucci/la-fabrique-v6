package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"lafabrique/internal/engine"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"time"
)

func help() {
	fmt.Println(`La Fabrique ` + engine.Version + ` — candidato de desenvolvimento, não validado para produção
Uso: lf <comando> --project <id> [opções]
  project init       criar configuração local (sem modificar repositórios)
  doctor             diagnóstico de ferramentas e configuração
  sync [--fixture]   sincronizar ClickUp/Jira (somente leitura)
  status | queue     consultar estado persistente
  inspect --issue    detalhes e eventos
  next               reservar próxima Issue para planejamento e emitir briefing
  accept-plan --issue --run --file   validar resultado do planejamento
  run                despacho de planejamento Maestri (somente se habilitado)
  pause | resume     impedir/liberar novos despachos
  retry --issue      replanejar Issue bloqueada sem apagar evidências
  approve-batch      conferir contratos READY e autorizar o lote pelo terminal humano
  tasks              listar subtarefas e estados
  next-task --issue --task  reservar trilha e emitir briefing
  accept-task --issue --run --file  verificar commit e executar testes
  worktree --issue --task   criar worktree local da subtarefa autorizada
  git-check --issue --repo --track   validar diff, SHA e escopo local
  test --issue --repo --track --suite   executar suíte local verificada
  preview-batch        listar IDs e hashes de contratos elegíveis
  start-review --issue --repo --track   reservar revisor e vincular SHA
  accept-review --issue --run           verificar resultado e evidências
  integrate --issue --repo              compor branch local e repetir suítes
  quality --issue    repetir testes finais locais e listar gates pendentes
  recover            reconciliar artefatos de tentativas ativas
  observer           consultar PRs registradas (não limpa recursos nesta versão)
  backup             backup consistente do SQLite
  report             atualizar projeções Markdown e JSON
  version            versão do binário
Use LF_HOME para diretório operacional e LF_PACKAGE para raiz da release.
Não há publicação remota, merge ou limpeza destrutiva nesta candidata.`)
}
func main() {
	if er := run(os.Args[1:]); er != nil {
		fmt.Fprintln(os.Stderr, "ERRO:", er)
		os.Exit(1)
	}
}
func run(args []string) error {
	if len(args) == 0 || args[0] == "help" || args[0] == "--help" {
		help()
		return nil
	}
	command := args[0]
	args = args[1:]
	if command == "version" || command == "--version" {
		fmt.Println(engine.Version)
		return nil
	}
	if command == "project" {
		if len(args) < 1 || args[0] != "init" {
			return errors.New("use project init")
		}
		command = "init"
		args = args[1:]
	}
	f := flag.NewFlagSet(command, flag.ContinueOnError)
	project := f.String("project", "intranet", "ID projeto")
	issue := f.String("issue", "", "Issue")
	runID := f.String("run", "", "Run")
	file := f.String("file", "", "Resultado JSON")
	fixture := f.String("fixture", "", "Fixture local")
	task := f.String("task", "", "Subtarefa")
	repo := f.String("repo", "", "Alias de repo")
	track := f.String("track", "", "frontend/backend")
	suite := f.String("suite", "", "Suíte")
	if er := f.Parse(args); er != nil {
		return er
	}
	if f.NArg() != 0 {
		return errors.New("argumento inesperado")
	}
	home, pkg := engine.HomeDir(), engine.PackageDir()
	if command == "init" {
		er := engine.Init(home, *project)
		if er == nil {
			fmt.Println(filepath.Join(home, "projects", *project, "project.json"))
		}
		return er
	}
	if command == "doctor" {
		fmt.Printf("La Fabrique %s | %s/%s\nHome: %s\nPackage: %s\n", engine.Version, runtime.GOOS, runtime.GOARCH, home, pkg)
		for _, x := range []string{"git", "gh", "docker", "maestri", "claude", "codex", "node", "python", "python3"} {
			p, er := exec.LookPath(x)
			if er != nil {
				fmt.Printf("%-12s AUSENTE\n", x)
			} else {
				fmt.Printf("%-12s LOCALIZADO %s\n", x, p)
			}
		}
		e, er := engine.Open(home, pkg, *project)
		if er != nil {
			fmt.Println("Projeto PENDENTE:", er)
			return nil
		}
		fmt.Printf("Projeto %s | Maestri verificado (config): %t | Live: %t | Ambiente verificado (config): %t\n", e.Config.Project, e.Config.Maestri.Verified, e.Config.Live, e.Config.EnvironmentVerified)
		var result any
		if er = e.Store("control", map[string]any{}, &result); er != nil {
			return er
		}
		fmt.Println("SQLite: comunicação OK; autenticação e capacidades externas não verificadas")
		return nil
	}
	e, er := engine.Open(home, pkg, *project)
	if er != nil {
		return er
	}
	printJSON := func(v any) { fmt.Print(string(engine.JSON(v))) }
	switch command {
	case "preview-batch", "approve-batch":
		var preview struct {
			Items  []map[string]any `json:"items"`
			Digest string           `json:"digest"`
		}
		if err := e.Store("approval-preview", map[string]any{}, &preview); err != nil {
			return err
		}
		if len(preview.Items) == 0 {
			return errors.New("nenhum contrato READY elegível")
		}
		if command == "preview-batch" {
			printJSON(preview)
			return nil
		}
		for _, item := range preview.Items {
			id, ok := item["issue"].(string)
			if !ok {
				return errors.New("identidade de contrato inválida")
			}
			issue, err := e.Inspect(id)
			if err != nil {
				return err
			}
			printJSON(issue.Plan)
		}
		printJSON(preview)
		if e.Config.Live {
			state, err := os.Stdin.Stat()
			if err != nil || state.Mode()&os.ModeCharDevice == 0 {
				return errors.New("aprovação live exige terminal do operador")
			}
		}
		fmt.Print("Confira os contratos e digite APROVAR seguido do hash do lote: ")
		line, err := bufio.NewReader(os.Stdin).ReadString('\n')
		if err != nil || strings.TrimSpace(line) != "APROVAR "+preview.Digest {
			return errors.New("lote sem autorização")
		}
		return e.Store("approve-batch", map[string]any{"items": preview.Items, "digest": preview.Digest}, nil)
	case "sync":
		v, er := e.Sync(*fixture)
		if er == nil {
			printJSON(v)
		}
		return er
	case "status", "queue":
		v, er := e.List()
		if er == nil {
			for _, i := range v {
				fmt.Printf("%s\tR%d\t%s\t%d\t%s\n", i.ID, i.Revision, i.State, i.Eligible, i.Reason)
			}
		}
		return er
	case "inspect":
		var v json.RawMessage
		er := e.Store("inspect", map[string]any{"id": *issue}, &v)
		if er == nil {
			printJSON(v)
		}
		return er
	case "next":
		i, r, d, er := e.Next()
		if er == nil {
			printJSON(map[string]string{"issue": i.ID, "run_id": r, "briefing": filepath.Join(d, "dispatch.json"), "result": filepath.Join(d, "result.json")})
			er = e.Export()
		}
		return er
	case "accept-plan":
		return e.AcceptPlan(*issue, *runID, *file)
	case "run":
		if *fixture != "" {
			if _, er = e.Sync(*fixture); er != nil {
				return er
			}
		}
		return e.RunPlanning()
	case "pause", "resume":
		return e.Store(command, map[string]any{}, nil)
	case "retry":
		if er = e.Store("retry", map[string]any{"id": *issue}, nil); er != nil {
			return er
		}
		return e.Export()
	case "report":
		return e.Export()
	case "tasks":
		v, er := e.Tasks()
		if er == nil {
			printJSON(v)
		}
		return er
	case "next-task":
		v, er := e.BeginTask(*issue, *task)
		if er == nil {
			printJSON(v)
		}
		return er
	case "accept-task":
		return e.AcceptTask(*issue, *runID, *file)
	case "worktree":
		w, er := e.PrepareWorktree(*issue, *task)
		if er == nil {
			printJSON(w)
		}
		return er
	case "git-check":
		v, er := e.GitStatus(*issue, *repo, *track)
		if er == nil {
			printJSON(v)
		}
		return er
	case "test":
		v, er := e.Test(*issue, *repo, *track, *suite)
		if v.RunID != "" {
			printJSON(v)
		}
		return er
	case "integrate":
		v, err := e.Integrate(*issue, *repo)
		if err == nil {
			printJSON(v)
		}
		return err
	case "start-review":
		v, err := e.BeginReview(*issue, *repo, *track)
		if err == nil {
			printJSON(v)
		}
		return err
	case "request-correction":
		var result any
		if err := e.Store("request-correction", map[string]any{"id": *issue, "task_id": *task}, &result); err != nil {
			return err
		}
		printJSON(result)
		return e.Export()
	case "accept-review":
		return e.AcceptReview(*issue, *runID)
	case "quality":
		v, er := e.Quality(*issue)
		if er == nil {
			printJSON(v)
		}
		return er
	case "recover":
		v, er := e.Recover()
		if er == nil {
			printJSON(v)
		}
		return er
	case "observer":
		v, er := e.Observe()
		if er == nil {
			printJSON(v)
		}
		return er
	case "backup":
		d := filepath.Join(e.Home, "backups", e.Config.Project, time.Now().UTC().Format("20060102T150405Z")+"-"+engine.NewID()+".sqlite3")
		b, er := e.Python("backup.py", []string{filepath.Join(e.Dir, "state.sqlite3"), d}, map[string]any{}, 90*time.Second)
		if er == nil {
			fmt.Print(string(b))
		}
		return er
	default:
		return fmt.Errorf("comando desconhecido: %s", strings.TrimSpace(command))
	}
}
