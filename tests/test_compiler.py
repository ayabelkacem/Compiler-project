import os
import sys
import unittest


# Ensure local project modules are importable when running via unittest discovery.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
	sys.path.insert(0, PROJECT_ROOT)


from lexer import LexError, tokenize
from bootstrap import bootstrap_local_parser_module


bootstrap_local_parser_module()


from parser import ParseError, parse, Assign, Binary, Number, Program, VarDecl
from semantic import SemanticError, check_semantics


class CompilerPipelineTests(unittest.TestCase):
	def test_lexer_handout_example_add(self) -> None:
		code = "x = 5 + 2;"
		tokens = [t for t in tokenize(code) if t.type != "EOF"]
		self.assertEqual(
			[t.__repr__() for t in tokens],
			["ID('x')", "'='", "NUM(5)", "'+'", "NUM(2)", "';'"],
		)

	def test_lexer_handout_example_parens_mul(self) -> None:
		code = "z = x * (y - 3);"
		tokens = [t for t in tokenize(code) if t.type != "EOF"]
		self.assertEqual(
			[t.__repr__() for t in tokens],
			[
				"ID('z')",
				"'='",
				"ID('x')",
				"'*'",
				"'('",
				"ID('y')",
				"'-'",
				"NUM(3)",
				"')'",
				"';'",
			],
		)

	def test_lexer_handout_example_if_equals(self) -> None:
		code = """\
if a = b then
a = a + 1;
else
b = b - 1;
"""
		tokens = [t for t in tokenize(code) if t.type != "EOF"]
		self.assertEqual(
			[t.__repr__() for t in tokens],
			[
				"KW('if')",
				"ID('a')",
				"'='",
				"ID('b')",
				"KW('then')",
				"ID('a')",
				"'='",
				"ID('a')",
				"'+'",
				"NUM(1)",
				"';'",
				"KW('else')",
				"ID('b')",
				"'='",
				"ID('b')",
				"'-'",
				"NUM(1)",
				"';'",
			],
		)

	def test_lexer_basic_tokens(self) -> None:
		code = "x = 5 + 2;"
		tokens = tokenize(code)
		# Strip EOF
		types = [t.type for t in tokens if t.type != "EOF"]
		values = [t.value for t in tokens if t.type != "EOF"]
		self.assertEqual(types, ["ID", "=", "NUM", "+", "NUM", ";"])
		self.assertEqual(values, ["x", "=", "5", "+", "2", ";"])

	def test_parser_assign_ast_shape(self) -> None:
		program = parse(tokenize("x = 5 + 2;"))
		self.assertIsInstance(program, Program)
		self.assertEqual(len(program.statements), 1)
		stmt = program.statements[0]
		self.assertIsInstance(stmt, Assign)
		self.assertEqual(stmt.name, "x")
		self.assertIsInstance(stmt.value, Binary)
		self.assertEqual(stmt.value.op, "+")
		self.assertIsInstance(stmt.value.left, Number)
		self.assertEqual(stmt.value.left.value, 5)
		self.assertIsInstance(stmt.value.right, Number)
		self.assertEqual(stmt.value.right.value, 2)

	def test_semantic_requires_declaration(self) -> None:
		code = "x = 5;"
		program = parse(tokenize(code))
		with self.assertRaises(SemanticError):
			check_semantics(program)

	def test_semantic_type_mismatch(self) -> None:
		code = """\
int x;
x = "hello";
"""
		program = parse(tokenize(code))
		with self.assertRaises(SemanticError):
			check_semantics(program)

	def test_semantic_valid_program(self) -> None:
		code = """\
int x;
x = 5 + 2;
"""
		program = parse(tokenize(code))
		check_semantics(program)  # no exception

	def test_semantic_if_condition_must_be_bool(self) -> None:
		code = """\
int x;
x = 1;
if x then { x = 2; }
"""
		program = parse(tokenize(code))
		with self.assertRaises(SemanticError):
			check_semantics(program)

	def test_semantic_while_valid(self) -> None:
		code = """\
int x;
x = 3;
while x > 0 do { x = x - 1; }
"""
		program = parse(tokenize(code))
		check_semantics(program)

	def test_semantic_while_condition_must_be_bool(self) -> None:
		code = """\
int x;
x = 3;
while x do { x = x - 1; }
"""
		program = parse(tokenize(code))
		with self.assertRaises(SemanticError):
			check_semantics(program)

	def test_parser_errors(self) -> None:
		with self.assertRaises(ParseError):
			parse(tokenize("int x x = 1;"))  # missing ';' after decl

	def test_lexer_errors(self) -> None:
		with self.assertRaises(LexError):
			tokenize("@")

	def test_decl_node(self) -> None:
		program = parse(tokenize("int x;"))
		self.assertEqual(len(program.statements), 1)
		self.assertIsInstance(program.statements[0], VarDecl)
		self.assertEqual(program.statements[0].type_name, "int")
		self.assertEqual(program.statements[0].name, "x")


if __name__ == "__main__":
	unittest.main()
