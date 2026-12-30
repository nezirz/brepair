use std::io::{self, BufRead, Write};
use jsonrepair::{repair_json, Options};

fn main() -> io::Result<()> {
    let mut out = io::BufWriter::new(io::stdout().lock());
    let opts = Options::default();
    for line in io::stdin().lock().lines() {
        match repair_json(&line?, &opts) {
            Ok(text) => writeln!(out, "{}", text)?,
            Err(_) => writeln!(out, "ERROR")?,
        }
    }
    Ok(())
}
