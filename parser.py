"""Parser: tokens -> AST.

Implements a small recursive-descent parser for the teaching compiler pipeline.

Supported syntax (minimal but practical):

- Declarations:   ("int" | "string") ID ";"
- Assignments:    ID "=" expr ";"
- If statements:  "if" expr "then" block ("else" block)?
- Blocks:         "{" stmt* "}"

Expressions (with precedence):
- Primary: NUMBER | STRING | ID | "(" expr ")"
- Unary:   "-" unary
- Mul:     unary ("*"|"/") unary
- Add:     mul ("+"|"-") mul
- Compare: add (">"|"<"|">="|"<=") add
- Equal:   compare ("=="|"!=") compare
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from lexer import Token


class ParseError(ValueError):
	pass


@dataclass(frozen=True)
class Program:
	statements: list[Stmt]


class Stmt:
	pass


class Expr:
	pass


@dataclass(frozen=True)
class VarDecl(Stmt):
	type_name: str  # "int" | "string"
	name: str
	token: Token


@dataclass(frozen=True)
class Assign(Stmt):
	name: str
	value: Expr
	token: Token  # identifier token


@dataclass(frozen=True)
class Block(Stmt):
	statements: list[Stmt]
	token: Token  # '{'


@dataclass(frozen=True)
class IfStmt(Stmt):
	condition: Expr
	then_branch: Stmt
	else_branch: Optional[Stmt]
	token: Token  # 'if'


@dataclass(frozen=True)
class WhileStmt(Stmt):
	condition: Expr
	body: Stmt
	token: Token  # 'while'


@dataclass(frozen=True)
class Number(Expr):
	value: int
	token: Token


@dataclass(frozen=True)
class String(Expr):
	value: str
	token: Token


@dataclass(frozen=True)
class Var(Expr):
	name: str
	token: Token


@dataclass(frozen=True)
class Unary(Expr):
	op: str
	expr: Expr
	token: Token


@dataclass(frozen=True)
class Binary(Expr):
	op: str
	left: Expr
	right: Expr
	token: Token


class Parser:
	def __init__(self, tokens: Iterable[Token]):
		self.tokens = list(tokens)
		self.pos = 0

	def current(self) -> Token:
		if self.pos >= len(self.tokens):
			return self.tokens[-1]
		return self.tokens[self.pos]

	def previous(self) -> Token:
		return self.tokens[self.pos - 1]

	def at_end(self) -> bool:
		return self.current().type == "EOF"

	def advance(self) -> Token:
		if not self.at_end():
			self.pos += 1
		return self.previous()

	def match(self, *types: str) -> Optional[Token]:
		if self.current().type in types:
			return self.advance()
		return None

	def expect(self, token_type: str, message: str) -> Token:
		if self.current().type == token_type:
			return self.advance()
		tok = self.current()
		raise ParseError(f"{message} (got {tok.type!r} at line {tok.line}, col {tok.column})")

	def parse_program(self) -> Program:
		statements: list[Stmt] = []
		while not self.at_end():
			statements.append(self.parse_stmt())
		self.expect("EOF", "Expected end of input")
		return Program(statements)

	def parse_stmt(self) -> Stmt:
		if self.current().type in {"INT", "STRING"}:
			return self.parse_decl()
		if self.current().type == "IF":
			return self.parse_if()
		if self.current().type == "WHILE":
			return self.parse_while()
		if self.current().type == "{":
			return self.parse_block()
		if self.current().type == "ID":
			return self.parse_assign()
		tok = self.current()
		raise ParseError(f"Unexpected token {tok.type!r} at line {tok.line}, col {tok.column}")

	def parse_decl(self) -> VarDecl:
		type_tok = self.advance()  # INT or STRING
		name_tok = self.expect("ID", "Expected identifier after type")
		self.expect(";", "Expected ';' after declaration")
		return VarDecl(type_name=type_tok.value, name=name_tok.value, token=type_tok)

	def parse_assign(self) -> Assign:
		name_tok = self.expect("ID", "Expected identifier")
		self.expect("=", "Expected '=' in assignment")
		expr = self.parse_expr()
		self.expect(";", "Expected ';' after assignment")
		return Assign(name=name_tok.value, value=expr, token=name_tok)

	def parse_if(self) -> IfStmt:
		if_tok = self.expect("IF", "Expected 'if'")
		condition = self.parse_expr()
		self.expect("THEN", "Expected 'then' after if condition")
		then_branch = self.parse_block() if self.current().type == "{" else self.parse_stmt()
		else_branch = None
		if self.match("ELSE"):
			else_branch = self.parse_block() if self.current().type == "{" else self.parse_stmt()
		return IfStmt(
			condition=condition,
			then_branch=then_branch,
			else_branch=else_branch,
			token=if_tok,
		)

	def parse_block(self) -> Block:
		lbrace = self.expect("{", "Expected '{' to start block")
		statements: list[Stmt] = []
		while not self.at_end() and self.current().type != "}":
			statements.append(self.parse_stmt())
		self.expect("}", "Expected '}' to close block")
		return Block(statements=statements, token=lbrace)

	def parse_while(self) -> WhileStmt:
		while_tok = self.expect("WHILE", "Expected 'while'")
		condition = self.parse_expr()
		self.expect("DO", "Expected 'do' after while condition")
		body = self.parse_block() if self.current().type == "{" else self.parse_stmt()
		return WhileStmt(condition=condition, body=body, token=while_tok)

	def parse_expr(self) -> Expr:
		return self.parse_equality()

	def parse_equality(self) -> Expr:
		expr = self.parse_comparison()
		while True:
			# The project handout uses '=' for equality in conditions (e.g. if a = b then ...).
			# We still keep '==' and '!=' too.
			op = self.match("==", "!=", "=")
			if not op:
				break
			right = self.parse_comparison()
			expr = Binary(op=op.type, left=expr, right=right, token=op)
		return expr

	def parse_comparison(self) -> Expr:
		expr = self.parse_term()
		while True:
			op = self.match(">", "<", ">=", "<=")
			if not op:
				break
			right = self.parse_term()
			expr = Binary(op=op.type, left=expr, right=right, token=op)
		return expr

	def parse_term(self) -> Expr:
		expr = self.parse_factor()
		while True:
			op = self.match("+", "-")
			if not op:
				break
			right = self.parse_factor()
			expr = Binary(op=op.type, left=expr, right=right, token=op)
		return expr

	def parse_factor(self) -> Expr:
		expr = self.parse_unary()
		while True:
			op = self.match("*", "/")
			if not op:
				break
			right = self.parse_unary()
			expr = Binary(op=op.type, left=expr, right=right, token=op)
		return expr

	def parse_unary(self) -> Expr:
		op = self.match("-")
		if op:
			right = self.parse_unary()
			return Unary(op=op.type, expr=right, token=op)
		return self.parse_primary()

	def parse_primary(self) -> Expr:
		tok = self.current()
		if self.match("NUM"):
			return Number(value=int(tok.value), token=tok)
		if self.match("STR"):
			return String(value=tok.value, token=tok)
		if self.match("ID"):
			return Var(name=tok.value, token=tok)
		if self.match("("):
			expr = self.parse_expr()
			self.expect(")", "Expected ')' after expression")
			return expr
		raise ParseError(f"Expected expression at line {tok.line}, col {tok.column} (got {tok.type!r})")


def parse(tokens: Iterable[Token]) -> Program:
	return Parser(tokens).parse_program()


def format_ast(node: object) -> str:
	"""Pretty-format an AST node for printing/debugging."""
	lines: list[str] = []

	def emit(text: str, indent: int) -> None:
		lines.append("  " * indent + text)

	def walk(n: object, indent: int) -> None:
		if isinstance(n, Program):
			emit("Program", indent)
			for s in n.statements:
				walk(s, indent + 1)
			return
		if isinstance(n, VarDecl):
			emit(f"VarDecl {n.type_name} {n.name}", indent)
			return
		if isinstance(n, Assign):
			emit(f"Assign {n.name}", indent)
			walk(n.value, indent + 1)
			return
		if isinstance(n, IfStmt):
			emit("If", indent)
			emit("Condition", indent + 1)
			walk(n.condition, indent + 2)
			emit("Then", indent + 1)
			walk(n.then_branch, indent + 2)
			if n.else_branch is not None:
				emit("Else", indent + 1)
				walk(n.else_branch, indent + 2)
			return
		if isinstance(n, WhileStmt):
			emit("While", indent)
			emit("Condition", indent + 1)
			walk(n.condition, indent + 2)
			emit("Body", indent + 1)
			walk(n.body, indent + 2)
			return
		if isinstance(n, Block):
			emit("Block", indent)
			for s in n.statements:
				walk(s, indent + 1)
			return
		if isinstance(n, Number):
			emit(f"Number {n.value}", indent)
			return
		if isinstance(n, String):
			emit(f"String {n.value!r}", indent)
			return
		if isinstance(n, Var):
			emit(f"Var {n.name}", indent)
			return
		if isinstance(n, Unary):
			emit(f"Unary {n.op}", indent)
			walk(n.expr, indent + 1)
			return
		if isinstance(n, Binary):
			emit(f"Binary {n.op}", indent)
			walk(n.left, indent + 1)
			walk(n.right, indent + 1)
			return

		emit(repr(n), indent)

	walk(node, 0)
	return "\n".join(lines)

