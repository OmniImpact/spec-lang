#! Package specifide:model
#! Snapshot describing an inline before/after lint auto-fix preview.

## Holds sliced before/after source text and line/inline highlight metadata for a [LintFix].
Class is LintFixPreview{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'text', TextEdit]
	];

	String is title: '';
	String is filePath: '';
	String is beforeText: '';
	String is afterText: '';
	Int is beforeChangeStart: -1;
	Int is beforeChangeEnd: -1;
	Int is afterChangeStart: -1;
	Int is afterChangeEnd: -1;
	String is beforeLineKind: '';
	String is afterLineKind: '';
	Array of TextEdit is beforeInlineSpans: Array();
	Array of String is beforeSpanKinds: Array();
	Array of TextEdit is afterInlineSpans: Array();
	Array of String is afterSpanKinds: Array();
}
