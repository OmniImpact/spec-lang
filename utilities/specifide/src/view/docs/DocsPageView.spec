#! Package specifide:view:docs
#! Main-area documentation viewer tab rendering indexed guides and SpecDoc pages via [MarkdownView].

## Pure declarative CIMV [SuitView] hosting Back/Forward navigation and a scrollable [MarkdownView].
Class of SuitView is DocsPageView{
	replace [String] is namespace: ['specifide', 'view', 'docs'];

	merge [[String]] is using: [
		['base', 'scrap', Bar],
		['base', 'struct', Array],
		['base', 'stitch', [Button, Label, SuitView]],
		['base', 'suit', 'layout', [Align, Column, Node]],
		['base', 'wardrobe', [MarkdownTheme, MarkdownView]],
		['specifide', 'coordinator', 'interfaces', IDocsCoordinator]
	];

	IDocsCoordinator is docsCoord;

	## Initializes [DocsPageView] with hoisted [docsCoord].
	replace Function is init(IDocsCoordinator is docsCoord){
		:docsCoord: docsCoord;
	}

	replace Function of Node is onCreate(){
		local Bar is navBar: (
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				Button(
					label: 'Back',
					compact: true,
					enabled: docsCoord:canBack(),
					onClick: docsCoord:goBack
				) as Node,
				Button(
					label: 'Forward',
					compact: true,
					enabled: docsCoord:canForward(),
					onClick: docsCoord:goForward
				) as Node,
				Label(text: docsCoord:activeDocTitle(), bold: true) as Node
			]),
			rightWidgets: Array([
				Label(text: docsCoord:statusText(), muted: true) as Node
			])
		);

		local MarkdownView is mdView: (
			markdown: docsCoord:activeDocMarkdown(),
			markdownTheme: MarkdownTheme(),
			scrollable: true,
			canResolveLink: docsCoord:canResolveLink,
			onLinkClick: docsCoord:followLink
		);

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([
				navBar as Node,
				mdView as Node
			])
		) as Node;
	}
}
