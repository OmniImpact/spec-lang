#! Package base:wardrobe
#! Scrollable directory and file list widget with sortable columns, button-styled directory rows,
#! single-click selection, double-click open, keyboard navigation, and folder drag-to-pin.

Class of SewNode is FileListPane{
	replace [String] is namespace: ['base', 'wardrobe', 'file'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()],
		['base', 'sys', Time],
		['base', 'struct', Array],
		['base', 'suit', KeyCode],
		['base', 'suit', KeyMod],
		['base', 'sew', SewNode],
		['base', 'sew', CursorShape],
		['base', 'sew', Size],
		['base', 'sew', Rect],
		['base', 'sew', Constraints],
		['base', 'sew', Scale],
		['base', 'fabric', Theme],
		['base', 'fabric', FillStyle],
		['base', 'fabric', DrawContext]
	];

	String is curDir: '.';
	Boolean is directoryMode: false;
	Boolean is saveMode: false;
	Boolean is allowMultiple: false;

	Array of String is entryNames: Array();
	Array of Boolean is entryIsDir: Array();
	Array of Int is entrySizes: Array();
	Array of String is selectedPaths: Array();

	Int is selectedRow: -1;
	Int is anchorRow: -1;
	Int is sortColumn: 0; ## 0=Name, 1=Type, 2=Size
	Boolean is sortAscending: true;
	Int is hoverRow: -1;
	Int is hoverHeaderCol: -1;
	Boolean is focused: false;
	Int is scrollY: 0;
	Int is maxScrollY: 0;
	Boolean is dragScrollbar: false;
	Int is dragGrabOffset: 0;

	Int is lastClickRow: -1;
	Int is lastClickMs: 0;
	Time is clock: Time();

	String is typeAheadQuery: '';
	Int is typeAheadMs: 0;

	Int is dragCandidateRow: -1;
	Int is dragStartX: 0;
	Int is dragStartY: 0;
	Boolean is isDraggingFolder: false;
	String is dragFolderName: '';
	String is dragFolderPath: '';

	Function is onSelectionChanged: local Function(String is _fileName, Array of String is _paths){};
	Function is onOpenDir: local Function(String is _fullPath){};
	Function is onActivateFile: local Function(String is _fullPath){};
	Function is onGoUp: local Function(){};
	Function is onSortChanged: local Function(Int is _col, Boolean is _asc){};

	replace Function is init(
		Function is onSelectionChanged: local Function(String is _fileName, Array of String is _paths){},
		Function is onOpenDir: local Function(String is _fullPath){},
		Function is onActivateFile: local Function(String is _fullPath){},
		Function is onGoUp: local Function(){},
		Function is onSortChanged: local Function(Int is _col, Boolean is _asc){}
	){
		:onSelectionChanged: onSelectionChanged;
		:onOpenDir: onOpenDir;
		:onActivateFile: onActivateFile;
		:onGoUp: onGoUp;
		:onSortChanged: onSortChanged;
	}

	Function is setMode(Boolean is directoryMode, Boolean is saveMode, Boolean is allowMultiple){
		:directoryMode: directoryMode;
		:saveMode: saveMode;
		:allowMultiple: allowMultiple;
	}

	Function is setEntries(
		String is curDir,
		Array of String is names,
		Array of Boolean is isDirs,
		Array of Int is sizes,
		Boolean is keepSelection: false
	){
		:curDir: curDir;
		:entryNames: names;
		:entryIsDir: isDirs;
		:entrySizes: sizes;
		:hoverRow: -1;
		:lastClickRow: -1;
		:dragCandidateRow: -1;
		:isDraggingFolder: false;
		if({ !keepSelection }, {
			:selectedRow: -1;
			:anchorRow: -1;
			:scrollY: 0;
			:selectedPaths: Array();
		}, {
			if({ selectedRow >= entryNames:length() }, {
				:selectedRow: entryNames:length() - 1;
			});
		});
		:recomputeScrollBounds();
		invalidate();
	}

	Function is clearSelection(){
		:selectedPaths: Array();
		:selectedRow: -1;
		:anchorRow: -1;
		invalidate();
	}

	local Function of String is joinPath(String is dir, String is name){
		if({ dir == '' || dir == '.' }, { return name; });
		local Int is len: dir:length();
		if({ dir:byteAt(index: len - 1) == 47 }, { return dir . name; });
		return dir . '/' . name;
	}

	local Function of String is fileExtension(String is name){
		local Int is len: name:length();
		local Int is i: len - 1;
		while({ i > 0 }, {
			if({ name:byteAt(index: i) == 46 }, {
				if({ i + 1 < len }, {
					return name:substring(start: i + 1, end: len):toUpper();
				});
				return 'File';
			});
			i: i - 1;
		});
		return 'File';
	}

	local Function of String is formatSize(Int is bytes){
		if({ bytes < 0 }, { return ''; });
		if({ bytes < 1024 }, { return (bytes as String) . ' B'; });
		local Int is kb10: (bytes * 10) / 1024;
		if({ kb10 < 10240 }, {
			local Int is whole: kb10 / 10;
			local Int is frac: kb10 - whole * 10;
			return (whole as String) . '.' . (frac as String) . ' KB';
		});
		local Int is mb10: (bytes * 10) / (1024 * 1024);
		if({ mb10 < 10240 }, {
			local Int is whole: mb10 / 10;
			local Int is frac: mb10 - whole * 10;
			return (whole as String) . '.' . (frac as String) . ' MB';
		});
		local Int is gb10: (bytes * 10) / (1024 * 1024 * 1024);
		local Int is whole: gb10 / 10;
		local Int is frac: gb10 - whole * 10;
		return (whole as String) . '.' . (frac as String) . ' GB';
	}

	local Function of Int is fontPx(){
		local Int is px: activeScale:px(pt: activeTheme:scaledTextPt(defaultPt: 13.0));
		return if({ px < 10 }, { 10 }, { px });
	}

	local Function of Int is headerHeightPx(){
		return activeScale:px(pt: 22.0);
	}

	local Function of Int is rowHeightPx(){
		return activeScale:px(pt: 22.0);
	}

	local Function of Int is sbWidthPx(){
		return activeScale:px(pt: 10.0);
	}

	local Function of Boolean is isPathSelected(String is fullPath){
		local Int is i: 0;
		while({ i < selectedPaths:length() }, {
			if({ selectedPaths:get(index: i) == fullPath }, { return true; });
			i: i + 1;
		});
		return false;
	}

	local Function is notifySelectionChanged(String is activeName){
		local Function is cb: onSelectionChanged;
		cb(activeName, selectedPaths);
	}

	local Function is selectRowIndex(Int is idx, Int is mods){
		if({ idx < 0 || idx >= entryNames:length() }, { return; });
		local String is name: entryNames:get(index: idx);
		local Boolean is isD: entryIsDir:get(index: idx);
		if({ directoryMode && !isD }, { return; });

		:selectedRow: idx;
		:ensureRowVisible(idx: idx);

		if({ isD }, {
			if({ !allowMultiple }, { :selectedPaths: Array(); });
			:anchorRow: idx;
			if({ directoryMode }, {
				:notifySelectionChanged(activeName: name);
			}, {
				:notifySelectionChanged(activeName: '');
			});
			invalidate();
			return;
		});

		local String is full: :joinPath(dir: curDir, name: name);
		if({ allowMultiple && !saveMode && KeyMod:hasShift(mods: mods) && anchorRow >= 0 }, {
			local Int is lo: if({ anchorRow < idx }, { anchorRow }, { idx });
			local Int is hi: if({ anchorRow > idx }, { anchorRow }, { idx });
			:selectedPaths: Array();
			local Int is k: lo;
			while({ k <= hi }, {
				if({ !entryIsDir:get(index: k) }, {
					:selectedPaths:add(item: :joinPath(dir: curDir, name: entryNames:get(index: k)));
				});
				k: k + 1;
			});
			:notifySelectionChanged(activeName: name);
			invalidate();
			return;
		});

		if({ allowMultiple && !saveMode && KeyMod:hasCtrl(mods: mods) }, {
			:anchorRow: idx;
			local Int is found: -1;
			local Int is i: 0;
			while({ i < selectedPaths:length() }, {
				if({ selectedPaths:get(index: i) == full }, { found: i; });
				i: i + 1;
			});
			if({ found >= 0 }, {
				:selectedPaths:removeAt(index: found);
			}, {
				:selectedPaths:add(item: full);
			});
			:notifySelectionChanged(activeName: name);
			invalidate();
			return;
		});

		:anchorRow: idx;
		if({ !saveMode }, {
			:selectedPaths: Array([full]);
		});
		:notifySelectionChanged(activeName: name);
		invalidate();
	}

	local Function is selectAllFiles(){
		if({ !allowMultiple || directoryMode || saveMode }, { return; });
		:selectedPaths: Array();
		local String is lastName: '';
		local Int is lastIdx: -1;
		local Int is i: 0;
		while({ i < entryNames:length() }, {
			if({ !entryIsDir:get(index: i) }, {
				local String is nm: entryNames:get(index: i);
				:selectedPaths:add(item: :joinPath(dir: curDir, name: nm));
				lastName: nm;
				lastIdx: i;
			});
			i: i + 1;
		});
		if({ lastIdx >= 0 }, {
			:selectedRow: lastIdx;
			:notifySelectionChanged(activeName: lastName);
		});
		invalidate();
	}

	local Function is recomputeScrollBounds(){
		local Rect is b: bounds();
		local Int is bodyH: b:height - :headerHeightPx();
		if({ bodyH < 0 }, { bodyH: 0; });
		local Int is contentH: entryNames:length() * :rowHeightPx();
		:maxScrollY: if({ contentH > bodyH }, { contentH - bodyH }, { 0 });
		if({ scrollY > maxScrollY }, { :scrollY: maxScrollY; });
		if({ scrollY < 0 }, { :scrollY: 0; });
	}

	local Function is ensureRowVisible(Int is idx){
		if({ idx < 0 }, { return; });
		local Rect is b: bounds();
		local Int is hdrH: :headerHeightPx();
		local Int is rowH: :rowHeightPx();
		local Int is bodyH: b:height - hdrH;
		if({ bodyH <= 0 || rowH <= 0 }, { return; });
		local Int is topY: idx * rowH;
		local Int is botY: topY + rowH;
		if({ topY < scrollY }, {
			:scrollY: topY;
		}, {
			if({ botY > scrollY + bodyH }, {
				:scrollY: botY - bodyH;
			});
		});
		:recomputeScrollBounds();
	}

	replace Function of Boolean is canFocus(){
		return true;
	}

	replace Function of Boolean is isFocused(){
		return focused;
	}

	replace Function is setFocused(Boolean is next){
		if({ focused != next }, {
			:focused: next;
			invalidate();
		});
	}

	replace Function of Size is measure(Constraints is c){
		local Int is w: if({ c:maxW >= 100000 }, { activeScale:px(pt: 420.0) }, { c:maxW });
		local Int is h: if({ c:maxH >= 100000 }, { activeScale:px(pt: 280.0) }, { c:maxH });
		desiredSize: Size(width: c:clampW(w: w), height: c:clampH(h: h));
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		:recomputeScrollBounds();
	}

	local Function of Int is typeColWidth(Int is bodyW){
		local Int is tw: activeScale:px(pt: 78.0);
		if({ bodyW < activeScale:px(pt: 260.0) }, { return 0; });
		return tw;
	}

	local Function of Int is sizeColWidth(Int is bodyW){
		local Int is sw: activeScale:px(pt: 82.0);
		if({ bodyW < activeScale:px(pt: 200.0) }, { return 0; });
		return sw;
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		local Rect is b: bounds();
		local Int is hdrH: :headerHeightPx();
		if({ x >= b:x && x < b:x + b:width && y >= b:y && y < b:y + hdrH }, {
			return CursorShape:POINTER;
		});
		if({ hoverRow >= 0 && hoverRow < entryIsDir:length() && entryIsDir:get(index: hoverRow) }, {
			return CursorShape:POINTER;
		});
		return CursorShape:DEFAULT;
	}

	local Function is paintHeader(DrawContext is ctx, Int is bx, Int is by, Int is bodyW, Int is hdrH, Int is linePx, Int is fpx){
		local Int is bw: bodyW + :sbWidthPx();
		ctx:fillRect(x: bx, y: by, w: bw, h: hdrH, color: activeTheme:toolbarBg);
		if({ linePx > 0 }, {
			ctx:fillRect(x: bx, y: by + hdrH - linePx, w: bw, h: linePx, color: activeTheme:toolbarBorder);
		});
		local Int is typeW: :typeColWidth(bodyW: bodyW);
		local Int is sizeW: :sizeColWidth(bodyW: bodyW);
		local Int is nameW: bodyW - typeW - sizeW;
		local Int is padX: activeScale:px(pt: 7.0);
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is ty: by + (hdrH - th) / 2;

		local String is arrow: if({ sortAscending }, { ' ^' }, { ' v' });
		local String is nameLbl: if({ sortColumn == 0 }, { 'Name' . arrow }, { 'Name' });
		if({ hoverHeaderCol == 0 }, {
			ctx:fillRect(x: bx, y: by, w: nameW, h: hdrH - linePx, color: activeTheme:hoverBg);
		});
		ctx:drawText(x: bx + padX, y: ty, text: nameLbl, color: activeTheme:textMuted, pixelHeight: fpx);

		if({ typeW > 0 }, {
			local Int is tx: bx + nameW;
			if({ hoverHeaderCol == 1 }, {
				ctx:fillRect(x: tx, y: by, w: typeW, h: hdrH - linePx, color: activeTheme:hoverBg);
			});
			if({ linePx > 0 }, {
				ctx:fillRect(x: tx, y: by, w: linePx, h: hdrH, color: activeTheme:toolbarBorder);
			});
			local String is typeLbl: if({ sortColumn == 1 }, { 'Type' . arrow }, { 'Type' });
			ctx:drawText(x: tx + activeScale:px(pt: 6.0), y: ty, text: typeLbl, color: activeTheme:textMuted, pixelHeight: fpx);
		});
		if({ sizeW > 0 }, {
			local Int is sx: bx + nameW + typeW;
			if({ hoverHeaderCol == 2 }, {
				ctx:fillRect(x: sx, y: by, w: sizeW, h: hdrH - linePx, color: activeTheme:hoverBg);
			});
			if({ linePx > 0 }, {
				ctx:fillRect(x: sx, y: by, w: linePx, h: hdrH, color: activeTheme:toolbarBorder);
			});
			local String is sizeLbl: if({ sortColumn == 2 }, { 'Size' . arrow }, { 'Size' });
			local Int is sw: ctx:measureTextWidth(text: sizeLbl, pixelHeight: fpx);
			ctx:drawText(x: sx + sizeW - padX - sw, y: ty, text: sizeLbl, color: activeTheme:textMuted, pixelHeight: fpx);
		});
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Int is linePx: activeTheme:borderPx(scaleFactor: activeScale:factor);
		local Int is hdrH: :headerHeightPx();
		local Int is rowH: :rowHeightPx();
		local Int is sbW: :sbWidthPx();
		local Int is bodyW: if({ b:width > sbW }, { b:width - sbW }, { b:width });
		local Int is bodyY: b:y + hdrH;
		local Int is bodyH: if({ b:height > hdrH }, { b:height - hdrH }, { 0 });
		local Int is fpx: :fontPx();
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is padX: activeScale:px(pt: 7.0);

		ctx:fillRect(x: b:x, y: b:y, w: b:width, h: b:height, color: activeTheme:windowBg);
		:paintHeader(ctx: ctx, bx: b:x, by: b:y, bodyW: bodyW, hdrH: hdrH, linePx: linePx, fpx: fpx);

		local Int is typeW: :typeColWidth(bodyW: bodyW);
		local Int is sizeW: :sizeColWidth(bodyW: bodyW);
		local Int is nameW: bodyW - typeW - sizeW;

		ctx:setClip(x: b:x, y: bodyY, w: bodyW, h: bodyH);
		if({ entryNames:length() == 0 }, {
			local String is emptyMsg: 'Empty folder';
			local Int is ew: ctx:measureTextWidth(text: emptyMsg, pixelHeight: fpx);
			ctx:drawText(
				x: b:x + (bodyW - ew) / 2,
				y: bodyY + (bodyH - th) / 2,
				text: emptyMsg,
				color: activeTheme:textMuted,
				pixelHeight: fpx
			);
		}, {
			local Int is startRow: if({ rowH > 0 }, { scrollY / rowH }, { 0 });
			local Int is endRow: if({ rowH > 0 }, { (scrollY + bodyH) / rowH + 1 }, { 0 });
			if({ startRow < 0 }, { startRow: 0; });
			if({ endRow >= entryNames:length() }, { endRow: entryNames:length() - 1; });

			local Int is btnPx: activeTheme:buttonBorderPx(scaleFactor: activeScale:factor);
			local Int is radPx: activeScale:px(pt: activeTheme:buttonCornerRadiusPt);
			local Int is i: startRow;
			while({ i <= endRow }, {
				local Int is ry: bodyY + i * rowH - scrollY;
				local String is name: entryNames:get(index: i);
				local Boolean is isD: entryIsDir:get(index: i);
				local Int is sz: if({ i < entrySizes:length() }, { entrySizes:get(index: i) }, { -1 });
				local String is full: :joinPath(dir: curDir, name: name);
				local Boolean is rowDisabled: directoryMode && !isD;
				local Boolean is isSel: if({ rowDisabled }, { false }, { if({ isD }, { selectedRow == i }, { :isPathSelected(fullPath: full) || selectedRow == i }) });
				local Boolean is isHov: !rowDisabled && hoverRow == i;

				if({ isSel }, {
					ctx:fillRect(x: b:x, y: ry, w: bodyW, h: rowH, color: activeTheme:activeBg);
				}, {
					if({ isHov }, {
						ctx:fillRect(x: b:x, y: ry, w: bodyW, h: rowH, color: activeTheme:hoverBg);
					});
				});

				if({ isD }, {
					## Button design for folders inside the Name datagrid cell
					local Int is bxBtn: b:x + activeScale:px(pt: 3.0);
					local Int is bwBtn: if({ nameW > activeScale:px(pt: 6.0) }, { nameW - activeScale:px(pt: 6.0) }, { nameW });
					local Int is byBtn: ry + activeScale:px(pt: 2.0);
					local Int is bhBtn: if({ rowH > activeScale:px(pt: 4.0) }, { rowH - activeScale:px(pt: 4.0) }, { rowH });
					local FillStyle is dirFill: activeTheme:resolveButtonFill(
						enabled: true,
						selected: isSel,
						hovered: isHov,
						focused: focused && selectedRow == i
					);
					ctx:fillRoundRectStyled(x: bxBtn, y: byBtn, w: bwBtn, h: bhBtn, radius: radPx, fill: dirFill);
					if({ btnPx > 0 }, {
						local Int is bCol: if({ isSel }, { activeTheme:textAccent }, { activeTheme:buttonBorder });
						ctx:strokeRoundRect(x: bxBtn, y: byBtn, w: bwBtn, h: bhBtn, radius: radPx, color: bCol, thickness: btnPx);
					});
				});

				local Int is rowCol: if({ rowDisabled }, { activeTheme:textMuted }, { activeTheme:textPrimary });
				local Int is textY: ry + (rowH - th) / 2;

				ctx:setClip(x: b:x + padX, y: ry, w: nameW - padX * 2, h: rowH);
				ctx:drawText(x: b:x + padX, y: textY, text: name, color: rowCol, pixelHeight: fpx);
				ctx:clearClip();
				ctx:setClip(x: b:x, y: bodyY, w: bodyW, h: bodyH);

				if({ typeW > 0 }, {
					if({ linePx > 0 }, {
						ctx:fillRect(x: b:x + nameW, y: ry, w: linePx, h: rowH, color: activeTheme:toolbarBorder);
					});
					local String is typeStr: if({ isD }, { 'Folder' }, { :fileExtension(name: name) });
					ctx:drawText(x: b:x + nameW + activeScale:px(pt: 6.0), y: textY, text: typeStr, color: activeTheme:textMuted, pixelHeight: fpx);
				});
				if({ sizeW > 0 }, {
					if({ linePx > 0 }, {
						ctx:fillRect(x: b:x + nameW + typeW, y: ry, w: linePx, h: rowH, color: activeTheme:toolbarBorder);
					});
					if({ !isD }, {
						local String is sizeStr: :formatSize(bytes: sz);
						local Int is sw: ctx:measureTextWidth(text: sizeStr, pixelHeight: fpx);
						ctx:drawText(x: b:x + nameW + typeW + sizeW - padX - sw, y: textY, text: sizeStr, color: activeTheme:textMuted, pixelHeight: fpx);
					});
				});
				if({ linePx > 0 }, {
					ctx:fillRect(x: b:x, y: ry + rowH - linePx, w: bodyW, h: linePx, color: activeTheme:toolbarBorder);
				});
				i: i + 1;
			});
		});
		ctx:clearClip();

		## Right-side scrollbar
		local Int is sbX: b:x + bodyW;
		ctx:fillRect(x: sbX, y: bodyY, w: sbW, h: bodyH, color: activeTheme:menuBg);
		if({ linePx > 0 }, {
			ctx:fillRect(x: sbX, y: bodyY, w: linePx, h: bodyH, color: activeTheme:toolbarBorder);
		});
		local Int is contentH: entryNames:length() * rowH;
		if({ maxScrollY > 0 && contentH > 0 && bodyH > 0 }, {
			local Int is thumbH: (bodyH * bodyH) / contentH;
			local Int is minThumb: activeScale:px(pt: 20.0);
			if({ thumbH < minThumb }, { thumbH: minThumb; });
			if({ thumbH > bodyH }, { thumbH: bodyH; });
			local Int is trackRange: bodyH - thumbH;
			local Int is thumbY: bodyY + (scrollY * trackRange) / maxScrollY;
			ctx:fillRoundRect(x: sbX + 2, y: thumbY + 1, w: sbW - 4, h: thumbH - 2, radius: 3, color: activeTheme:activeBg);
		});

		if({ focused && linePx > 0 }, {
			ctx:strokeRect(x: b:x, y: b:y, w: b:width, h: b:height, color: activeTheme:textAccent, thickness: linePx);
		});
	}

	replace Function of Boolean is onScroll(Int is deltaY){
		if({ maxScrollY <= 0 }, { return false; });
		local Int is step: :rowHeightPx() * 2;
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

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Rect is b: bounds();
		local Int is hdrH: :headerHeightPx();
		local Int is rowH: :rowHeightPx();
		local Int is sbW: :sbWidthPx();
		local Int is bodyW: if({ b:width > sbW }, { b:width - sbW }, { b:width });
		local Int is bodyY: b:y + hdrH;

		local Int is nextHdr: -1;
		if({ x >= b:x && x < b:x + bodyW && y >= b:y && y < bodyY }, {
			local Int is typeW: :typeColWidth(bodyW: bodyW);
			local Int is sizeW: :sizeColWidth(bodyW: bodyW);
			local Int is nameW: bodyW - typeW - sizeW;
			if({ x < b:x + nameW }, { nextHdr: 0; }, {
				if({ typeW > 0 && x < b:x + nameW + typeW }, { nextHdr: 1; }, { nextHdr: 2; });
			});
		});

		local Int is nextRow: -1;
		if({ x >= b:x && x < b:x + bodyW && y >= bodyY && y < b:y + b:height && rowH > 0 }, {
			local Int is cand: (y - bodyY + scrollY) / rowH;
			if({ cand >= 0 && cand < entryNames:length() }, { nextRow: cand; });
		});

		if({ nextHdr != hoverHeaderCol || nextRow != hoverRow }, {
			:hoverHeaderCol: nextHdr;
			:hoverRow: nextRow;
			invalidate();
			return true;
		});
		return false;
	}

	replace Function of Boolean is onPointerDrag(Int is x, Int is y, Int is _mods){
		local Rect is b: bounds();
		local Int is hdrH: :headerHeightPx();
		local Int is bodyY: b:y + hdrH;
		local Int is bodyH: if({ b:height > hdrH }, { b:height - hdrH }, { 0 });

		if({ dragScrollbar && maxScrollY > 0 && bodyH > 0 }, {
			local Int is contentH: entryNames:length() * :rowHeightPx();
			local Int is thumbH: if({ contentH > 0 }, { (bodyH * bodyH) / contentH }, { bodyH });
			local Int is minThumb: activeScale:px(pt: 20.0);
			if({ thumbH < minThumb }, { thumbH: minThumb; });
			if({ thumbH > bodyH }, { thumbH: bodyH; });
			local Int is trackRange: bodyH - thumbH;
			if({ trackRange > 0 }, {
				local Int is relY: y - bodyY - dragGrabOffset;
				local Int is next: (relY * maxScrollY) / trackRange;
				if({ next < 0 }, { next: 0; });
				if({ next > maxScrollY }, { next: maxScrollY; });
				if({ next != scrollY }, {
					:scrollY: next;
					invalidate();
					return true;
				});
			});
			return true;
		});

		if({ dragCandidateRow >= 0 && !isDraggingFolder }, {
			local Int is dx: x - dragStartX;
			local Int is dy: y - dragStartY;
			if({ dx * dx + dy * dy > 36 }, {
				:isDraggingFolder: true;
				invalidate();
				return true;
			});
		});
		return isDraggingFolder;
	}

	replace Function of Boolean is onPointerUp(Int is _x, Int is _y){
		local Boolean is changed: dragScrollbar || isDraggingFolder || dragCandidateRow >= 0;
		:dragScrollbar: false;
		:dragCandidateRow: -1;
		:isDraggingFolder: false;
		:dragFolderName: '';
		:dragFolderPath: '';
		if({ changed }, { invalidate(); });
		return changed;
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods){
		local Rect is b: bounds();
		if({ x < b:x || x >= b:x + b:width || y < b:y || y >= b:y + b:height }, { return false; });

		local Int is hdrH: :headerHeightPx();
		local Int is rowH: :rowHeightPx();
		local Int is sbW: :sbWidthPx();
		local Int is bodyW: if({ b:width > sbW }, { b:width - sbW }, { b:width });
		local Int is bodyY: b:y + hdrH;
		local Int is bodyH: if({ b:height > hdrH }, { b:height - hdrH }, { 0 });

		## Column header sort click
		if({ y < bodyY && x < b:x + bodyW }, {
			local Int is typeW: :typeColWidth(bodyW: bodyW);
			local Int is sizeW: :sizeColWidth(bodyW: bodyW);
			local Int is nameW: bodyW - typeW - sizeW;
			local Int is col: if({ x < b:x + nameW }, { 0 }, {
				if({ typeW > 0 && x < b:x + nameW + typeW }, { 1 }, { 2 })
			});
			if({ col == sortColumn }, {
				:sortAscending: !sortAscending;
			}, {
				:sortColumn: col;
				:sortAscending: true;
			});
			local Function is scb: onSortChanged;
			scb(sortColumn, sortAscending);
			invalidate();
			return true;
		});

		## Scrollbar click
		if({ x >= b:x + bodyW && y >= bodyY && bodyH > 0 }, {
			:dragScrollbar: true;
			if({ maxScrollY > 0 }, {
				local Int is contentH: entryNames:length() * rowH;
				local Int is thumbH: if({ contentH > 0 }, { (bodyH * bodyH) / contentH }, { bodyH });
				local Int is minThumb: activeScale:px(pt: 20.0);
				if({ thumbH < minThumb }, { thumbH: minThumb; });
				if({ thumbH > bodyH }, { thumbH: bodyH; });
				local Int is trackRange: bodyH - thumbH;
				local Int is thumbY: bodyY + if({ trackRange > 0 }, { (scrollY * trackRange) / maxScrollY }, { 0 });
				if({ y >= thumbY && y <= thumbY + thumbH }, {
					:dragGrabOffset: y - thumbY;
				}, {
					:dragGrabOffset: thumbH / 2;
					if({ trackRange > 0 }, {
						local Int is next: ((y - bodyY - dragGrabOffset) * maxScrollY) / trackRange;
						if({ next < 0 }, { next: 0; });
						if({ next > maxScrollY }, { next: maxScrollY; });
						:scrollY: next;
					});
				});
				invalidate();
			});
			return true;
		});

		## Row click: single-click select, double-click open
		if({ y >= bodyY && rowH > 0 }, {
			local Int is idx: (y - bodyY + scrollY) / rowH;
			if({ idx >= 0 && idx < entryNames:length() }, {
				local Int is nowMs: clock:monotonicMs();
				local Boolean is isDouble: (idx == lastClickRow) && ((nowMs - lastClickMs) <= 450);
				:lastClickRow: idx;
				:lastClickMs: nowMs;

				local String is name: entryNames:get(index: idx);
				local Boolean is isD: entryIsDir:get(index: idx);
				if({ isD }, {
					if({ isDouble }, {
						local Function is dcb: onOpenDir;
						dcb(:joinPath(dir: curDir, name: name));
						return true;
					});
					:selectRowIndex(idx: idx, mods: mods);
					:dragCandidateRow: idx;
					:dragStartX: x;
					:dragStartY: y;
					:dragFolderName: name;
					:dragFolderPath: :joinPath(dir: curDir, name: name);
					return true;
				});

				if({ directoryMode }, { return true; });
				if({ isDouble }, {
					:selectRowIndex(idx: idx, mods: KeyMod:NONE);
					local Function is fcb: onActivateFile;
					fcb(:joinPath(dir: curDir, name: name));
					return true;
				});
				:selectRowIndex(idx: idx, mods: mods);
				return true;
			});
		});
		return false;
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		if({ !focused }, { return false; });
		if({ key == 65 || key == 97 }, {
			if({ KeyMod:hasCtrl(mods: mods) || KeyMod:hasSuper(mods: mods) }, {
				:selectAllFiles();
				return true;
			});
		});
		if({ key == KeyCode:BACKSPACE }, {
			local Function is ucb: onGoUp;
			ucb();
			return true;
		});
		local Int is count: entryNames:length();
		if({ count <= 0 }, { return false; });

		if({ key == KeyCode:UP }, {
			local Int is next: if({ selectedRow > 0 }, { selectedRow - 1 }, { 0 });
			:selectRowIndex(idx: next, mods: mods);
			return true;
		});
		if({ key == KeyCode:DOWN }, {
			local Int is next: if({ selectedRow < 0 }, { 0 }, { if({ selectedRow + 1 < count }, { selectedRow + 1 }, { count - 1 }) });
			:selectRowIndex(idx: next, mods: mods);
			return true;
		});
		if({ key == KeyCode:HOME }, {
			:selectRowIndex(idx: 0, mods: mods);
			return true;
		});
		if({ key == KeyCode:END }, {
			:selectRowIndex(idx: count - 1, mods: mods);
			return true;
		});
		if({ key == KeyCode:PAGE_UP || key == KeyCode:PAGE_DOWN }, {
			local Rect is b: bounds();
			local Int is bodyH: b:height - :headerHeightPx();
			local Int is pageRows: if({ :rowHeightPx() > 0 && bodyH > 0 }, { bodyH / :rowHeightPx() }, { 5 });
			if({ pageRows < 1 }, { pageRows: 1; });
			local Int is baseIdx: if({ selectedRow < 0 }, { 0 }, { selectedRow });
			local Int is next: if({ key == KeyCode:PAGE_UP }, { baseIdx - pageRows }, { baseIdx + pageRows });
			if({ next < 0 }, { next: 0; });
			if({ next >= count }, { next: count - 1; });
			:selectRowIndex(idx: next, mods: mods);
			return true;
		});
		if({ KeyCode:isEnter(key: key) }, {
			if({ selectedRow >= 0 && selectedRow < count }, {
				local String is name: entryNames:get(index: selectedRow);
				local Boolean is isD: entryIsDir:get(index: selectedRow);
				if({ isD }, {
					local Function is dcb: onOpenDir;
					dcb(:joinPath(dir: curDir, name: name));
					return true;
				});
				if({ !directoryMode }, {
					local Function is fcb: onActivateFile;
					fcb(:joinPath(dir: curDir, name: name));
					return true;
				});
			});
			return false;
		});
		return false;
	}

	replace Function of Boolean is onText(String is ch, Int is mods){
		if({ !focused || KeyMod:hasCtrl(mods: mods) || KeyMod:hasSuper(mods: mods) || KeyMod:hasAlt(mods: mods) }, {
			return false;
		});
		local Int is count: entryNames:length();
		if({ count <= 0 || ch == '' }, { return false; });
		local Int is nowMs: clock:monotonicMs();
		if({ nowMs - typeAheadMs > 900 }, {
			:typeAheadQuery: ch:toLower();
		}, {
			:typeAheadQuery: typeAheadQuery . ch:toLower();
		});
		:typeAheadMs: nowMs;

		local Int is start: if({ selectedRow >= 0 && typeAheadQuery:length() == 1 }, { (selectedRow + 1) % count }, { 0 });
		local Int is i: 0;
		while({ i < count }, {
			local Int is idx: (start + i) % count;
			if({ entryNames:get(index: idx):toLower():startsWith(prefix: typeAheadQuery) }, {
				:selectRowIndex(idx: idx, mods: KeyMod:NONE);
				return true;
			});
			i: i + 1;
		});
		return false;
	}
}
