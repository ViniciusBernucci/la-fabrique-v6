"""Exercise SQL writes in a new, socket-only MySQL container on Docker Desktop."""
import argparse
import json
import os
import re
import subprocess
import time
import uuid


def docker(*args, timeout=45, stdin=None):
    result = subprocess.run(["docker", *args], input=stdin, capture_output=True,
                            text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Docker {args[0]} falhou (código {result.returncode})")
    return result.stdout.strip()


def run(issue):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,80}", issue):
        raise ValueError("ID de Issue inválido")
    if os.name != "nt" or os.environ.get("DOCKER_HOST"):
        raise ValueError("O teste requer Docker Desktop em canal local do Windows")
    current = json.loads(docker("context", "inspect"))[0]
    pipe = current["Endpoints"]["docker"]["Host"].lower()
    if pipe not in {"npipe:////./pipe/docker_engine",
                    "npipe:////./pipe/dockerdesktoplinuxengine"}:
        raise ValueError("Canal local desconhecido")
    def local(*args, **kwargs):
        return docker("--host", pipe, *args, **kwargs)
    if local("info", "--format", "{{.OperatingSystem}}") != "Docker Desktop":
        raise ValueError("Daemon Docker Desktop local não confirmado")
    image = local("image", "inspect", "mysql:8.0", "--format", "{{.Id}}")
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image):
        raise ValueError("Imagem MySQL local indisponível")
    token = uuid.uuid4().hex
    cid = local("create", "--network", "none", "--read-only", "--user", "mysql",
                "--tmpfs", "/var/lib/mysql:rw,nosuid,nodev,mode=1777",
                "--tmpfs", "/tmp:rw,nosuid,nodev,mode=1777",
                "--label", "lafabrique.run="+token, "--label", "lafabrique.issue="+issue,
                "--entrypoint", "/bin/sh", image, "-ec",
                "mysqld --no-defaults --initialize-insecure --datadir=/var/lib/mysql && "
                "exec mysqld --no-defaults --datadir=/var/lib/mysql --skip-networking "
                "--mysqlx=OFF --socket=/tmp/lf.sock --pid-file=/tmp/lf.pid")
    def verify():
        obj = json.loads(local("inspect", cid))[0]
        host = obj["HostConfig"]
        if (obj["Id"] != cid or obj["Image"] != image or
                obj["Config"]["Labels"].get("lafabrique.run") != token or
                not host["ReadonlyRootfs"] or host["NetworkMode"] != "none" or
                host["Privileged"] or host["Binds"] or host["PortBindings"] or
                set(host["Tmpfs"]) != {"/var/lib/mysql", "/tmp"} or
                any(m["Type"] != "tmpfs" for m in obj["Mounts"])):
            raise ValueError("Identidade ou isolamento do container divergente")
    def sql(statement):
        verify()
        return local("exec", "-i", cid, "mysql", "--no-defaults", "--protocol=SOCKET",
                     "--socket=/tmp/lf.sock", "-uroot", "-N", "-B", stdin=statement)
    try:
        verify()
        local("start", cid)
        deadline = time.monotonic() + 120
        while True:
            try:
                if sql("SELECT @@skip_networking;") == "1":
                    break
            except RuntimeError:
                pass
            if time.monotonic() >= deadline:
                raise TimeoutError("MySQL isolado sem resposta")
            time.sleep(1)
        result = sql("CREATE DATABASE lf_probe; CREATE TABLE lf_probe.probe(id INT); "
                     "INSERT INTO lf_probe.probe VALUES (17); SELECT id FROM lf_probe.probe;")
        if result != "17":
            raise ValueError("Leitura após escrita divergiu")
    finally:
        verify()
        local("rm", "--force", cid)
    return {"issue": issue, "container": cid, "image": image, "network": "none",
            "data": "tmpfs", "write_read": "PASS", "cleanup": "PASS"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--issue", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.issue)))
