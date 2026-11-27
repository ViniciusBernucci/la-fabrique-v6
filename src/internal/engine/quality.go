package engine

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"time"
)

type QualityTrack struct {
	Repo           string       `json:"repo"`
	Track          string       `json:"track"`
	Commit         string       `json:"commit_sha"`
	Tests          []TestResult `json:"tests"`
	ReviewRequired bool         `json:"review_required"`
	ReviewStatus   string       `json:"review_status"`
}

func (e *Engine) Quality(id string) (map[string]any, error) {
	i, er := e.Inspect(id)
	if er != nil {
		return nil, er
	}
	if i.State != "VALIDATING" || i.Plan == nil || i.Eligible != 1 {
		return nil, errors.New("Issue não está VALIDATING")
	}
	if er = ValidatePlan(*i.Plan, i, e.Config); er != nil {
		return nil, er
	}
	if er = e.VerifyBases(*i.Plan); er != nil {
		return nil, er
	}
	tasks, er := e.Tasks()
	if er != nil {
		return nil, er
	}
	for _, t := range tasks {
		if t.Issue == id && t.Revision == i.Revision && t.State != "DONE" {
			return nil, errors.New("subtarefa pendente")
		}
	}
	tracks := map[string][]string{}
	for _, t := range i.Plan.Tasks {
		k := t.Repo + ":" + t.Track
		for _, s := range t.Tests {
			if !contains(tracks[k], s) {
				tracks[k] = append(tracks[k], s)
			}
		}
	}
	out := []QualityTrack{}
	blockers := []string{}
	for _, k := range SortedKeys(tracks) {
		parts := strings.SplitN(k, ":", 2)
		repo, track := parts[0], parts[1]
		w, err := e.LoadWorktree(id, repo, track)
		if err != nil {
			return nil, err
		}
		head, err := e.GitGate(w, *i.Plan)
		if err != nil {
			return nil, err
		}
		accepted := false
		for _, completed := range tasks {
			if completed.Issue != id || completed.Revision != i.Revision || completed.Definition.Repo != repo || completed.Definition.Track != track {
				continue
			}
			if completed.Commit == nil || !SHA.MatchString(*completed.Commit) {
				return nil, errors.New("subtarefa sem commit válido")
			}
			if _, err := git(w.Path, "merge-base", "--is-ancestor", *completed.Commit, head); err != nil {
				return nil, errors.New("commit de subtarefa ausente na trilha")
			}
			accepted = accepted || *completed.Commit == head
		}
		if !accepted {
			return nil, errors.New("HEAD sem implementação aceita")
		}
		q := QualityTrack{Repo: repo, Track: track, Commit: head, ReviewRequired: track == "frontend" || i.Plan.Risk == "R3" || i.Plan.Risk == "R4", ReviewStatus: "NOT_REQUIRED_BY_INITIAL_RISK"}
		for _, t := range i.Plan.Tasks {
			if t.Repo == repo && t.Track == track {
				for _, p := range t.Paths {
					if sensitive(p) {
						q.ReviewRequired = true
					}
				}
			}
		}
		for _, s := range tracks[k] {
			res, err := e.Test(id, repo, track, s)
			if res.RunID != "" {
				q.Tests = append(q.Tests, res)
			}
			if err != nil {
				blockers = append(blockers, fmt.Sprintf("Teste %s não aprovado", s))
			}
		}
		if q.ReviewRequired {
			var review struct {
				Status string `json:"status"`
			}
			if err := e.Store("review-status", map[string]any{"id": id, "revision": i.Revision, "repo": repo, "track": track, "sha": head}, &review); err != nil {
				return nil, err
			}
			q.ReviewStatus = review.Status
			if review.Status != "PASS" {
				blockers = append(blockers, "Review independente pendente: "+k)
			}
		}
		out = append(out, q)
	}

	v := map[string]any{"schema_version": 1, "issue_id": id, "revision": i.Revision, "source_hash": i.Hash, "generated_at": time.Now().UTC(), "tracks": out, "blockers": blockers, "remote_publication_allowed": false, "outcome": "PENDING_DELIVERY_GATES"}
	if len(blockers) == 0 {
		v["outcome"] = "READY_FOR_LOCAL_INTEGRATION"
	}
	er = Atomic(filepath.Join(e.Dir, "issues", id, fmt.Sprintf("rev-%d", i.Revision), "validation", "quality.json"), JSON(v))
	return v, er
}
func sensitive(p string) bool {
	p = strings.ToLower(p)
	for _, s := range []string{"auth", "permission", "security", "migration", "payment", "finance", "password", "credential", "schema"} {
		if strings.Contains(p, s) {
			return true
		}
	}
	return false
}
func contains(xs []string, v string) bool {
	for _, x := range xs {
		if x == v {
			return true
		}
	}
	return false
}

// Recovery consumes existing durable results; absence is not proof a session stopped.
func (e *Engine) Recover() ([]map[string]any, error) {
	var jobs []Job
	if er := e.Store("jobs", map[string]any{}, &jobs); er != nil {
		return nil, er
	}
	out := []map[string]any{}
	for _, j := range jobs {
		if j.State != "RUNNING" {
			continue
		}
		f := filepath.Join(e.Dir, "issues", j.Issue, fmt.Sprintf("rev-%d", j.Revision), "runs", j.RunID, "result.json")
		r := map[string]any{"run_id": j.RunID, "issue": j.Issue, "stage": j.Stage}
		if _, er := os.Stat(f); er == nil {
			if j.Stage == "plan" {
				er = e.AcceptPlan(j.Issue, j.RunID, f)
			} else if j.Stage == "implement" {
				er = e.AcceptTask(j.Issue, j.RunID, f)
			} else if j.Stage == "review" {
				er = e.AcceptReview(j.Issue, j.RunID)
			} else {
				er = errors.New("etapa não suportada")
			}
			if er != nil {
				r["outcome"] = "RECONCILIATION_REQUIRED"
				r["reason"] = er.Error()
			} else {
				r["outcome"] = "RESULT_VERIFIED"
			}
		} else {
			r["outcome"] = "WAITING_UNCONFIRMED_SESSION"
			r["reason"] = "Sem artefato final; lock preservado"
		}
		out = append(out, r)
	}
	return out, e.Export()
}
