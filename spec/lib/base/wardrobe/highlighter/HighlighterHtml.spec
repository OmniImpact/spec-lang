#! Package base:scrap
#! Syntax highlighter for HTML documents (`.html`, `.htm`, `.xhtml`), inheriting [MarkupHighlighter].

Class of MarkupHighlighter is HighlighterHtml{
	replace [String] is namespace: ['base', 'wardrobe', 'highlighter'];

	merge [[String]] is using: [
		['base', 'wardrobe', 'highlighter', MarkupHighlighter]
	];

	## Initializes a new [HighlighterHtml] instance.
	replace Function is init(){
		:langId: 'html';
		:langDisplay: 'HTML';
		:extensions: Array(['.html', '.htm', '.xhtml']);
	}
}
