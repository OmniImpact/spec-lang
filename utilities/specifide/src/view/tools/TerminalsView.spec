#! Package specifide:view:tools
#! Dockable `Terminals` [SuitView] hosting multiple live PTY tabs with scroll-lock and new-tab controls.

## Pure CIMV [SuitView] rendering the IDE's dockable multi-tab terminal panel.
Class of SuitView is TerminalsView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'scrap', [Bar, IconButton, TabBar]],
		['base', 'suit', 'layout', [Align, Center, Column, Node, ZStack]],
		['base', 'stitch', [Label, SuitView]],
		['specifide', 'coordinator', 'interfaces', ITerminalsCoordinator],
		['specifide', 'util', IdeIcons],
		['specifide', 'view', 'tools', TerminalPaneView]
	];

	ITerminalsCoordinator is termCoord;
	local SignalBag is bag: ();
	local TabBar is tabBar: ();
	local ZStack is termHost: ();
	local Array of TerminalPaneView is panes: Array();
	local Node is emptyNote: ();

	## Initializes [TerminalsView] with hoisted [termCoord].
	replace Function is init(ITerminalsCoordinator is termCoord){
		:termCoord: termCoord;
	}

	## Syncs the active terminal pane's scroll position after PTY output arrives.
	Function is syncActivePane(){
		local Int is sel: termCoord:selectedTabIndex():current();
		if { sel >= 0 && sel < panes:length() } then {
			panes:get(index: sel):syncAndScroll(scrollLocked: termCoord:isScrollLockedAt(idx: sel));
		}
	}

	local Function is reconcilePanes(){
		local Array of TerminalPaneView is nextPanes: Array();
		local Array of Node is hostNodes: Array();
		local Int is count: termCoord:tabCount();
		local Int is sel: termCoord:selectedTabIndex():current();
		termHost:clearChildren();
		times count { (Int is i)
			local Int is id: termCoord:tabIdAt(idx: i);
			local Int is foundIdx: -1;
			times panes:length() { (Int is j)
				if { panes:get(index: j):tabId == id } then {
					foundIdx: j;
				}
			}
			local TerminalPaneView is pane: if({ foundIdx >= 0 }, { panes:get(index: foundIdx) }, {
				TerminalPaneView(tabId: id, session: termCoord:sessionAt(idx: i))
			});
			pane:scroll:setVisible(next: i == sel);
			pane:scroll:setParent(parent: termHost as Node);
			pane:scroll:setScale(scale: termHost:activeScale);
			pane:view:setFocused(next: i == sel);
			nextPanes:add(item: pane);
			hostNodes:add(item: pane:scroll as Node);
		}
		times panes:length() { (Int is i)
			local TerminalPaneView is oldPane: panes:get(index: i);
			local Boolean is kept: false;
			times nextPanes:length() { (Int is j)
				if { nextPanes:get(index: j):tabId == oldPane:tabId } then {
					kept: true;
				}
			}
			if { !kept } then {
				oldPane:dispose();
			}
		}
		panes: nextPanes;
		local Array of Node is desired: if({ count == 0 }, { Array([emptyNote]) }, { hostNodes });
		termHost:children: desired;
		times desired:length() { (Int is i)
			local Node is child: desired:get(index: i);
			child:setParent(parent: termHost as Node);
			child:applyTheme(theme: termHost:activeTheme);
		}
		local [String] is rawTitles: termCoord:tabTitles():current();
		local Array of String is arrTitles: Array();
		times rawTitles:length() { (Int is i)
			arrTitles:add(item: rawTitles:get(index: i));
		}
		tabBar:tabs: arrTitles;
		tabBar:setSelectedIndex(idx: sel);
		tabBar:markLayoutDirty();
		termHost:markLayoutDirty();
		termHost:invalidate();
	}

	replace Function is onDestroy(){
		bag:clear();
		times panes:length() { (Int is i)
			panes:get(index: i):dispose();
		}
		panes:clear();
	}

	replace Function of Node is onCreate(){
		tabBar: TabBar(
			tabs: Array(),
			selectedIndex: termCoord:selectedTabIndex():current(),
			draggable: true,
			closable: true,
			compact: true,
			useBackgroundSurface: true,
			onSelect: termCoord:selectTab,
			onReorder: termCoord:reorderTab,
			onCloseTab: termCoord:closeTab
		);
		emptyNote: Center(
			child: Label(text: 'No open terminals. Click + or Run to launch.', muted: true) as Node
		) as Node;
		tabBar:attachedToSurface: true;
		termHost: ZStack(children: Array([emptyNote]));

		local Bar is actionBar: (
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				IconButton(
					svg: IdeIcons:shared:newTermSvg,
					tooltip: 'New Terminal',
					onClick: local Function(){ termCoord:openShellTab(); }
				) as Node,
				IconButton(
					svg: IdeIcons:shared:scrollLockSvg,
					selected: termCoord:activeScrollLocked(),
					tooltip: 'Scroll Lock',
					onClick: termCoord:toggleActiveScrollLock
				) as Node
			])
		);

		bag:track(
			slot: 'termRev',
			emitter: termCoord:revision(),
			collector: termCoord:revision():collect(onEmit: local Function(Int is _rev){
				reconcilePanes();
			})
		);

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, false, true]),
			children: Array([
				actionBar as Node,
				tabBar as Node,
				termHost as Node
			])
		) as Node;
	}
}
