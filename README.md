
# Teaching Compiler Pipeline (Lexer → Parser → Semantic)

This project implements a small, end-to-end compiler front-end in Python:

Source code → **Lexer** → tokens → **Parser** → AST → **Semantic analyzer** → checked program

## Supported mini-language

Statements:
- Variable declarations: `int x;` / `string name;`
- Assignments: `x = 5 + 2;`
- If statements: `if x > 0 then { ... } else { ... }`
- While loops: `while x > 0 do { ... }`

Expressions:
- Numbers: `123`
- Strings: `"hello"` (supports escapes like `\n`)
- Identifiers: `x`
- Operators: `+ - * / > < >= <= == !=`
- Parentheses: `( ... )`

## Grammar (EBNF)

This is the grammar implemented by the recursive-descent parser.

```ebnf
program     ::= stmt* EOF

stmt        ::= decl
			 | assign
			 | if_stmt
			 | while_stmt
			 | block

decl        ::= type ID ";"
type        ::= "int" | "string"

assign      ::= ID "=" expr ";"

if_stmt     ::= "if" expr "then" branch ("else" branch)?
branch      ::= block | stmt

while_stmt  ::= "while" expr "do" branch

block       ::= "{" stmt* "}"

expr        ::= equality
equality    ::= comparison (("==" | "!=" | "=") comparison)*
comparison  ::= term ((">" | "<" | ">=" | "<=") term)*
term        ::= factor (("+" | "-") factor)*
factor      ::= unary (("*" | "/") unary)*
unary       ::= "-" unary | primary
primary     ::= NUM | STR | ID | "(" expr ")"
```

Note: The handout examples use `=` for equality in conditions (e.g. `if a = b then ...`).
This project supports that form, and also supports `==`/`!=`.

Type rules (semantic checks):
- Variables must be declared before use.
- `int` and `string` are supported.
- `+` supports `int+int` and `string+string`.
- `- * /` require `int` operands.
- Comparisons return `bool` and require `int` operands (except `==`/`!=` which allow same-typed operands).
- `if` condition must be `bool`.

## Run

Run the demo program:

```powershell
python main.py
```

Or run a file:

```powershell
python main.py path\to\program.txt
```

## Tests

Run unit tests:

```powershell
python -m unittest discover -s tests -p "test_*.py" -q
```

