#! Package specedit:view:settings
#! Pure CIMV top-level Settings dialog driven by [ISettingsCoordinator].

Class of Dialog is SettingsDialogView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'fabric', TextStyle],
		['base', 'suit', 'layout', [Node, Column, Row, Padding, NavStack, NavRoute, Align]],
		['base', 'stitch', [Button, Dialog, Label, Panel, ScrollView, SectionV]],
		['specedit', 'util', [SpecEditNumerics, SpecEditStrings]],
		['specedit', 'coordinator', 'interfaces', ISettingsCoordinator],
		['specedit', 'view', 'settings', [AppearanceSettingsView, LocationsSettingsView, InterfaceSettingsView]]
	];

	merge Function is init(ISettingsCoordinator is coord){
		local String is dlgTitle: SpecEditStrings:SETTINGS_TITLE;
		local Float is w: SpecEditNumerics:SETTINGS_WIDTH_PT;
		local Float is h: SpecEditNumerics:SETTINGS_HEIGHT_PT;
		local Float is minW: SpecEditNumerics:SETTINGS_MIN_WIDTH_PT;
		local Float is minH: SpecEditNumerics:SETTINGS_MIN_HEIGHT_PT;
		local Node is body: buildContent(coord: coord);
		(
			title: dlgTitle,
			open: coord:getOpen(),
			widthPt: w,
			heightPt: h,
			minWidthPt: minW,
			minHeightPt: minH,
			hasContent: true,
			onTick: coord:onDialogTick,
			content: body
		);
	}

	local Function of Node is buildContent(ISettingsCoordinator is coord){
		Padding(
			all: 12.0,
			child: Column(
				gapPt: SpecEditNumerics:SETTINGS_ROOT_GAP_PT,
				flexFlags: Array([true, false]),
				children: Array([
					Row(
						gapPt: SpecEditNumerics:SETTINGS_COLUMNS_GAP_PT,
						crossAlign: Align:STRETCH,
						flexFlags: Array([false, true]),
						children: Array([
							Column(
								gapPt: SpecEditNumerics:SETTINGS_SIDEBAR_GAP_PT,
								children: Array([
									Label(text: SpecEditStrings:SETTINGS_EYEBROW, style: TextStyle:OVERLINE, useTextStyle: true, muted: true),
									SectionV(
										segmented: true,
										options: coord:categoryLabels(),
										selectedIndex: coord:getSelectedCategoryIdx(),
										onSelect: coord:selectCategoryByIndex
									)
								])
							),
							Panel(
								paddingPt: 0.0,
								child: NavStack(
									route: coord:getSelectedRoute(),
									routes: Array([
										makeScrollRoute(name: SpecEditStrings:SETTINGS_ROUTE_APPEARANCE, child: AppearanceSettingsView():build(coord: coord)),
										makeScrollRoute(name: SpecEditStrings:SETTINGS_ROUTE_LOCATIONS, child: LocationsSettingsView():build(coord: coord)),
										makeScrollRoute(name: SpecEditStrings:SETTINGS_ROUTE_INTERFACE, child: InterfaceSettingsView():build(coord: coord))
									])
								)
							)
						])
					),
					Row(
						gapPt: SpecEditNumerics:SETTINGS_FOOTER_GAP_PT,
						flexFlags: Array([true, false]),
						children: Array([
							Label(
								text: SpecEditStrings:SETTINGS_FOOTER_HINT,
								style: TextStyle:CAPTION,
								useTextStyle: true,
								muted: true
							),
							Button(
								label: SpecEditStrings:SETTINGS_CLOSE_LABEL,
								tooltip: SpecEditStrings:SETTINGS_CLOSE_TOOLTIP,
								onClick: coord:closeSettings
							)
						])
					)
				])
			)
		)
	}

	local Function of NavRoute is makeScrollRoute(String is name, Node is child){
		NavRoute(
			name: name,
			child: ScrollView(
				child: Padding(all: 8.0, child: child),
				compact: true,
				showEndCaps: true,
				showJumpButtons: true
			)
		)
	}
}
