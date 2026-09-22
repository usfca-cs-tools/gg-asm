"""Reference instruction words from LLVM's assembler (llvm-mc), for testing.

Set LLVM_BIN to the directory holding llvm-mc and llvm-objcopy if they are
not on PATH (for example /opt/homebrew/opt/llvm/bin).
"""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

# RV64IM with no compressed instructions and no linker relaxation, so that
# local labels are resolved by the assembler instead of left as relocations.
LLVM_MC_FLAGS = ["-triple=riscv64", "-mattr=+m,-c,-relax", "-filetype=obj"]


def llvm_tool(name):
    llvm_bin = os.environ.get("LLVM_BIN")
    if llvm_bin:
        path = Path(llvm_bin) / name
        return str(path) if path.exists() else None
    return shutil.which(name)


def llvm_available():
    return llvm_tool("llvm-mc") is not None and llvm_tool("llvm-objcopy") is not None


def llvm_words(source):
    """Assemble source text with llvm-mc; return the .text section as words.

    .global/.globl lines are removed first: llvm-mc leaves jumps and calls to
    global symbols for the linker to fill in, but ggasm resolves every label
    itself, so we make all labels local to get comparable words."""
    source = re.sub(r"^\s*\.globa?l\b.*$", "", source, flags=re.M)
    with tempfile.TemporaryDirectory() as tmp:
        src, obj, text = (Path(tmp) / n for n in ("in.s", "out.o", "text.bin"))
        src.write_text(source)
        subprocess.run([llvm_tool("llvm-mc"), *LLVM_MC_FLAGS, str(src), "-o", str(obj)],
                       check=True, capture_output=True, text=True)
        subprocess.run([llvm_tool("llvm-objcopy"), "-O", "binary", "--only-section=.text",
                        str(obj), str(text)], check=True)
        data = text.read_bytes()
    return [int.from_bytes(data[i:i + 4], "little") for i in range(0, len(data), 4)]


def llvm_words_files(sources):
    """Assemble several source texts as one program, the way ggasm does:
    labels not declared .global are private to their file, so rename them
    to keep files from colliding when llvm-mc sees them as one."""
    parts = []
    for i, text in enumerate(sources):
        exported = set(re.findall(r"^\s*\.globa?l\s+(\w+)", text, flags=re.M))
        for name in set(re.findall(r"^\s*([A-Za-z_]\w*):", text, flags=re.M)) - exported:
            text = re.sub(rf"\b{name}\b", f"{name}__file{i}", text)
        parts.append(text)
    return llvm_words("\n".join(parts))
