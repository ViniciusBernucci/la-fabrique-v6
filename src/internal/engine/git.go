package engine

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strings"
	"time"
)

func git(dir string, args ...string) (string, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 90*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", append([]string{"-C", dir}, args...)...)
	b, e := cmd.Output()
	if e != nil {
		return "", fmt.Errorf("git %s falhou: %w", args[0], e)
	}
	if bytes.IndexByte(b, 0) >= 0 {
		return string(b), nil
	}
	return strings.TrimSpace(string(b)), nil
}
func baseRef(r Repo) string {
	if r.Remote == "" {
		return "refs/heads/" + r.Base
	}
	return "refs/remotes/" + r.Remote + "/" + r.Base
}
func safeBranch(s string) bool {
	return regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._/-]*$`).MatchString(s) && !strings.Contains(s, "..") && !strings.Contains(s, "//") && !strings.HasSuffix(s, ".lock") && !strings.HasSuffix(s, "/")
}
func inside(root, p string) bool {
	r, err := filepath.Rel(root, p)
	return err == nil && r != "." && r != ".." && !strings.HasPrefix(r, ".."+string(os.PathSeparator)) && !filepath.IsAbs(r)
}
func sameDirectory(a, b string) bool {
	left, err := os.Stat(a)
	if err != nil || !left.IsDir() {
		return false
	}
	right, err := os.Stat(b)
	return err == nil && right.IsDir() && os.SameFile(left, right)
}
func absoluteClean(p string) (string, error) {
	if !filepath.IsAbs(p) {
		return "", errors.New("caminho precisa ser absoluto")
	}
	p = filepath.Clean(p)
	cur := p
	for {
		st, e := os.Lstat(cur)
		if e == nil && st.Mode()&os.ModeSymlink != 0 {
			return "", errors.New("symlink não permitido")
		}
		if e != nil && !os.IsNotExist(e) {
			return "", e
		}
		parent := filepath.Dir(cur)
		if parent == cur {
			break
		}
		cur = parent
	}
	return p, nil
}

type Worktree struct {
	Schema     int    `json:"schema_version"`
	Issue      string `json:"issue_id"`
	Revision   int    `json:"revision"`
	Repo       string `json:"repo"`
	Track      string `json:"track"`
	Root       string `json:"root"`
	Path       string `json:"path"`
	Branch     string `json:"branch"`
	Base       string `json:"base_sha"`
	SourceHash string `json:"source_hash"`
}

func (e *Engine) worktreeFile(id, repo, track string) string {
	return filepath.Join(e.Dir, "issues", id, "worktrees", repo+"-"+track+".json")
}
func (e *Engine) PrepareWorktree(id, taskID string) (Worktree, error) {
	i, er := e.Inspect(id)
	if er != nil {
		return Worktree{}, er
	}
	if i.Eligible != 1 || i.State != "READY" && i.State != "IN_DEVELOPMENT" || i.Plan == nil {
		return Worktree{}, errors.New("Issue sem contrato vigente READY")
	}
	if er = e.Store("verify-approval", map[string]any{"id": id}, nil); er != nil {
		return Worktree{}, er
	}
	if er = ValidatePlan(*i.Plan, i, e.Config); er != nil {
		return Worktree{}, er
	}
	if er = e.VerifyBases(*i.Plan); er != nil {
		return Worktree{}, er
	}
	var t *Task
	for _, x := range i.Plan.Tasks {
		if x.ID == taskID {
			a := x
			t = &a
			break
		}
	}
	if t == nil {
		return Worktree{}, errors.New("subtarefa não encontrada")
	}
	if !ID.MatchString(t.Repo) {
		return Worktree{}, errors.New("alias repo inválido")
	}
	r := e.Config.Repos[t.Repo]
	root, er := absoluteClean(e.Config.WorktreeRoot)
	if er != nil {
		return Worktree{}, er
	}
	repo, er := absoluteClean(r.Path)
	if er != nil {
		return Worktree{}, er
	}
	top, er := git(repo, "rev-parse", "--show-toplevel")
	if er != nil || !sameDirectory(top, repo) {
		return Worktree{}, errors.New("repositório não corresponde à raiz configurada")
	}
	if inside(repo, root) || inside(root, repo) || repo == root {
		return Worktree{}, errors.New("root de worktree deve ser externo ao repositório")
	}
	if !safeBranch(r.Base) || r.Remote != "" && !safeBranch(r.Remote) {
		return Worktree{}, errors.New("ref inválida")
	}
	p := filepath.Join(root, t.Repo, t.Track, id)
	if !inside(root, p) {
		return Worktree{}, errors.New("path inválido")
	}
	p, er = absoluteClean(p)
	if er != nil {
		return Worktree{}, er
	}
	w := Worktree{1, id, i.Revision, t.Repo, t.Track, repo, p, "lf/" + e.Config.Project + "/" + id + "/" + t.Track, i.Plan.Base[t.Repo], i.Hash}
	mf := e.worktreeFile(id, t.Repo, t.Track)
	if _, er = os.Stat(mf); er == nil {
		var old Worktree
		if er = readJSON(mf, &old); er != nil {
			return w, er
		}
		if old != w {
			return w, errors.New("worktree registrada em outra revisão; reconciliar")
		}
		if er = e.VerifyWorktree(w); er != nil {
			return w, er
		}
		return w, nil
	}
	if _, er = os.Lstat(p); !os.IsNotExist(er) {
		return w, errors.New("destino já existe sem registro; não adotar")
	}
	if er = os.MkdirAll(filepath.Dir(p), 0700); er != nil {
		return w, er
	}
	if _, er = git(repo, "show-ref", "--verify", "refs/heads/"+w.Branch); er == nil {
		return w, errors.New("branch existe sem registro; não adotar")
	}
	if _, er = git(repo, "worktree", "add", "-b", w.Branch, p, w.Base); er != nil {
		return w, er
	}
	if er = Atomic(mf, JSON(w)); er != nil {
		return w, fmt.Errorf("worktree criada mas registro falhou; preservar e reconciliar: %w", er)
	}
	return w, e.VerifyWorktree(w)
}
func (e *Engine) VerifyWorktree(w Worktree) error {
	root, er := absoluteClean(e.Config.WorktreeRoot)
	if er != nil {
		return er
	}
	p, er := absoluteClean(w.Path)
	if er != nil || !inside(root, p) {
		return errors.New("worktree fora do root autorizado")
	}
	repo, ok := e.Config.Repos[w.Repo]
	if !ok || !sameDirectory(repo.Path, w.Root) {
		return errors.New("repo divergente")
	}
	top, er := git(w.Path, "rev-parse", "--show-toplevel")
	if er != nil || !sameDirectory(top, w.Path) {
		return errors.New("diretório não é worktree esperada")
	}
	branch, er := git(w.Path, "symbolic-ref", "--short", "HEAD")
	if er != nil || branch != w.Branch {
		return errors.New("branch divergente")
	}
	common, er := git(w.Path, "rev-parse", "--path-format=absolute", "--git-common-dir")
	if er != nil {
		return er
	}
	want, er := git(w.Root, "rev-parse", "--path-format=absolute", "--git-common-dir")
	if er != nil || !sameDirectory(common, want) {
		return errors.New("Git common dir divergente")
	}
	return nil
}
func (e *Engine) LoadWorktree(id, repo, track string) (Worktree, error) {
	var w Worktree
	if !ID.MatchString(id) || !ID.MatchString(repo) || !ID.MatchString(track) {
		return w, errors.New("identificador inválido")
	}
	if er := readJSON(e.worktreeFile(id, repo, track), &w); er != nil {
		return w, er
	}
	if w.Issue != id || w.Repo != repo || w.Track != track {
		return w, errors.New("registro incompatível")
	}
	i, er := e.Inspect(id)
	if er != nil || i.Hash != w.SourceHash || i.Revision != w.Revision || i.Eligible != 1 {
		return w, errors.New("registro não pertence à revisão elegível")
	}
	return w, e.VerifyWorktree(w)
}
func allowedPath(p string, paths []string) bool {
	for _, a := range paths {
		if p == a || strings.HasPrefix(p, a+"/") {
			return true
		}
	}
	return false
}

var secretPatterns = []*regexp.Regexp{regexp.MustCompile(`(?i)-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----`), regexp.MustCompile(`(?i)\b(?:ghp_|github_pat_|sk-ant-|sk-proj-)[A-Za-z0-9_-]{12,}`), regexp.MustCompile(`(?i)(?:password|api[_-]?key|secret|token)\s*[:=]\s*["'][^"'\r\n]{12,}["']`)}

func (e *Engine) GitGate(w Worktree, plan Plan) (string, error) {
	if er := e.VerifyWorktree(w); er != nil {
		return "", er
	}
	head, er := git(w.Path, "rev-parse", "HEAD")
	if er != nil || !SHA.MatchString(head) {
		return "", errors.New("HEAD inválido")
	}
	if _, er = git(w.Path, "merge-base", "--is-ancestor", w.Base, head); er != nil {
		return "", errors.New("base não ancestral")
	}
	if head == w.Base {
		return "", errors.New("nenhuma alteração commitada")
	}
	dirty, er := git(w.Path, "status", "--porcelain", "--untracked-files=all")
	if er != nil || dirty != "" {
		return "", errors.New("worktree não está limpa")
	}
	var paths []string
	for _, t := range plan.Tasks {
		if t.Repo == w.Repo && (t.Track == w.Track || w.Track == "integration") {
			paths = append(paths, t.Paths...)
		}
	}
	diff, er := git(w.Path, "diff", "--name-only", "--no-renames", "-z", w.Base, head)
	if er != nil {
		return "", er
	}
	for _, p := range strings.Split(diff, "\x00") {
		if p == "" {
			continue
		}
		if !SafeRel(p) || Prohibited(p) || !allowedPath(p, paths) {
			return "", fmt.Errorf("arquivo fora da política: %s", p)
		}
		mode, er := git(w.Path, "--literal-pathspecs", "ls-tree", head, "--", p)
		if er != nil {
			return "", er
		}
		if strings.HasPrefix(mode, "120000") || strings.HasPrefix(mode, "160000") {
			return "", errors.New("symlink/submodule alterado não permitido")
		}
		if mode == "" {
			continue
		}
		clean, er := absoluteClean(filepath.Join(w.Path, filepath.FromSlash(p)))
		if er != nil {
			return "", er
		}
		f, er := os.Open(clean)
		if er != nil {
			return "", er
		}
		b, er := io.ReadAll(io.LimitReader(f, 2*1024*1024+1))
		f.Close()
		if er != nil {
			return "", er
		}
		if len(b) > 2*1024*1024 || bytes.IndexByte(b, 0) >= 0 {
			return "", fmt.Errorf("arquivo binário ou grande exige validação adicional: %s", p)
		}
		for _, pat := range secretPatterns {
			if pat.Match(b) {
				return "", fmt.Errorf("possível segredo em %s", p)
			}
		}
	}
	return head, nil
}

type TestResult struct {
	Schema     int     `json:"schema_version"`
	RunID      string  `json:"run_id"`
	Issue      string  `json:"issue_id"`
	Revision   int     `json:"revision"`
	SourceHash string  `json:"source_hash"`
	Repo       string  `json:"repo"`
	Track      string  `json:"track"`
	Commit     string  `json:"commit_sha"`
	Suite      string  `json:"suite"`
	Exit       int     `json:"exit_code"`
	Duration   float64 `json:"duration_seconds"`
	Origin     string  `json:"origin"`
	Outcome    string  `json:"outcome"`
	LogHash    string  `json:"log_sha256"`
}

func (e *Engine) Test(id, repo, track, suite string) (TestResult, error) {
	var res TestResult
	if !SuiteID.MatchString(suite) {
		return res, errors.New("suite inválida")
	}
	w, er := e.LoadWorktree(id, repo, track)
	if er != nil {
		return res, er
	}
	i, er := e.Inspect(id)
	if er != nil || i.Plan == nil {
		return res, errors.New("contrato ausente")
	}
	s, ok := e.Config.Suites[suite]
	if !ok || !s.LocalSafe || s.Repo != repo || len(s.Argv) == 0 || s.Timeout < 1 || s.Timeout > 7200 || (s.Mode != "" && s.Mode != "unit" && s.Mode != "fixture") {
		return res, errors.New("suíte não verificada")
	}
	allowed := false
	for _, t := range i.Plan.Tasks {
		if t.Repo == repo && (t.Track == track || track == "integration") {
			for _, n := range t.Tests {
				if n == suite {
					allowed = true
				}
			}
		}
	}
	if !allowed {
		return res, errors.New("suíte fora do contrato")
	}
	head, er := e.GitGate(w, *i.Plan)
	if er != nil {
		return res, er
	}
	run := NewID()
	started := time.Now()
	ctx, cancel := context.WithTimeout(context.Background(), time.Duration(s.Timeout)*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, s.Argv[0], s.Argv[1:]...)
	cmd.Dir = w.Path // Do not inherit provider credentials into test child.
	cmd.Env = []string{}
	for _, v := range os.Environ() {
		k := strings.ToUpper(strings.SplitN(v, "=", 2)[0])
		switch k {
		case "PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "LANG", "LC_ALL", "HOMEDRIVE", "HOMEPATH":
			cmd.Env = append(cmd.Env, v)
		}
	}
	log := newSafeLog()
	cmd.Stdout = log
	cmd.Stderr = log
	runErr := cmd.Run()
	exit := 0
	if runErr != nil {
		exit = -1
		var ee *exec.ExitError
		if errors.As(runErr, &ee) {
			exit = ee.ExitCode()
		}
	}
	outcome := "PASS"
	if exit != 0 {
		outcome = "FAIL"
	}
	if got, err := e.GitGate(w, *i.Plan); err != nil || got != head {
		outcome = "INVALIDATED"
	} // raw logs may contain unknown data; store digest, not plaintext by default.
	res = TestResult{1, run, id, i.Revision, i.Hash, repo, track, head, suite, exit, time.Since(started).Seconds(), "MEASURED", outcome, log.Sum()}
	p := filepath.Join(e.Dir, "issues", id, fmt.Sprintf("rev-%d", i.Revision), "validation", run+".json")
	if er = Atomic(strings.TrimSuffix(p, ".json")+".log", []byte(log.Redacted())); er != nil {
		return res, er
	}
	if er = Atomic(p, JSON(res)); er != nil {
		return res, er
	}
	if outcome != "PASS" {
		return res, errors.New("suíte não aprovada")
	}
	return res, nil
}
func (e *Engine) GitStatus(id, repo, track string) (map[string]string, error) {
	w, er := e.LoadWorktree(id, repo, track)
	if er != nil {
		return nil, er
	}
	i, er := e.Inspect(id)
	if er != nil || i.Plan == nil {
		return nil, errors.New("contrato ausente")
	}
	head, er := e.GitGate(w, *i.Plan)
	return map[string]string{"head": head, "worktree": w.Path, "branch": w.Branch}, er
}

// Observer reads only explicitly registered PRs; it does not delete resources in this candidate.
type PRRef struct {
	Repo   string `json:"repo"`
	Number int    `json:"number"`
	Head   string `json:"head_sha"`
	Base   string `json:"base"`
	Branch string `json:"branch"`
}

func (e *Engine) Observe() ([]map[string]any, error) {
	rows, er := e.List()
	if er != nil {
		return nil, er
	}
	out := []map[string]any{}
	for _, i := range rows {
		f := filepath.Join(e.Dir, "issues", i.ID, "delivery", "pull-requests.json")
		var prs []PRRef
		if er = readJSON(f, &prs); os.IsNotExist(er) {
			continue
		} else if er != nil {
			return out, er
		}
		for _, p := range prs {
			r, ok := e.Config.Repos[p.Repo]
			if !ok || p.Number < 1 || !SHA.MatchString(p.Head) || p.Base != r.Base || !regexp.MustCompile(`^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$`).MatchString(r.GitHub) {
				return out, errors.New("referência de PR inválida")
			}
			ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
			cmd := exec.CommandContext(ctx, "gh", "api", fmt.Sprintf("repos/%s/pulls/%d", r.GitHub, p.Number))
			b, err := cmd.Output()
			cancel()
			if err != nil {
				return out, fmt.Errorf("consulta GitHub indisponível: %w", err)
			}
			var v struct {
				Merged   bool   `json:"merged"`
				State    string `json:"state"`
				MergeSHA string `json:"merge_commit_sha"`
				Head     struct {
					SHA string `json:"sha"`
					Ref string `json:"ref"`
				} `json:"head"`
				Base struct {
					Ref string `json:"ref"`
				} `json:"base"`
			}
			if err = json.Unmarshal(b, &v); err != nil {
				return out, err
			}
			status := "UNCONFIRMED"
			if v.Head.SHA == p.Head && v.Head.Ref == p.Branch && v.Base.Ref == p.Base {
				if v.Merged && SHA.MatchString(v.MergeSHA) {
					status = "MERGE_REPORTED_NEEDS_REMOTE_VERIFICATION"
					confirmed, err := confirmRemoteMerge(r.GitHub, p.Base, v.MergeSHA)
					if err != nil {
						return out, err
					}
					if confirmed {
						status = "MERGE_CONFIRMED_ON_BASE"
					}
				} else if v.State == "closed" && !v.Merged {
					status = "CLOSED_UNMERGED"
				} else {
					status = "OPEN"
				}
			}
			out = append(out, map[string]any{"issue": i.ID, "repository": r.GitHub, "number": p.Number, "status": status, "merge_sha": v.MergeSHA})
		}
	}
	return out, Atomic(filepath.Join(e.Dir, "notes", "LF-OBSERVER.json"), JSON(out))
}

// Confirm that the current base contains the commit GitHub reports for this merged PR.
func confirmRemoteMerge(repository, base, mergeSHA string) (bool, error) {
	if !safeBranch(base) || !SHA.MatchString(mergeSHA) {
		return false, errors.New("referência de merge inválida")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
	defer cancel()
	var ref struct {
		Object struct {
			SHA  string `json:"sha"`
			Type string `json:"type"`
		} `json:"object"`
	}
	cmd := exec.CommandContext(ctx, "gh", "api", "repos/"+repository+"/git/ref/heads/"+base)
	raw, err := cmd.Output()
	if err != nil {
		return false, fmt.Errorf("consulta da base remota: %w", err)
	}
	if err = json.Unmarshal(raw, &ref); err != nil {
		return false, err
	}
	if ref.Object.Type != "commit" || !SHA.MatchString(ref.Object.SHA) {
		return false, errors.New("ref remota sem commit")
	}
	if ref.Object.SHA == mergeSHA {
		return true, nil
	}
	cmd = exec.CommandContext(ctx, "gh", "api", "repos/"+repository+"/compare/"+mergeSHA+"..."+ref.Object.SHA, "--jq", ".status")
	raw, err = cmd.Output()
	if err != nil {
		return false, fmt.Errorf("comparação remota: %w", err)
	}
	status := strings.TrimSpace(string(raw))
	return status == "ahead" || status == "identical", nil
}
