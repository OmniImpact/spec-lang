#! Package base:compiler:parser
#! Metadata for a single `as Function` infix method overload discovered
#! during Pass 1 (header/signature parsing) and consulted during Pass 2.

Class is InfixSignature{
	replace [String] is namespace: ['base', 'compiler', 'parser'];

	## Method name of the `as Function` overload.
	String is name: '';

	## Minimum required arguments (parameters without default values).
	Int is minArity: 0;

	## Maximum arguments (total formal parameters).
	Int is maxArity: 0;

	## Formal parameter names in declaration order (used for continuation labels like `else`).
	[String] is paramNames: [];

	## Parallel flags indicating which formal parameters have `Function` type.
	[Boolean] is paramIsFunction: [];
}
