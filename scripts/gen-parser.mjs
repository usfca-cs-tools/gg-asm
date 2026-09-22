// Generate src/ggasm/_rv64_parser.py from src/ggasm/rv64.lark.
//
// Runs Lark's standalone parser generator inside Pyodide, so the build only
// needs Node. The generated module uses only the Python standard library, so
// ggasm runs under Pyodide in the browser with nothing to install.

import { loadPyodide } from "pyodide";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const LARK_VERSION = "1.3.1"; // keep in step with pyproject.toml

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const grammarPath = join(root, "src/ggasm/rv64.lark");
const outputPath = join(root, "src/ggasm/_rv64_parser.py");

const pyodide = await loadPyodide();
await pyodide.loadPackage("micropip", { messageCallback: () => {} });
pyodide.globals.set("grammar", readFileSync(grammarPath, "utf8"));
const parser = await pyodide.runPythonAsync(`
import micropip
await micropip.install("lark==${LARK_VERSION}")
import io
from lark import Lark
from lark.tools.standalone import gen_standalone
out = io.StringIO()
gen_standalone(Lark(grammar, parser="lalr", start="program"), out=out)
out.getvalue()
`);
writeFileSync(outputPath, parser);
console.log(`wrote ${outputPath} (lark ${LARK_VERSION})`);
