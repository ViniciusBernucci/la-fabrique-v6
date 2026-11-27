package engine

import (
	"errors"
	"fmt"
	"image/png"
	"io"
	"os"
	"path/filepath"
	"strings"
)

type ReviewBinding struct {
	Issue    string `json:"id"`
	Revision int    `json:"revision"`
	Repo     string `json:"repo"`
	Track    string `json:"track"`
	SHA      string `json:"sha"`
	RunID    string `json:"run_id"`
}

type ReviewResult struct {
	ReviewBinding
	Outcome  string            `json:"outcome"`
	Findings string            `json:"findings"`
	Checks   map[string]string `json:"checks"`
	Browser  string            `json:"browser,omitempty"`
}

func (e *Engine) BeginReview(id, repo, track string) (map[string]string, error) {
	w, err := e.LoadWorktree(id, repo, track)
	if err != nil {
		return nil, err
	}
	issue, err := e.Inspect(id)
	if err != nil || issue.Plan == nil {
		return nil, errors.New("contrato ausente")
	}
	head, err := e.GitGate(w, *issue.Plan)
	if err != nil {
		return nil, err
	}
	binding := ReviewBinding{id, issue.Revision, repo, track, head, NewID()}
	dir := filepath.Join(e.Dir, "issues", id, fmt.Sprintf("rev-%d", issue.Revision), "runs", binding.RunID)
	if err = Atomic(filepath.Join(dir, "review.json"), JSON(binding)); err != nil {
		return nil, err
	}
	if err = e.Store("review-start", binding, nil); err != nil {
		return nil, err
	}
	return map[string]string{"run_id": binding.RunID, "dispatch": filepath.Join(dir, "review.json"), "result": filepath.Join(dir, "result.json"), "worktree": w.Path}, nil
}

func (e *Engine) AcceptReview(id, run string) error {
	if !ID.MatchString(run) || !ID.MatchString(id) {
		return errors.New("identificador inválido")
	}
	issue, err := e.Inspect(id)
	if err != nil || issue.Plan == nil {
		return errors.New("contrato ausente")
	}
	dir := filepath.Join(e.Dir, "issues", id, fmt.Sprintf("rev-%d", issue.Revision), "runs", run)
	var binding ReviewBinding
	if err = readJSON(filepath.Join(dir, "review.json"), &binding); err != nil {
		return err
	}
	var result ReviewResult
	if err = readJSON(filepath.Join(dir, "result.json"), &result); err != nil {
		return err
	}
	if result.ReviewBinding != binding || binding.Issue != id || binding.RunID != run || binding.Revision != issue.Revision || strings.TrimSpace(result.Findings) == "" {
		return errors.New("parecer sem vínculo ou justificativa")
	}
	w, err := e.LoadWorktree(id, binding.Repo, binding.Track)
	if err != nil {
		return err
	}
	head, err := e.GitGate(w, *issue.Plan)
	if err != nil || head != binding.SHA {
		return errors.New("HEAD mudou desde o despacho de review")
	}
	for _, task := range issue.Plan.Tasks {
		if task.Repo == binding.Repo && task.Track == binding.Track {
			for _, ca := range task.Acceptance {
				if strings.TrimSpace(result.Checks[ca]) == "" {
					return fmt.Errorf("critério sem parecer: %s", ca)
				}
			}
		}
	}
	if binding.Track == "frontend" && result.Outcome == "PASS" {
		if result.Browser != "chrome-devtools-mcp" {
			return errors.New("review FE exige Chrome DevTools MCP")
		}
		path, err := absoluteClean(filepath.Join(dir, "screenshot.png"))
		if err != nil {
			return err
		}
		file, err := os.Open(path)
		if err != nil {
			return err
		}
		defer file.Close()
		config, err := png.DecodeConfig(file)
		if err != nil || config.Width < 1 || config.Height < 1 || int64(config.Width)*int64(config.Height) > 32000000 {
			return errors.New("captura PNG inválida")
		}
		if _, err = file.Seek(0, 0); err != nil {
			return err
		}
		if _, err = png.Decode(io.LimitReader(file, 32<<20)); err != nil {
			return errors.New("captura PNG incompleta")
		}
	}
	var ack struct {
		Outcome string `json:"outcome"`
	}
	if err = e.Store("review-finish", result, &ack); err != nil {
		return err
	}
	if ack.Outcome != "PASS" {
		return fmt.Errorf("review: %s", ack.Outcome)
	}
	return nil
}
