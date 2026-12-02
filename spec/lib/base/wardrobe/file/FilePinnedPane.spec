#! Package base:wardrobe:file
#! Left "Pinned" favorites sidebar widget for [FileDialog], backed by [FilePinnedLocations].

Class of Node is FilePinnedPane{
	replace [String] is namespace: ['base', 'wardrobe', 'file'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', 'layout', [Node, Size, Constraints, Rect, Column, Row, Padding]],
		['base', 'scrap', [Button, Label, MenuContext, MenuEntry, ParsedEvent, ScrollView]],
		['base', 'wardrobe', 'file', FilePinnedLocations]
	];

	FilePinnedLocations is pinned: FilePinnedLocations();
	String is curDir: '.';
	Float is widthPt: 132.0;
	Boolean is dragOver: false;

	Array of Button is itemButtons: Array();
	Column is listCol: Column(gapPt: 3.0);
	ScrollView is listScroll: ScrollView();
	Label is hdrLabel: Label();
	Column is rootCol: Column(gapPt: 0.0);

	Function is onSelectPin: local Function(String is _path){};
	Function is onPinnedChanged: local Function(){};

	replace Function is init(
		FilePinnedLocations is pinned: FilePinnedLocations(),
		Float is widthPt: 132.0,
		Function is onSelectPin: local Function(String is _path){},
		Function is onPinnedChanged: local Function(){}
	){
		:pinned: pinned;
		:widthPt: widthPt;
		:onSelectPin: onSelectPin;
		:onPinnedChanged: onPinnedChanged;
		:rebuildItems();
	}

	Function is rebuildItems(){
		:clearChildren();
		:itemButtons: Array();
		:listCol: Column(gapPt: 3.0);
		local Int is i: 0;
		while({ i < :pinned:names:length() }, {
			local Int is idx: i;
			local String is pinName: :pinned:names:get(index: idx);
			local String is pinPath: :pinned:paths:get(index: idx);
			local Boolean is isCur: pinPath == :curDir;
			local Boolean is canUnpin: !:pinned:isDefaultAt(index: idx);

			local Button is btn: Button(
				label: pinName,
				compact: true,
				selected: isCur,
				onClick: local Function(){
					local Function is cb: :onSelectPin;
					cb(pinPath);
				}
			);
			btn:tooltip: pinPath;
			:itemButtons:add(item: btn);

			if({ canUnpin }, {
				local Button is unpinBtn: Button(
					label: '×',
					compact: true,
					padXPt: 3.0,
					padYPt: 0.0,
					onClick: local Function(){
						if({ :pinned:removeAt(index: idx) }, {
							:pinned:save();
							:rebuildItems();
							local Function is pcb: :onPinnedChanged;
							pcb();
						});
					}
				);
				unpinBtn:tooltip: 'Unpin';
				:listCol:addChild(child: Row(gapPt: 2.0, flexFlags: Array([true, false]), children: Array([btn, unpinBtn])));
			}, {
				:listCol:addChild(child: btn);
			});
			i: i + 1;
		});

		:listScroll: ScrollView(child: Padding(all: 4.0, child: :listCol), compact: true, showEndCaps: true, showJumpButtons: true);
		:hdrLabel: Label(text: if({ :dragOver }, { 'Drop to Pin' }, { 'Pinned' }), muted: !:dragOver, bold: true);
		:rootCol: Column(
			gapPt: 0.0,
			flexFlags: Array([false, true]),
			children: Array([
				Padding(top: 5.0, right: 6.0, bottom: 4.0, left: 8.0, child: :hdrLabel),
				:listScroll
			])
		);
		:addChild(child: :rootCol);
		:rootCol:applyTheme(theme: :activeTheme);
		:rootCol:setScale(scale: :activeScale);
		:markLayoutDirty();
	}

	Function is setCurDir(String is path){
		if({ :curDir != path }, {
			:curDir: path;
			local Int is i: 0;
			while({ i < :itemButtons:length() && i < :pinned:paths:length() }, {
				:itemButtons:get(index: i):selected: (:pinned:paths:get(index: i) == :curDir);
				i: i + 1;
			});
			:markLayoutDirty();
		});
	}

	Function is setDragOver(Boolean is over){
		if({ :dragOver != over }, {
			:dragOver: over;
			:hdrLabel:setText(next: if({ :dragOver }, { 'Drop to Pin' }, { 'Pinned' }));
			:hdrLabel:muted: !:dragOver;
		});
	}

	Function of Boolean is hasPoint(Int is x, Int is y){
		return :containsPoint(x: x, y: y);
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is w: if({ c:maxW < 100000 }, { c:maxW }, { :px(pt: :widthPt * :activeTheme:sizes:uiScaleFactor) });
		local Int is h: if({ c:maxH >= 100000 }, { :px(pt: 260.0 * :activeTheme:sizes:uiScaleFactor) }, { c:maxH });
		local Int is outW: c:clampW(w: w);
		local Int is outH: c:clampH(h: h);
		if({ outW > 0 && outH > 0 }, {
			:rootCol:measure(c: Constraints(minW: outW, maxW: outW, minH: 0, maxH: outH));
		});
		return Size(width: outW, height: outH);
	}

	replace Function is onArrange(Rect is bounds){
		local Int is linePx: :px(pt: 1.0 * :activeTheme:sizes:uiScaleFactor);
		if({ linePx < 1 }, { linePx: 1; });
		local Int is cw: if({ bounds:width > linePx }, { bounds:width - linePx }, { bounds:width });
		:rootCol:measure(c: Constraints(minW: cw, maxW: cw, minH: 0, maxH: bounds:height));
		:rootCol:arrange(bounds: Rect(x: bounds:x, y: bounds:y, width: cw, height: bounds:height));
	}

	replace Function is onPaint(DrawContext is ctx){
		if({ :bounds:width <= 0 || :bounds:height <= 0 }, { return; });
		local Int is linePx: :px(pt: 1.0 * :activeTheme:sizes:uiScaleFactor);
		if({ linePx < 1 }, { linePx: 1; });
		local Color is baseBg: :activeTheme:panel:background:fill:baseColorA();
		local Int is bg: if({ :dragOver }, { :activeTheme:effects:active:applyToColor(c: baseBg):toArgb() }, { baseBg:toArgb() });
		ctx:fillRect(x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, color: bg);
		if({ linePx > 0 }, {
			ctx:fillRect(x: :bounds:x + :bounds:width - linePx, y: :bounds:y, w: linePx, h: :bounds:height, color: :activeTheme:panel:edge:color:toArgb());
		});
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 2 && pe:isRightButton() && !pe:pressed && :containsPoint(x: pe:x, y: pe:y) }, {
			local Int is i: 0;
			while({ i < :itemButtons:length() && i < :pinned:paths:length() }, {
				local Button is btn: :itemButtons:get(index: i);
				if({ btn:containsPoint(x: pe:x, y: pe:y) }, {
					local Int is idx: i;
					local Int is count: :pinned:names:length();
					local String is pinPath: :pinned:paths:get(index: idx);
					local Array of MenuEntry is items: Array([
						MenuEntry(label: 'Open', onSelect: local Function(){
							local Function is cb: :onSelectPin;
							cb(pinPath);
						}),
						MenuEntry(label: 'Move Up', enabled: idx > 0, onSelect: local Function(){
							if({ :pinned:move(fromIdx: idx, toIdx: idx - 1) }, {
								:pinned:save();
								:rebuildItems();
								local Function is pcb: :onPinnedChanged;
								pcb();
							});
						}),
						MenuEntry(label: 'Move Down', enabled: idx + 1 < count, onSelect: local Function(){
							if({ :pinned:move(fromIdx: idx, toIdx: idx + 1) }, {
								:pinned:save();
								:rebuildItems();
								local Function is pcb: :onPinnedChanged;
								pcb();
							});
						})
					]);
					if({ !:pinned:isDefaultAt(index: idx) }, {
						items:add(item: MenuEntry(label: 'Unpin', onSelect: local Function(){
							if({ :pinned:removeAt(index: idx) }, {
								:pinned:save();
								:rebuildItems();
								local Function is pcb: :onPinnedChanged;
								pcb();
							});
						}));
					});
					MenuContext:openShared(x: pe:x, y: pe:y, items: items);
					return true;
				});
				i: i + 1;
			});
		});
		return false;
	}
}
