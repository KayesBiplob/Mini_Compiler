# Mini Compiler

A small educational compiler for a C-like language written in Python.

This project demonstrates a complete compiler pipeline with a graphical editor and command-line interface, covering:
- Lexical analysis
- Syntax parsing into an AST
- Semantic analysis with symbol table checks
- Intermediate code generation (three-address code)
- Constant folding optimization
- Simple assembly generation

## Features

- `lexer.py`: Tokenizes source code into lexical tokens
- `parser_.py`: Parses tokens into an abstract syntax tree (AST)
- `semantic.py`: Performs semantic analysis and symbol table validation
- `codegen.py`: Generates intermediate code, optimizes it, and produces assembly-like output
- `compiler.py`: CLI compiler driver for file input or built-in demo
- `main.py`: Tkinter-based GUI editor with syntax highlighting, line numbers, and error reporting
- `demo.py`: Example MiniLang programs for testing and experimentation

## Language Supported

The MiniLang language is a C-like subset supporting:
- `int`, `float`, `void`, `string`
- variable declarations
- arithmetic expressions
- `if` / `else`
- `while` and `for` loops
- function definitions and calls
- `return`
- `print`

## Getting Started

### Requirements

- Python 3.x
- Standard library only
- Uses `tkinter` for the GUI

### Run the CLI Compiler

```bash
python compiler.py <source_file>
```

To run the built-in example program:

```bash
python compiler.py --example
```

### Run the GUI Editor

```bash
python main.py
```

The GUI includes:
- code editor with line numbers
- simple syntax highlighting
- error badge and diagnostics
- tabs for console and errors

## Example

A valid MiniLang program looks like:

```c
int main() {
    int x;
    x = 10;
    if (x > 5) {
        print(x);
    }
    return x;
}
```

## Project Structure

- `main.py` - GUI application for writing and compiling MiniLang code
- `compiler.py` - command-line compiler entry point
- `lexer.py` - tokenizer for MiniLang source code
- `parser_.py` - parser that builds the AST
- `semantic.py` - semantic analyzer and symbol table logic
- `codegen.py` - intermediate code generation, optimization, and assembly output
- `demo.py` - sample MiniLang programs and test cases
- `utils.py` - helper utilities for printing and formatting

## Notes

This compiler is designed primarily for learning and experimentation rather than production use. It is a compact example of a multi-stage compilation pipeline.
