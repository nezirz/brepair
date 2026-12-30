import fs from "node:fs";
import assert from "node:assert/strict";
import {createRepair} from "./engine.mjs";
const wasm=fs.readFileSync("brepair.wasm");
assert.ok(fs.readFileSync("playground.html","utf8").includes(wasm.toString("base64")));
const repair=await createRepair(wasm);
const cases=JSON.parse(fs.readFileSync(0,"utf8"));
for(const [input,expected] of cases){
  if(expected===null) assert.throws(()=>repair(input));
  else assert.equal(repair(input),expected);
}
for(let i=0;i<10000;i++) assert.equal(repair("{x:True}"),'{"x":true}');
console.log("WebAssembly parity and 10,000 repeated calls passed.");
