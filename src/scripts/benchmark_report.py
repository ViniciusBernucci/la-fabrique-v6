"""Aggregate persisted run timings and attributable consumption without inferring usage."""
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import sys
import os
import tempfile


def summarize(jobs):
    grouped = defaultdict(list)
    for job in jobs:
        grouped[job["role"], job["stage"]].append(job)
    rows = []
    for (role, stage), group in sorted(grouped.items()):
        intervals = []
        for job in group:
            if job.get("finished"):
                start = datetime.fromisoformat(job["started"].replace("Z","+00:00"))
                end = datetime.fromisoformat(job["finished"].replace("Z","+00:00"))
                if end >= start:
                    intervals.append((start, end))
        durations = [(end-start).total_seconds() for start,end in intervals]
        rows.append({"role":role, "stage":stage, "attempts":len(group),
                     "finished_with_duration":len(durations),
                     "duration_sum_seconds":sum(durations) if durations else None,
                     "duration_mean_seconds":sum(durations)/len(durations) if durations else None,
                     "duration_origin":"DERIVED" if durations else "UNAVAILABLE",
                     "outcomes":{state:sum(j["state"]==state for j in group)
                                 for state in sorted({j["state"] for j in group})},
                     "tokens":None, "cost_actual":None, "cost_api_estimated":None,
                     "subscription_allocation":None,"cost_origin":"UNAVAILABLE"})
    return {"schema_version":1,"by_role_stage":rows}


if __name__ == "__main__":
    print(json.dumps(summarize(json.load(sys.stdin)),ensure_ascii=False))
