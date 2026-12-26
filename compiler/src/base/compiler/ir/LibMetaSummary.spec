#! Package base:compiler:ir
#! Preloaded `.meta` header summary and raw manifest bytes shared across compiler stages.

Class is LibMetaSummary{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	Int is shardCount: 0;
	String is metaRaw: '';
	[String] is specDeps: [];
	[String] is extCallees: [];
	[String] is unwindCallees: [];
	[String] is unwindSummaries: [];
}
