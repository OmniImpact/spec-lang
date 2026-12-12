#! Package specdraw:view
#! Pure CIMV Welcome dialog displayed over the main window on startup.

## Declarative Welcome dialog hoisted onto [IWelcomeCoordinator].
Class of Dialog is WelcomeDialogView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Center, Column, Node, Padding, Row]],
		['base', 'stitch', [Button, Dialog, Label, Panel, ScrollView]],
		['specdraw', 'util', [SpecDrawConsts, SpecDrawStrings]],
		['specdraw', 'coordinator', 'interfaces', IWelcomeCoordinator]
	];

	replace Function is init(IWelcomeCoordinator is coord){
		title: SpecDrawStrings:WELCOME_TITLE;
		open: coord:isOpen();
		widthPt: 480.0;
		heightPt: 380.0;
		hasContent: true;
		content: Padding(
			all: 16.0,
			child: Column(
				gapPt: 12.0,
				children: Array([
					Label(text: SpecDrawStrings:WELCOME_TITLE, bold: true),
					Label(text: SpecDrawStrings:WELCOME_SUBTITLE, muted: true),
					Row(
						gapPt: 10.0,
						children: Array([
							Button(label: SpecDrawStrings:ITEM_NEW, onClick: coord:newDrawing),
							Button(label: SpecDrawStrings:ITEM_OPEN, onClick: coord:requestOpen)
						])
					),
					Label(text: SpecDrawStrings:ITEM_OPEN_RECENT, bold: true),
					buildRecentList(coord: coord),
					Center(child: Button(label: SpecDrawStrings:DIALOG_CLOSE, onClick: coord:close))
				])
			)
		);
	}

	local Function of Node is buildRecentList(IWelcomeCoordinator is coord){
		local Array of Node is rows: Array();
		rows:add(item: Label(text: SpecDrawStrings:RECENT_EMPTY, muted: true, visible: coord:isRecentEmpty()) as Node);
		local Int is i: 0;
		while { i < SpecDrawConsts:MAX_RECENT_FILES } {
			local Int is capIdx: i;
			rows:add(item: Row(
				visible: coord:recentSlotVisible(index: capIdx),
				gapPt: 4.0,
				flexFlags: Array([true, false]),
				children: Array([
					Button(
						label: coord:recentSlotLabel(index: capIdx),
						compact: true,
						expand: true,
						onClick: local Function(){ coord:openRecentAt(index: capIdx); }
					),
					Button(
						label: 'X',
						compact: true,
						onClick: local Function(){ coord:removeRecentAt(index: capIdx); }
					)
				])
			));
			i: i + 1;
		}
		return Panel(
			widthPt: 440.0,
			heightPt: 170.0,
			paddingPt: 6.0,
			child: ScrollView(
				compact: true,
				child: Column(
					gapPt: 4.0,
					children: rows
				)
			)
		);
	}
}
