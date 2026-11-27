#!/usr/bin/env python3
"""Read-only ClickUp -> Markdown/JSON intake for Le Fabrique / Maestri.

Requires Python 3.10+, no third-party packages. Writes only local generated files.
Import and planning approval are different operations: no external status updates.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = 'https://api.clickup.com/api'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
OPENER=urllib.request.build_opener(NoRedirect)
MAX_PAGES = 1000


def normalize(s):
    s = unicodedata.normalize('NFKD', str(s or ''))
    return ' '.join(''.join(x for x in s if not unicodedata.combining(x)).casefold().split())


def atomic_write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.lf_', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def render_json(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + '\n'


def slug_id(task_id):
    task_id = str(task_id)
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', task_id):
        raise ValueError('Invalid task ID from API')
    return task_id


def api_get(token, endpoint, params=None):
    if not endpoint.startswith('/') or endpoint.startswith('//'):
        raise ValueError('API endpoint not allowed')
    url = API + endpoint
    if params:
        url += '?' + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers={'Authorization': token, 'Accept': 'application/json', 'User-Agent': 'LFMaestriIntake/3.0'})
    for attempt in range(5):
        try:
            with OPENER.open(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise RuntimeError(f'ClickUp HTTP {e.code} reading {endpoint}') from None
            try:
                delay = min(30, max(1, float(e.headers.get('Retry-After', '0'))))
            except (ValueError, TypeError):
                delay = 2 ** attempt
            time.sleep(max(delay, 2 ** attempt))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 4:
                raise RuntimeError(f'Network failure reading {endpoint}') from None
            time.sleep(2 ** attempt)
    raise RuntimeError('API retry exhausted')


def assignee_id(token, team_id, target):
    teams = api_get(token, '/v2/team').get('teams', [])
    team = next((t for t in teams if str(t.get('id')) == str(team_id)), None)
    if not team:
        raise RuntimeError('Workspace not available for ClickUp token')
    members = [m.get('user') or {} for m in team.get('members', [])]
    wanted = normalize(target)
    matches = sorted({str(u['id']) for u in members if wanted in {normalize(u.get('username')), normalize(u.get('name'))}})
    if not matches:
        # Accept 'Vinicius Silva' only when unique, never guess between people.
        matches = sorted({str(u['id']) for u in members if any(normalize(u.get(k)).startswith(wanted + ' ') for k in ('name', 'username'))})
    if len(matches) != 1:
        raise RuntimeError('No unique assignee named Vinicius; configure CLICKUP_ASSIGNEE_ID explicitly')
    return matches[0]


def fetch_tasks(token, team_id, person, status):
    tasks = {}
    count = 0
    for page in range(MAX_PAGES):
        params = {'page': page, 'assignees[]': [person], 'statuses[]': [status], 'subtasks': 'true', 'include_closed': 'false', 'include_markdown_description': 'true'}
        obj = api_get(token, f'/v2/team/{team_id}/task', params)
        page_tasks = obj.get('tasks')
        if not isinstance(page_tasks, list):
            raise RuntimeError('Unexpected ClickUp page structure')
        for item in page_tasks:
            if (item.get('status') or {}).get('status') != status:
                continue
            if str(person) not in {str(x.get('id')) for x in item.get('assignees', [])}:
                continue
            task_id = slug_id(item.get('id', ''))
            tasks[task_id] = item
        count += 1
        if obj.get('last_page') is True or not page_tasks or (obj.get('last_page') is None and len(page_tasks) < 100):
            return tasks, count
    raise RuntimeError('Pagination cap reached; refusing incomplete snapshot')


def find_docs(text, workspace):
    # Only internal ClickUp Docs URLs with a confirmed workspace ID. No guessing IDs.
    pattern = r'https://app\.clickup\.com/(\d+)/(?:docs|v/dc)/([A-Za-z0-9_-]+)'
    docs = {}
    for m in re.finditer(pattern, text or ''):
        if m.group(1) == str(workspace):
            docs[m.group(2)] = m.group(0)
    return docs


def extract_content(node):
    """Conservatively extract Markdown from recognized Docs v3 response shapes."""
    results = []
    if isinstance(node, list):
        for child in node:
            results += extract_content(child)
    elif isinstance(node, dict):
        title = str(node.get('name') or node.get('title') or '').strip()
        content = node.get('content')
        if isinstance(content, str) and content.strip():
            results.append(f'## {title or "Página"}\n\n{content.strip()}')
        elif isinstance(content, dict):
            md = content.get('markdown') or content.get('text')
            if isinstance(md, str) and md.strip():
                results.append(f'## {title or "Página"}\n\n{md.strip()}')
        for key in ('pages', 'children', 'subpages', 'data'):
            if key in node:
                results += extract_content(node[key])
    return results


def doc_contents(token, workspace, doc_id):
    payload = api_get(token, f'/v3/workspaces/{workspace}/docs/{urllib.parse.quote(doc_id)}/pages', {'content_format': 'text/md', 'max_page_depth': -1})
    chunks = extract_content(payload)
    if not chunks:
        raise RuntimeError('Document content not exposed in recognized API response format')
    return '\n\n'.join(chunks)


def get_description(item):
    raw = item.get('markdown_description')
    if not isinstance(raw, str):
        raw = item.get('description')
    return raw if isinstance(raw, str) else ''


def detect_inline_prd(description):
    # Explicitly titled section, not a guess from generic task prose.
    if re.search(r'^#{1,6}\s+.*\b(?:prd|especifica[cç][aã]o|requisitos)\b|\bCA-\d+\b', description, re.I | re.M):
        return description.strip()
    return ''


def has_acceptance_criteria(text):
    return bool(re.search(r'(crit[eé]rios?\s+de\s+aceite|acceptance\s+criteria|crit[eé]rios?\s+de\s+aceita[cç][aã]o)', text or '', re.I))


def record_for(item, team_id, token, fetch_doc=True):
    task_id = slug_id(item['id'])
    description = get_description(item)
    url = str(item.get('url') or '')
    docs = find_docs(description, team_id)
    sources = []
    chunks = []
    errors = []
    inline = detect_inline_prd(description)
    if inline:
        chunks.append('## PRD/Especificação na descrição da tarefa\n\n' + inline)
        sources.append('inline-description')
    if fetch_doc:
        for docid, link in docs.items():
            try:
                markdown = doc_contents(token, team_id, docid)
                chunks.append(f'## ClickUp Doc {docid}\n\nFonte: {link}\n\n{markdown}')
                sources.append(link)
            except RuntimeError as e:
                # Do not discard ALL tasks if one Doc is unavailable. Mark THIS task blocked.
                # Old generated snapshots remain available in backups when required.
                errors.append(f'ClickUp Doc {docid} NÃO recuperado: {e}. Fonte: {link}')
    else:
        errors += [f'Doc {docid}: não consultado em modo fixture' for docid in docs]
    prd = '\n\n---\n\n'.join(chunks)
    warnings = []
    if not description.strip():
        warnings.append('Descrição vazia')
    if not prd:
        warnings.append('PRD não identificado pela heurística; conferir descrição integral')
    if errors:
        warnings += errors
    # A Doc URL from another workspace or unfamiliar URL shape is not silently assumed fetched.
    if re.search(r'https?://(?:app\.)?clickup\.com/[^\s<>)]+(?:/docs/|/v/dc/)', description or '', re.I) and not docs:
        warnings.append('Há link de ClickUp Doc não reconhecido automaticamente; validar o ID e o acesso ao documento')
    if not has_acceptance_criteria(prd or description):
        warnings.append('Critérios de aceite não identificados textualmente; validar manualmente')
    # A heuristic does NOT authorize AI execution or publish immutable contracts.
    status = 'PENDENTE_REVISAO' if warnings else 'CONTEUDO_COLETADO'
    return {
        'id': task_id, 'workspace_id': str(team_id), 'name': item.get('name') or '(Sem título)',
        'url': url, 'status': (item.get('status') or {}).get('status'),
        'priority': (item.get('priority') or {}).get('priority') or 'Sem prioridade',
        'due_date_ms': item.get('due_date'), 'date_updated_ms': item.get('date_updated'),
        'list': (item.get('list') or {}).get('name'), 'list_id': (item.get('list') or {}).get('id'),
        'parent': item.get('parent'), 'assignees': [str(x.get('id')) for x in item.get('assignees', [])],
        'description': description, 'prd': prd, 'doc_urls': list(docs.values()),
        'sources': sources, 'warnings': warnings, 'intake_status': status,
        'content_sha256': hashlib.sha256(render_json({'description': description, 'prd': prd, 'name': item.get('name'), 'priority': (item.get('priority') or {}).get('priority'), 'due_date': item.get('due_date'), 'status': (item.get('status') or {}).get('status'), 'assignees': sorted(str(x.get('id')) for x in item.get('assignees', [])), 'list_id': (item.get('list') or {}).get('id'), 'parent': item.get('parent'), 'doc_urls': sorted(docs.values()), 'warnings': warnings}).encode('utf-8')).hexdigest()
    }


