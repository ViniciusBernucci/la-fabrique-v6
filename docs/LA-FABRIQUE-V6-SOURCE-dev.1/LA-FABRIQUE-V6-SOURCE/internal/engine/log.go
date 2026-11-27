package engine

import (
	"crypto/sha256"
	"encoding/hex"
	"hash"
	"os"
	"regexp"
	"strings"
	"sync"
)

// Bounded capture. The digest covers the original stream, the persisted text is sanitized.
type safeLog struct {
	mu        sync.Mutex
	h         hash.Hash
	b         []byte
	truncated bool
}

func newSafeLog() *safeLog { return &safeLog{h: sha256.New()} }
func (l *safeLog) Write(p []byte) (int, error) {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.h.Write(p)
	room := 1024*1024 - len(l.b)
	if room > 0 {
		n := len(p)
		if n > room {
			n = room
		}
		l.b = append(l.b, p[:n]...)
	}
	if len(p) > room {
		l.truncated = true
	}
	return len(p), nil
}
func (l *safeLog) Sum() string { return hex.EncodeToString(l.h.Sum(nil)) }
func (l *safeLog) Redacted() string {
	s := string(l.b)
	for _, v := range os.Environ() {
		a := strings.SplitN(v, "=", 2)
		k := strings.ToUpper(a[0])
		if len(a) == 2 && len(a[1]) >= 6 && (strings.Contains(k, "TOKEN") || strings.Contains(k, "PASSWORD") || strings.Contains(k, "SECRET") || strings.Contains(k, "API_KEY")) {
			s = strings.ReplaceAll(s, a[1], "[REDACTED]")
		}
	}
	for _, p := range []*regexp.Regexp{regexp.MustCompile(`(?i)(authorization\s*[:=]\s*)(?:bearer\s+|basic\s+)?[^\r\n]+`), regexp.MustCompile(`(?i)(?:password|passwd|api[_-]?key|secret|token)\s*[:=]\s*[^\r\n]+`), regexp.MustCompile(`(?i)\b(?:ghp_|github_pat_|sk-ant-|sk-proj-)[A-Za-z0-9_-]{8,}`)} {
		s = p.ReplaceAllString(s, "[REDACTED]")
	}
	if l.truncated {
		s += "\n[TRUNCATED; digest covers full stream]\n"
	}
	return s
}
