"""Run from the project root. All producers read the same UTF-8 bytes."""
import csv
import importlib.metadata
import json
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

root = Path("benchmark")
out = root / "results"
out.mkdir(exist_ok=True)
tools = {
    "brepair": ["./brepair", "--jsonl"],
    "Rust": ["benchmark/target/release/repairbench"],
    "JavaScript": ["node", "benchmark/node.mjs"],
    "Python": [sys.executable, "benchmark/python.py"],
}
cases = [
    ("compact numeric ID", "{id:0,name:'Mia',active:True,items:[0,2,3,],}", {"id":0,"name":"Mia","active":True,"items":[0,2,3]}),
    ("valid", '{"flag":false,"n":-2.5e3}', {"flag":False,"n":-2500.0}),
    ("bare key", '{first_name:"Mia"}', {"first_name":"Mia"}),
    ("single quotes", "{'city':'Bihać'}", {"city":"Bihać"}),
    ("trailing commas", '{"a":[1,2,],}', {"a":[1,2]}),
    ("python", '[True,False,None]', [True,False,None]),
    ("truncated array", '{"rows":[1,2', {"rows":[1,2]}),
    ("truncated string", '{"city":"Sarajevo', {"city":"Sarajevo"}),
    ("markdown", '```json {"ok":true}```', {"ok":True}),
    ("inline comment", '{"a":/* 42 */2}', {"a":2}),
    ("end comment", '[1,2] // values', [1,2]),
    ("missing commas", '[1 2 3]', [1,2,3]),
    ("missing separator", '{"a":1 "b":2}', {"a":1,"b":2}),
    ("apostrophe", "{name:'O'Neil'}", {"name":"O'Neil"}),
    ("double in single", '''{s:'say "hi"'}''', {"s":'say "hi"'}),
    ("url", "{url:'https://example.org/a?x=1'}", {"url":"https://example.org/a?x=1"}),
    ("literal punctuation", '''{s:'True,} None // end'}''', {"s":"True,} None // end"}),
    ("unicode", "{语言:'中文 🌙'}", {"语言":"中文 🌙"}),
    ("empty structures", '[{},[],]', [{},[]]),
    ("quoted boolean", "{active:'False'}", {"active":"False"}),
    ("nested", "{a:[{x:1},{x:2,}],}", {"a":[{"x":1},{"x":2}]}),
    ("unquoted string", '{city:London}', {"city":"London"}),
    ("missing colon", '{"a" 42}', {"a":42}),
    ("curly quotes", '{“x”:“ok”}', {"x":"ok"}),
    ("mismatched closer", '{"a":[1,2}', {"a":[1,2]}),
    ("prose", 'Here is the result: {"a":1}', {"a":1}),
    ("leading zero", '[007]', [7]),
    ("missing first quote", '{name":"Alex"}', {"name":"Alex"}),
    ("extra bracket", '[1,2]]', [1,2]),
]

def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False)

def compare(raw, expected):
    try:
        obj = json.loads(raw)
        return "match" if canonical(obj) == canonical(expected) else "different"
    except ValueError:
        return "invalid"

def version(*args):
    return subprocess.check_output(args, text=True).strip()

info = dict(cpu=version("sysctl","-n","machdep.cpu.brand_string"), platform=platform.platform(),
            blood=version("blood","--version"), python=platform.python_version(),
            node=version("node","--version"), rust=version("rustc","--version"),
            json_repair=importlib.metadata.version("json-repair"),
            js=json.loads((root/"package.json").read_text())["dependencies"]["jsonrepair"],
            rust_jsonrepair="0.1.0")
(out/"versions.json").write_text(json.dumps(info,indent=2)+"\n")
with (out/"accuracy.csv").open("w",newline="") as f:
    writer=csv.writer(f,lineterminator="\n")
    writer.writerow(["case","input","expected","producer","status","output"])
    for label,raw,expected in cases:
        for key,cmd in tools.items():
            p=subprocess.run(cmd,input=(raw+"\n").encode(),capture_output=True,timeout=10)
            result=p.stdout.decode().strip()
            status="rejected" if p.returncode or result in ("","ERROR") else compare(result,expected)
            writer.writerow([label,raw,canonical(expected),key,status,result])

N=50000
rng=random.Random(42)
with (out/"runs.csv").open("w",newline="") as f, tempfile.TemporaryDirectory() as tmp:
    writer=csv.writer(f,lineterminator="\n")
    writer.writerow(["workload","round","position","producer","records","input_bytes","seconds"])
    for workload in ("broken","valid"):
        path=Path(tmp)/"input.jsonl"
        def expected(i):
            return dict(id=i,name="Mia",active=True,items=[i%17,2,3])
        with path.open("w") as dest:
            for i in range(N):
                if workload=="broken":
                    print(f"{{id: {i}, name: 'Mia', active: True, items: [{i%17},2,3,],}}",file=dest)
                else:
                    print(json.dumps(expected(i),separators=(",",":")),file=dest)
        for key,cmd in tools.items():
            with path.open("rb") as src:
                lines=subprocess.check_output(cmd,stdin=src).splitlines()
            assert len(lines)==N,(key,len(lines))
            for i,record in enumerate(lines):
                assert compare(record,expected(i))=="match",(key,i,record)
        samples={k:[] for k in tools}
        for r in range(1,6):
            order=list(tools)
            rng.shuffle(order)
            for pos,k in enumerate(order,1):
                with path.open("rb") as src:
                    start=time.perf_counter_ns()
                    subprocess.run(tools[k],stdin=src,stdout=subprocess.DEVNULL,check=True)
                    elapsed=(time.perf_counter_ns()-start)/1e9
                samples[k].append(elapsed)
                writer.writerow([workload,r,pos,k,N,path.stat().st_size,elapsed])
                f.flush()
        for k,v in samples.items():
            print(workload,k,statistics.median(v),flush=True)
