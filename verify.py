"""Run from the project root after building the native CLI and playground."""
import csv
import json
import random
import subprocess
import tempfile
from pathlib import Path

def run(text, *args, code=0):
    result = subprocess.run(["./brepair", *args], input=text, capture_output=True, timeout=10)
    assert result.returncode == code, (args,result.returncode,result.stderr[:200])
    return result

pairs=[]
for item in csv.DictReader(Path("benchmark/results/accuracy.csv").open()):
    if item["producer"] != "brepair":
        continue
    success=item["status"]=="match"
    p=run(item["input"].encode(),code=0 if success else 2)
    if success:
        assert json.loads(p.stdout)==json.loads(item["expected"])
    pairs.append([item["input"],p.stdout.decode().rstrip("\n") or None])

rng=random.Random(42)
rows=[json.dumps({"key":i, "s":"🎛️ café / 漢字 "+str(rng.random()),"v":[True,None,False]},
                 ensure_ascii=False).encode() for i in range(5000)]
source=b"\n".join(rows)
for flags in [("--jsonl",),("--jsonl","--strict")]:
    assert run(source,*flags).stdout==source+b"\n"
    assert run(b'\n{bad:1}\n',*flags,code=2 if "--strict" in flags else 0)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"rows.jsonl"
        path.write_bytes(source)
        assert run(b"",*flags,str(path)).stdout==source+b"\n"
long=b'{"s":"' + b'x'*65529 + "🌍".encode() + b'"}'
assert run(long,"--jsonl").stdout==long+b"\n"
p=run(b"[1,]\n\n{a:", "--jsonl", "--report",code=2)
assert p.stdout==b"[1]\n"
reports=list(map(json.loads,p.stderr.splitlines()))
assert reports[0]["edits"]==1 and reports[1]["line"]==3 and reports[1]["error"]
assert json.loads(run(b"{x:[true","--report").stderr)["truncated"]
for raw in (b'\xff', b'['*500+b'0',b'{"x":',b'1 2',b'[1,,2]',b'null null'):
    assert not run(raw,code=2).stdout
assert run(b"[1,]","--strict",code=2).returncode==2
assert run(b"","missing-file.json",code=1).returncode==1
subprocess.run(["node","web/test.mjs"],input=json.dumps(pairs).encode(),check=True)
print("Native CLI, UTF-8, strict mode, JSONL boundaries and diagnostics passed.")
