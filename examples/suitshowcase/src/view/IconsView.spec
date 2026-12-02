#! Package suitshowcase:view
#! Icons & Vector showcase view (Icon & ImageSvg with solid, gradient, and texture Material tinting).

Class is IconsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [Color, FillMode]],
		['base', 'suit', [Theme, Material, MaterialBackground, PatternFill]],
		['base', 'suit', 'layout', [Node, Row, Column, Padding]],
		['base', 'scrap', [Label, ScrollView, Panel, Icon, ImageSvg]],
		['suitshowcase', 'util', ShowcaseIcons],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local Theme is theme: vm:theme;
		local Material is gradTintMat: Material(
			name: 'iconGradTint',
			background: MaterialBackground:fromFill(fillDef: PatternFill(mode: FillMode:LINEAR, colorA: Color(r: 36, g: 86, b: 200), colorB: Color(r: 235, g: 120, b: 60)))
		);
		local Material is texTintMat: Material(
			name: 'iconTexTint',
			background: MaterialBackground:fromFill(fillDef: PatternFill(mode: FillMode:PERLIN, colorA: Color(r: 24, g: 64, b: 74), colorB: Color(r: 90, g: 205, b: 180)))
		);

		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Icons & Vector (Icon & ImageSvg)', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Icon (Default Foreground, Muted, Accent Material, Highlight Material)', bold: true),
						Panel(child: Row(children: Array([
							Icon(svg: ShowcaseIcons:COPY_SVG, sizePt: 16.0, tooltip: 'Copy (foreground)'),
							Icon(svg: ShowcaseIcons:PASTE_SVG, sizePt: 16.0, tooltip: 'Paste (foreground)'),
							Icon(svg: ShowcaseIcons:SEARCH_SVG, sizePt: 16.0, muted: true, tooltip: 'Search (muted)'),
							Icon(svg: ShowcaseIcons:STAR_SVG, sizePt: 18.0, tintMaterial: theme:accent, tooltip: 'Star (theme:accent)'),
							Icon(svg: ShowcaseIcons:GEAR_SVG, sizePt: 20.0, tintMaterial: theme:highlight, tooltip: 'Settings (theme:highlight)')
						]), gapPt: 14.0)),
						Label(text: 'Gradient & Texture Material Tinting', bold: true),
						Panel(child: Row(children: Array([
							Icon(svg: ShowcaseIcons:FILLED_STAR_SVG, sizePt: 28.0, tintMaterial: gradTintMat, tooltip: 'Icon tinted with Linear Gradient Material'),
							Icon(svg: ShowcaseIcons:FILLED_STAR_SVG, sizePt: 28.0, tintMaterial: texTintMat, tooltip: 'Icon tinted with Perlin Texture Material'),
							ImageSvg(svg: ShowcaseIcons:COLOR_BADGE_SVG, widthPt: 28.0, heightPt: 28.0, tintMaterial: gradTintMat, tooltip: 'ImageSvg tinted with Linear Gradient Material'),
							ImageSvg(svg: ShowcaseIcons:COLOR_BADGE_SVG, widthPt: 28.0, heightPt: 28.0, tintMaterial: texTintMat, tooltip: 'ImageSvg tinted with Perlin Texture Material')
						]), gapPt: 14.0)),
						Label(text: 'ImageSvg (Untinted Multi-Color vs Material-Tinted)', bold: true),
						Panel(child: Row(children: Array([
							ImageSvg(svg: ShowcaseIcons:COLOR_BADGE_SVG, widthPt: 28.0, heightPt: 28.0, tooltip: 'Untinted ImageSvg'),
							ImageSvg(svg: ShowcaseIcons:COLOR_BADGE_SVG, widthPt: 28.0, heightPt: 28.0, tintMaterial: theme:accent, tooltip: 'ImageSvg tinted with theme:accent'),
							ImageSvg(svg: ShowcaseIcons:STAR_SVG, widthPt: 28.0, heightPt: 28.0, tintMaterial: theme:foreground, tooltip: 'ImageSvg tinted with theme:foreground')
						]), gapPt: 14.0))
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
