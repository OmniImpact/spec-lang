#! Package specdocbrowser:view
#! Pure empty-state welcome screen with Open Project button and Recent Projects list.

Class is WelcomeView{
	replace [String] is namespace: ['specdocbrowser', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Align, Center, Column, Padding]],
		['base', 'scrap', [Button, ImageSvg, Label, Line, Panel, ScrollView]],
		['specdocbrowser', 'util', [BrowserIcons, BrowserStrings]]
	];

	Node is rootNode: Node();
	Column is recentCol: Column(gapPt: 4.0, crossAlign: Align:STRETCH);
	Label is recentHeader: Label(text: BrowserStrings:RECENT_PROJECTS_HEADER, bold: true, muted: true);

	local Function of Button is makeRecentButton(String is dirPath, Function is onPickRecent){
		return Button(
			label: dirPath,
			compact: true,
			expand: true,
			padXPt: 10.0,
			padYPt: 4.0,
			onClick: {
				onPickRecent(dirPath);
			}
		);
	}

	## Rebuilds the Recent Projects button list from [recentDirs].
	Function is syncRecent(Array of String is recentDirs, Function is onPickRecent){
		local Array of Node is kids: Array();
		if({ recentDirs:length() == 0 }, {
			:recentHeader:setVisible(next: false);
			kids:add(item: Label(text: BrowserStrings:NO_RECENT_PROJECTS, sizeMultiplier: 0.9, muted: true) as Node);
		}, {
			:recentHeader:setVisible(next: true);
			local Int is i: 0;
			while({ i < recentDirs:length() }, {
				kids:add(item: :makeRecentButton(
					dirPath: recentDirs:get(index: i),
					onPickRecent: onPickRecent
				) as Node);
				i: i + 1;
			});
		});
		:recentCol:setChildren(children: kids);
	}

	## Builds a [WelcomeView] bound to [onOpenProject] and [onPickRecent].
	held Function of WelcomeView is build(
		Array of String is recentDirs,
		Function is onOpenProject,
		Function is onPickRecent
	){
		local WelcomeView is out: WelcomeView();
		local Button is openBtn: Button(
			label: BrowserStrings:BTN_OPEN_PROJECT,
			selected: true,
			padXPt: 20.0,
			padYPt: 6.0,
			onClick: onOpenProject
		);

		local ScrollView is recentScroll: ScrollView(
			child: out:recentCol,
			showEndCaps: false,
			showJumpButtons: false
		);

		local Column is cardCol: Column(
			gapPt: 10.0,
			crossAlign: Align:CENTER,
			flexFlags: Array([false, false, false, false, false, false, true]),
			children: Array([
				Center(
					child: ImageSvg(
						svg: BrowserIcons:shared:appIcon,
						widthPt: 64.0,
						heightPt: 64.0
					)
				) as Node,
				Center(
					child: Label(text: BrowserStrings:APP_TITLE, sizeMultiplier: 1.5, bold: true)
				) as Node,
				Center(
					child: Label(
						text: BrowserStrings:WELCOME_SUBTITLE,
						wrap: true,
						maxWidthPt: 420.0,
						muted: true
					)
				) as Node,
				Center(
					child: Padding(top: 4.0, bottom: 6.0, child: openBtn)
				) as Node,
				Line(orientation: Line:HORIZONTAL, thicknessPt: 1.0) as Node,
				out:recentHeader as Node,
				recentScroll as Node
			])
		);

		local Panel is card: Panel(
			child: cardCol,
			widthPt: 480.0,
			heightPt: 420.0,
			paddingPt: 24.0
		);
		out:rootNode: Center(child: card) as Node;
		out:syncRecent(recentDirs: recentDirs, onPickRecent: onPickRecent);
		return out;
	}
}
