package engine

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

type TaskState struct {
	Issue      string  `json:"issue_id"`
	Revision   int     `json:"revision"`
	TaskID     string  `json:"task_id"`
	Track      string  `json:"track"`
	Repo       string  `json:"repo"`
	State      string  `json:"state"`
	Definition Task    `json:"definition"`
	Commit     *string `json:"commit_sha"`
}
type TaskRun struct {
	Job
	TaskID string `json:"task_id"`
}
type TaskResult struct {
	RunID    string `json:"run_id"`
	Issue    string `json:"issue_id"`
	Revision int    `json:"revision"`
	TaskID   string `json:"task_id"`
	Outcome  string `json:"outcome"`
	Commit   string `json:"commit_sha"`
	Reason   string `json:"reason"`
}

func (e *Engine) Tasks() ([]TaskState, error) {
	var x []TaskState
	er := e.Store("tasks", map[string]any{}, &x)
	return x, er
}
func (e *Engine) BeginTask(id, taskID string) (map[string]string, error) {
	i, er := e.Inspect(id)
	if er != nil {
		return nil, er
	}
	if i.Plan == nil {
		return nil, errors.New("contrato ausente")
	}
	if er = ValidatePlan(*i.Plan, i, e.Config); er != nil {
		return nil, er
	}
	var task *Task
	for _, t := range i.Plan.Tasks {
		if t.ID == taskID {
			x := t
			task = &x
			break
		}
	}
	if task == nil {
		return nil, errors.New("subtarefa desconhecida")
	}
	w, er := e.PrepareWorktree(id, taskID)
	if er != nil {
		return nil, er
	}
	run := NewID()
	dir := filepath.Join(e.Dir, "issues", id, fmt.Sprintf("rev-%d", i.Revision), "runs", run)
	head, er := git(w.Path, "rev-parse", "HEAD")
	if er != nil {
		return nil, er
	}
	dirty, er := git(w.Path, "status", "--porcelain", "--untracked-files=all")
	if er != nil || dirty != "" {
		return nil, errors.New("worktree tem alterações pendentes; reconciliar antes do despacho")
	}
	repoHash := sha256.Sum256([]byte(strings.ToLower(filepath.Clean(w.Root))))
	scope := hex.EncodeToString(repoHash[:])
	resources := []string{"wt:" + scope + ":" + w.Branch}
	for _, p := range task.Paths {
		resources = append(resources, "path:"+scope+":"+strings.ToLower(p))
	}
	for _, p := range task.Resources {
		resources = append(resources, "shared:"+strings.ToLower(p))
	}
	brief := map[string]any{"schema_version": 1, "run_id": run, "issue_id": id, "revision": i.Revision, "source_hash": i.Hash, "role": task.Track, "task": task, "contract": i.Plan, "worktree": w, "start_sha": head, "result_file": filepath.Join(dir, "result.json"), "instructions": "Trabalhe apenas nesta worktree. Confira pwd e HEAD. Leia a skill da especialidade e somente o escopo do contrato. Não utilize banco/serviços sem gate verificado, não faça push/merge, não altere status externo ou CI. Crie testes aplicáveis, commit atômico e resultado JSON. Não inclua credenciais. Use conexões do Maestri para esclarecimentos, sem ampliar contrato."}
	if er = Atomic(filepath.Join(dir, "dispatch.json"), JSON(brief)); er != nil {
		return nil, er
	}
	if er = e.Store("claim-task", map[string]any{"id": id, "task_id": taskID, "revision": i.Revision, "run_id": run, "resources": resources}, nil); er != nil {
		return nil, er
	}
	return map[string]string{"issue": id, "task": taskID, "run_id": run, "briefing": filepath.Join(dir, "dispatch.json"), "result": filepath.Join(dir, "result.json"), "worktree": w.Path}, nil
}

// AcceptTask checks the actual commit and executes the configured tests, independently of agent assertions.
func (e *Engine) AcceptTask(id, run, file string) error {
	var result TaskResult
	if er := readJSON(file, &result); er != nil {
		return er
	}
	if result.RunID != run || result.Issue != id {
		return errors.New("identidade do resultado divergente")
	}
	var j TaskRun
	if er := e.Store("task-run", map[string]any{"run_id": run}, &j); er != nil {
		return er
	}
	if j.Issue != id || j.TaskID != result.TaskID || j.Revision != result.Revision || j.State != "RUNNING" {
		return errors.New("resultado não corresponde ao despacho ativo")
	}
	if er := e.Store("verification-claim", map[string]any{"run_id": run}, nil); er != nil {
		return er
	}
	defer e.Store("verification-release", map[string]any{"run_id": run}, nil)
	i, er := e.Inspect(id)
	if er != nil {
		return er
	}
	ok := result.Outcome == "SUCCESS"
	reason := result.Reason
	if i.Revision != j.Revision || i.Eligible != 1 || i.Plan == nil {
		ok = false
		reason = "revisão supersedida ou tarefa não elegível"
	}
	if ok {
		var t *Task
		for _, x := range i.Plan.Tasks {
			if x.ID == j.TaskID {
				a := x
				t = &a
				break
			}
		}
		if t == nil {
			return errors.New("subtarefa ausente")
		}
		w, err := e.LoadWorktree(id, t.Repo, t.Track)
		if err != nil {
			ok = false
			reason = err.Error()
		} else {
			head, err := e.GitGate(w, *i.Plan)
			if err != nil || head != result.Commit {
				ok = false
				reason = "commit ou Git Safety Gate divergente"
			} else { // Test diff against the exact starting SHA, not just the whole track.
				var brief struct {
					StartSHA string `json:"start_sha"`
				}
				raw, err := os.ReadFile(filepath.Join(e.Dir, "issues", id, fmt.Sprintf("rev-%d", i.Revision), "runs", run, "dispatch.json"))
				if err != nil {
					return err
				}
				if err = decodeLoose(raw, &brief); err != nil {
					return err
				}
				if !SHA.MatchString(brief.StartSHA) || head == brief.StartSHA {
					ok = false
					reason = "nenhuma alteração nova comprovada"
				} else if _, err = git(w.Path, "merge-base", "--is-ancestor", brief.StartSHA, head); err != nil {
					ok = false
					reason = "histórico divergente"
				} else {
					diff, err := git(w.Path, "diff", "--name-only", "--no-renames", "-z", brief.StartSHA, head)
					if err != nil {
						ok = false
						reason = "diff indisponível"
					} else {
						for _, p := range strings.Split(diff, "\x00") {
							if p != "" && !allowedPath(p, t.Paths) {
								ok = false
								reason = "arquivo fora da subtarefa: " + p
								break
							}
						}
					}
				}
				if ok {
					for _, s := range t.Tests {
						if _, err = e.Test(id, t.Repo, t.Track, s); err != nil {
							ok = false
							reason = "teste obrigatório falhou: " + s
							break
						}
					}
				}
			}
		}
	}
	if !ok && reason == "" {
		reason = "resultado sem sucesso"
	}
	if er = e.Store("finish-task", map[string]any{"run_id": run, "success": ok, "reason": reason, "result": result}, nil); er != nil {
		return er
	}
	if er = e.Export(); er != nil {
		return er
	}
	if !ok {
		return errors.New(reason)
	}
	return nil
}
