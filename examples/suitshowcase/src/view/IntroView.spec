#! Package suitshowcase:view
#! Introduction showcase view.

Class of SuitView is IntroView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['suitshowcase', 'util', ShowcaseRoute]
	];

	held Function of Node is build(){
		Padding(
			all: 12.0,
			child: Column(
				gapPt: 8.0,
				children: Array([
					Label(text: ShowcaseRoute:INTRO:title(), sizeMultiplier: 1.25, bold: true)
				])
			)
		)
	}
}
