#! Package base:wardrobe
#! Left "Pinned" favorites sidebar widget for [FileDialog], backed by [FilePinnedLocations].
#! Composes [ScrapButton] items (with an inline Unicode `×` Unpin icon button on user-added pins)
#! inside a standard [ScrollView], plus right-click [MenuContext] and folder drag-and-drop pinning.

Class of SewNode is FilePinnedPane{
	replace [String] is namespace: ['base', 'wardrobe', 'file'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', CursorShape],
		['base', 'sew', Size],
		['base', 'sew', Rect],
		['base', 'sew', Constraints],
		['base', 'sew', Scale],
		['base', 'sew', Column],
		['base', 'sew', Row],
		['base', 'sew', Padding],
		['base', 'fabric', Theme],
		['base', 'fabric', DrawContext],
		['base', 'scrap', ScrapButton],
		['base', 'scrap', ScrapPanel],
		['base', 'scrap', Label],
		['base', 'scrap', ScrollView],
		['base', 'scrap', 'menu', MenuItemConfig],
		['base', 'scrap', 'menu', MenuContext],
		['base', 'wardrobe', 'file', FilePinnedLocations]
	];

	FilePinnedLocations is pinned: FilePinnedLocations();
	MenuContext is contextMenu: MenuContext();
	String is curDir: '.';
	Float is widthPt: 132.0;
	Boolean is dragOver: false;

	Array of ScrapButton is itemButtons: Array();
	Column is listCol: Column(gapPt: 3.0);
	ScrollView is listScroll: ScrollView(child: Column());
	Label is hdrLabel: Label(text: 'Pinned', muted: true);
	Column is rootCol: Column();

	Function is onSelectPin: local Function(String is _path){};
	Function is onPinnedChanged: local Function(){};

	replace Function is init(
		FilePinnedLocations is pinned: FilePinnedLocations(),
		MenuContext is contextMenu: MenuContext(),
		Float is widthPt: 132.0,
		Function is onSelectPin: local Function(String is _path){},
		Function is onPinnedChanged: local Function(){}
	){
		:pinned: pinned;
		:contextMenu: contextMenu;
		:widthPt: widthPt;
		:onSelectPin: onSelectPin;
		:onPinnedChanged: onPinnedChanged;
		:rebuildItems();
	}

	Function is rebuildItems(){
		:itemButtons: Array();
		:listCol: Column(gapPt: 3.0);
		local Int is i: 0;
		while({ i < pinned:names:length() }, {
			local Int is idx: i;
			local String is pinName: pinned:names:get(index: idx);
			local String is pinPath: pinned:paths:get(index: idx);
			local Boolean is isCur: pinPath == curDir;
			local Boolean is canUnpin: !pinned:isDefaultAt(index: idx);

			local Array of SewNode is rowChildren: Array([
				Label(text: pinName, ellipsize: true) as SewNode
			]);
			local Array of Boolean is rowFlex: Array([true]);
			if({ canUnpin }, {
				rowChildren:add(item: ScrapButton(
					label: String:fromCodePoint(code: 215),
					compact: true,
					minWidthPt: 14.0,
					heightPt: 14.0,
					tooltip: 'Unpin',
					onClick: local Function(){
						if({ pinned:removeAt(index: idx) }, {
							pinned:save();
							:rebuildItems();
							local Function is pcb: onPinnedChanged;
							pcb();
							invalidate();
						});
					}
				) as SewNode);
				rowFlex:add(item: false);
			});

			local ScrapButton is btn: ScrapButton(
				hasChild: true,
				expand: true,
				compact: true,
				heightPt: 20.0,
				selected: isCur,
				tooltip: pinPath,
				child: Padding(
					left: activeScale:px(pt: 6.0),
					right: activeScale:px(pt: 3.0),
					top: 0,
					bottom: 0,
					shrinkToChild: false,
					child: Row(children: rowChildren, flexFlags: rowFlex, gapPt: 4.0)
				) as SewNode,
				onClick: local Function(){
					local Function is cb: onSelectPin;
					cb(pinPath);
				}
			);
			:itemButtons:add(item: btn);
			:listCol:addChild(child: btn as SewNode, expand: false);
			i: i + 1;
		});

		:listScroll: ScrollView(child: Padding(padPt: 4.0, shrinkToChild: false, child: listCol));
		:hdrLabel: Label(text: if({ dragOver }, { 'Drop to Pin' }, { 'Pinned' }), muted: !dragOver);
		:rootCol: Column(
			children: Array([
				Padding(left: activeScale:px(pt: 8.0), right: activeScale:px(pt: 6.0), top: activeScale:px(pt: 5.0), bottom: activeScale:px(pt: 4.0), shrinkToChild: false, child: hdrLabel) as SewNode,
				listScroll as SewNode
			]),
			flexFlags: Array([false, true]),
			gapPt: 0.0
		);
		:rootCol:applyTheme(theme: activeTheme);
		:rootCol:setScale(scale: activeScale);
		if({ dirtyListeners:length() > 0 }, {
			:rootCol:bindDirty(cb: dirtyListeners:get(index: 0));
		});
		invalidate();
	}

	Function is setCurDir(String is path){
		if({ curDir != path }, {
			:curDir: path;
			local Int is i: 0;
			while({ i < itemButtons:length() && i < pinned:paths:length() }, {
				itemButtons:get(index: i):setSelected(next: pinned:paths:get(index: i) == curDir);
				i: i + 1;
			});
			invalidate();
		});
	}

	Function is setDragOver(Boolean is over){
		if({ dragOver != over }, {
			:dragOver: over;
			:hdrLabel:text: if({ dragOver }, { 'Drop to Pin' }, { 'Pinned' });
			:hdrLabel:muted: !dragOver;
			invalidate();
		});
	}

	Function of Boolean is hasPoint(Int is x, Int is y){
		local Rect is b: bounds();
		return x >= b:x && x < b:x + b:width && y >= b:y && y < b:y + b:height;
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		rootCol:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		rootCol:setScale(scale: scale);
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		rootCol:bindDirty(cb: cb);
	}

	replace Function of Size is measure(Constraints is c){
		local Int is w: if({ c:maxW < 100000 }, { c:maxW }, { activeScale:px(pt: widthPt) });
		local Int is h: if({ c:maxH >= 100000 }, { activeScale:px(pt: 260.0) }, { c:maxH });
		local Int is outW: c:clampW(w: w);
		local Int is outH: c:clampH(h: h);
		if({ outW > 0 && outH > 0 }, {
			rootCol:measure(c: Constraints(minW: outW, maxW: outW, minH: 0, maxH: outH));
		});
		desiredSize: Size(width: outW, height: outH);
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		local Int is linePx: activeTheme:borderPx(scaleFactor: activeScale:factor);
		local Int is cw: if({ bounds:width > linePx }, { bounds:width - linePx }, { bounds:width });
		rootCol:measure(c: Constraints(minW: cw, maxW: cw, minH: 0, maxH: bounds:height));
		rootCol:arrange(bounds: Rect(x: bounds:x, y: bounds:y, width: cw, height: bounds:height));
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Int is linePx: activeTheme:borderPx(scaleFactor: activeScale:factor);
		local Int is bg: if({ dragOver }, { activeTheme:activeBg }, { activeTheme:menuBg });
		ctx:fillRect(x: b:x, y: b:y, w: b:width, h: b:height, color: bg);
		if({ linePx > 0 }, {
			ctx:fillRect(x: b:x + b:width - linePx, y: b:y, w: linePx, h: b:height, color: activeTheme:toolbarBorder);
		});
		rootCol:paint(ctx: ctx);
	}

	replace Function is clearHover(){
		rootCol:clearHover();
	}

	replace Function of Boolean is onScroll(Int is deltaY){
		return rootCol:onScroll(deltaY: deltaY);
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		return rootCol:onPointerMove(x: x, y: y);
	}

	replace Function of Boolean is onPointerDrag(Int is x, Int is y, Int is mods: 0){
		return rootCol:onPointerDrag(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onPointerUp(Int is x, Int is y){
		return rootCol:onPointerUp(x: x, y: y);
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		return rootCol:onPointerClickMod(x: x, y: y, mods: mods);
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		return rootCol:cursorAt(x: x, y: y);
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		return rootCol:tooltipAt(x: x, y: y);
	}

	local Function of Int is indexAt(Int is x, Int is y){
		local Int is i: 0;
		while({ i < itemButtons:length() }, {
			local Rect is br: itemButtons:get(index: i):bounds();
			if({ x >= br:x && x < br:x + br:width && y >= br:y && y < br:y + br:height }, {
				return i;
			});
			i: i + 1;
		});
		return -1;
	}

	Function of Boolean is openContextMenuAt(Int is x, Int is y){
		local Int is idx: :indexAt(x: x, y: y);
		if({ idx < 0 }, { return false; });
		local Int is count: pinned:names:length();
		local Array of MenuItemConfig is items: Array();
		items:add(item: MenuItemConfig(
			id: 'pin_open',
			label: 'Open',
			onClick: local Function(){
				local Function is cb: onSelectPin;
				cb(pinned:paths:get(index: idx));
			}
		));
		items:add(item: MenuItemConfig(
			id: 'pin_up',
			label: 'Move Up',
			enabled: idx > 0,
			onClick: local Function(){
				if({ pinned:move(fromIdx: idx, toIdx: idx - 1) }, {
					pinned:save();
					:rebuildItems();
					local Function is pcb: onPinnedChanged;
					pcb();
					invalidate();
				});
			}
		));
		items:add(item: MenuItemConfig(
			id: 'pin_down',
			label: 'Move Down',
			enabled: idx + 1 < count,
			onClick: local Function(){
				if({ pinned:move(fromIdx: idx, toIdx: idx + 1) }, {
					pinned:save();
					:rebuildItems();
					local Function is pcb: onPinnedChanged;
					pcb();
					invalidate();
				});
			}
		));
		if({ !pinned:isDefaultAt(index: idx) }, {
			items:add(item: MenuItemConfig(
				id: 'pin_unpin',
				label: 'Unpin',
				onClick: local Function(){
					if({ pinned:removeAt(index: idx) }, {
						pinned:save();
						:rebuildItems();
						local Function is pcb: onPinnedChanged;
						pcb();
						invalidate();
					});
				}
			));
		});
		contextMenu:open(x: x, y: y, items: items);
		return true;
	}
}
