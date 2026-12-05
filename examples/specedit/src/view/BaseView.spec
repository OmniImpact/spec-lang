#! Package specedit:view
#! Shared base class for SpecEdit views providing common layout/widget imports and helpers.

Class of SuitView is BaseView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', TextStyle],
		['base', 'stitch', SuitView],
		['specedit', 'util', [SpecEditNumerics, SpecEditStrings]]
	];

	replace Function is init(){}

	## Builds a standard two-line settings label with a primary title and muted caption subtitle.
	Function of Node is settingLabel(String is title, String is subtitle){
		Column(
			gapPt: SpecEditNumerics:LABEL_PAIR_GAP_PT,
			children: Array([
				Label(text: title),
				Label(text: subtitle, style: TextStyle:CAPTION, useTextStyle: true, muted: true)
			])
		)
	}
}
