"""Build ZIP distributions from a clean source checkout and verified Windows assets."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile
import os


def sha(data):
    return hashlib.sha256(data).hexdigest()


def archive(target, files, version, distribution):
    manifest = {}
    with zipfile.ZipFile(target, "w") as output:
        def put(name, data):
            item = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            output.writestr(item, data)
        for name, path in sorted(files.items()):
            if path.is_symlink() or not path.is_file():
                raise ValueError("Entrada inválida: " + name)
            data = path.read_bytes()
            manifest[name] = {"bytes":len(data), "sha256":sha(data)}
            put(name, data)
        metadata = {"product":"La Fabrique", "version":version, "distribution":distribution, "files":manifest}
        put("MANIFEST.json", json.dumps(metadata, indent=2, ensure_ascii=False).encode("utf8"))
    with zipfile.ZipFile(target) as verify:
        if verify.testzip() or any(sha(verify.read(n)) != info["sha256"] for n,info in manifest.items()):
            raise ValueError("Verificação do pacote falhou")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pdf-dir", type=Path, required=True)
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    binary = root/"bin/lf.exe"
    version = subprocess.check_output([binary, "version"], text=True).strip()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?", version):
        raise ValueError("Versão inválida")
    prefixes = {"cmd","internal","scripts","installer","docs","templates","tests",
                "prompts","roles","skills","schemas","legacy-v5","reference"}
    extensions = {".go",".py",".ps1",".md",".json",".csv",".png",".dot",".tex",".txt"}
    files = {str(f.relative_to(root)).replace(os.sep, "/"):f for d in prefixes for f in (root/d).rglob("*")
             if f.is_file() and f.suffix.lower() in extensions and "__pycache__" not in f.parts}
    for name in ["go.mod","README.md","RELEASE.md","00-COMECE-AQUI.md"]:
        files[name]=root/name
    docs={n:f for n,f in files.items() if n.startswith("docs/")}
    for f in sorted((root/"docs").glob("[0-9][0-9]-*.md")):
        pdf=args.pdf_dir/(f.stem+".pdf")
        if not pdf.read_bytes().startswith(b"%PDF-"):
            raise ValueError("PDF inválido: "+f.stem)
        docs["docs/"+pdf.name]=pdf
    if len([n for n in docs if n.endswith(".pdf")]) != 6:
        raise ValueError("Esperados cinco volumes e um apêndice")
    windows={n:f for n,f in files.items() if n.split("/")[0] in {"scripts","installer","roles","skills","schemas","templates","prompts"} or n in {"README.md","RELEASE.md"}}
    windows.update(docs)
    windows["bin/lf.exe"]=binary
    out=args.output.resolve()
    if out.exists():
        raise ValueError("Diretório de distribuição já existe")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"release"
        stage.mkdir()
        digests=[]
        for label, entries in [("SOURCE",files),("WINDOWS",windows),("DOCUMENTACAO",docs)]:
            z=stage/f"LA-FABRIQUE-V6-{label}-{version}.zip"
            archive(z,entries,version,label)
            digests.append(sha(z.read_bytes())+"  "+z.name)
        (stage/"SHA256.txt").write_text("\n".join(digests)+"\n",encoding="utf8")
        stage.rename(out)


if __name__ == "__main__":
    main()
