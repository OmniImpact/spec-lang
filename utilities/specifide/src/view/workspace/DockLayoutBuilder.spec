#! Package specifide:view:workspace
#! Reusable dock-zone layout builder managing the 10 [TabToolbarContainer] regions and `1em` drag slots.

## Builds the 10-zone dockable workspace layout and keeps empty drag targets thin (`1em`).
Class is DockLayoutBuilder{
	replace [String] is namespace: ['specifide', 'view', 'workspace'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, SignalBag]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [GridFlexH, GridFlexPanel, GridFlexV, Node]],
		['base', 'scrap', [MenuBar, TabToolbarContainer, TabToolbarGroup]],
		['specifide', 'view', 'workspace', ToolPanelDescriptor]
	];

	local SignalBag is bag;

	## Initializes [DockLayoutBuilder] tracking subscriptions in [bag].
	replace Function is init(SignalBag is bag){
		:bag: bag;
	}

	local Function of Float is dragSlotEmPt(TabToolbarContainer is dock){
		local Float is em: dock:activeTheme:sizes:baseTextPt;
		return if({ em > 0.0 }, { em }, { 13.0 });
	}

	local Function is applyPanelSlotSize(
		GridFlexPanel is panel,
		Boolean is thin,
		Float is emPt,
		Float is origSize,
		Float is origMin,
		Boolean is origFlex,
		TabToolbarContainer is owner
	){
		if { thin } then {
			panel:flex: false;
			panel:sizePt: emPt;
			panel:minSizePt: emPt;
		} else {
			panel:flex: origFlex;
			panel:sizePt: origSize;
			panel:minSizePt: origMin;
		}
		owner:markLayoutDirty();
	}

	local Function is bindDockSlotSizing(TabToolbarContainer is dock, GridFlexPanel is panel){
		local Float is origSize: panel:sizePt;
		local Float is origMin: panel:minSizePt;
		local Boolean is origFlex: panel:flex;
		bag:track(
			slot: "{{dock:containerId}}SlotSize",
			emitter: dock:emptyDragSlotSignal,
			collector: dock:emptyDragSlotSignal:collect(onEmit: local Function(Boolean is thin){
				applyPanelSlotSize(
					panel: panel,
					thin: thin,
					emPt: dragSlotEmPt(dock: dock),
					origSize: origSize,
					origMin: origMin,
					origFlex: origFlex,
					owner: dock
				);
			})
		);
	}

	local Function of Boolean is pairIsDragOnly(TabToolbarContainer is a, TabToolbarContainer is b){
		local Boolean is aDrag: a:emptyDragSlotSignal:current();
		local Boolean is bDrag: b:emptyDragSlotSignal:current();
		local Boolean is aReal: a:visibleSignal:current() && !aDrag;
		local Boolean is bReal: b:visibleSignal:current() && !bDrag;
		return (aDrag || bDrag) && !aReal && !bReal;
	}

	local Function is bindPairSlotSizing(
		TabToolbarContainer is first,
		TabToolbarContainer is second,
		GridFlexPanel is panel
	){
		local Float is origSize: panel:sizePt;
		local Float is origMin: panel:minSizePt;
		local Boolean is origFlex: panel:flex;
		local Function is update: local Function(Boolean is _v){
			applyPanelSlotSize(
				panel: panel,
				thin: pairIsDragOnly(a: first, b: second),
				emPt: dragSlotEmPt(dock: first),
				origSize: origSize,
				origMin: origMin,
				origFlex: origFlex,
				owner: first
			);
		};
		bag:track(
			slot: "{{first:containerId}}PairSizeA",
			emitter: first:emptyDragSlotSignal,
			collector: first:emptyDragSlotSignal:collect(onEmit: update)
		);
		bag:track(
			slot: "{{second:containerId}}PairSizeB",
			emitter: second:emptyDragSlotSignal,
			collector: second:emptyDragSlotSignal:collect(onEmit: update)
		);
	}

	local Function of BoolEmitter is combineDockVisibility(TabToolbarContainer is first, TabToolbarContainer is second){
		local BoolEmitter is combined: (initial: first:visibleSignal:current() || second:visibleSignal:current());
		bag:track(
			slot: "{{first:containerId}}Vis",
			emitter: first:visibleSignal,
			collector: first:visibleSignal:collect(onEmit: local Function(Boolean is _v){
				combined:emit(value: first:visibleSignal:current() || second:visibleSignal:current());
			})
		);
		bag:track(
			slot: "{{second:containerId}}Vis",
			emitter: second:visibleSignal,
			collector: second:visibleSignal:collect(onEmit: local Function(Boolean is _v){
				combined:emit(value: first:visibleSignal:current() || second:visibleSignal:current());
			})
		);
		return combined;
	}

	local Function of Node is dockSplitV(TabToolbarContainer is topDock, TabToolbarContainer is botDock){
		return GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 90.0, flex: true, visible: topDock:visibleSignal, child: topDock),
				GridFlexPanel(minSizePt: 90.0, flex: true, visible: botDock:visibleSignal, child: botDock)
			])
		) as Node;
	}

	local Function of Node is dockSplitH(TabToolbarContainer is leftDock, TabToolbarContainer is rightDock){
		return GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 120.0, flex: true, visible: leftDock:visibleSignal, child: leftDock),
				GridFlexPanel(minSizePt: 120.0, flex: true, visible: rightDock:visibleSignal, child: rightDock)
			])
		) as Node;
	}

	local Function of GridFlexPanel is singleEdgePanel(
		TabToolbarContainer is dock,
		Float is sizePt,
		Float is minSizePt,
		Float is maxSizePt
	){
		local GridFlexPanel is panel: (
			sizePt: sizePt,
			minSizePt: minSizePt,
			maxSizePt: maxSizePt,
			flex: false,
			visible: dock:visibleSignal,
			child: dock
		);
		bindDockSlotSizing(dock: dock, panel: panel);
		return panel;
	}

	local Function of GridFlexPanel is pairedRegionPanel(
		TabToolbarContainer is first,
		TabToolbarContainer is second,
		Boolean is vertical,
		Float is sizePt,
		Float is minSizePt,
		Float is maxSizePt
	){
		local Node is split: if({ vertical }, { dockSplitV(topDock: first, botDock: second) }, { dockSplitH(leftDock: first, rightDock: second) });
		local GridFlexPanel is panel: (
			sizePt: sizePt,
			minSizePt: minSizePt,
			maxSizePt: maxSizePt,
			flex: false,
			visible: combineDockVisibility(first: first, second: second),
			child: split
		);
		bindPairSlotSizing(first: first, second: second, panel: panel);
		return panel;
	}

	## Selects the tab matching [toolId] inside whichever container currently owns it.
	held Function is selectTool(TabToolbarGroup is tbGroup, String is toolId){
		if { toolId == '' } then { return; }
		times tbGroup:containers:length() { (Int is ci)
			local TabToolbarContainer is c: tbGroup:containers:get(index: ci);
			times c:toolbars:length() { (Int is ti)
				if { c:toolbars:get(index: ti):id == toolId } then {
					c:selectToolbarById(id: toolId);
					return;
				}
			}
		}
	}

	## Applies [visible] state for [desc] within [tbGroup], syncing its menu checkbox and container attachment.
	held Function is applyToolVisibility(
		TabToolbarGroup is tbGroup,
		MenuBar is topBar,
		ToolPanelDescriptor is desc,
		Boolean is visible
	){
		desc:menuItem:checked: visible;
		topBar:invalidate();
		local Int is foundIdx: -1;
		times tbGroup:containers:length() { (Int is ci)
			local TabToolbarContainer is c: tbGroup:containers:get(index: ci);
			times c:toolbars:length() { (Int is ti)
				if { c:toolbars:get(index: ti):id == desc:id } then {
					foundIdx: ci;
				}
			}
		}
		if { !visible } then {
			if { foundIdx >= 0 } then {
				local TabToolbarContainer is cur: tbGroup:containers:get(index: foundIdx);
				desc:lastContainerId: cur:containerId;
				cur:detachToolbarById(id: desc:id);
			}
			return;
		}
		if { foundIdx >= 0 } then {
			local TabToolbarContainer is owner: tbGroup:containers:get(index: foundIdx);
			desc:lastContainerId: owner:containerId;
			owner:selectToolbarById(id: desc:id);
			return;
		}
		local Int is dstIdx: tbGroup:findContainerIndex(containerId: desc:lastContainerId);
		if { dstIdx < 0 } then {
			dstIdx: tbGroup:findContainerIndex(containerId: desc:defaultContainerId);
		}
		if { dstIdx >= 0 } then {
			tbGroup:containers:get(index: dstIdx):attachToolbar(toolbar: desc:toolbar, index: -1, selectIt: true);
		}
	}

	## Builds the nested dockable workspace layout wrapping [tabArea] and registering all 10 [docks].
	Function of Node is build(Array of TabToolbarContainer is docks, Node is tabArea){
		local TabToolbarContainer is outerLeft: docks:get(index: 0);
		local TabToolbarContainer is innerLeftTop: docks:get(index: 1);
		local TabToolbarContainer is innerLeftBot: docks:get(index: 2);
		local TabToolbarContainer is centerBotLeft: docks:get(index: 3);
		local TabToolbarContainer is centerBotRight: docks:get(index: 4);
		local TabToolbarContainer is innerRightTop: docks:get(index: 5);
		local TabToolbarContainer is innerRightBot: docks:get(index: 6);
		local TabToolbarContainer is outerRight: docks:get(index: 7);
		local TabToolbarContainer is innerBottom: docks:get(index: 8);
		local TabToolbarContainer is outerBottom: docks:get(index: 9);

		local Node is centerCol: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 160.0, flex: true, child: tabArea),
				pairedRegionPanel(first: centerBotLeft, second: centerBotRight, vertical: false, sizePt: 150.0, minSizePt: 80.0, maxSizePt: 360.0)
			])
		) as Node;
		local Node is mainRow: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				pairedRegionPanel(first: innerLeftTop, second: innerLeftBot, vertical: true, sizePt: 220.0, minSizePt: 120.0, maxSizePt: 420.0),
				GridFlexPanel(minSizePt: 260.0, flex: true, child: centerCol),
				pairedRegionPanel(first: innerRightTop, second: innerRightBot, vertical: true, sizePt: 260.0, minSizePt: 160.0, maxSizePt: 460.0)
			])
		) as Node;
		local Node is middleArea: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 180.0, flex: true, child: mainRow),
				singleEdgePanel(dock: innerBottom, sizePt: 140.0, minSizePt: 80.0, maxSizePt: 340.0)
			])
		) as Node;
		local Node is upperArea: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				singleEdgePanel(dock: outerLeft, sizePt: 200.0, minSizePt: 120.0, maxSizePt: 380.0),
				GridFlexPanel(minSizePt: 300.0, flex: true, child: middleArea),
				singleEdgePanel(dock: outerRight, sizePt: 200.0, minSizePt: 120.0, maxSizePt: 380.0)
			])
		) as Node;
		return GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 220.0, flex: true, child: upperArea),
				singleEdgePanel(dock: outerBottom, sizePt: 140.0, minSizePt: 80.0, maxSizePt: 340.0)
			])
		) as Node;
	}
}
