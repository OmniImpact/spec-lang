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
		['specedit', 'viewmodel', SettingsViewModel],
		['specedit', 'view', 'settings', AppearanceSettingsView],
		['specedit', 'view', 'settings', LocationsSettingsView],
		['specedit', 'view', 'settings', InterfaceSettingsView]
	];

	SettingsViewModel is vm: SettingsViewModel();
	AppearanceSettingsView is appearanceView: AppearanceSettingsView(vm: SettingsViewModel());
	LocationsSettingsView is locationsView: LocationsSettingsView(vm: SettingsViewModel());
	InterfaceSettingsView is interfaceView: InterfaceSettingsView(vm: SettingsViewModel());
	Array of String is categoryRoutes: Array(['appearance', 'locations', 'interface']);
	SectionV is categorySection: SectionV();
	NavStack is navStack: NavStack();

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:title: 'Settings';
		:open: vm:open;
		:widthPt: 580.0;
		:heightPt: 400.0;
		:minWidthPt: 480.0;
		:minHeightPt: 320.0;
		:hasContent: true;
		:appearanceView: AppearanceSettingsView(vm: vm);
		:locationsView: LocationsSettingsView(vm: vm);
		:interfaceView: InterfaceSettingsView(vm: vm);
		:categorySection: SectionV();
		:navStack: NavStack();
		:content: :buildContent();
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
		return categoryRoutes:indexOf(search: routeName, default: 0);
	}

	local Function of SewNode is buildContent(){
		:navStack: NavStack(
			route: vm:selectedRoute,
			routes: Array([
				NavRoute(name: 'appearance', child: ScrollView(child: Padding(useThemePad: true, child: appearanceView:build()))),
				NavRoute(name: 'locations', child: ScrollView(child: Padding(useThemePad: true, child: locationsView:build()))),
				NavRoute(name: 'interface', child: ScrollView(child: Padding(useThemePad: true, child: interfaceView:build())))
			])
		);

		:categorySection: SectionV(
			segmented: true,
			options: Array(['Appearance', 'Locations', 'Interface']),
			selectedIndex: :routeIndex(routeName: vm:selectedRoute:current()),
			itemMinWidthPt: 96.0,
			itemHeightPt: 24.0,
			onSelect: local Function(Int is idx){
				vm:selectRoute(routeName: categoryRoutes:get(index: idx));
			}
		);

		local Column is sidebarCol: Column(
			gapPt: 4.0,
			children: Array([
				Label(text: 'SETTINGS', style: TextStyle:OVERLINE, muted: true) as SewNode,
				categorySection as SewNode
			])
		);

		local Row is bodyRow: Row(
			gapPt: 6.0,
			centerY: false,
			children: Array([
				sidebarCol,
				Frame(padPt: 0.0, fillBg: true, child: navStack)
			]),
			flexFlags: Array([false, true])
		);

		local Row is footerRow: Row(
			gapPt: 8.0,
			children: Array([
				Label(
					text: 'Changes apply immediately and are saved automatically.',
					style: TextStyle:CAPTION,
					muted: true
				),
				ScrapButton(
					label: 'Close',
					minWidthPt: 72.0,
					heightPt: 24.0,
					tooltip: 'Close Settings dialog (Esc)',
					onClick: local Function(){ vm:closeSettings(); }
				)
			]),
			flexFlags: Array([true, false])
		);

		local Column is root: Column(
			gapPt: 8.0,
			children: Array([
				bodyRow,
				footerRow
			]),
			flexFlags: Array([true, false])
		);

		return Padding(useThemePad: true, padScale: 1.5, child: root);
	}

	Function is sync(){
		categorySection:setSelectedIndex(index: :routeIndex(routeName: vm:selectedRoute:current()));
		appearanceView:sync();
		locationsView:sync();
		interfaceView:sync();
		navStack:invalidate();
	}
}