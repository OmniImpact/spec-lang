#! Package base:wardrobe
#! Reusable start-screen / recent-documents view modeled on `specifide`'s welcome card:
#! app icon, title, subtitle, configurable action buttons, optional status text, and a
#! [TableView] of recent items with optional inline `×` remove buttons and right-click removal.

Class of Node is RecentDocumentsView{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'signal', [ListEmitter, SignalBag, StringListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Center, Column, Constraints, Node, Padding, Rect, Row, Size]],
		['base', 'scrap', [Button, ImageSvg, MenuContext, MenuEntry, Panel]],
		['base', 'stitch', Label],
		['base', 'wardrobe', [AboutInfo, RecentAction, TableView]]
	];

	local Node is rootNode: ();
	local TableView is recentTable: ();
	local MenuContext is ctxMenu: ();
	local SignalBag is bag: ();
	local Array of String is currentItems: Array();
	local Boolean is removeEnabled: false;
	local String is removeTooltip: 'Remove from Recent';
	local Function is onRemoveCb: local Function(Int is _idx){};

	## Initializes a [RecentDocumentsView] node.
	##
	## When [title], [subtitle], or [iconSvg] are empty, they are automatically populated
	## from `specbuild`'s bundled [AboutInfo]. Apps that want this view inside a modal
	## window can wrap it in a [Dialog] (typically with `framed: false`).
	##
	## @param title: Optional heading override (defaults to bundled `displayName` / `name`).
	## @param subtitle: Optional subtitle override (defaults to bundled `description`).
	## @param iconSvg: Optional SVG markup override (defaults to bundled `.specbuild/app-icon.svg`).
	## @param actions: Configurable row of [RecentAction] buttons.
	## @param recentHeader: Header text for the recent items column.
	## @param emptyText: Placeholder shown when the recent list is empty.
	## @param removeLabel: Tooltip and context-menu label for removing a recent item.
	## @param itemsEmitter: Optional reactive [ListEmitter] of recent item paths.
	## @param hasItemsEmitter: Set `true` to subscribe to [itemsEmitter].
	## @param items: Initial static list of recent item paths (when not using [itemsEmitter]).
	## @param statusText: Optional reactive [TextEmitter] displayed above the recent table.
	## @param showStatus: Set `true` to display [statusText].
	## @param showRecent: Set `true` (default) to display the recent items [TableView].
	## @param allowRemove: Set `true` to show inline `×` remove buttons and a right-click Remove menu.
	## @param framed: When `true` (default), wraps content in a bordered [Panel] card; set `false` inside a [Dialog].
	## @param widthPt: Preferred card width in points.
	## @param heightPt: Preferred card height in points.
	## @param paddingPt: Inner padding in points.
	## @param onSelect: Callback invoked with the selected row index when a recent item is clicked.
	## @param onRemove: Callback invoked with the row index when a recent item is removed.
	replace Function is init(
		String is title: '',
		String is subtitle: '',
		String is iconSvg: '',
		Array of RecentAction is actions: Array(),
		String is recentHeader: 'Recent Documents',
		String is emptyText: 'No recent documents.',
		String is removeLabel: 'Remove from Recent',
		ListEmitter of String is itemsEmitter: (),
		Boolean is hasItemsEmitter: false,
		StringListEmitter is stringListEmitter: (),
		Boolean is hasStringListEmitter: false,
		Array of String is items: Array(),
		TextEmitter is statusText: (initial: ''),
		Boolean is showStatus: false,
		Boolean is showRecent: true,
		Boolean is allowRemove: true,
		Boolean is framed: true,
		Float is widthPt: 500.0,
		Float is heightPt: 420.0,
		Float is paddingPt: 24.0,
		Function is onSelect: local Function(Int is _idx){},
		Function is onRemove: local Function(Int is _idx){}
	){
		removeEnabled: allowRemove;
		removeTooltip: removeLabel;
		onRemoveCb: onRemove;
		bag: SignalBag();
		ctxMenu: MenuContext();
		currentItems: Array();

		local Array of Node is kids: Array();
		local Array of Boolean is flexFlags: Array();
		appendHeaderKids(title: title, subtitle: subtitle, iconSvg: iconSvg, widthPt: widthPt, kids: kids, flexFlags: flexFlags);
		if { actions:length() > 0 } then {
			kids:add(item: buildActionRow(actions: actions));
			flexFlags:add(item: false);
		}
		if { showStatus } then {
			kids:add(item: Label(text: statusText, muted: true) as Node);
			flexFlags:add(item: false);
		}
		if { showRecent } then {
			buildRecentSection(
				recentHeader: recentHeader, emptyText: emptyText, removeLabel: removeLabel,
				allowRemove: allowRemove, onSelect: onSelect, kids: kids, flexFlags: flexFlags
			);
		}

		local Column is col: (gapPt: 12.0, crossAlign: Align:STRETCH, flexFlags: flexFlags, children: kids);
		if { framed } then {
			rootNode: Panel(paddingPt: paddingPt, widthPt: widthPt, heightPt: heightPt, child: col as Node) as Node;
		} else {
			rootNode: Padding(all: paddingPt, child: col as Node) as Node;
		}
		addChild(child: rootNode);

		if { showRecent } then {
			bindInitialItems(
				itemsEmitter: itemsEmitter, hasItemsEmitter: hasItemsEmitter,
				stringListEmitter: stringListEmitter, hasStringListEmitter: hasStringListEmitter,
				items: items
			);
		}
	}

	local Function is appendHeaderKids(
		String is title,
		String is subtitle,
		String is iconSvg,
		Float is widthPt,
		Array of Node is kids,
		Array of Boolean is flexFlags
	){
		local AboutInfo is info: AboutInfo:fromBundle();
		local String is resTitle: if({ title != '' }, { title }, { info:title() });
		local String is resSub: if({ subtitle != '' }, { subtitle }, { info:description });
		local String is resIcon: if({ iconSvg != '' }, { iconSvg }, { info:iconSvg });

		if { resIcon != '' } then {
			kids:add(item: Center(child: ImageSvg(svg: resIcon, widthPt: 64.0, heightPt: 64.0)) as Node);
			flexFlags:add(item: false);
		}
		if { resTitle != '' } then {
			kids:add(item: Center(child: Label(text: resTitle, sizeMultiplier: 1.5, bold: true)) as Node);
			flexFlags:add(item: false);
		}
		if { resSub != '' } then {
			local Float is subMaxW: if({ widthPt > 64.0 }, { widthPt - 48.0 }, { 360.0 });
			kids:add(item: Center(child: Label(text: resSub, wrap: true, maxWidthPt: subMaxW, muted: true)) as Node);
			flexFlags:add(item: false);
		}
	}

	local Function of Node is buildActionRow(Array of RecentAction is actions){
		local Array of Node is btnKids: Array();
		times actions:length() { (Int is ai)
			local RecentAction is act: actions:get(index: ai);
			btnKids:add(item: Button(
				label: act:label,
				selected: act:primary,
				padXPt: 18.0,
				padYPt: 6.0,
				onClick: act:onClick
			) as Node);
		}
		return Center(child: Row(gapPt: 12.0, children: btnKids)) as Node;
	}

	local Function is buildRecentSection(
		String is recentHeader,
		String is emptyText,
		String is removeLabel,
		Boolean is allowRemove,
		Function is onSelect,
		Array of Node is kids,
		Array of Boolean is flexFlags
	){
		if { allowRemove } then {
			ctxMenu:registerShared();
		}
		local Array of String is cols: if({ allowRemove }, { Array([recentHeader, '']) }, { Array([recentHeader]) });
		local Array of Float is colWs: if({ allowRemove }, { Array([380.0, 34.0]) }, { Array([414.0]) });
		local MenuContext is menuRef: ctxMenu;
		local RecentDocumentsView is selfRef: :;
		recentTable: TableView(
			columns: cols,
			colWidthsPt: colWs,
			flexCol: 0,
			sortable: false,
			expand: true,
			rowHeightPt: 26.0,
			emptyText: emptyText,
			onSelect: onSelect,
			onRightClickRow: local Function(Int is idx, Int is x, Int is y){
				if { !allowRemove } then { return; }
				menuRef:open(
					x: x,
					y: y,
					items: Array([
						MenuEntry(
							label: removeLabel,
							onSelect: local Function(){
								selfRef:triggerRemove(idx: idx);
							}
						)
					])
				);
			}
		);
		kids:add(item: recentTable as Node);
		flexFlags:add(item: true);
		if { allowRemove } then {
			kids:add(item: ctxMenu as Node);
			flexFlags:add(item: false);
		}
	}

	local Function is bindInitialItems(
		ListEmitter of String is itemsEmitter,
		Boolean is hasItemsEmitter,
		StringListEmitter is stringListEmitter,
		Boolean is hasStringListEmitter,
		Array of String is items
	){
		if { hasItemsEmitter } then {
			local RecentDocumentsView is selfRef: :;
			bag:track(
				slot: 'recent',
				emitter: itemsEmitter,
				collector: itemsEmitter:collect(onEmit: local Function([String] is next){
					selfRef:setItemsList(next: next);
				})
			);
			return;
		}
		if { hasStringListEmitter } then {
			local RecentDocumentsView is selfRef: :;
			bag:track(
				slot: 'recent',
				emitter: stringListEmitter,
				collector: stringListEmitter:collect(onEmit: local Function(Array of String is next){
					selfRef:setItems(next: next);
				})
			);
			return;
		}
		setItems(next: items);
	}

	local Function is triggerRemove(Int is idx){
		onRemoveCb(idx);
	}

	## Updates the displayed recent items from a `[String]` list.
	Function is setItemsList([String] is next){
		local Array of String is arr: Array();
		times next:length() { (Int is i)
			arr:add(item: next:get(index: i));
		}
		setItems(next: arr);
	}

	## Updates the displayed recent items from an [Array] of paths.
	Function is setItems(Array of String is next){
		currentItems: next;
		local Array of Array of String is rows: Array();
		times next:length() { (Int is i)
			if { removeEnabled } then {
				rows:add(item: Array([next:get(index: i), '']));
			} else {
				rows:add(item: Array([next:get(index: i)]));
			}
		}
		recentTable:setSelectedIndex(index: -1);
		recentTable:setRows(next: rows);
		if { removeEnabled } then {
			local RecentDocumentsView is selfRef: :;
			times next:length() { (Int is i)
				local Int is rowIdx: i;
				local Button is removeBtn: (
					label: '×',
					compact: true,
					padXPt: 6.0,
					padYPt: 2.0,
					onClick: local Function(){
						selfRef:triggerRemove(idx: rowIdx);
					}
				);
				removeBtn:tooltip: removeTooltip;
				recentTable:setCellWidget(
					row: i,
					col: 1,
					widget: Center(child: removeBtn as Node) as Node,
					sortKey: '',
					sortNum: 0,
					hasSortNum: false
				);
			}
		}
		recentTable:markLayoutDirty();
		recentTable:invalidate();
	}

	## Returns the number of recent items currently displayed.
	Function of Int is itemCount(){
		return currentItems:length();
	}

	replace Function of Size is onMeasure(Constraints is c){
		return rootNode:measure(c: c);
	}

	replace Function is onArrange(Rect is bounds){
		rootNode:arrange(bounds: bounds);
	}

	replace Function is onDispose(){
		bag:clear();
		ctxMenu:dispose();
	}
}
