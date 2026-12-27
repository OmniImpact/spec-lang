#! Package base:compiler:ast
#! Structural concurrency/immutability qualifier for an AST [Type] node.

Enum is TypeKind {
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	NORMAL,
	READ_ONLY,
	QUEUE,
	ATOMIC,
	LOCKED,
	SELF
}
