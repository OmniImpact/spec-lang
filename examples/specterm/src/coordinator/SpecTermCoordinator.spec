#! Package specterm:coordinator
#! CIMV application coordinator for [SpecTerm]: owns tab lifecycle, ordering,
#! rename, theme/scale/font propagation, focus management, and PTY polling.

Class of ISpecTermCoordinator is SpecTermCoordinator{
	replace [String] is namespace: ['specterm', 'coordinator'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'suit', 'layout', [Node, ZStack]],
		['base', 'scrap', TabBar],
		['specterm', 'coordinator', TerminalSessionCoordinator],
		['specterm', 'coordinator', 'interfaces', [ISpecTermCoordinator, ITerminalSessionCoordinator]],
		['specterm', 'util', [TermSettingsStore, TermStrings]],
		['specterm', 'view', [TermStatusBar, TermTab]]
	];

	Array of TermTab is tabs: Array();
	local Int is nextTabNum: 1;
	local Int is selectedIdx: 0;
	TabBar is tabBar;
	ZStack is termHost;
	TermStatusBar is statusBar;
	Function is onRedraw: local Function(){};
	Function is onThemeChanged: local Function(Theme is _theme){};

	## Initializes a [SpecTermCoordinator] wired to [tabBar], [termHost], and [statusBar].
	replace Function is init(
		TabBar is tabBar,
		ZStack is termHost,
		TermStatusBar is statusBar,
		Function is onRedraw: local Function(){},
		Function is onThemeChanged: local Function(Theme is _theme){}
	){
		:tabBar: tabBar;
		:termHost: termHost;
		:statusBar: statusBar;
		:onRedraw: onRedraw;
		:onThemeChanged: onThemeChanged;
	}

	replace Function of Int is tabCount(){ return tabs:length(); }

	replace Function of Int is activeTabIndex(){
		if { selectedIdx < 0 || selectedIdx >= tabs:length() } then { return 0; }
		return selectedIdx;
	}

	replace Function of String is tabTitle(Int is idx){
		if { idx < 0 || idx >= tabs:length() } then { return ''; }
		return tabs:get(index: idx):title;
	}

	replace Function of Theme is activeTheme(){
		if { tabs:length() > 0 } then { return tabs:get(index: activeTabIndex()):coord:getTheme(); }
		return Theme();
	}

	replace Function of Boolean is isDarkTheme(){
		if { tabs:length() > 0 } then { return tabs:get(index: activeTabIndex()):coord:isDarkTheme(); }
		return true;
	}

	replace Function of Float is activeUiScale(){
		if { tabs:length() > 0 } then { return tabs:get(index: activeTabIndex()):coord:getUiScale(); }
		return TermSettingsStore:DEFAULT_SCALE;
	}

	replace Function of Float is activeFontPt(){
		if { tabs:length() > 0 } then { return tabs:get(index: activeTabIndex()):coord:getFontPt(); }
		return TermSettingsStore:DEFAULT_FONT_PT;
	}

	local Function is notifyRedraw(){
		local Function is cb: onRedraw;
		cb();
	}

	local Function is notifyTheme(Theme is theme){
		local Function is cb: onThemeChanged;
		cb(theme);
	}

	local Function is syncStatusBar(){
		if { tabs:length() > 0 } then {
			local TermTab is cur: tabs:get(index: activeTabIndex());
			statusBar:updateFrom(buf: cur:coord:getBuffer(), scrollLocked: cur:scrollLocked, overwriteMode: cur:overwriteMode);
		}
	}

	local Function is refreshTabsUi(Int is nextSel){
		local Int is sel: nextSel;
		if { sel >= tabs:length() } then { sel: tabs:length() - 1; }
		if { sel < 0 } then { sel: 0; }
		selectedIdx: sel;

		local Array of String is titles: Array();
		local Array of Node is hostNodes: Array();
		termHost:clearChildren();
		times tabs:length() { (Int is i)
			local TermTab is t: tabs:get(index: i);
			titles:add(item: t:title);
			t:scroll:visible: i == sel;
			t:scroll:setParent(parent: termHost as Node);
			t:scroll:setScale(scale: termHost:activeScale);
			hostNodes:add(item: t:scroll as Node);
		}
		termHost:children: hostNodes;
		tabBar:tabs: titles;
		tabBar:setSelectedIndex(idx: sel);
		tabBar:markLayoutDirty();
		termHost:markLayoutDirty();
		if { tabs:length() > 0 } then {
			local Theme is curTheme: tabs:get(index: 0):coord:getTheme();
			tabBar:applyTheme(theme: curTheme);
			termHost:applyTheme(theme: curTheme);
		}
		focusActiveTab();
		syncStatusBar();
	}

	## Adds a new tab without starting a PTY (used by tests and initial setup).
	Function is addShellTab(){
		local ITerminalSessionCoordinator is tabCoord: TerminalSessionCoordinator();
		local String is title: "{{TermStrings:TAB_SHELL_PREFIX}}{{nextTabNum}}";
		nextTabNum: nextTabNum + 1;

		local TermTab is tab: (
			title: title,
			coord: tabCoord,
			onFontDelta: local Function(Float is delta){
				applyFontPt(pt: tabCoord:getFontPt() + delta);
			},
			onFontReset: local Function(){
				applyFontPt(pt: TermSettingsStore:DEFAULT_FONT_PT);
			},
			onUserInput: local Function(){
				if { tabs:length() > 0 } then {
					tabs:get(index: activeTabIndex()):handleUserInput();
				}
				notifyRedraw();
			}
		);
		tabs:add(item: tab);
		refreshTabsUi(nextSel: tabs:length() - 1);
	}

	replace Function is spawnShellTab(Boolean is startNow, ThreadScope is scope, SuitApp is app){
		addShellTab();
		if { startNow && tabs:length() > 0 } then {
			local TermTab is newest: tabs:get(index: tabs:length() - 1);
			newest:coord:start(scope: scope, app: app);
			newest:syncViewportAndScrollBottom();
			notifyRedraw();
		}
	}

	replace Function is selectTab(Int is idx){
		if { idx >= 0 && idx < tabs:length() } then {
			refreshTabsUi(nextSel: idx);
			tabs:get(index: activeTabIndex()):syncViewportAndScrollBottom();
			notifyRedraw();
		}
	}

	replace Function is reorderTab(Int is fromIdx, Int is toIdx){
		if { fromIdx >= 0 && fromIdx < tabs:length() && toIdx >= 0 && toIdx < tabs:length() && fromIdx != toIdx } then {
			local TermTab is mv: tabs:get(index: fromIdx);
			if { fromIdx < toIdx } then {
				range fromIdx toIdx { (Int is k)
					tabs:set(index: k, item: tabs:get(index: k + 1));
				}
			} else {
				downto fromIdx (toIdx + 1) { (Int is k)
					tabs:set(index: k, item: tabs:get(index: k - 1));
				}
			}
			tabs:set(index: toIdx, item: mv);
			refreshTabsUi(nextSel: toIdx);
			notifyRedraw();
		}
	}

	replace Function is renameTab(Int is idx, String is nextTitle){
		if { idx >= 0 && idx < tabs:length() } then {
			tabs:get(index: idx):title: nextTitle;
			refreshTabsUi(nextSel: selectedIdx);
			notifyRedraw();
		}
	}

	replace Function of Boolean is closeTab(Int is idx){
		if { idx < 0 || idx >= tabs:length() } then { return false; }
		if { tabs:length() <= 1 } then { return true; }
		tabs:get(index: idx):shutdown();
		local Array of TermTab is kept: Array();
		times tabs:length() { (Int is i)
			if { i != idx } then { kept:add(item: tabs:get(index: i)); }
		}
		tabs: kept;
		local Int is nextSel: if({ idx >= tabs:length() }, { tabs:length() - 1 }, { idx });
		refreshTabsUi(nextSel: nextSel);
		notifyRedraw();
		return false;
	}

	replace Function is applyThemePreset(ThemePreset is preset){
		times tabs:length() { (Int is i)
			tabs:get(index: i):coord:applyThemePreset(preset: preset);
		}
		if { tabs:length() > 0 } then {
			notifyTheme(theme: activeTheme());
		}
		notifyRedraw();
	}

	replace Function is applyUiScale(Float is scale){
		times tabs:length() { (Int is i)
			tabs:get(index: i):coord:applyUiScale(scale: scale);
		}
		if { tabs:length() > 0 } then {
			notifyTheme(theme: activeTheme());
			tabs:get(index: activeTabIndex()):syncViewportAndScrollBottom();
		}
		syncStatusBar();
		notifyRedraw();
	}

	replace Function is applyFontPt(Float is pt){
		times tabs:length() { (Int is i)
			local TermTab is t: tabs:get(index: i);
			t:coord:applyFontPt(pt: pt);
			t:syncViewportAndScrollBottom();
		}
		syncStatusBar();
		notifyRedraw();
	}

	replace Function is adjustFontPt(Float is delta){
		if { tabs:length() > 0 } then {
			applyFontPt(pt: activeFontPt() + delta);
		}
	}

	replace Function is toggleScrollLock(){
		if { tabs:length() > 0 } then {
			local TermTab is cur: tabs:get(index: activeTabIndex());
			cur:scrollLocked: !cur:scrollLocked;
			if { !cur:scrollLocked } then {
				cur:syncViewportAndScrollBottom();
			}
			focusActiveTab();
			notifyRedraw();
		}
	}

	replace Function is toggleOverwriteMode(){
		if { tabs:length() > 0 } then {
			tabs:get(index: activeTabIndex()):toggleOverwriteMode();
			focusActiveTab();
			notifyRedraw();
		}
	}

	replace Function is unfocusAllTabs(){
		times tabs:length() { (Int is i)
			tabs:get(index: i):view:setFocused(next: false);
		}
	}

	replace Function is focusActiveTab(){
		local Int is sel: activeTabIndex();
		times tabs:length() { (Int is i)
			tabs:get(index: i):view:setFocused(next: i == sel);
		}
	}

	replace Function of Boolean is pollAllTabs(){
		local Boolean is anyOutput: false;
		times tabs:length() { (Int is i)
			if { tabs:get(index: i):pollAndSync() } then { anyOutput: true; }
		}
		syncStatusBar();
		return anyOutput;
	}

	replace Function is startInitialTab(ThreadScope is scope, SuitApp is app){
		if { tabs:length() > 0 } then {
			tabs:get(index: 0):coord:start(scope: scope, app: app);
		}
	}

	replace Function is shutdownAll(){
		times tabs:length() { (Int is i)
			tabs:get(index: i):shutdown();
		}
	}
}
