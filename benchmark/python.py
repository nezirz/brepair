import sys
from json_repair import repair_json

for line in sys.stdin:
    print(repair_json(line.rstrip("\n"), ensure_ascii=False, separators=(",", ":")))
