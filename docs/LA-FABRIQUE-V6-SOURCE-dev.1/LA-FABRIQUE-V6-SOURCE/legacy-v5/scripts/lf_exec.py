#!/usr/bin/env python3
"""Run a NON-INTERACTIVE program capturing exit code, redacted stdout/stderr and telemetry.
Do not use to wrap interactive agent CLI sessions; use lf_telemetry start/finish for those.
"""
from __future__ import annotations
import argparse, subprocess, sys, time
from pathlib import Path
import lf_telemetry as t

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--task-id',default='');parser.add_argument('--agent',required=True);parser.add_argument('--stage',required=True)
    parser.add_argument('--provider',default='local-process');parser.add_argument('--timeout-seconds',type=int,default=1800)
    parser.add_argument('command',nargs=argparse.REMAINDER);a=parser.parse_args()
    cmd=list(a.command)
    if cmd and cmd[0]=='--':cmd.pop(0)
    if not cmd:parser.error('Expected command after --')
    rid=t.run_id(); t.event('START','INFO',a.agent,a.stage,a.task_id,rid,provider=a.provider)
    root=t.ROOT/'raw';root.mkdir(parents=True,exist_ok=True)
    code=1;started=time.monotonic()
    try:
        cp=subprocess.run(cmd,shell=False,capture_output=True,text=True,timeout=a.timeout_seconds,errors='replace')
        code=cp.returncode
        (root/f'{rid}.stdout.txt').write_text(t.clean(cp.stdout),encoding='utf-8')
        (root/f'{rid}.stderr.txt').write_text(t.clean(cp.stderr),encoding='utf-8')
        if code != 0:t.event('EVENT','ERROR',a.agent,a.stage,a.task_id,rid,f'Processo falhou: {cmd[0]}',exit_code=code,evidence=f'raw/{rid}.stderr.txt',confirmed_cause='Não determinada (ver stderr)',command=' '.join(cmd))
        else:t.event('EVENT','INFO',a.agent,a.stage,a.task_id,rid,f'Processo terminou com código 0: {cmd[0]}',exit_code=0)
        if cp.stdout:print(t.clean(cp.stdout[-3000:]))
        if cp.stderr:print(t.clean(cp.stderr[-3000:]),file=sys.stderr)
    except subprocess.TimeoutExpired:
        code=124;t.event('EVENT','ERROR',a.agent,a.stage,a.task_id,rid,'Timeout do processo',exit_code=124,hypothesis='Processo não terminou no prazo')
    except Exception as e:
        code=125;t.event('EVENT','ERROR',a.agent,a.stage,a.task_id,rid,f'Exceção ao executar processo: {type(e).__name__}',exit_code=125,confirmed_cause=t.clean(str(e)))
    t.event('FAIL' if code else 'FINISH','ERROR' if code else 'INFO',a.agent,a.stage,a.task_id,rid,'Execução encerrada',outcome='FAILED' if code else 'SUCCESS',exit_code=code,elapsed_monotonic_seconds=round(time.monotonic()-started,3))
    t.report();return code
if __name__=='__main__':raise SystemExit(main())
