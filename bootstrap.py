"""Bootstrap helper to avoid stdlib 'parser' module name conflict.

Python 3.8 includes a built-in module named 'parser'. That built-in module
shadows any local file named 'parser.py'.

This project intentionally uses 'parser.py' (per assignment structure), so we
force-load the local file and register it as sys.modules['parser'].

Call bootstrap_local_parser_module() before importing from `parser`.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from types import ModuleType


def bootstrap_local_parser_module() -> ModuleType:
	if getattr(sys.modules.get("parser"), "__file__", None) == os.path.join(
		os.path.dirname(__file__), "parser.py"
	):
		return sys.modules["parser"]  # already bootstrapped

	project_root = os.path.dirname(__file__)
	parser_path = os.path.join(project_root, "parser.py")

	spec = importlib.util.spec_from_file_location("parser", parser_path)
	if spec is None or spec.loader is None:
		raise ImportError(f"Failed to create import spec for {parser_path}")

	module = importlib.util.module_from_spec(spec)
	sys.modules["parser"] = module  # ensure subsequent imports see our module
	spec.loader.exec_module(module)
	return module
