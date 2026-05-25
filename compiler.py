"""
MiniLang Compiler
=================
A simple multi-phase compiler for a C-like language.

Phases shown:
  1. Lexical Analysis  (Tokenizer)
  2. Syntax Analysis   (Parser -> AST)
  3. Semantic Analysis (Type checking + Symbol Table)
  4. Intermediate Code Generation (Three-Address Code)
  5. Code Optimization (Constant Folding)   <-- UNIQUE FEATURE
  6. Code Generation   (Simple Assembly)

Usage:
    python compiler.py <source_file>
    python compiler.py --example          # runs built-in demo program
"""

import sys
from lexer import Lexer
from parser_ import Parser
from semantic import SemanticAnalyzer
from codegen import IntermediateCodeGen, Optimizer, AssemblyGen
from utils import print_banner, print_phase, print_table

# ─────────────────────────────────────────────────────────────────────────────
# Built-in demo program (MiniLang source)
# ─────────────────────────────────────────────────────────────────────────────
DEMO_PROGRAM = """\
int main() {
    int x;
    int y;
    int result;
    x = 10;
    y = 20 + 5;
    result = x + y;
    if (result > 30) {
        result = result - 1;
    } else {
        result = result + 1;
    }
    int i;
    i = 0;
    while (i < 3) {
        i = i + 1;
    }
    return result;
}
"""


def compile_source(source: str, verbose: bool = True) -> None:
    print_banner("MiniLang Compiler  v1.0")

    # ── Phase 1: Lexical Analysis ─────────────────────────────────────────────
    print_phase(1, "Lexical Analysis")
    lexer = Lexer(source)
    try:
        tokens = lexer.tokenize()
    except SyntaxError as e:
        print(f"  [LEXER ERROR] {e}")
        return

    if verbose:
        headers = ["#", "Type", "Value", "Line"]
        rows = [(str(i+1), t.type, repr(t.value), str(t.line))
                for i, t in enumerate(tokens) if t.type != "EOF"]
        print_table(headers, rows)

    # ── Phase 2: Syntax Analysis ──────────────────────────────────────────────
    print_phase(2, "Syntax Analysis  (AST)")
    parser = Parser(tokens)
    try:
        ast = parser.parse()
    except SyntaxError as e:
        print(f"  [PARSER ERROR] {e}")
        return

    if verbose:
        print(ast.pretty())

    # ── Phase 3: Semantic Analysis ────────────────────────────────────────────
    print_phase(3, "Semantic Analysis  +  Symbol Table")
    sem = SemanticAnalyzer()
    try:
        sem.analyze(ast)
    except Exception as e:
        print(f"  [SEMANTIC ERROR] {e}")
        return

    if verbose:
        headers = ["Name", "Type", "Scope", "Initialized"]
        rows = [(name, info["type"], info["scope"], str(info["initialized"]))
                for name, info in sem.symbol_table.items()]
        print_table(headers, rows)
        print("  ✔  No semantic errors found.")

    # ── Phase 4: Intermediate Code Generation ────────────────────────────────
    print_phase(4, "Intermediate Code  (Three-Address Code)")
    irgen = IntermediateCodeGen()
    ir = irgen.generate(ast)

    if verbose:
        for i, instr in enumerate(ir):
            print(f"  {i:3d}:  {instr}")

    # ── Phase 5: Optimization (Constant Folding)  ★ UNIQUE FEATURE ★ ─────────
    print_phase(5, "★  Optimization  —  Constant Folding  ★")
    optimizer = Optimizer()
    opt_ir = optimizer.optimize(ir)

    if verbose:
        removed = len(ir) - len(opt_ir)
        print(f"  Instructions before: {len(ir)}   after: {len(opt_ir)}   "
              f"(folded/removed {removed})")
        print()
        for i, instr in enumerate(opt_ir):
            print(f"  {i:3d}:  {instr}")

    # ── Phase 6: Code Generation (Assembly) ──────────────────────────────────
    print_phase(6, "Code Generation  (Simple Assembly)")
    asm_gen = AssemblyGen()
    asm = asm_gen.generate(opt_ir)

    if verbose:
        for line in asm:
            print(f"  {line}")

    print("\n" + "═" * 60)
    print("  Compilation finished successfully.")
    print("═" * 60 + "\n")


def main():
    if len(sys.argv) == 1 or (len(sys.argv) == 2 and sys.argv[1] == "--example"):
        print("  [INFO] Running built-in demo program.\n")
        compile_source(DEMO_PROGRAM)
    else:
        filename = sys.argv[1]
        try:
            with open(filename) as f:
                source = f.read()
        except FileNotFoundError:
            print(f"  [ERROR] File not found: {filename}")
            sys.exit(1)
        compile_source(source)


if __name__ == "__main__":
    main()
