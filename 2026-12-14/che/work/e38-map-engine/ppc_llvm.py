#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent big-endian PPC instruction decoding using the installed LLVM C API.

Reads raw image bytes only. An ISA variant and file-offset address model are
analysis assumptions, and a successful decode does not identify executable code.
"""
import argparse
import ctypes as C
import ctypes.util
from pathlib import Path


class Decoder:
    def __init__(self, library=None, cpu="generic", features=""):
        library = library or next((p for n in ("LLVM-19", "LLVM-17", "LLVM")
                                   if (p := ctypes.util.find_library(n))), None)
        if not library:
            for p in ("libLLVM.so.19.1", "libLLVM-17.so.1"):
                try:
                    C.CDLL(p)
                    library = p
                    break
                except OSError:
                    pass
        if not library:
            raise RuntimeError("LLVM shared library with PowerPC backend not available")
        self.lib = C.CDLL(library)
        self.library = library
        for name in ("TargetInfo", "Target", "TargetMC", "Disassembler"):
            getattr(self.lib, "LLVMInitializePowerPC" + name)()
        create = self.lib.LLVMCreateDisasmCPUFeatures
        create.restype = C.c_void_p
        create.argtypes = [C.c_char_p, C.c_char_p, C.c_char_p, C.c_void_p,
                           C.c_int, C.c_void_p, C.c_void_p]
        self.context = create(b"powerpc-unknown-linux-gnu", cpu.encode(), features.encode(),
                              None, 0, None, None)
        if not self.context:
            raise RuntimeError("LLVM refused PPC disassembler")
        self.decode_instruction = self.lib.LLVMDisasmInstruction
        self.decode_instruction.argtypes = [C.c_void_p, C.c_void_p, C.c_uint64,
                                            C.c_uint64, C.c_char_p, C.c_size_t]
        self.decode_instruction.restype = C.c_size_t
        self.lib.LLVMDisasmDispose.argtypes = [C.c_void_p]

    def close(self):
        if self.context:
            self.lib.LLVMDisasmDispose(self.context)
            self.context = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def decode(self, image, pc):
        if not self.context:
            raise RuntimeError("decoder already closed")
        if pc < 0 or pc % 4 or pc + 4 > len(image):
            raise ValueError("instruction outside aligned image")
        # Four bytes only: a prefixed ISA variant is not assumed.
        raw = C.create_string_buffer(image[pc:pc+4])
        out = C.create_string_buffer(256)
        count = self.decode_instruction(self.context, raw, 4, pc, out, len(out))
        return out.value.decode("ascii").strip() if count == 4 else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image", type=Path)
    p.add_argument("start", type=lambda v: int(v, 0))
    p.add_argument("end", type=lambda v: int(v, 0))
    p.add_argument("--library")
    p.add_argument("--cpu", default="generic")
    p.add_argument("--features", default="")
    a = p.parse_args()
    image = a.image.read_bytes()
    if not 0 <= a.start < a.end <= len(image) or (a.start | a.end) & 3:
        p.error("invalid aligned range")
    with Decoder(a.library, a.cpu, a.features) as d:
        print(f"# LLVM library: {d.library}; PPC big endian, cpu={a.cpu}; file offset = PC hypothesis")
        for pc in range(a.start, a.end, 4):
            raw = image[pc:pc+4]
            print(f"{pc:08x}: {raw.hex()}  {d.decode(image, pc) or '[undecoded]'}")


if __name__ == "__main__":
    main()
