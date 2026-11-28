#! Package base:wardrobe
#! Left "Pinned" favorites sidebar widget for [FileDialog], backed by [FilePinnedLocations].
#! Supports button-styled items, hover unpin (`x`), right-click context menu (Open/Move/Unpin),
#! vertical scrolling, and folder drag-and-drop pinning.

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
		['base', 'fabric', Theme],
		['base', 'fabric', FillStyle],
		['base', 'fabric', DrawContext],
		['base', 'scrap', 'menu', MenuItemConfig],
		['base', 'scrap', 'menu', MenuItemKind],
		['base', 'scrap', 'menu', MenuContext],
		['base', 'wardrobe', 'file', FilePinnedLocations]
	];

	FilePinnedLocations is pinned: FilePinnedLocations();
	MenuContext is contextMenu: MenuContext();
	String is curDir: '.';
	Float is widthPt: 156.0;
	Boolean is dragOver: false;
	Int is hoverIdx: -1;
	Boolean is hoverRemove: false;
	Int is scrollY: 0;
	Int is maxScrollY: 0;

	Function is onSelectPin: local Function(String is _path){};
	Function is onPinnedChanged: local Function(){};

	replace Function is init(
		FilePinnedLocations is pinned: FilePinnedLocations(),
		MenuContext is contextMenu: MenuContext(),
		Float is widthPt: 156.0,
		Function is onSelectPin: local Function(String is _path){},
		Function is onPinnedChanged: local Function(){}
	){
		:pinned: pinned;
		:contextMenu: contextMenu;
		:widthPt: widthPt;
		:onSelectPin: onSelectPin;
		:onPinnedChanged: onPinnedChanged;
	}

	Function is setCurDir(String is path){
		if({ curDir != path }, {
			:curDir: path;
			invalidate();
		});
	}

	Function is setDragOver(Boolean is over){
		if({ dragOver != over }, {
			:dragOver: over;
			invalidate();
		});
	}

	Function of Boolean is hasPoint(Int is x, Int is y){
		local Rect is b: bounds();
		return x >= b:x && x < b:x + b:width && y >= b:y && y < b:y + b:height;
	}

	local Function of Int is fontPx(){
		local Int is px: activeScale:px(pt: activeTheme:scaledTextPt(defaultPt: 14.5));
		return if({ px < 10 }, { 10 }, { px });
	}

	local Function of Int is headerHeightPx(){
		return activeScale:px(pt: 28.0);
	}

	local Function of Int is rowHeightPx(){
		return activeScale:px(pt: 28.0);
	}

	local Function is recomputeScroll(){
		local Rect is b: bounds();
		local Int is bodyH: b:height - :headerHeightPx();
		if({ bodyH < 0 }, { bodyH: 0; });
		local Int is contentH: pinned:names:length() * :rowHeightPx();
		:maxScrollY: if({ contentH > bodyH }, { contentH - bodyH }, { 0 });
		if({ scrollY > maxScrollY }, { :scrollY: maxScrollY; });
		if({ scrollY < 0 }, { :scrollY: 0; });
	}

	replace Function of Size is measure(Constraints is c){
		local Int is w: activeScale:px(pt: widthPt);
		if({ c:maxW < w * 2 }, { w: 0; });
		local Int is h: if({ c:maxH >= 100000 }, { activeScale:px(pt: 260.0) }, { c:maxH });
		desiredSize: Size(width: c:clampW(w: w), height: c:clampH(h: h));
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		:recomputeScroll();
	}

	replace Function of CursorShape is cursorAt(Int is _x, Int is _y){
		if({ hoverIdx >= 0 }, { return CursorShape:POINTER; });
		return CursorShape:DEFAULT;
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Int is linePx: activeTheme:borderPx(scaleFactor: activeScale:factor);
		local Int is btnPx: activeTheme:buttonBorderPx(scaleFactor: activeScale:factor);
		local Int is radPx: activeScale:px(pt: activeTheme:buttonCornerRadiusPt);
		local Int is hdrH: :headerHeightPx();
		local Int is rowH: :rowHeightPx();
		local Int is padX: activeScale:px(pt: 10.0);
		local Int is fpx: :fontPx();
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);

		local Int is bg: if({ dragOver }, { activeTheme:activeBg }, { activeTheme:menuBg });
		ctx:fillRect(x: b:x, y: b:y, w: b:width, h: b:height, color: bg);
		if({ linePx > 0 }, {
			ctx:fillRect(x: b:x + b:width - linePx, y: b:y, w: linePx, h: b:height, color: activeTheme:toolbarBorder);
		});

		ctx:drawText(
			x: b:x + padX,
			y: b:y + (hdrH - th) / 2,
			text: if({ dragOver }, { 'Drop to Pin' }, { 'Pinned' }),
			color: if({ dragOver }, { activeTheme:textPrimary }, { activeTheme:textMuted }),
			pixelHeight: fpx
		);
		if({ linePx > 0 }, {
			ctx:fillRect(x: b:x, y: b:y + hdrH - linePx, w: b:width - linePx, h: linePx, color: activeTheme:toolbarBorder);
		});

		local Int is bodyY: b:y + hdrH;
		local Int is bodyH: if({ b:height > hdrH }, { b:height - hdrH }, { 0 });
		local Int is rmW: activeScale:px(pt: 18.0);

		ctx:setClip(x: b:x, y: bodyY, w: b:width - linePx, h: bodyH);
		local Int is i: 0;
		while({ i < pinned:names:length() }, {
			local Int is ry: bodyY + i * rowH - scrollY;
			if({ ry + rowH >= bodyY && ry < b:y + b:height }, {
				local Boolean is isCur: pinned:paths:get(index: i) == curDir;
				local Boolean is isHov: hoverIdx == i;
				local Boolean is canRm: !pinned:isDefaultAt(index: i);
				local Int is rx: b:x + activeScale:px(pt: 4.0);
				local Int is rw: b:width - linePx - activeScale:px(pt: 8.0);
				local Int is rh: rowH - activeScale:px(pt: 4.0);
				local Int is rTop: ry + activeScale:px(pt: 2.0);

				local FillStyle is fill: activeTheme:resolveButtonFill(
					enabled: true,
					selected: isCur,
					hovered: isHov,
					focused: false
				);
				ctx:fillRoundRectStyled(x: rx, y: rTop, w: rw, h: rh, radius: radPx, fill: fill);
				if({ btnPx > 0 }, {
					local Int is bCol: if({ isCur }, { activeTheme:textAccent }, { activeTheme:buttonBorder });
					ctx:strokeRoundRect(x: rx, y: rTop, w: rw, h: rh, radius: radPx, color: bCol, thickness: btnPx);
				});

				local Int is textMaxW: if({ canRm && isHov }, { rw - padX - rmW }, { rw - padX });
				ctx:setClip(x: rx + activeScale:px(pt: 6.0), y: ry, w: textMaxW, h: rowH);
				ctx:drawText(
					x: rx + activeScale:px(pt: 6.0),
					y: ry + (rowH - th) / 2,
					text: pinned:names:get(index: i),
					color: activeTheme:textPrimary,
					pixelHeight: fpx
				);
				ctx:clearClip();
				ctx:setClip(x: b:x, y: bodyY, w: b:width - linePx, h: bodyH);

				if({ canRm && isHov }, {
					local Int is rmX: rx + rw - rmW - activeScale:px(pt: 2.0);
					local Int is rmCol: if({ hoverRemove }, { activeTheme:textPrimary }, { activeTheme:textMuted });
					ctx:drawText(
						x: rmX + activeScale:px(pt: 4.0),
						y: ry + (rowH - th) / 2,
						text: 'x',
						color: rmCol,
						pixelHeight: fpx
					);
				});
			});
			i: i + 1;
		});
		ctx:clearClip();
	}

	replace Function of Boolean is onScroll(Int is deltaY){
		if({ maxScrollY <= 0 }, { return false; });
		local Int is step: :rowHeightPx();
		local Int is next: scrollY + if({ deltaY > 0 }, { step }, { -step });
		if({ next < 0 }, { next: 0; });
		if({ next > maxScrollY }, { next: maxScrollY; });
		if({ next != scrollY }, {
			:scrollY: next;
			invalidate();
			return true;
		});
		return false;
	}

	local Function of Int is indexAt(Int is x, Int is y){
		local Rect is b: bounds();
		local Int is bodyY: b:y + :headerHeightPx();
		local Int is rowH: :rowHeightPx();
		if({ x < b:x || x >= b:x + b:width || y < bodyY || y >= b:y + b:height || rowH <= 0 }, { return -1; });
		local Int is idx: (y - bodyY + scrollY) / rowH;
		if({ idx >= 0 && idx < pinned:names:length() }, { return idx; });
		return -1;
	}

	local Function of Boolean is inRemoveZone(Int is x, Int is idx){
		if({ idx < 0 || pinned:isDefaultAt(index: idx) }, { return false; });
		local Rect is b: bounds();
		local Int is linePx: activeTheme:borderPx(scaleFactor: activeScale:factor);
		local Int is rx: b:x + activeScale:px(pt: 4.0);
		local Int is rw: b:width - linePx - activeScale:px(pt: 8.0);
		local Int is rmW: activeScale:px(pt: 20.0);
		return x >= (rx + rw - rmW) && x <= (rx + rw);
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Int is nextIdx: :indexAt(x: x, y: y);
		local Boolean is nextRm: :inRemoveZone(x: x, idx: nextIdx);
		if({ nextIdx != hoverIdx || nextRm != hoverRemove }, {
			:hoverIdx: nextIdx;
			:hoverRemove: nextRm;
			invalidate();
			return true;
		});
		return false;
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is _mods){
		local Int is idx: :indexAt(x: x, y: y);
		if({ idx < 0 }, { return false; });
		if({ :inRemoveZone(x: x, idx: idx) }, {
			if({ pinned:removeAt(index: idx) }, {
				pinned:save();
				:hoverIdx: -1;
				:hoverRemove: false;
				:recomputeScroll();
				local Function is pcb: onPinnedChanged;
				pcb();
				invalidate();
			});
			return true;
		});
		local Function is cb: onSelectPin;
		cb(pinned:paths:get(index: idx));
		return true;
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
						:recomputeScroll();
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
