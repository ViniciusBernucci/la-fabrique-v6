package engine

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

// Integrate composes only accepted commits and validates the resulting checkout.
func (e *Engine) Integrate(id, repo string) (map[string]any, error) {
	if !ID.MatchString(id) || !ID.MatchString(repo) {
		return nil, errors.New("identificador inválido")
	}
	if err := e.Store("verify-approval", map[string]string{"id": id}, nil); err != nil {
		return nil, err
	}
	report, err := e.Quality(id)
	if err != nil {
		return nil, err
	}
	if report["outcome"] != "READY_FOR_LOCAL_INTEGRATION" {
		return nil, errors.New("testes ou reviews pendentes")
	}
	issue, err := e.Inspect(id)
	if err != nil || issue.Plan == nil {
		return nil, errors.New("contrato ausente")
	}
	if report["revision"] != issue.Revision || report["source_hash"] != issue.Hash {
		return nil, errors.New("revisão alterada")
	}
	var heads []string
	suites := map[string]bool{}
	for _, track := range report["tracks"].([]QualityTrack) {
		if track.Repo != repo {
			continue
		}
		heads = append(heads, track.Commit)
		for _, test := range track.Tests {
			suites[test.Suite] = true
		}
	}
	if len(heads) < 1 || len(heads) > 2 || len(suites) == 0 {
		return nil, errors.New("trilhas ou testes ausentes")
	}
	r := e.Config.Repos[repo]
	workRoot, err := absoluteClean(e.Config.WorktreeRoot)
	if err != nil {
		return nil, err
	}
	path, err := absoluteClean(filepath.Join(workRoot, repo, "integration", id))
	if err != nil || !inside(workRoot, path) || inside(r.Path, path) {
		return nil, errors.New("destino de integração inválido")
	}
	branch := "lf/" + e.Config.Project + "/" + id + "/feature"
	w := Worktree{1, id, issue.Revision, repo, "integration", r.Path, path, branch, issue.Plan.Base[repo], issue.Hash}
	tree, err := git(r.Path, "rev-parse", heads[0]+"^{tree}")
	if len(heads) == 2 {
		tree, err = git(r.Path, "merge-tree", "--write-tree", heads[0], heads[1])
	}
	if err != nil || !SHA.MatchString(tree) {
		return nil, errors.New("conflito entre trilhas; integração requer revisão")
	}
	if _, err = os.Stat(path); os.IsNotExist(err) {
		target := heads[0]
		if len(heads) == 2 {
			target, err = git(r.Path, "commit-tree", tree, "-p", heads[0], "-p", heads[1], "-m", "Integrar trilhas da Issue "+id)
			if err != nil || !SHA.MatchString(target) {
				return nil, errors.New("falha ao compor commit")
			}
		}
		if err = os.MkdirAll(filepath.Dir(path), 0700); err != nil {
			return nil, err
		}
		if _, err = git(r.Path, "worktree", "add", "-b", branch, path, target); err != nil {
			return nil, err
		}
	} else if err != nil {
		return nil, err
	}
	if err = e.VerifyWorktree(w); err != nil {
		return nil, err
	}
	head, err := e.GitGate(w, *issue.Plan)
	if err != nil {
		return nil, err
	}
	got, err := git(path, "rev-parse", "HEAD^{tree}")
	if err != nil || got != tree {
		return nil, errors.New("integração existente diverge do conteúdo aprovado")
	}
	if len(heads) == 1 && head != heads[0] {
		return nil, errors.New("SHA final divergente")
	}
	if len(heads) == 2 {
		parents, err := git(path, "show", "-s", "--format=%P", head)
		if err != nil || parents != strings.Join(heads, " ") {
			return nil, errors.New("ancestralidade final divergente")
		}
	}
	if err = Atomic(e.worktreeFile(id, repo, "integration"), JSON(w)); err != nil {
		return nil, err
	}
	results := []TestResult{}
	for _, name := range SortedKeys(suites) {
		res, err := e.Test(id, repo, "integration", name)
		if err != nil {
			return nil, err
		}
		results = append(results, res)
	}
	final, err := e.GitGate(w, *issue.Plan)
	if err != nil || final != head {
		return nil, errors.New("SHA alterado durante a validação")
	}
	var body strings.Builder
	fmt.Fprintf(&body, "## Issue %s\n\n%s\n\nRisco %s. Revisão %d.\n\n", id, issue.Plan.Summary, issue.Plan.Risk, issue.Revision)
	body.WriteString("## Critérios de aceite\n\n")
	for _, ca := range issue.Plan.Acceptance {
		fmt.Fprintf(&body, "- %s — %s (%s)\n", ca.ID, ca.Description, ca.Verification)
	}
	body.WriteString("\n## Verificações da integração\n\n")
	for _, test := range results {
		fmt.Fprintf(&body, "- %s — %s, execução %s\n", test.Suite, test.Outcome, test.RunID)
	}
	fmt.Fprintf(&body, "\nBase `%s`. Commit integrado `%s`.\n", w.Base, head)
	dir := filepath.Join(e.Dir, "issues", id, fmt.Sprintf("rev-%d", issue.Revision), "integration")
	if err = Atomic(filepath.Join(dir, repo+"-draft-pr.md"), []byte(body.String())); err != nil {
		return nil, err
	}
	result := map[string]any{"issue": id, "revision": issue.Revision, "source_hash": issue.Hash, "repo": repo, "head": head, "base": w.Base, "branch": branch, "inputs": heads, "tests": results, "outcome": "LOCAL_SUITES_PASSED"}
	target := filepath.Join(e.Dir, "issues", id, fmt.Sprintf("rev-%d", issue.Revision), "integration", repo+".json")
	return result, Atomic(target, JSON(result))
}
