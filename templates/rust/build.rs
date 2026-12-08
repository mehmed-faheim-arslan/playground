//! Turns ./constraints into Rust constants: writes `constraints.rs` to OUT_DIR,
//! which `src/main.rs` includes as `mod constraints`. Same file format as the
//! playground's other languages: `KEY = integer` lines, `#` comments.

use std::{env, fs, path::Path};

fn main() {
    println!("cargo::rerun-if-changed=constraints");
    let text = fs::read_to_string("constraints").expect("constraints file is missing (copy the playground's templates/constraints)");

    let (mut max_memory, mut max_buffer, mut no_malloc) = (None, None, None);
    for raw in text.lines() {
        let line = raw.split('#').next().unwrap().trim();
        if line.is_empty() {
            continue;
        }
        let (key, value) = line.split_once('=').unwrap_or_else(|| panic!("constraints: expected KEY = number, got: {raw}"));
        let value: u64 = value.trim().parse().unwrap_or_else(|_| panic!("constraints: expected KEY = number, got: {raw}"));
        match key.trim() {
            "MAX_MEMORY" => max_memory = Some(value),
            "MAX_BUFFER" => max_buffer = Some(value),
            "NO_MALLOC" if value <= 1 => no_malloc = Some(value == 1),
            "NO_MALLOC" => panic!("constraints: NO_MALLOC must be 0 or 1"),
            other => panic!("constraints: unknown key {other} (expected MAX_MEMORY, MAX_BUFFER, NO_MALLOC)"),
        }
    }

    let code = format!(
        "pub const MAX_MEMORY: usize = {};\npub const MAX_BUFFER: usize = {};\npub const NO_MALLOC: bool = {};\n",
        max_memory.expect("constraints: MAX_MEMORY is not set"),
        max_buffer.expect("constraints: MAX_BUFFER is not set"),
        no_malloc.expect("constraints: NO_MALLOC is not set"),
    );
    fs::write(Path::new(&env::var("OUT_DIR").unwrap()).join("constraints.rs"), code).unwrap();
}
