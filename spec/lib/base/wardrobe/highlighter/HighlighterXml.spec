#! Package base:scrap
#! Syntax highlighter for generic XML documents (`.xml`, `.svg`, `.xsd`, `.xsl`, `.plist`, `.csproj`, `.props`), inheriting [MarkupHighlighter].

Class of MarkupHighlighter is HighlighterXml{
	replace [String] is namespace: ['base', 'wardrobe', 'highlighter'];

	merge [[String]] is using: [
		['base', 'wardrobe', 'highlighter', MarkupHighlighter]
	];

	## Initializes a new [HighlighterXml] instance.
	replace Function is init(){
		:langId: 'xml';
		:langDisplay: 'XML';
		:extensions: Array(['.xml', '.svg', '.xsd', '.xsl', '.plist', '.csproj', '.props']);
	}
}
