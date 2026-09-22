"""Build 32-bit instruction words from an Opcode and its operand values."""

from .opcodes import ARG_LUT


def bit(value, n):
    return (value >> n) & 1


def bits(value, msb, lsb):
    return (value >> lsb) & ((1 << (msb - lsb + 1)) - 1)


def encode(opcode, **fields):
    """Place each operand field into the instruction word at the bit
    positions given by ARG_LUT. Field values must already be unsigned and
    fit in their field."""
    word = opcode.match
    for arg in opcode.args:
        msb, lsb = ARG_LUT[arg]
        value = fields[arg]
        assert 0 <= value < (1 << (msb - lsb + 1)), f"{arg}={value} does not fit"
        word |= value << lsb
    return word


# Immediates for I, S, B, U and J type instructions. The S, B and J formats
# split the immediate into pieces so that the register fields stay in the
# same place in every format. These functions compute each piece.

def i_imm(imm):
    """I-type: imm[11:0] -> imm12"""
    return {"imm12": bits(imm, 11, 0)}


def s_imm(imm):
    """S-type: imm[11:5] -> imm12hi, imm[4:0] -> imm12lo"""
    return {"imm12hi": bits(imm, 11, 5), "imm12lo": bits(imm, 4, 0)}


def b_imm(offset):
    """B-type: offset[12|10:5] -> bimm12hi, offset[4:1|11] -> bimm12lo"""
    return {
        "bimm12hi": (bit(offset, 12) << 6) | bits(offset, 10, 5),
        "bimm12lo": (bits(offset, 4, 1) << 1) | bit(offset, 11),
    }


def u_imm(imm):
    """U-type: the 20-bit immediate goes in the upper 20 bits"""
    return {"imm20": bits(imm, 19, 0)}


def j_imm(offset):
    """J-type: offset[20|10:1|11|19:12] -> jimm20"""
    return {
        "jimm20": (bit(offset, 20) << 19)
        | (bits(offset, 10, 1) << 9)
        | (bit(offset, 11) << 8)
        | bits(offset, 19, 12)
    }
