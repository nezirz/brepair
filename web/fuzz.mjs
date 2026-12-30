import {createRepair} from "./engine.mjs";
import fs from 'node:fs';
const r=await createRepair(fs.readFileSync('brepair.wasm'))
let seed=1;
function rand(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n}
let alphabet=Array.from('truefalseN😀"\\\n,{}[]\'#:[]_0\t,é/* +-12345');
for(let i=0;i<50000;i++){
 let s=Array.from({length:rand(75)+1},()=>alphabet[rand(alphabet.length)]).join('')
 let v;
 try{v=r(s)}catch(e){if(e.message.startsWith('Cannot repair'))continue;throw e}
 try{JSON.parse(v)}catch{throw Error(JSON.stringify([s,v]))}
}
console.log('50,000 cases passed')
