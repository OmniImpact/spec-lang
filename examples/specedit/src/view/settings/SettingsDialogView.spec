#! Package specedit:view:settings
#! Top-level Settings dialog (subclass of Dialog) combining left category sidebar and NavStack pane.

Class of Dialog is SettingsDialogView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', Column],
		['base', 'sew', Row],
		['base', 'sew', Padding],
		['base', 'sew', 'nav', NavStack],
		['base', 'sew', 'nav', NavRoute],
		['base', 'fabric', TextStyle],
		['base', 'scrap', Dialog],
		['base', 'scrap', Clickable],
		['base', 'scrap', Label],
		['base', 'scrap', ScrapButton],
		['base', 'scrap', ScrollView],
		['base', 'scrap', Frame],
		['base', 'scrap', SectionV],
		['specedit', 'util', SettingsCategory],
		['specedit', 'util', SpecEditNumerics],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'viewmodel', SettingsViewModel],
		['specedit', 'view', 'settings', AppearanceSettingsView],
		['specedit', 'view', 'settings', LocationsSettingsView],
		['specedit', 'view', 'settings', InterfaceSettingsView]
	];

	SettingsViewModel is vm: SettingsViewModel();
	AppearanceSettingsView is appearanceView: AppearanceSettingsView(vm: SettingsViewModel());
	LocationsSettingsView is locationsView: LocationsSettingsView(vm: SettingsViewModel());
	InterfaceSettingsView is interfaceView: InterfaceSettingsView(vm: SettingsViewModel());
	Array of SettingsCategory is categories: SpecEditStrings:settingsCategories();
	SectionV is categorySection: SectionV();
	NavStack is navStack: NavStack();

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:title: SpecEditStrings:SETTINGS_TITLE;
		:open: vm:open;
		:widthPt: SpecEditNumerics:SETTINGS_WIDTH_PT;
		:heightPt: SpecEditNumerics:SETTINGS_HEIGHT_PT;
		:minWidthPt: SpecEditNumerics:SETTINGS_MIN_WIDTH_PT;
		:minHeightPt: SpecEditNumerics:SETTINGS_MIN_HEIGHT_PT;
		:hasContent: true;
		:appearanceView: AppearanceSettingsView(vm: vm);
		:locationsView: LocationsSettingsView(vm: vm);
		:interfaceView: InterfaceSettingsView(vm: vm);
		:categorySection: SectionV();
		:navStack: NavStack();
		:content: :buildContent();
		# Drain one deferred SettingsViewModel apply callback per frame tick so theme/zoom
		# updates run safely outside widget pointer/input dispatch.
		:onTick: local Function(Int is _ms){
			if({ vm:stepPending() }, {
				:isDirty: true;
			});
		};
		vm:bindViewRefresh(onRefresh: local Function(){
			:sync();
			:layoutDirty: true;
			:isDirty: true;
		});
	}

	local Function of Int is routeIndex(String is routeName){
		return SpecEditStrings:settingsCategoryIndex(routeName: routeName);
	}

	local Function of SewNode is buildContent(){
		:navStack: NavStack(
			route: vm:selectedRoute,
			routes: Array([
				NavRoute(name: SpecEditStrings:SETTINGS_ROUTE_APPEARANCE, child: ScrollView(child: Padding(useThemePad: true, child: appearanceView:build()))),
				NavRoute(name: SpecEditStrings:SETTINGS_ROUTE_LOCATIONS, child: ScrollView(child: Padding(useThemePad: true, child: locationsView:build()))),
				NavRoute(name: SpecEditStrings:SETTINGS_ROUTE_INTERFACE, child: ScrollView(child: Padding(useThemePad: true, child: interfaceView:build())))
			])
		);

		local Array of String is catLabels: Array();
		categories:each(action: local Function(SettingsCategory is cat){
			catLabels:add(item: SpecEditStrings:settingsCategoryLabel(cat: cat));
		});
		:categorySection: SectionV(
			segmented: true,
			options: catLabels,
			selectedIndex: :routeIndex(routeName: vm:selectedRoute:current()),
			itemMinWidthPt: SpecEditNumerics:SETTINGS_NAV_WIDTH_PT,
			itemHeightPt: SpecEditNumerics:SETTINGS_NAV_HEIGHT_PT,
			onSelect: local Function(Int is idx){
				if({ idx >= 0 && idx < categories:length() }, {
					vm:selectRoute(routeName: SpecEditStrings:settingsCategoryRoute(cat: categories:get(index: idx)));
				});
			}
		);

		local Column is sidebarCol: Column(
			gapPt: SpecEditNumerics:SETTINGS_SIDEBAR_GAP_PT,
			children: Array([
				Label(text: SpecEditStrings:SETTINGS_EYEBROW, style: TextStyle:OVERLINE, muted: true) as SewNode,
				categorySection as SewNode
			])
		);

		local Row is bodyRow: Row(
			gapPt: SpecEditNumerics:SETTINGS_COLUMNS_GAP_PT,
			centerY: false,
			children: Array([
				sidebarCol,
				Frame(padPt: 0.0, fillBg: true, child: navStack)
			]),
			flexFlags: Array([false, true])
		);

		local Row is footerRow: Row(
			gapPt: SpecEditNumerics:SETTINGS_FOOTER_GAP_PT,
			children: Array([
				Label(
					text: SpecEditStrings:SETTINGS_FOOTER_HINT,
					style: TextStyle:CAPTION,
					muted: true
				),
				ScrapButton(
					label: SpecEditStrings:SETTINGS_CLOSE_LABEL,
					minWidthPt: SpecEditNumerics:SETTINGS_CLOSE_WIDTH_PT,
					heightPt: SpecEditNumerics:SETTINGS_CLOSE_HEIGHT_PT,
					tooltip: SpecEditStrings:SETTINGS_CLOSE_TOOLTIP,
					onClick: local Function(){ vm:closeSettings(); }
				)
			]),
			flexFlags: Array([true, false])
		);

		local Column is root: Column(
			gapPt: SpecEditNumerics:SETTINGS_ROOT_GAP_PT,
			children: Array([
				bodyRow,
				footerRow
			]),
			flexFlags: Array([true, false])
		);

		return Padding(useThemePad: true, padScale: SpecEditNumerics:SETTINGS_DIALOG_PAD_SCALE, child: root);
	}

	## Syncs all category sub-views and the navigation sectional with current model state.
	Function is sync(){
		categorySection:setSelectedIndex(index: :routeIndex(routeName: vm:selectedRoute:current()));
		appearanceView:sync();
		locationsView:sync();
		interfaceView:sync();
		navStack:invalidate();
	}
}