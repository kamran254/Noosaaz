"""Phase 3: function-by-function migration with Claude.

Not implemented yet. The migrator will read the analyzer's risk report, split
Delphi units into functions with tree-sitter, and ask Claude (through the
official ``anthropic`` SDK) to translate each one, pointing the model at the
Persian risks the analyzer found. See docs/roadmap.md.
"""
