"""Semantic analysis: AST -> checked program (or errors).

Responsibilities (Milestone 3):
- Build symbol tables (with block scoping)
- Enforce declarations-before-use
- Type check assignments and expressions
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from lexer import Token

from bootstrap import bootstrap_local_parser_module


bootstrap_local_parser_module()


from parser import (
	Assign,
	Binary,
	Block,
	Expr,
	IfStmt,
	WhileStmt,
	Number,
	Program,
	Stmt,
	String,
	Unary,
	Var,
	VarDecl,
)


class SemanticError(ValueError):
	pass


@dataclass(frozen=True)
class Symbol:
	name: str
	type_name: str  # "int" | "string"
	decl_token: Token


class SemanticChecker:
	def __init__(self) -> None:
		self.scopes: list[dict[str, Symbol]] = [dict()]

	def _error(self, message: str, token: Optional[Token]) -> SemanticError:
		if token is None:
			return SemanticError(message)
		return SemanticError(f"{message} (line {token.line}, col {token.column})")

	def push_scope(self) -> None:
		self.scopes.append({})

	def pop_scope(self) -> None:
		self.scopes.pop()

	def declare(self, name: str, type_name: str, token: Token) -> None:
		if name in self.scopes[-1]:
			raise self._error(f"Variable '{name}' already declared in this scope", token)
		self.scopes[-1][name] = Symbol(name=name, type_name=type_name, decl_token=token)

	def lookup(self, name: str, token: Token) -> Symbol:
		for scope in reversed(self.scopes):
			sym = scope.get(name)
			if sym is not None:
				return sym
		raise self._error(f"Variable '{name}' is not declared", token)

	def check_program(self, program: Program) -> None:
		for stmt in program.statements:
			self.check_stmt(stmt)

	def check_stmt(self, stmt: Stmt) -> None:
		if isinstance(stmt, VarDecl):
			if stmt.type_name not in {"int", "string"}:
				raise self._error(f"Unknown type '{stmt.type_name}'", stmt.token)
			self.declare(stmt.name, stmt.type_name, stmt.token)
			return

		if isinstance(stmt, Assign):
			sym = self.lookup(stmt.name, stmt.token)
			expr_type = self.infer_expr_type(stmt.value)
			if expr_type != sym.type_name:
				raise self._error(
					f"Type mismatch: cannot assign {expr_type} to {sym.type_name} variable '{stmt.name}'",
					stmt.token,
				)
			return

		if isinstance(stmt, Block):
			self.push_scope()
			try:
				for s in stmt.statements:
					self.check_stmt(s)
			finally:
				self.pop_scope()
			return

		if isinstance(stmt, IfStmt):
			cond_type = self.infer_expr_type(stmt.condition)
			if cond_type != "bool":
				raise self._error(
					f"If condition must be bool, got {cond_type}",
					stmt.token,
				)
			self.check_stmt(stmt.then_branch)
			if stmt.else_branch is not None:
				self.check_stmt(stmt.else_branch)
			return

		if isinstance(stmt, WhileStmt):
			cond_type = self.infer_expr_type(stmt.condition)
			if cond_type != "bool":
				raise self._error(
					f"While condition must be bool, got {cond_type}",
					stmt.token,
				)
			self.check_stmt(stmt.body)
			return

		raise self._error(f"Unsupported statement {type(stmt).__name__}", getattr(stmt, "token", None))

	def infer_expr_type(self, expr: Expr) -> str:
		if isinstance(expr, Number):
			return "int"
		if isinstance(expr, String):
			return "string"
		if isinstance(expr, Var):
			sym = self.lookup(expr.name, expr.token)
			return sym.type_name
		if isinstance(expr, Unary):
			inner = self.infer_expr_type(expr.expr)
			if expr.op == "-":
				if inner != "int":
					raise self._error("Unary '-' expects int", expr.token)
				return "int"
			raise self._error(f"Unsupported unary operator {expr.op!r}", expr.token)
		if isinstance(expr, Binary):
			left = self.infer_expr_type(expr.left)
			right = self.infer_expr_type(expr.right)
			op = expr.op

			if op in {"+"}:
				if left == right == "int":
					return "int"
				if left == right == "string":
					return "string"
				raise self._error(f"Operator '+' not supported for {left} and {right}", expr.token)

			if op in {"-", "*", "/"}:
				if left == right == "int":
					return "int"
				raise self._error(f"Operator {op!r} expects int operands", expr.token)

			if op in {">", "<", ">=", "<="}:
				if left == right == "int":
					return "bool"
				raise self._error(f"Operator {op!r} expects int operands", expr.token)

			if op in {"==", "!=", "="}:
				# Allow equality comparison for same-typed operands.
				if left == right:
					return "bool"
				raise self._error(f"Cannot compare {left} and {right} with {op!r}", expr.token)

			raise self._error(f"Unsupported binary operator {op!r}", expr.token)

		raise self._error(f"Unsupported expression {type(expr).__name__}", getattr(expr, "token", None))


def check_semantics(program: Program) -> None:
	SemanticChecker().check_program(program)

