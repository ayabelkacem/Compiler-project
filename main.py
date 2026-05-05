from __future__ import annotations

import sys

from bootstrap import bootstrap_local_parser_module


bootstrap_local_parser_module()

from lexer import LexError, tokenize
from parser import ParseError, format_ast, parse
from semantic import SemanticError, check_semantics


def compile_source(code: str, *, debug: bool = True) -> None:
	"""Run the full pipeline: Lexer -> Parser -> Semantic checker."""
	tokens = tokenize(code)
	program = parse(tokens)
	check_semantics(program)

	if debug:
		print("TOKENS:")
		# Show without the EOF sentinel
		print([t for t in tokens if t.type != "EOF"])
		print("\nAST:")
		print(format_ast(program))
		print("\nSEMANTIC: OK")


def main(argv: list[str]) -> int:
	if len(argv) > 2:
		print("Usage: python main.py [path/to/source.txt]", file=sys.stderr)
		return 2

	if len(argv) == 2:
		path = argv[1]
		with open(path, "r", encoding="utf-8") as f:
			code = f.read()
	else:
		# Default demo program
		code = """\
int x;
x = 5 + 2;
if x > 3 then {\
  string s;
  s = "hello" + " world";
} else {\
  x = x + 1;
}
"""

	try:
		compile_source(code, debug=True)
		return 0
	except (LexError, ParseError, SemanticError) as e:
		print(f"ERROR: {e}", file=sys.stderr)
		return 1


if __name__ == "__main__":
	raise SystemExit(main(sys.argv))

