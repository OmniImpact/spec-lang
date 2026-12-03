#! Package specedit:view:settings
#! Top-level Settings dialog (subclass of Dialog) combining left category sidebar and NavStack pane.

Class of Dialog is SettingsDialogView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'fabric', TextStyle],
		['base', 'suit', 'layout', [Node, Column, Row, Padding, NavStack, NavRoute, Align]],
		['base', 'scrap', [Dialog, Button, Label, Panel, ScrollView, SectionV]],
		['specedit', 'util', [SettingsCategory, SpecEditNumerics, SpecEditStrings]],
		['specedit', 'viewmodel', SettingsViewModel],
		['specedit', 'view', 'settings', [AppearanceSettingsView, LocationsSettingsView, InterfaceSettingsView]]
	];

	SettingsViewModel is vm: SettingsViewModel();
	AppearanceSettingsView is appearanceView: AppearanceSettingsView(vm: SettingsViewModel());
	LocationsSettingsView is locationsView: LocationsSettingsView(vm: SettingsViewModel());
	InterfaceSettingsView is interfaceView: InterfaceSettingsView(vm: SettingsViewModel());
	Array of SettingsCategory is categories: SpecEditStrings:settingsCategories();
	SectionV is categorySection: SectionV();
	NavStack is navStack: NavStack();
	SignalBag is signalBag: SignalBag();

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
		:onTick: local Function(Int is _ms){
			if({ vm:stepPending() }, {
				:requestRedraw();
			});
		};
		vm:bindViewRefresh(onRefresh: local Function(){
			:sync();
			:markLayoutDirty();
		});
	}

	local Function of Int is routeIndex(String is routeName){
		return SpecEditStrings:settingsCategoryIndex(routeName: routeName);
	}

	local Function of Node is buildContent(){
		:navStack: NavStack(
			route: :vm:selectedRoute,
			routes: Array([
				NavRoute(name: SpecEditStrings:SETTINGS_ROUTE_APPEARANCE, child: ScrollView(child: Padding(all: 8.0, child: :appearanceView:build()), compact: true, showEndCaps: true, showJumpButtons: true)),
				NavRoute(name: SpecEditStrings:SETTINGS_ROUTE_LOCATIONS, child: ScrollView(child: Padding(all: 8.0, child: :locationsView:build()), compact: true, showEndCaps: true, showJumpButtons: true)),
				NavRoute(name: SpecEditStrings:SETTINGS_ROUTE_INTERFACE, child: ScrollView(child: Padding(all: 8.0, child: :interfaceView:build()), compact: true, showEndCaps: true, showJumpButtons: true))
			])
		);

		local Array of String is catLabels: Array();
		:categories:each(action: local Function(SettingsCategory is cat){
			catLabels:add(item: SpecEditStrings:settingsCategoryLabel(cat: cat));
		});
		:categorySection: SectionV(
			segmented: true,
			options: catLabels,
			selectedIndex: :routeIndex(routeName: :vm:selectedRoute:current()),
			onSelect: local Function(Int is idx){
				if({ idx >= 0 && idx < :categories:length() }, {
					:vm:selectRoute(routeName: SpecEditStrings:settingsCategoryRoute(cat: :categories:get(index: idx)));
				});
			}
		);

		local Button is closeBtn: Button(
			label: SpecEditStrings:SETTINGS_CLOSE_LABEL,
			onClick: local Function(){ :vm:closeSettings(); }
		);
		closeBtn:tooltip: SpecEditStrings:SETTINGS_CLOSE_TOOLTIP;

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
									:categorySection
								])
							),
							Panel(paddingPt: 0.0, child: :navStack)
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
							closeBtn
						])
					)
				])
			)
		)
	}

	Function is sync(){
		:categorySection:setSelectedIndex(index: :routeIndex(routeName: :vm:selectedRoute:current()));
		:appearanceView:sync();
		:locationsView:sync();
		:interfaceView:sync();
		:navStack:markLayoutDirty();
	}
}
