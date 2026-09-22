// Check that ggasm runs under Pyodide using only the generated parser:
// load src/ggasm into Pyodide's file system (without installing lark) and
// assemble each tests/programs/*.s, comparing with the expected .hex words.

import { loadPyodide } from "pyodide";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const pkgDir = join(root, "src/ggasm");
const programsDir = join(root, "tests/programs");

if (!existsSync(join(pkgDir, "_rv64_parser.py"))) {
  console.error("src/ggasm/_rv64_parser.py is missing: run `npm run gen:parser` first");
  process.exit(1);
}

const pyodide = await loadPyodide();
pyodide.FS.mkdirTree("/home/pyodide/ggasm");
for (const name of readdirSync(pkgDir).filter((n) => n.endsWith(".py"))) {
  pyodide.FS.writeFile(`/home/pyodide/ggasm/${name}`, readFileSync(join(pkgDir, name), "utf8"));
}

const programs = readdirSync(programsDir).filter((n) => n.endsWith(".s"));
pyodide.globals.set("programs", programs.map((n) => [
  n,
  readFileSync(join(programsDir, n), "utf8"),
  readFileSync(join(programsDir, n.replace(/\.s$/, ".hex")), "utf8"),
]));
const failures = pyodide.runPython(`
import importlib.util, sys
sys.path.insert(0, "/home/pyodide")
assert importlib.util.find_spec("lark") is None, "lark should not be installed"
import ggasm, ggasm.parser
assert ggasm.parser._standalone is not None, "generated parser was not used"
failures = 0
for name, source, expected in programs.to_py():
    words = ggasm.assemble(source, name).words
    ok = words == [int(w, 16) for w in expected.split()]
    failures += not ok
    print(("ok  " if ok else "FAIL"), name, len(words), "words")
failures
`);
console.log(`Pyodide ${pyodide.version}: ${programs.length - failures} of ${programs.length} programs match`);
process.exit(failures ? 1 : 0);
