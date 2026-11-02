"""Assemble parsed Statements into 32-bit RISC-V instruction words.

Assembly happens in three steps:

1. expand:  replace each pseudo-instruction (li, mv, call, ...) with the
            real instructions it stands for. Every real instruction is 4 bytes.
2. layout:  walk the instructions, assigning addresses, and record the
            address of each label.
3. encode:  check each instruction's operands, resolve label references into
            pc-relative offsets, and build the instruction word.
"""

from dataclasses import dataclass, field

from . import encoder
from .errors import AsmError
from .opcodes import OPCODES
from .parser import Imm, LabelRef, Mem, Reg, REGISTERS, parse

ZERO = Reg(0, "zero")
RA = Reg(REGISTERS["ra"], "ra")
T1 = Reg(REGISTERS["t1"], "t1")

SUPPORTED_DIRECTIVES = ("text", "global", "globl")


@dataclass(frozen=True)
class PcRel:
    """The upper (hi) or lower (lo) part of the distance from an auipc
    instruction to a label, used by call, tail and la. `auipc_delta` is the
    distance back from this instruction to its auipc."""
    label: LabelRef
    part: str
    auipc_delta: int = 0

    def __str__(self):
        return f"%pcrel_{self.part}({self.label})"


@dataclass
class Instruction:
    """A real (not pseudo) instruction, ready to be placed and encoded."""
    stmt: object
    mnemonic: str
    operands: list
    address: int = 0


@dataclass
class Program:
    words: list = field(default_factory=list)      # instruction words
    labels: dict = field(default_factory=dict)     # filename -> {label: address}
    globals: dict = field(default_factory=dict)    # .global label -> address
    listing: list = field(default_factory=list)    # (address, word, Statement)

    def resolve(self, name, filename):
        """The address of a label, as seen from code in `filename`. A file
        sees its own labels, plus labels other files declare .global."""
        if name in self.labels.get(filename, {}):
            return self.labels[filename][name]
        if name in self.globals:
            return self.globals[name]
        for other, labels in self.labels.items():
            if name in labels:
                raise AsmOperandError(f"label '{name}' is defined in {other} "
                                      "but not declared .global there")
        raise AsmOperandError(f"undefined label '{name}'")


def assemble(source, filename="<input>"):
    """Assemble one source file. Returns a Program; raises AsmError."""
    return assemble_files([(filename, source)])


def assemble_files(files):
    """Assemble several (filename, source) pairs into a single program.
    Each file's labels are private to it, except the ones it declares with
    .global, which other files can use."""
    statements = []
    errors = []
    for filename, source in files:
        try:
            statements += parse(source, filename)
        except AsmError as e:
            errors += e.diagnostics
    if errors:
        raise AsmError(errors)

    program = Program(labels={filename: {} for filename, _ in files})
    instructions, errors = _expand_and_layout(statements, program)
    failed = set()                  # report one error per source statement
    for inst in instructions:
        try:
            word = _encode(inst, program)
        except AsmOperandError as e:
            if id(inst.stmt) not in failed:
                failed.add(id(inst.stmt))
                errors.append(inst.stmt.error(str(e)))
            continue
        program.words.append(word)
        program.listing.append((inst.address, word, inst.stmt))
    if errors:
        file_order = {filename: i for i, (filename, _) in enumerate(files)}
        raise AsmError(sorted(errors, key=lambda d: (file_order[d.filename], d.line)))
    return program


class AsmOperandError(Exception):
    pass


# Step 1 and 2: expand pseudo-instructions and assign addresses

def _expand_and_layout(statements, program):
    """Expand pseudo-instructions, assign addresses, and fill in the
    program's label tables. Returns the real instructions and any errors."""
    instructions = []
    errors = []
    declared_global = []            # .global statements, checked at the end
    for stmt in statements:
        try:
            if stmt.kind == "label":
                labels = program.labels[stmt.filename]
                if stmt.name in labels:
                    raise AsmOperandError(f"label '{stmt.name}' is already defined")
                labels[stmt.name] = 4 * len(instructions)
            elif stmt.kind == "directive":
                if _check_directive(stmt) in ("global", "globl"):
                    declared_global.append(stmt)
            else:
                for mnemonic, operands in _expand(stmt):
                    instructions.append(Instruction(stmt, mnemonic, operands,
                                                    4 * len(instructions)))
        except AsmOperandError as e:
            errors.append(stmt.error(str(e)))

    for stmt in declared_global:
        name = stmt.operands[0]
        labels = program.labels[stmt.filename]
        if name not in labels:
            continue                # declared here, defined elsewhere (or nowhere)
        if name in program.globals:
            errors.append(stmt.error(f"global label '{name}' is defined in more than one file"))
        program.globals[name] = labels[name]
    return instructions, errors


def _check_directive(stmt):
    if stmt.name not in SUPPORTED_DIRECTIVES:
        supported = ", ".join("." + d for d in SUPPORTED_DIRECTIVES)
        raise AsmOperandError(f"unsupported directive '.{stmt.name}' (ggasm supports {supported})")
    if stmt.name in ("global", "globl") and len(stmt.operands) != 1:
        raise AsmOperandError(f"'.{stmt.name}' expects one label name")
    return stmt.name


def _expect(stmt, *kinds):
    """Check that a pseudo-instruction has operands of the given kinds.
    Kinds are 'reg', 'imm' and 'target' (a label or an immediate offset)."""
    ops = stmt.operands
    if len(ops) != len(kinds):
        usage = f"{stmt.name} {', '.join(kinds)}".strip()
        raise AsmOperandError(f"'{stmt.name}' expects {len(kinds)} operand(s): {usage}")
    for i, (op, kind) in enumerate(zip(ops, kinds)):
        ok = {"reg": Reg, "imm": Imm, "target": (LabelRef, Imm)}[kind]
        if not isinstance(op, ok):
            raise AsmOperandError(f"operand {i + 1} of '{stmt.name}' must be "
                                  f"{_describe_kind(kind)}, not '{op}'")
    return ops


def _describe_kind(kind):
    return {"reg": "a register", "imm": "an immediate",
            "target": "a label"}[kind]


def _imm(value):
    return Imm(value, str(value))


# Each pseudo-instruction maps to a function returning the list of real
# instructions it stands for, as (mnemonic, operands) pairs.

def _li(stmt):
    rd, imm = _expect(stmt, "reg", "imm")
    value = imm.value
    if 1 << 63 <= value < 1 << 64:          # e.g. 0xFFFFFFFFFFFFFFFF means -1
        value -= 1 << 64
    if -2048 <= value < 2048:
        return [("addi", [rd, ZERO, _imm(value)])]
    if -(1 << 31) <= value < (1 << 31):
        lo = ((value & 0xFFF) ^ 0x800) - 0x800      # sign-extended low 12 bits
        hi = ((value - lo) >> 12) & 0xFFFFF
        insts = [("lui", [rd, _imm(hi)])]
        if lo != 0:
            insts.append(("addiw", [rd, rd, _imm(lo)]))
        return insts
    raise AsmOperandError(f"'li' value {imm} does not fit in 32 bits; "
                          "ggasm only supports 32-bit signed values for li")


def _branch_zero(base, swap):
    def expand(stmt):
        rs, target = _expect(stmt, "reg", "target")
        return [(base, [ZERO, rs, target] if swap else [rs, ZERO, target])]
    return expand


def _branch_swap(base):
    def expand(stmt):
        rs, rt, target = _expect(stmt, "reg", "reg", "target")
        return [(base, [rt, rs, target])]
    return expand


def _jal(stmt):
    if len(stmt.operands) == 1:
        (target,) = _expect(stmt, "target")
        return [("jal", [RA, target])]
    return [("jal", stmt.operands)]


def _jalr(stmt):
    if len(stmt.operands) == 1 and isinstance(stmt.operands[0], Reg):
        return [("jalr", [RA, Mem(_imm(0), stmt.operands[0])])]
    return [("jalr", stmt.operands)]


def _no_operands(real):
    def expand(stmt):
        _expect(stmt)
        return [real]
    return expand


def _auipc_pair(link, base):
    def expand(stmt):
        (target,) = _expect(stmt, "target")
        return [("auipc", [base, PcRel(target, "hi")]),
                ("jalr", [link, Mem(PcRel(target, "lo", 4), base)])]
    return expand


def _la(stmt):
    rd, target = _expect(stmt, "reg", "target")
    return [("auipc", [rd, PcRel(target, "hi")]),
            ("addi", [rd, rd, PcRel(target, "lo", 4)])]


def _unary(base, make_operands):
    def expand(stmt):
        rd, rs = _expect(stmt, "reg", "reg")
        return [(base, make_operands(rd, rs))]
    return expand


PSEUDO_INSTRUCTIONS = {
    "nop":    _no_operands(("addi", [ZERO, ZERO, _imm(0)])),
    "li":     _li,
    "la":     _la,
    "mv":     _unary("addi", lambda rd, rs: [rd, rs, _imm(0)]),
    "not":    _unary("xori", lambda rd, rs: [rd, rs, _imm(-1)]),
    "neg":    _unary("sub", lambda rd, rs: [rd, ZERO, rs]),
    "negw":   _unary("subw", lambda rd, rs: [rd, ZERO, rs]),
    "sext.w": _unary("addiw", lambda rd, rs: [rd, rs, _imm(0)]),
    "zext.b": _unary("andi", lambda rd, rs: [rd, rs, _imm(255)]),
    "seqz":   _unary("sltiu", lambda rd, rs: [rd, rs, _imm(1)]),
    "snez":   _unary("sltu", lambda rd, rs: [rd, ZERO, rs]),
    "sltz":   _unary("slt", lambda rd, rs: [rd, rs, ZERO]),
    "sgtz":   _unary("slt", lambda rd, rs: [rd, ZERO, rs]),
    "beqz":   _branch_zero("beq", swap=False),
    "bnez":   _branch_zero("bne", swap=False),
    "bgez":   _branch_zero("bge", swap=False),
    "bltz":   _branch_zero("blt", swap=False),
    "blez":   _branch_zero("bge", swap=True),
    "bgtz":   _branch_zero("blt", swap=True),
    "bgt":    _branch_swap("blt"),
    "ble":    _branch_swap("bge"),
    "bgtu":   _branch_swap("bltu"),
    "bleu":   _branch_swap("bgeu"),
    "j":      lambda s: [("jal", [ZERO, _expect(s, "target")[0]])],
    "jal":    _jal,
    "jr":     lambda s: [("jalr", [ZERO, Mem(_imm(0), _expect(s, "reg")[0])])],
    "jalr":   _jalr,
    "ret":    _no_operands(("jalr", [ZERO, Mem(_imm(0), RA)])),
    "call":   _auipc_pair(RA, RA),
    "tail":   _auipc_pair(ZERO, T1),
}


# A register instruction written with an immediate in place of rs2, such as
# `sll t0, a1, 2` or `add sp, sp, -16`. Like GNU as and llvm-mc, assemble
# it as the matching immediate instruction (slli, addi, ...).
IMMEDIATE_FORMS = {
    "add": "addi", "slt": "slti", "sltu": "sltiu",
    "xor": "xori", "or": "ori", "and": "andi",
    "sll": "slli", "srl": "srli", "sra": "srai",
    "addw": "addiw", "sllw": "slliw", "srlw": "srliw", "sraw": "sraiw",
}


def _expand(stmt):
    if stmt.name in PSEUDO_INSTRUCTIONS:
        return PSEUDO_INSTRUCTIONS[stmt.name](stmt)
    if (stmt.name in IMMEDIATE_FORMS and len(stmt.operands) == 3
            and isinstance(stmt.operands[2], Imm)):
        return [(IMMEDIATE_FORMS[stmt.name], stmt.operands)]
    if stmt.name in OPCODES:
        return [(stmt.name, stmt.operands)]
    raise AsmOperandError(f"unknown instruction '{stmt.name}'")


# Step 3: check operands and encode

def _syntax(opcode):
    """The assembly operand syntax for a real instruction, derived from its
    riscv-opcodes fields. Returns (operand kinds, encoder for the fields)."""
    args = opcode.args
    is_load = opcode.match & 0x7F == 0x03
    if args == ("rd", "rs1", "rs2"):
        return ("rd", "rs1", "rs2")
    if args == ("rd", "rs1", "imm12"):
        return ("rd", "mem") if is_load or opcode.name == "jalr" else ("rd", "rs1", "imm12")
    if args in (("rd", "rs1", "shamtd"), ("rd", "rs1", "shamtw")):
        return ("rd", "rs1", args[2])
    if args == ("imm12hi", "rs1", "rs2", "imm12lo"):
        return ("rs2", "mem")
    if args == ("bimm12hi", "rs1", "rs2", "bimm12lo"):
        return ("rs1", "rs2", "branch")
    if args == ("rd", "imm20"):
        return ("rd", "imm20")
    if args == ("rd", "jimm20"):
        return ("rd", "jump")
    if args == ():
        return ()
    raise AssertionError(f"no syntax for {opcode.name} {args}")


SYNTAX_NAMES = {"rd": "rd", "rs1": "rs1", "rs2": "rs2", "imm12": "imm",
                "shamtd": "shamt", "shamtw": "shamt", "mem": "offset(rs1)",
                "branch": "label", "imm20": "imm", "jump": "label"}


def _encode(inst, program):
    opcode = OPCODES[inst.mnemonic]
    syntax = _syntax(opcode)
    ops = inst.operands
    usage = f"{inst.mnemonic} " + ", ".join(SYNTAX_NAMES[s] for s in syntax)
    if len(ops) != len(syntax):
        raise AsmOperandError(f"'{inst.mnemonic}' expects {len(syntax)} operand(s): {usage.strip()}")

    fields = {}
    for i, (op, kind) in enumerate(zip(ops, syntax)):
        where = f"operand {i + 1} of '{inst.mnemonic}'"
        if kind in ("rd", "rs1", "rs2"):
            if not isinstance(op, Reg):
                raise AsmOperandError(f"{where} must be a register, not '{op}'")
            fields[kind] = op.num
        elif kind == "mem":
            if not isinstance(op, Mem):
                raise AsmOperandError(f"{where} must be a memory operand like 8(sp), not '{op}'")
            fields["rs1"] = op.base.num
            offset = _value(op.offset, inst, program)
            _check_range(offset, -2048, 2047, where)
            fields.update(encoder.s_imm(offset) if "imm12hi" in opcode.args
                          else encoder.i_imm(offset))
        elif kind == "imm12":
            value = _value(_expect_imm(op, where), inst, program)
            _check_range(value, -2048, 2047, where)
            fields.update(encoder.i_imm(value))
        elif kind in ("shamtd", "shamtw"):
            value = _expect_imm(op, where).value
            _check_range(value, 0, 63 if kind == "shamtd" else 31, where)
            fields[kind] = value
        elif kind == "imm20":
            value = _value(_expect_imm(op, where), inst, program)
            _check_range(value, 0, 0xFFFFF, where)
            fields.update(encoder.u_imm(value))
        elif kind == "branch":
            offset = _offset(op, inst, program, where)
            _check_range(offset, -4096, 4094, where)
            fields.update(encoder.b_imm(offset))
        elif kind == "jump":
            offset = _offset(op, inst, program, where)
            _check_range(offset, -(1 << 20), (1 << 20) - 2, where)
            fields.update(encoder.j_imm(offset))
    return encoder.encode(opcode, **fields)


def _expect_imm(op, where):
    if not isinstance(op, (Imm, PcRel)):
        raise AsmOperandError(f"{where} must be an immediate, not '{op}'")
    return op


def _value(op, inst, program):
    """The value of an immediate, including the hi/lo parts of a pc-relative
    label address used by call, tail and la."""
    if isinstance(op, PcRel):
        target = program.resolve(op.label.name, inst.stmt.filename)
        offset = target - (inst.address - op.auipc_delta)
        lo = ((offset & 0xFFF) ^ 0x800) - 0x800
        return ((offset - lo) >> 12) & 0xFFFFF if op.part == "hi" else lo
    return op.value


def _offset(op, inst, program, where):
    if isinstance(op, LabelRef):
        return program.resolve(op.name, inst.stmt.filename) - inst.address
    if isinstance(op, Imm):
        if op.value % 2:
            raise AsmOperandError(f"{where}: offset {op} must be even")
        return op.value
    raise AsmOperandError(f"{where} must be a label, not '{op}'")


def _check_range(value, low, high, where):
    if not low <= value <= high:
        raise AsmOperandError(f"{where}: {value} is out of range [{low}, {high}]")
