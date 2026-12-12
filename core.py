# Created and owned by Shoukhin.
"""Verified, bounded shared-filesystem production handoff."""
import json,re,os,stat,hashlib
from pathlib import Path
MARKER=".ubd-production-dataset"
READY="ready.json"
MAX_FILE=16*1024**3
MAX_TOTAL=64*1024**3
MAX_MANIFEST=262144
BLOCK=1024*1024
RESERVED={"CON","PRN","AUX","NUL",*[f"COM{i}" for i in range(1,10)],*[f"LPT{i}" for i in range(1,10)]}
def identifier(x):
    if not isinstance(x,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}",x):raise ValueError("invalid identifier")
    return x
def filename(x):
    if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",x) or x.endswith(".") or x.casefold()==READY or x.split(".")[0].upper() in RESERVED:raise ValueError("invalid portable filename")
    return x
def run(d):
    if not isinstance(d,dict) or set(d)!={"dataset_id","job_id","files"}:raise ValueError("invalid plan")
    dataset=identifier(d["dataset_id"]);job=identifier(d["job_id"])
    if job.upper() in RESERVED:raise ValueError("reserved job name")
    files=d["files"]
    if not isinstance(files,list) or not 1<=len(files)<=256:raise ValueError("invalid file count")
    names=[filename(x) for x in files]
    if len(set(x.casefold() for x in names))!=len(names):raise ValueError("duplicate filename")
    return {"dataset_id":dataset,"job_id":job,"files":sorted(names)}
def regular(p):
    s=p.lstat()
    if not stat.S_ISREG(s.st_mode) or getattr(s,"st_file_attributes",0)&0x400:raise ValueError("nonregular or reparse file refused")
    return s
def directory(p):
    s=p.lstat()
    if not stat.S_ISDIR(s.st_mode) or getattr(s,"st_file_attributes",0)&0x400:raise ValueError("nonregular or reparse directory refused")
def bounded_read(p,limit):
    s=regular(p)
    if s.st_size>limit:raise ValueError("file limit")
    with p.open("rb") as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError("file limit")
    return b
def select(plan,primary,secondary):
    for role,root in (("primary",primary),("secondary",secondary)):
        if root is None:continue
        try:
            p=Path(root).resolve(strict=True)
            directory(p)
            value=bounded_read(p/MARKER,256).decode("utf-8").strip()
        except OSError:continue
        if value!=plan["dataset_id"]:raise ValueError("dataset marker mismatch")
        return role,p
    raise OSError("no approved share available")
def digest(p,expected):
    s=regular(p)
    if s.st_size!=expected or not 0<=expected<=MAX_FILE:raise ValueError("size mismatch")
    h=hashlib.sha256();n=0
    with p.open("rb") as f:
        while True:
            b=f.read(BLOCK)
            if not b:break
            n+=len(b)
            if n>expected:raise ValueError("size changed")
            h.update(b)
    after=regular(p)
    if n!=expected or after.st_size!=s.st_size or after.st_mtime_ns!=s.st_mtime_ns:raise ValueError("file changed")
    return h.hexdigest()
def copy_verified(src,dst,size):
    before=regular(src)
    if before.st_size!=size:raise ValueError("source changed")
    h=hashlib.sha256();n=0
    with src.open("rb") as f,dst.open("xb") as out:
        while True:
            b=f.read(BLOCK)
            if not b:break
            n+=len(b)
            if n>size:raise ValueError("source grew")
            h.update(b);out.write(b)
        out.flush();os.fsync(out.fileno())
    after=regular(src)
    if n!=size or after.st_size!=size or after.st_mtime_ns!=before.st_mtime_ns:raise ValueError("source changed")
    sha=h.hexdigest()
    if digest(dst,size)!=sha:raise ValueError("destination mismatch")
    return {"name":dst.name,"bytes":size,"sha256":sha}
def publish(d,source,primary,secondary=None):
    plan=run(d);src=Path(source).resolve(strict=True);directory(src)
    sizes={}
    for name in plan["files"]:
        size=regular(src/name).st_size
        if not 0<=size<=MAX_FILE:raise ValueError("file size limit")
        sizes[name]=size
    if sum(sizes.values())>MAX_TOTAL:raise ValueError("total size limit")
    role,root=select(plan,primary,secondary)
    job=root/plan["job_id"]
    # Once this operation is attempted, no automatic alternate-path retry.
    job.mkdir(exist_ok=False)
    entries=[copy_verified(src/name,job/name,sizes[name]) for name in plan["files"]]
    manifest={"version":1,"dataset_id":plan["dataset_id"],"job_id":plan["job_id"],"entries":entries}
    raw=json.dumps(manifest,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
    if len(raw)>MAX_MANIFEST:raise ValueError("manifest limit")
    with (job/READY).open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
    return {"complete":True,"path_role":role,"manifest":manifest}
def verify(d,primary,secondary=None):
    plan=run(d);role,root=select(plan,primary,secondary);job=root/plan["job_id"];directory(job)
    manifest=json.loads(bounded_read(job/READY,MAX_MANIFEST).decode("utf-8"))
    if not isinstance(manifest,dict) or set(manifest)!={"version","dataset_id","job_id","entries"} or type(manifest["version"]) is not int or manifest["version"]!=1 or manifest["dataset_id"]!=plan["dataset_id"] or manifest["job_id"]!=plan["job_id"]:raise ValueError("invalid manifest")
    entries=manifest["entries"]
    if not isinstance(entries,list) or len(entries)!=len(plan["files"]):raise ValueError("manifest count")
    total=0
    for name,e in zip(plan["files"],entries):
        if not isinstance(e,dict) or set(e)!={"name","bytes","sha256"} or e["name"]!=name or type(e["bytes"]) is not int or not 0<=e["bytes"]<=MAX_FILE or not isinstance(e["sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",e["sha256"]):raise ValueError("invalid manifest entry")
        total+=e["bytes"]
        if total>MAX_TOTAL or digest(job/name,e["bytes"])!=e["sha256"]:raise ValueError("integrity mismatch")
    if set(x.name for x in job.iterdir())!=set(plan["files"])|{READY}:raise ValueError("unexpected job contents")
    return {"complete":True,"path_role":role,"files":len(entries),"bytes":total}
