export async function createRepair(bytes) {
  const {instance:{exports:e}} = await WebAssembly.instantiate(bytes);
  e.__wasm_call_ctors?.();
  const encode = new TextEncoder(), decode = new TextDecoder("utf-8",{fatal:true});
  return function repair(text) {
    const input = encode.encode(text), n = input.length;
    if (n === 0 || n > 1048576) throw new Error("Enter 1 byte to 1 MiB of UTF-8 text.");
    const cap = n*4 + 256;
    const a = e.blood_alloc(n,16) >>> 0;
    if (!a) throw new Error("Input allocation failed.");
    try {
      const b = e.blood_alloc(cap,16) >>> 0;
      if (!b) throw new Error("Output allocation failed.");
      try {
        new Uint8Array(e.memory.buffer,a,n).set(input);
        const len = Number(e.repair_utf8(a,n,b,cap));
        if (!len) throw new Error("Cannot repair this input. Check missing values and delimiters.");
        return decode.decode(new Uint8Array(e.memory.buffer,b,len));
      } finally { e.blood_free(b,cap); }
    } finally { e.blood_free(a,n); }
  };
}
