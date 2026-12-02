#! Package suitshowcase:view
#! Introduction showcase view.

Class is IntroView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Column, Padding]],
		['base', 'scrap', Label],
		['suitshowcase', 'util', ShowcaseRoute]
	];

	held Function of Node is build(){
		Padding(
			all: 12.0,
			child: Column(
				gapPt: 8.0,
				children: Array([
					Label(text: ShowcaseRoute:titleOf(r: ShowcaseRoute:INTRO), sizeMultiplier: 1.25, bold: true)
				])
			)
		)
	}
}
