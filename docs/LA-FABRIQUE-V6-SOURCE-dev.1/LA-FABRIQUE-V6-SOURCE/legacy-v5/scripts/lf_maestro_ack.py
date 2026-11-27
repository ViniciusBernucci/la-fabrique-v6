#!/usr/bin/env python3
"""Record that LF Maestro SAW a specific source revision; never approve work."""
import argparse, json, sys
from pathlib import Path
from datetime import datetime, timezone
import importlib.util

BASE = Path(__file__).parent / 'clickup_maestri_intake.py'
spec = importlib.util.spec_from_file_location('lf_intake', BASE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', default='.lefabrique/intake')
    p.add_argument('--task-id', required=True)
    p.add_argument('--hash', required=True)
    p.add_argument('--kind', choices=['REVISION','LEFT_SCOPE'], default='REVISION')
    p.add_argument('--disposition', choices=['BLOCKED','READY_FOR_GATE','ALREADY_HANDLED','LEFT_SCOPE_REVIEWED'], required=True)
    p.add_argument('--note', default='')
    args=p.parse_args(argv)
    out=Path(args.out)
    with mod.exclusive_lock(out):
        manifest_file=out/'manifest.json'
        if not manifest_file.exists():
            raise RuntimeError('No successful manifest yet')
        manifest=json.loads(manifest_file.read_text(encoding='utf-8'))
        task=(manifest.get('tasks') or {}).get(args.task_id)
        departure=(manifest.get('departures') or {}).get(args.task_id)
        ack_file=out/'maestro-ack.json'
        data=json.loads(ack_file.read_text(encoding='utf-8')) if ack_file.exists() else {'schema_version':2,'acknowledged':{}, 'departures_acknowledged':{}}
        if args.kind == 'REVISION':
            if args.disposition == 'LEFT_SCOPE_REVIEWED':
                raise RuntimeError('LEFT_SCOPE_REVIEWED requires --kind LEFT_SCOPE')
            if not task:
                raise RuntimeError('Task is no longer active; do not acknowledge stale task')
            if task['content_sha256'] != args.hash:
                raise RuntimeError('Source changed! Refusing acknowledgement of obsolete hash')
            data.setdefault('acknowledged',{})[args.task_id]={
                'content_sha256':args.hash,'disposition':args.disposition,
                'note':args.note[:1000], 'at_utc':datetime.now(timezone.utc).isoformat()}
        else:
            if args.disposition != 'LEFT_SCOPE_REVIEWED':
                raise RuntimeError('LEFT_SCOPE requires LEFT_SCOPE_REVIEWED disposition')
            if task or not departure or departure['departure_sha256'] != args.hash:
                raise RuntimeError('Departure not pending or hash is obsolete')
            data.setdefault('departures_acknowledged',{})[args.task_id]={
                'departure_sha256':args.hash,'disposition':args.disposition,
                'note':args.note[:1000], 'at_utc':datetime.now(timezone.utc).isoformat()}
        mod.atomic_write(ack_file,mod.render_json(data))
        pending=mod.maestro_pending(manifest,data)
        mod.atomic_write(out/'maestro-pending.json',mod.render_json(pending))
        # Rebuild the live note with the same renderer as the collector.
        # The manifest stores enough metadata for the pending list, even if a task left scope.
        mod.atomic_write(out/'MAESTRO-INBOX.md',
                         mod.make_maestro_inbox(manifest.get('tasks') or {}, pending))
        print(mod.render_json({'ack_task_id':args.task_id,'disposition':args.disposition,'pending':pending['pending_count']}),end='')
    return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError, OSError, RuntimeError, json.JSONDecodeError) as e:
        print(f'ERRO: {e}',file=sys.stderr);sys.exit(1)
