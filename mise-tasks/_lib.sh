# Shared helpers for the playground tasks in this directory.
# Sourced, not run: it has no executable bit, so mise does not list it as a task.
#
# A project is a directory src/<lang>/<name>/ holding the language's sources and
# a `constraints` file. Names are unique across languages, so a name alone finds
# its project.

set -euo pipefail

ROOT=${MISE_PROJECT_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}
cd "$ROOT"

LANGS=(c cpp zig rust)

# C and C++ flags. Development builds (run, test, debug) are debug builds: no
# optimisation, full debug info (-g3 keeps macros such as MAX_MEMORY visible in
# gdb), frame pointers for complete stack traces, and ASan + UBSan. Warnings
# follow the guides: C uses the C guide's set (c-standards.md), C++ the C++
# book's. `limit` builds optimised and without sanitizers, because
# AddressSanitizer reserves terabytes of address space and cannot start under a
# virtual-memory cap; it keeps -g so a crash there is still debuggable.
C_WARNINGS=(-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion -Wstrict-prototypes
  -Wmissing-prototypes -Wformat=2 -Wcast-align -Wnull-dereference -Wdouble-promotion -Wvla)
CPP_WARNINGS=(-Wall -Wextra -Wpedantic -Wconversion)
DEBUG_FLAGS=(-O0 -g3 -fno-omit-frame-pointer -fsanitize=address,undefined)
C_DEV_FLAGS=(-std=c17 "${C_WARNINGS[@]}" "${DEBUG_FLAGS[@]}")
C_LIMIT_FLAGS=(-std=c17 "${C_WARNINGS[@]}" -O2 -g)
CPP_DEV_FLAGS=(-std=c++23 "${CPP_WARNINGS[@]}" "${DEBUG_FLAGS[@]}")
CPP_LIMIT_FLAGS=(-std=c++23 "${CPP_WARNINGS[@]}" -O2 -g)

die() {
  echo "error: $*" >&2
  exit 1
}

is_lang() {
  local l
  for l in "${LANGS[@]}"; do [[ $1 == "$l" ]] && return 0; done
  return 1
}

# all_projects: prints "<lang> <name>" for every project, sorted by language then name.
all_projects() {
  local lang dir
  for lang in "${LANGS[@]}"; do
    for dir in src/"$lang"/*/; do
      [[ -d $dir ]] || continue
      dir=${dir%/}
      echo "$lang ${dir##*/}"
    done
  done
}

# project_lang NAME: prints the language of project NAME, or dies listing the projects.
project_lang() {
  local name=${1:-} lang
  [[ -n $name ]] || die "missing project name. Projects: $(all_projects | awk '{print $2}' | xargs)"
  for lang in "${LANGS[@]}"; do
    if [[ -d src/$lang/$name ]]; then
      echo "$lang"
      return
    fi
  done
  die "unknown project '$name'. Projects: $(all_projects | awk '{print $2}' | xargs)"
}

# read_constraints DIR: sets MAX_MEMORY, MAX_BUFFER and NO_MALLOC from DIR/constraints.
# Format (shared with build.zig and the Rust template's build.rs): one KEY = integer
# per line, `#` starts a comment, every key required, NO_MALLOC is 0 or 1.
read_constraints() {
  local file=$1/constraints line key value
  [[ -f $file ]] || die "$file is missing (copy templates/constraints)"
  MAX_MEMORY='' MAX_BUFFER='' NO_MALLOC=''
  while IFS= read -r line || [[ -n $line ]]; do
    line=${line%%#*}
    [[ $line =~ ^[[:space:]]*$ ]] && continue
    [[ $line =~ ^[[:space:]]*([A-Z_]+)[[:space:]]*=[[:space:]]*([0-9]+)[[:space:]]*$ ]] ||
      die "$file: expected KEY = number, got: $line"
    key=${BASH_REMATCH[1]} value=$((10#${BASH_REMATCH[2]}))
    case $key in
      MAX_MEMORY | MAX_BUFFER | NO_MALLOC) printf -v "$key" '%s' "$value" ;;
      *) die "$file: unknown key $key (expected MAX_MEMORY, MAX_BUFFER, NO_MALLOC)" ;;
    esac
  done <"$file"
  for key in MAX_MEMORY MAX_BUFFER NO_MALLOC; do
    [[ -n ${!key} ]] || die "$file: $key is not set"
  done
  [[ $NO_MALLOC == 0 || $NO_MALLOC == 1 ]] || die "$file: NO_MALLOC must be 0 or 1"
}

# cc_flags LANG NAME MODE: sets cc, ext and flags (compiler flags, including
# the include path and the project's constraints) for a C or C++ project.
cc_flags() {
  local lang=$1 dir=src/$1/$2 mode=$3
  if [[ $lang == c ]]; then
    cc=${CC:-gcc} ext=c
    [[ $mode == limit ]] && flags=("${C_LIMIT_FLAGS[@]}") || flags=("${C_DEV_FLAGS[@]}")
  else
    cc=${CXX:-g++} ext=cpp
    [[ $mode == limit ]] && flags=("${CPP_LIMIT_FLAGS[@]}") || flags=("${CPP_DEV_FLAGS[@]}")
  fi
  read_constraints "$dir"
  flags+=(-I"$dir" -Iinclude -DMAX_MEMORY="$MAX_MEMORY" -DMAX_BUFFER="$MAX_BUFFER" -DNO_MALLOC="$NO_MALLOC")
}

# json STRING: prints STRING as a JSON string literal.
json() {
  local v=${1//\\/\\\\}
  printf '"%s"' "${v//\"/\\\"}"
}

# write_compile_commands LANG NAME: writes the project's compile_commands.json,
# so clangd (in any editor) uses the same standard, warnings and constraint
# macros as the build. clangd finds it by walking up from each source file.
write_compile_commands() {
  local lang=$1 dir=src/$1/$2 cc ext f arg sep=""
  local -a flags
  cc_flags "$lang" "$2" dev
  shopt -s nullglob
  {
    echo "["
    for f in "$dir"/*."$ext" "$dir"/tests/*."$ext"; do
      printf '%s  {"directory": %s, "file": %s, "arguments": [%s' "$sep" "$(json "$ROOT")" "$(json "$ROOT/$f")" "$(json "$cc")"
      for arg in "${flags[@]}" -c "$f"; do printf ', %s' "$(json "$arg")"; done
      printf ']}'
      sep=$',\n'
    done
    printf '\n]\n'
  } >"$dir/compile_commands.json"
  shopt -u nullglob
}

# cc_build LANG NAME MODE: compiles a C or C++ project and prints the binary path.
# MODE is dev (the program), limit (the program, optimised, no sanitizers) or
# test (every source except main.<ext>, plus tests/*.<ext>).
cc_build() {
  local lang=$1 name=$2 mode=$3 dir=src/$1/$2 cc ext out f
  local -a flags srcs=()
  cc_flags "$lang" "$name" "$mode"
  [[ $mode == limit ]] || write_compile_commands "$lang" "$name"
  shopt -s nullglob
  for f in "$dir"/*."$ext"; do
    [[ $mode == test && $f == "$dir/main.$ext" ]] && continue
    srcs+=("$f")
  done
  case $mode in
    dev) out=bin/$name ;;
    limit) out=bin/$name.limit ;;
    test)
      srcs+=("$dir"/tests/*."$ext")
      out=bin/${name}_test
      ;;
  esac
  shopt -u nullglob
  [[ ${#srcs[@]} -gt 0 ]] || die "$dir has no .$ext files to build"
  mkdir -p bin
  "$cc" "${flags[@]}" "${srcs[@]}" -o "$out" >&2
  echo "$out"
}

# build_project NAME [MODE]: builds the program and prints its path (MODE: dev or limit).
build_project() {
  local name=$1 mode=${2:-dev} lang dir
  lang=$(project_lang "$name")
  dir=src/$lang/$name
  case $lang in
    c | cpp) cc_build "$lang" "$name" "$mode" ;;
    zig)
      zig build -Dtry="$name" >&2
      echo "zig-out/bin/$name"
      ;;
    rust)
      cargo build --quiet --manifest-path "$dir/Cargo.toml" >&2
      echo "$dir/target/debug/$name"
      ;;
  esac
}
