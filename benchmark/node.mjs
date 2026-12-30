import {jsonrepair} from "jsonrepair";
import {createInterface} from "node:readline";
import {once} from "node:events";

let batch = "";
for await (const line of createInterface({input: process.stdin, crlfDelay: Infinity})) {
  try { batch += jsonrepair(line) + "\n"; }
  catch { batch += "ERROR\n"; }
  if (batch.length >= 65536) {
    if (!process.stdout.write(batch)) await once(process.stdout, "drain");
    batch = "";
  }
}
process.stdout.write(batch);
