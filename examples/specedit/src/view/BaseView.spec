#! Package specedit:view
#! Shared base class for SpecEdit views providing common layout/widget imports and helpers.

Class is BaseView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sew', [SewNode, Column, Row]],
		['base', 'fabric', TextStyle],
		['base', 'scrap', [Label, ScrapButton]],
		['specedit', 'util', [SpecEditNumerics, SpecEditStrings]]
	];

	replace Function is init(){}

	## Builds a standard two-line settings label with a primary title and muted caption subtitle.
	##
	## @param title: Setting title text.
	## @param subtitle: Explanatory caption shown beneath [title].
	## @return: Vertical [Column] containing both labels.
	Function of SewNode is settingLabel(String is title, String is subtitle){
		return Column(
			gapPt: SpecEditNumerics:LABEL_PAIR_GAP_PT,
			children: Array([
				Label(text: title),
				Label(text: subtitle, style: TextStyle:CAPTION, muted: true)
			])
		);
	}
}
