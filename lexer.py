"""Lexer (scanner): source code -> tokens.

Designed to stay close to the milestone requirements (readable token list),
while also providing enough structure for the parser/semantic phases:
- Keywords: if/then/else + type keywords (int/string)
- Identifiers, numbers, strings
- Operators: + - * / = > < >= <= == !=
- Punctuation: { } ( ) ;
- Tracks line/column for helpful errors
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from typing import Iterable

TOKEN_SPEC: list[tuple[str, str]] = [
	("LINE_COMMENT", r"//[^\n]*"),
	("BLOCK_COMMENT", r"/\*.*?\*/"),
	("STRING", r'"(?:[^"\\]|\\.)*"'),
	("NUMBER", r"\d+"),
	("ID", r"[a-zA-Z_]\w*"),
	("OP", r"==|!=|<=|>=|[+\-*/=<>]"),
	("LBRACE", r"\{"),
	("RBRACE", r"\}"),
	("LPAREN", r"\("),
	("RPAREN", r"\)"),
	("SEMI", r";"),
	("SKIP", r"[ \t\r\n]+"),
]

KEYWORDS = {"if", "then", "else", "while", "do", "int", "string"}

TOKEN_REGEX = re.compile(
	"|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC),
	re.DOTALL,
)


@dataclass(frozen=True)
class Token:
	type: str
	value: str
	line: int
	column: int
	index: int

	def __repr__(self) -> str:
		if self.type == "ID":
			return f"ID({self.value!r})"
		if self.type == "NUM":
			# Represent as NUM(5) instead of NUM('5')
			try:
				as_int = int(self.value)
			except ValueError:
				as_int = self.value
			return f"NUM({as_int})"
		if self.type == "STR":
			return f"STR({self.value!r})"
		if self.type in {"IF", "THEN", "ELSE", "WHILE", "DO", "INT", "STRING"}:
			return f"KW({self.value!r})"
		if self.type == "EOF":
			return "EOF"
		# Operators/punctuation are shown as quoted strings in the handout examples.
		return repr(self.value)


class LexError(ValueError):
	pass


def tokenize(code: str) -> list[Token]:
	tokens: list[Token] = []
	position = 0
	line = 1
	column = 1

	def advance_position(text: str) -> None:
		nonlocal line, column
		for ch in text:
			if ch == "\n":
				line += 1
				column = 1
			else:
				column += 1

	while position < len(code):
		match = TOKEN_REGEX.match(code, position)
		if not match:
			raise LexError(
				f"Unexpected character {code[position]!r} at line {line}, col {column}"
			)

		kind = match.lastgroup
		raw = match.group()
		tok_line, tok_col, tok_index = line, column, position

		if kind in {"SKIP", "LINE_COMMENT", "BLOCK_COMMENT"}:
			advance_position(raw)
			position = match.end()
			continue

		if kind == "ID" and raw in KEYWORDS:
			tok_type = raw.upper()
			tok_value = raw
		elif kind == "NUMBER":
			tok_type = "NUM"
			tok_value = raw
		elif kind == "STRING":
			# Keep value as a real Python string (handles escapes).
			try:
				decoded = ast.literal_eval(raw)
			except (SyntaxError, ValueError):
				raise LexError(f"Invalid string literal at line {tok_line}, col {tok_col}")
			tok_type = "STR"
			tok_value = decoded
		elif kind == "OP":
			tok_type = raw
			tok_value = raw
		elif kind == "LBRACE":
			tok_type = "{"
			tok_value = raw
		elif kind == "RBRACE":
			tok_type = "}"
			tok_value = raw
		elif kind == "LPAREN":
			tok_type = "("
			tok_value = raw
		elif kind == "RPAREN":
			tok_type = ")"
			tok_value = raw
		elif kind == "SEMI":
			tok_type = ";"
			tok_value = raw
		else:
			tok_type = kind
			tok_value = raw

		tokens.append(Token(tok_type, tok_value, tok_line, tok_col, tok_index))

		advance_position(raw)
		position = match.end()

	# Sentinel for the parser.
	tokens.append(Token("EOF", "", line, column, position))
	return tokens


def tokenize_lines(lines: Iterable[str]) -> list[Token]:
	"""Tokenize an iterable of source lines.

	The handout mentions "reads source code line by line".
	This helper keeps that workflow while still producing one token stream.
	"""
	return tokenize("".join(lines))


def tokenize_file(path: str, encoding: str = "utf-8") -> list[Token]:
	with open(path, "r", encoding=encoding) as f:
		return tokenize_lines(f)


if __name__ == "__main__":
	sample = "x = 5 + 2;"
	print([t for t in tokenize(sample) if t.type != "EOF"])
