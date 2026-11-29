#! Package base:scrap
#! Single-line editable text input widget derived from [Theme] and participating in Sew layout.

Class of SewNode is TextInput{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'suit', KeyCode],
		['base', 'sew', SewNode],
		['base', 'sew', Column],
		['base', 'sew', Padding],
		['base', 'fabric', [FillStyle, AnimState]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'scrap', DropdownPopup],
		['base', 'scrap', Clickable],
		['base', 'scrap', Label],
		['base', 'scrap', ScrollView],
		['base', 'scrap', TextEditBridge],
		['base', 'scrap', TextEditOp],
		['base', 'scrap', UndoHistory]
	];

	held String is ICON_SEARCH_SVG: "<svg viewBox=\"0 0 16 16\"><circle cx=\"7\" cy=\"7\" r=\"4.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.6\"/><path d=\"M10.5 10.5L14 14\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.6\" stroke-linecap=\"round\"/></svg>";
	held String is ICON_CLEAR_SVG: "<svg viewBox=\"0 0 16 16\"><path d=\"M4.5 4.5L11.5 11.5M11.5 4.5L4.5 11.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.7\" stroke-linecap=\"round\"/></svg>";

	String is text: '';
	String is placeholder: '';
	String is suffix: '';
	String is leftIconSvg: '';
	String is rightButtonIconSvg: '';
	String is rightButtonText: '';
	String is rightButtonTooltip: '';
	Boolean is rightButtonOnlyWhenNonEmpty: false;
	Boolean is clearable: false;
	Function is onRightButtonClick: local Function(){};
	Boolean is hasAutocomplete: false;
	Function of Array of String is autocompleteProvider: local Function of Array of String(String is _query){ return Array(); };
	Int is autocompleteMaxVisible: 6;
	Function is onAutocompleteSelect: local Function(String is _val){};
	Boolean is focused: false;
	Boolean is hovered: false;
	Boolean is rightBtnHovered: false;
	Int is cursorPos: 0;
	Int is selAnchor: 0;
	Int is scrollX: 0;
	Boolean is caretVisible: true;
	Int is caretBlinkMs: 0;
	Int is lastClickMs: 0;
	Int is clickStreak: 0;
	Int is lastClickPos: -1;
	Time is clock: Time();
	UndoHistory is history: UndoHistory(maxSteps: 20);
	Float is minWidthPt: 0.0;
	Float is heightPt: 0.0;
	Boolean is expand: false;
	Boolean is submitOnBlur: false;
	Boolean is borderless: false;
	Function is onChange: local Function(String is _next){};
	Function is onSubmit: local Function(String is _val){};
	Function is onUp: local Function(){};
	Function is onDown: local Function(){};
	Array of String is suggestions: Array();
	Array of Clickable is acButtons: Array();
	ScrollView is acScroll: ScrollView(child: Column(), compact: true);
	Boolean is acOpen: false;
	Boolean is acClosing: false;
	Int is acHighlight: -1;
	Int is acHover: -1;
	Rect is acPopupRect: Rect();
	Int is lastViewW: 0;
	Int is lastViewH: 0;

	replace Function is init(
		String is text: '',
		String is placeholder: '',
		String is suffix: '',
		String is leftIconSvg: '',
		String is rightButtonIconSvg: '',
		String is rightButtonText: '',
		String is rightButtonTooltip: '',
		Boolean is rightButtonOnlyWhenNonEmpty: false,
		Boolean is clearable: false,
		Function is onRightButtonClick: local Function(){},
		Boolean is hasAutocomplete: false,
		Function of Array of String is autocompleteProvider: local Function of Array of String(String is _query){ return Array(); },
		Int is autocompleteMaxVisible: 6,
		Function is onAutocompleteSelect: local Function(String is _val){},
		Boolean is focused: false,
		Float is minWidthPt: 0.0,
		Float is heightPt: 0.0,
		Boolean is expand: false,
		Boolean is submitOnBlur: false,
		Boolean is borderless: false,
		Function is onChange: local Function(String is _next){},
		Function is onSubmit: local Function(String is _val){},
		Function is onUp: local Function(){},
		Function is onDown: local Function(){},
		String is tooltip: ''
	){
		:text: text;
		:placeholder: placeholder;
		:suffix: suffix;
		:leftIconSvg: leftIconSvg;
		:clearable: clearable;
		if({ clearable && rightButtonIconSvg == '' }, {
			:rightButtonIconSvg: TextInput:ICON_CLEAR_SVG;
		}, {
			:rightButtonIconSvg: rightButtonIconSvg;
		});
		if({ clearable && rightButtonTooltip == '' }, {
			:rightButtonTooltip: 'Clear';
		}, {
			:rightButtonTooltip: rightButtonTooltip;
		});
		:rightButtonText: rightButtonText;
		:rightButtonOnlyWhenNonEmpty: rightButtonOnlyWhenNonEmpty || clearable;
		:onRightButtonClick: onRightButtonClick;
		:hasAutocomplete: hasAutocomplete;
		:autocompleteProvider: autocompleteProvider;
		:autocompleteMaxVisible: if({ autocompleteMaxVisible > 0 }, { autocompleteMaxVisible }, { 6 });
		:onAutocompleteSelect: onAutocompleteSelect;
		:focused: focused;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:expand: expand;
		:submitOnBlur: submitOnBlur;
		:borderless: borderless;
		:onChange: onChange;
		:onSubmit: onSubmit;
		:onUp: onUp;
		:onDown: onDown;
		:hovered: false;
		:rightBtnHovered: false;
		:suggestions: Array();
		:acOpen: false;
		:acHighlight: -1;
		:acHover: -1;
		:tooltip: tooltip;
	}

	local Function of String is stripSuffix(String is s){
		if({ suffix == '' }, { return s; });
		local Int is sl: s:length();
		local Int is fl: suffix:length();
		if({ sl >= fl && s:substring(start: sl - fl, end: sl) == suffix }, {
			return s:substring(start: 0, end: sl - fl);
		});
		return s;
	}

	local Function of String is ensureSuffix(String is s){
		if({ suffix == '' || s == '' }, { return s; });
		local Int is sl: s:length();
		local Int is fl: suffix:length();
		if({ sl >= fl && s:substring(start: sl - fl, end: sl) == suffix }, {
			return s;
		});
		return s . suffix;
	}

	local Function of Boolean is hasSelection(){
		return selAnchor != cursorPos;
	}

	local Function of Int is selStart(){
		return if({ selAnchor < cursorPos }, { selAnchor }, { cursorPos });
	}

	local Function of Int is selEnd(){
		return if({ selAnchor > cursorPos }, { selAnchor }, { cursorPos });
	}

	local Function is clearSelection(){
		:selAnchor: cursorPos;
	}

	local Function of Boolean is isWordCode(Int is cp){
		return (cp >= 48 && cp <= 57) || (cp >= 65 && cp <= 90) || (cp >= 97 && cp <= 122) || cp == 95;
	}

	local Function is selectWordAt(Int is pos){
		local Int is n: text:length();
		if({ n == 0 }, {
			:cursorPos: 0;
			:selAnchor: 0;
			return;
		});
		local Int is p: pos;
		if({ p >= n }, { p: n - 1; });
		if({ p < 0 }, { p: 0; });
		local Int is cp: text:codePointAtRune(runeIndex: p);
		if({ !:isWordCode(cp: cp) && p > 0 && :isWordCode(cp: text:codePointAtRune(runeIndex: p - 1)) }, {
			p: p - 1;
			cp: text:codePointAtRune(runeIndex: p);
		});
		local Int is start: p;
		local Int is end: p + 1;
		if({ :isWordCode(cp: cp) }, {
			while({ start > 0 && :isWordCode(cp: text:codePointAtRune(runeIndex: start - 1)) }, {
				start: start - 1;
			});
			while({ end < n && :isWordCode(cp: text:codePointAtRune(runeIndex: end)) }, {
				end: end + 1;
			});
		});
		:selAnchor: start;
		:cursorPos: end;
	}

	local Function is selectAll(){
		:selAnchor: 0;
		:cursorPos: text:length();
		:caretVisible: true;
		:caretBlinkMs: 0;
		invalidate();
	}

	local Function is copySelection(){
		if({ !:hasSelection() }, { return; });
		local String is sel: text:substring(start: :selStart(), end: :selEnd());
		if({ sel != '' }, {
			TextEditBridge:shared:writeClipboard(text: sel);
		});
	}

	local Function is applyEdit(Int is start, Int is end, String is inserted, Int is kind){
		local Int is s0: Math:clamp(val: start, minVal: 0, maxVal: text:length());
		local Int is s1: Math:clamp(val: end, minVal: s0, maxVal: text:length());
		local String is deleted: text:substring(start: s0, end: s1);
		if({ deleted == '' && inserted == '' }, { return; });
		local Int is prevCur: cursorPos;
		local Int is prevAnc: selAnchor;
		:text: text:substring(start: 0, end: s0) . inserted . text:substring(start: s1, end: text:length());
		:cursorPos: s0 + inserted:length();
		:selAnchor: cursorPos;
		history:record(op: TextEditOp(
			offset: s0,
			deletedText: deleted,
			insertedText: inserted,
			kind: kind,
			beforeCursor: prevCur,
			beforeAnchor: prevAnc,
			afterCursor: cursorPos,
			afterAnchor: selAnchor
		));
	}

	local Function is notifyEdited(){
		:caretVisible: true;
		:caretBlinkMs: 0;
		local Function is cb: onChange;
		cb(text);
		:refreshAutocomplete();
		invalidate();
	}

	Function of UndoHistory is undoHistory(){
		return history;
	}

	Function is setUndoLimit(Int is maxSteps){
		history:setLimit(maxSteps: maxSteps);
	}

	Function is setUndoPauseMs(Int is ms){
		history:setPauseMs(ms: ms);
	}

	Function is clearUndoHistory(){
		history:clear();
	}

	Function of Boolean is canUndo(){
		return history:canUndo();
	}

	Function of Boolean is canRedo(){
		return history:canRedo();
	}

	Function of Boolean is undo(){
		if({ !history:canUndo() }, { return false; });
		local TextEditOp is op: history:stepUndo();
		local Int is s0: Math:clamp(val: op:offset, minVal: 0, maxVal: text:length());
		local Int is s1: Math:clamp(val: s0 + op:insertedText:length(), minVal: s0, maxVal: text:length());
		:text: text:substring(start: 0, end: s0) . op:deletedText . text:substring(start: s1, end: text:length());
		:cursorPos: Math:clamp(val: op:beforeCursor, minVal: 0, maxVal: text:length());
		:selAnchor: Math:clamp(val: op:beforeAnchor, minVal: 0, maxVal: text:length());
		:notifyEdited();
		return true;
	}

	Function of Boolean is redo(){
		if({ !history:canRedo() }, { return false; });
		local TextEditOp is op: history:stepRedo();
		local Int is s0: Math:clamp(val: op:offset, minVal: 0, maxVal: text:length());
		local Int is s1: Math:clamp(val: s0 + op:deletedText:length(), minVal: s0, maxVal: text:length());
		:text: text:substring(start: 0, end: s0) . op:insertedText . text:substring(start: s1, end: text:length());
		:cursorPos: Math:clamp(val: op:afterCursor, minVal: 0, maxVal: text:length());
		:selAnchor: Math:clamp(val: op:afterAnchor, minVal: 0, maxVal: text:length());
		:notifyEdited();
		return true;
	}

	Function is restoreHistoryIndex(Int is index){
		local Int is target: Math:clamp(val: index, minVal: 0, maxVal: history:count());
		while({ history:cursor > target }, { :undo(); });
		while({ history:cursor < target }, { :redo(); });
	}

	local Function is cutSelection(){
		if({ !:hasSelection() }, { return; });
		:copySelection();
		:applyEdit(start: :selStart(), end: :selEnd(), inserted: '', kind: 0);
		:notifyEdited();
	}

	local Function is pasteText(){
		local String is clip: TextEditBridge:shared:readClipboard();
		if({ clip == '' }, { return; });
		local Int is s0: if({ :hasSelection() }, { :selStart() }, { cursorPos });
		local Int is s1: if({ :hasSelection() }, { :selEnd() }, { cursorPos });
		:applyEdit(start: s0, end: s1, inserted: clip, kind: 0);
		:notifyEdited();
	}

	local Function is deleteSelection(){
		local Int is s0: :selStart();
		local Int is s1: :selEnd();
		if({ s1 <= s0 }, { return; });
		:applyEdit(start: s0, end: s1, inserted: '', kind: 0);
	}

	Function is setText(String is next){
		local String is val: if({ focused }, { :stripSuffix(s: next) }, { next });
		if({ text != val }, {
			:text: val;
			if({ cursorPos > text:length() }, { :cursorPos: text:length(); });
			:selAnchor: cursorPos;
			invalidate();
		});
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
			:caretVisible: true;
			:caretBlinkMs: 0;
			if({ next }, {
				:text: :stripSuffix(s: text);
				:cursorPos: text:length();
				:selAnchor: cursorPos;
				:refreshAutocomplete();
			}, {
				:closeAcPopup();
				if({ submitOnBlur }, {
					local Function is scb: onSubmit;
					scb(text);
				});
				:text: :ensureSuffix(s: text);
				:cursorPos: 0;
				:scrollX: 0;
			});
			invalidate();
		});
	}

	local Function of Int is iconSizePx(){
		local Int is sz: activeScale:px(pt: 13.0);
		return if({ sz < 11 }, { 11 }, { sz });
	}

	local Function of Boolean is rightButtonVisible(){
		if({ rightButtonIconSvg == '' && rightButtonText == '' }, { return false; });
		if({ rightButtonOnlyWhenNonEmpty && text == '' }, { return false; });
		return true;
	}

	local Function of Rect is rightButtonRect(){
		local Rect is b: bounds();
		if({ !:rightButtonVisible() || b:width <= 0 || b:height <= 0 }, { return Rect(); });
		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
		local Int is iconSz: :iconSizePx();
		local Int is btnW: iconSz + padX;
		local Int is btnH: if({ b:height > 4 }, { b:height - 4 }, { b:height });
		return Rect(x: b:x + b:width - btnW - 2, y: b:y + (b:height - btnH) / 2, width: btnW, height: btnH);
	}

	local Function of Int is textStartX(){
		local Rect is b: bounds();
		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
		if({ leftIconSvg != '' }, {
			return b:x + padX + :iconSizePx() + activeScale:px(pt: 5.0);
		});
		return b:x + padX;
	}

	local Function of Int is textEndX(){
		local Rect is b: bounds();
		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
		if({ :rightButtonVisible() }, {
			local Rect is rbr: :rightButtonRect();
			return rbr:x - activeScale:px(pt: 4.0);
		});
		return b:x + b:width - padX;
	}

	local Function is rebuildAcScroll(){
		:acButtons: Array();
		local Column is col: Column(gapPt: 0.0);
		local Float is rhPt: activeTheme:buttonHeightPt;
		if({ rhPt < 20.0 }, { rhPt: 20.0; });
		local Int is i: 0;
		while({ i < suggestions:length() }, {
			local Int is idx: i;
			local String is itemText: suggestions:get(index: idx);
			local Clickable is itemBtn: Clickable(
				hasChild: true,
				expand: true,
				compact: true,
				heightPt: rhPt,
				selected: idx == acHighlight,
				child: Padding(
					left: activeScale:px(pt: activeTheme:paddingPt),
					right: activeScale:px(pt: activeTheme:paddingPt),
					top: 0,
					bottom: 0,
					shrinkToChild: false,
					child: Label(text: itemText)
				) as SewNode,
				onClick: local Function(){
					:acceptAutocomplete(idx: idx);
				}
			);
			:acButtons:add(item: itemBtn);
			col:addChild(child: itemBtn as SewNode, expand: false);
			i: i + 1;
		});
		:acScroll: ScrollView(child: col, compact: true);
		:acScroll:applyTheme(theme: activeTheme);
		:acScroll:setScale(scale: activeScale);
	}

	local Function is syncAcHighlight(Boolean is ensureVisible){
		local Int is i: 0;
		while({ i < acButtons:length() }, {
			acButtons:get(index: i):setSelected(next: i == acHighlight);
			i: i + 1;
		});
		if({ ensureVisible && acHighlight >= 0 && acHighlight < acButtons:length() }, {
			local Rect is sb: acScroll:bounds();
			local Int is rh: acButtons:get(index: acHighlight):bounds():height;
			if({ rh <= 0 }, { rh: :acRowHeightPx(); });
			local Int is topY: acHighlight * rh;
			local Int is botY: topY + rh;
			local Int is viewH: sb:height;
			if({ viewH > 0 }, {
				local Int is curY: acScroll:scrollY;
				local Int is nextY: curY;
				if({ topY < curY }, {
					nextY: topY;
				}, {
					if({ botY > curY + viewH }, {
						nextY: botY - viewH;
					});
				});
				if({ nextY != curY }, {
					:acScroll:scrollY: nextY;
					:acScroll:arrange(bounds: sb);
				});
			});
		});
	}

	local Function is openAcPopup(){
		local Boolean is wasClosed: !acOpen;
		:acOpen: true;
		:acClosing: false;
		if({ wasClosed }, {
			local AnimState is st: :ensureAnim();
			st:opacity:animate(startVal: if({ hasAnim }, { st:opacity:current }, { 0.0 }), endVal: 1.0, durationMs: 120);
			st:offsetY:animate(startVal: -4.0, endVal: 0.0, durationMs: 120);
			invalidate();
		});
	}

	local Function is closeAcPopup(){
		:acHighlight: -1;
		:acHover: -1;
		if({ !acOpen }, { return; });
		:acOpen: false;
		:acClosing: true;
		local AnimState is st: :ensureAnim();
		st:opacity:animate(startVal: st:opacity:current, endVal: 0.0, durationMs: 100, onComplete: {
			:acClosing: false;
			invalidate();
		});
		st:offsetY:animate(startVal: st:offsetY:current, endVal: -3.0, durationMs: 100);
		invalidate();
	}

	Function is refreshAutocomplete(){
		if({ !hasAutocomplete || !focused }, {
			:closeAcPopup();
			return;
		});
		local Function of Array of String is prov: autocompleteProvider;
		local Array of String is res: prov(text);
		:suggestions: res;
		if({ res:length() > 0 }, {
			:openAcPopup();
			:acHighlight: 0;
			:acHover: -1;
			:rebuildAcScroll();
		}, {
			:closeAcPopup();
		});
	}

	Function is acceptAutocomplete(Int is idx){
		if({ idx < 0 || idx >= suggestions:length() }, { return; });
		local String is chosen: suggestions:get(index: idx);
		:text: chosen;
		:cursorPos: text:length();
		:selAnchor: cursorPos;
		:scrollX: 0;
		:closeAcPopup();
		:caretVisible: true;
		:caretBlinkMs: 0;
		local Function is cb: onChange;
		cb(text);
		local Function is acb: onAutocompleteSelect;
		acb(chosen);
		invalidate();
	}

	local Function of Int is acRowHeightPx(){
		local Int is h: activeScale:px(pt: activeTheme:buttonHeightPt);
		return if({ h < 20 }, { 20 }, { h });
	}

	local Function is layoutAcPopup(Int is viewW, Int is viewH){
		if({ viewW > 0 }, { lastViewW: viewW; });
		if({ viewH > 0 }, { lastViewH: viewH; });
		local Rect is b: bounds();
		local Int is vis: suggestions:length();
		if({ vis > autocompleteMaxVisible }, { vis: autocompleteMaxVisible; });
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is popH: vis * :acRowHeightPx() + bw * 2;
		local Int is popW: b:width;
		:acPopupRect: DropdownPopup:shared:placeRect(
			anchor: b,
			popupW: popW,
			popupH: popH,
			viewW: lastViewW,
			viewH: lastViewH,
			gapPx: 2
		);
		local Int is iw: if({ acPopupRect:width > bw * 2 }, { acPopupRect:width - bw * 2 }, { 0 });
		local Int is ih: if({ acPopupRect:height > bw * 2 }, { acPopupRect:height - bw * 2 }, { 0 });
		:acScroll:applyTheme(theme: activeTheme);
		:acScroll:setScale(scale: activeScale);
		:acScroll:measure(c: Constraints(minW: iw, maxW: iw, minH: 0, maxH: ih));
		:acScroll:arrange(bounds: Rect(x: acPopupRect:x + bw, y: acPopupRect:y + bw, width: iw, height: ih));
	}

	local Function of Int is fontPx(){
		local Int is px: activeScale:px(pt: activeTheme:baseTextPt);
		return if({ px < 10 }, { 10 }, { px });
	}


	replace Function of Size is measure(Constraints is c){
		local Int is minW: activeScale:px(pt: if({ minWidthPt > 0.0 }, { minWidthPt }, { activeTheme:inputMinWidthPt }));
		local Int is h: activeScale:px(pt: if({ heightPt > 0.0 }, { heightPt }, { activeTheme:inputHeightPt }));
		local Int is fpx: :fontPx();
		local Int is tw: DrawContext:measureWidth(text: text, pixelHeight: fpx) + activeScale:px(pt: activeTheme:paddingPt * 2.5);
		local Int is natW: if({ tw > minW }, { tw }, { minW });
		local Int is w: if({ expand && c:maxW > natW }, { c:maxW }, { natW });
		desiredSize: Size(width: c:clampW(w: w), height: c:clampH(h: h));
		return desiredSize;
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Int is bw: activeTheme:borderPx(scaleFactor: activeScale:factor);
		local Int is border: if({ focused }, { activeTheme:textAccent }, {
			if({ hovered }, { activeTheme:textMuted }, { activeTheme:buttonBorder })
		});
		if({ !borderless }, {
			ctx:fillRect(x: b:x, y: b:y, w: b:width, h: b:height, color: activeTheme:windowBg);
			if({ bw > 0 }, {
				ctx:strokeRect(x: b:x, y: b:y, w: b:width, h: b:height, color: border, thickness: bw);
			});
		});

		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
		local Int is iconSz: :iconSizePx();
		if({ leftIconSvg != '' }, {
			local Int is ix: b:x + padX;
			local Int is iy: b:y + (b:height - iconSz) / 2;
			local Int is iconCol: if({ focused }, { activeTheme:textPrimary }, { activeTheme:textMuted });
			SvgRenderer:shared:draw(ctx: ctx, svgSrc: leftIconSvg, x: ix, y: iy, widthPx: iconSz, heightPx: iconSz, tintColor: iconCol, useTint: true);
		});

		if({ :rightButtonVisible() }, {
			local Rect is rbr: :rightButtonRect();
			if({ rightBtnHovered }, {
				local Int is btnRad: activeScale:px(pt: activeTheme:buttonCornerRadiusPt);
				ctx:fillRoundRect(x: rbr:x, y: rbr:y, w: rbr:width, h: rbr:height, radius: btnRad, color: activeTheme:hoverBg);
			});
			local Int is rix: rbr:x + (rbr:width - iconSz) / 2;
			local Int is riy: rbr:y + (rbr:height - iconSz) / 2;
			local Int is rCol: if({ rightBtnHovered }, { activeTheme:textPrimary }, { activeTheme:textMuted });
			if({ rightButtonText != '' }, {
				local Int is rfpx: :fontPx();
				local Int is rtw: DrawContext:measureWidth(text: rightButtonText, pixelHeight: rfpx);
				local Int is rth: DrawContext:measureHeight(pixelHeight: rfpx);
				ctx:drawText(
					x: rbr:x + (rbr:width - rtw) / 2,
					y: rbr:y + (rbr:height - rth) / 2,
					text: rightButtonText,
					color: rCol,
					pixelHeight: rfpx
				);
			}, {
				SvgRenderer:shared:draw(ctx: ctx, svgSrc: rightButtonIconSvg, x: rix, y: riy, widthPx: iconSz, heightPx: iconSz, tintColor: rCol, useTint: true);
			});
		});

		local Int is fpx: :fontPx();
		local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
		local Int is txStart: :textStartX();
		local Int is txEnd: :textEndX();
		local Int is clipW: txEnd - txStart;
		if({ clipW > 4 }, {
			ctx:setClip(x: txStart, y: b:y, w: clipW, h: b:height);
			local Int is textY: b:y + (b:height - th) / 2;
			if({ text == '' && !focused && placeholder != '' }, {
				ctx:drawText(x: txStart, y: textY, text: placeholder, color: activeTheme:textMuted, pixelHeight: fpx);
			}, {
				local Int is cPos: cursorPos;
				if({ cPos < 0 }, { cPos: 0; });
				if({ cPos > text:length() }, { cPos: text:length(); });
				local Int is caretOff: if({ focused && cPos > 0 }, {
					ctx:measureTextWidth(text: text:substring(start: 0, end: cPos), pixelHeight: fpx)
				}, { 0 });
				local Int is caretW: activeScale:px(pt: 1.0);
				if({ caretW < 1 }, { caretW: 1; });
				if({ focused }, {
					if({ caretOff - scrollX > clipW - caretW }, {
						:scrollX: caretOff - (clipW - caretW);
					});
					if({ caretOff - scrollX < 0 }, {
						:scrollX: caretOff;
					});
					if({ scrollX < 0 }, { :scrollX: 0; });
				}, {
					:scrollX: 0;
				});
				if({ focused && :hasSelection() }, {
					local Int is s0: :selStart();
					local Int is s1: :selEnd();
					if({ s0 > text:length() }, { s0: text:length(); });
					if({ s1 > text:length() }, { s1: text:length(); });
					if({ s1 > s0 }, {
						local Int is sx0: if({ s0 > 0 }, { ctx:measureTextWidth(text: text:substring(start: 0, end: s0), pixelHeight: fpx) }, { 0 });
						local Int is sx1: ctx:measureTextWidth(text: text:substring(start: 0, end: s1), pixelHeight: fpx);
						local Int is selW: sx1 - sx0;
						if({ selW > 0 }, {
							ctx:fillRect(x: txStart + sx0 - scrollX, y: textY, w: selW, h: th, color: activeTheme:highlight:toArgb());
						});
					});
				});
				ctx:drawText(x: txStart - scrollX, y: textY, text: text, color: activeTheme:textPrimary, pixelHeight: fpx);
				if({ focused && caretVisible }, {
					ctx:fillRect(x: txStart + caretOff - scrollX, y: textY, w: caretW, h: th, color: activeTheme:textPrimary);
				});
			});
			ctx:clearClip();
		});
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Boolean is h: :containsPoint(x: x, y: y);
		local Boolean is rbh: :rightButtonVisible() && :rightButtonRect():contains(px: x, py: y);
		if({ h != hovered || rbh != rightBtnHovered }, {
			:hovered: h;
			:rightBtnHovered: rbh;
			invalidate();
			return true;
		});
		return false;
	}

	replace Function is clearHover(){
		if({ hovered || rightBtnHovered }, {
			:hovered: false;
			:rightBtnHovered: false;
			invalidate();
		});
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ acOpen && acPopupRect:contains(px: x, py: y) }, { return CursorShape:POINTER; });
		if({ :rightButtonVisible() && :rightButtonRect():contains(px: x, py: y) }, { return CursorShape:POINTER; });
		if({ :containsPoint(x: x, y: y) }, { return CursorShape:TEXT; });
		return CursorShape:DEFAULT;
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ :rightButtonVisible() && rightButtonTooltip != '' && :rightButtonRect():contains(px: x, py: y) }, {
			return rightButtonTooltip;
		});
		if({ tooltip != '' && :containsPoint(x: x, y: y) }, { return tooltip; });
		return '';
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		local Boolean is inside: :containsPoint(x: x, y: y);
		if({ inside && :rightButtonVisible() && :rightButtonRect():contains(px: x, py: y) }, {
			if({ clearable }, {
				:text: '';
				:cursorPos: 0;
				:selAnchor: 0;
				:scrollX: 0;
				:closeAcPopup();
				local Function is cb: onChange;
				cb('');
			});
			local Function is rcb: onRightButtonClick;
			rcb();
			:refreshAutocomplete();
			invalidate();
			return true;
		});
		if({ inside != focused }, {
			:setFocused(next: inside);
		});
		if({ inside }, {
			local Int is fpx: :fontPx();
			local Int is relX: (x - :textStartX()) + scrollX;
			local Int is best: 0;
			if({ relX > 0 && text:length() > 0 }, {
				local Int is bestDist: relX;
				local Int is i: 1;
				while({ i <= text:length() }, {
					local Int is w: DrawContext:measureWidth(text: text:substring(start: 0, end: i), pixelHeight: fpx);
					local Int is d: if({ w >= relX }, { w - relX }, { relX - w });
					if({ d <= bestDist }, {
						bestDist: d;
						best: i;
					});
					i: i + 1;
				});
			});
			local Int is nowMs: clock:monotonicMs();
			local Int is dist: if({ best >= lastClickPos }, { best - lastClickPos }, { lastClickPos - best });
			if({ lastClickMs > 0 && (nowMs - lastClickMs) <= 450 && dist <= 2 }, {
				:clickStreak: clickStreak + 1;
				if({ clickStreak > 3 }, { :clickStreak: 1; });
			}, {
				:clickStreak: 1;
			});
			:lastClickMs: nowMs;
			:lastClickPos: best;
			if({ clickStreak == 2 }, {
				:selectWordAt(pos: best);
			}, {
			if({ clickStreak == 3 }, {
				:selectAll();
			}, {
				:cursorPos: best;
				:selAnchor: best;
			}); });
			:caretVisible: true;
			:caretBlinkMs: 0;
			invalidate();
			return true;
		});
		return false;
	}

	replace Function of Boolean is tick(Int is nowMs){
		local Boolean is animChanged: :stepAnim(nowMs: nowMs);
		if({ !focused }, {
			:caretBlinkMs: 0;
			:caretVisible: true;
			return animChanged;
		});
		if({ caretBlinkMs == 0 }, {
			:caretBlinkMs: nowMs;
			return animChanged;
		});
		if({ nowMs - caretBlinkMs >= 530 }, {
			:caretBlinkMs: nowMs;
			:caretVisible: !caretVisible;
			invalidate();
			return true;
		});
		return animChanged;
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		if({ !focused }, { return false; });
		if({ (mods & 2) != 0 }, {
			if({ key == 97 || key == 65 || key == 1 }, {
				:selectAll();
				return true;
			});
			if({ key == 99 || key == 67 || key == 3 }, {
				:copySelection();
				return true;
			});
			if({ key == 120 || key == 88 || key == 24 }, {
				:cutSelection();
				return true;
			});
			if({ key == 118 || key == 86 || key == 22 }, {
				:pasteText();
				return true;
			});
			if({ key == 122 || key == 90 || key == 26 }, {
				if({ (mods & 1) != 0 }, { :redo(); }, { :undo(); });
				return true;
			});
			if({ key == 121 || key == 89 || key == 25 }, {
				:redo();
				return true;
			});
			return false;
		});
		if({ acOpen }, {
			local Int is vis: suggestions:length();
			if({ key == KeyCode:ESC }, {
				:closeAcPopup();
				invalidate();
				return true;
			});
			if({ key == KeyCode:UP }, {
				if({ vis > 0 }, {
					:acHighlight: if({ acHighlight > 0 }, { acHighlight - 1 }, { vis - 1 });
					:syncAcHighlight(ensureVisible: true);
					invalidate();
				});
				return true;
			});
			if({ key == KeyCode:DOWN }, {
				if({ vis > 0 }, {
					:acHighlight: if({ acHighlight + 1 < vis }, { acHighlight + 1 }, { 0 });
					:syncAcHighlight(ensureVisible: true);
					invalidate();
				});
				return true;
			});
			if({ (KeyCode:isEnter(key: key) || key == KeyCode:TAB) && acHighlight >= 0 && acHighlight < vis }, {
				:acceptAutocomplete(idx: acHighlight);
				return true;
			});
		});
		if({ key == KeyCode:UP }, {
			local Function is ucb: onUp;
			ucb();
			return true;
		});
		if({ key == KeyCode:DOWN }, {
			if({ hasAutocomplete && !acOpen }, {
				:refreshAutocomplete();
				if({ acOpen }, {
					invalidate();
					return true;
				});
			});
			local Function is dcb: onDown;
			dcb();
			return true;
		});
		if({ key == KeyCode:LEFT }, {
			if({ :hasSelection() }, {
				:cursorPos: :selStart();
				:clearSelection();
				:caretVisible: true;
				:caretBlinkMs: 0;
				invalidate();
			}, {
			if({ cursorPos > 0 }, {
				:cursorPos: cursorPos - 1;
				:clearSelection();
				:caretVisible: true;
				:caretBlinkMs: 0;
				invalidate();
			}); });
			return true;
		});
		if({ key == KeyCode:RIGHT }, {
			if({ :hasSelection() }, {
				:cursorPos: :selEnd();
				:clearSelection();
				:caretVisible: true;
				:caretBlinkMs: 0;
				invalidate();
			}, {
			if({ cursorPos < text:length() }, {
				:cursorPos: cursorPos + 1;
				:clearSelection();
				:caretVisible: true;
				:caretBlinkMs: 0;
				invalidate();
			}); });
			return true;
		});
		if({ key == KeyCode:HOME }, {
			:cursorPos: 0;
			:clearSelection();
			:caretVisible: true;
			:caretBlinkMs: 0;
			invalidate();
			return true;
		});
		if({ key == KeyCode:END }, {
			:cursorPos: text:length();
			:clearSelection();
			:caretVisible: true;
			:caretBlinkMs: 0;
			invalidate();
			return true;
		});
		if({ key == KeyCode:BACKSPACE }, {
			if({ :hasSelection() }, {
				:deleteSelection();
				:notifyEdited();
			}, {
			if({ cursorPos > 0 }, {
				:applyEdit(start: cursorPos - 1, end: cursorPos, inserted: '', kind: 2);
				:notifyEdited();
			}); });
			return true;
		});
		if({ key == KeyCode:DELETE }, {
			if({ :hasSelection() }, {
				:deleteSelection();
				:notifyEdited();
			}, {
			if({ cursorPos < text:length() }, {
				:applyEdit(start: cursorPos, end: cursorPos + 1, inserted: '', kind: 3);
				:notifyEdited();
			}); });
			return true;
		});
		if({ KeyCode:isEnter(key: key) }, {
			local Function is scb: onSubmit;
			scb(text);
			return true;
		});
		return false;
	}

	replace Function of Boolean is onText(String is ch, Int is mods){
		if({ !focused || ch == '' }, { return false; });
		local Int is s0: if({ :hasSelection() }, { :selStart() }, { cursorPos });
		local Int is s1: if({ :hasSelection() }, { :selEnd() }, { cursorPos });
		local Int is editKind: if({ s1 > s0 }, { 0 }, { 1 });
		:applyEdit(start: s0, end: s1, inserted: ch, kind: editKind);
		:notifyEdited();
		return true;
	}

	replace Function of Boolean is onRightClickMod(Int is x, Int is y, Int is mods: 0){
		if({ !:containsPoint(x: x, y: y) }, { return false; });
		local Boolean is hasSel: :hasSelection();
		TextEditBridge:shared:openEditMenu(
			x: x,
			y: y,
			onCut: local Function(){ :cutSelection(); },
			onCopy: local Function(){ :copySelection(); },
			onPaste: local Function(){ :pasteText(); },
			onSelectAll: local Function(){ :selectAll(); },
			canCut: hasSel,
			canCopy: hasSel,
			canPaste: TextEditBridge:shared:readClipboard() != ''
		);
		return true;
	}

	replace Function of Boolean is blocksPointerAt(Int is x, Int is y){
		if({ acOpen && acPopupRect:contains(px: x, py: y) }, { return true; });
		return :containsPoint(x: x, y: y);
	}

	replace Function of Boolean is closePopupsOutside(Int is x, Int is y){
		if({ !acOpen }, { return false; });
		if({ acPopupRect:contains(px: x, py: y) || :containsPoint(x: x, y: y) }, { return false; });
		:closeAcPopup();
		return true;
	}

	replace Function of Boolean is onOverlayScroll(Int is deltaY){
		if({ !acOpen }, { return false; });
		if({ acScroll:onScroll(deltaY: deltaY) }, {
			invalidate();
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerDrag(Int is x, Int is y, Int is mods: 0){
		if({ !acOpen }, { return false; });
		if({ acScroll:onPointerDrag(x: x, y: y, mods: mods) }, {
			invalidate();
			return true;
		});
		return acPopupRect:contains(px: x, py: y);
	}

	replace Function of Boolean is onOverlayPointerUp(Int is x, Int is y){
		if({ !acOpen }, { return false; });
		if({ acScroll:onPointerUp(x: x, y: y) }, {
			invalidate();
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerMove(Int is x, Int is y){
		if({ !acOpen }, { return false; });
		if({ !acPopupRect:contains(px: x, py: y) }, {
			acScroll:clearHover();
			return false;
		});
		if({ acScroll:onPointerMove(x: x, y: y) }, {
			invalidate();
		});
		return true;
	}

	replace Function of Boolean is onOverlayPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ !acOpen }, { return false; });
		if({ !acPopupRect:contains(px: x, py: y) }, { return false; });
		if({ acScroll:onPointerClickMod(x: x, y: y, mods: mods) }, {
			invalidate();
		});
		return true;
	}

	replace Function is paintOverlay(DrawContext is ctx){
		if({ (!acOpen && !acClosing) || suggestions:length() == 0 }, { return; });
		local Float is alpha: if({ hasAnim }, { anim:opacity:current }, { 1.0 });
		local Float is offY: if({ hasAnim }, { anim:offsetY:current }, { 0.0 });
		local Boolean is pushedVis: alpha < 0.999 || offY != 0.0;
		if({ pushedVis }, { ctx:pushVisual(opacity: alpha, offsetY: offY); });
		:layoutAcPopup(viewW: ctx:canvas:width, viewH: ctx:canvas:height);
		local Rect is pr: acPopupRect;
		if({ pr:width <= 0 || pr:height <= 0 }, {
			if({ pushedVis }, { ctx:popVisual(); });
			return;
		});
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is radPx: activeScale:px(pt: activeTheme:panelCornerRadiusPt);
		DropdownPopup:shared:drawLayeredShadow(
			ctx: ctx, theme: activeTheme, scale: activeScale,
			x: pr:x, y: pr:y, w: pr:width, h: pr:height, radius: radPx
		);
		ctx:drawStyledBox(
			x: pr:x, y: pr:y, w: pr:width, h: pr:height,
			bgColor: activeTheme:panelBg, borderColor: activeTheme:panelBorderColorArgb(),
			thickness: bw, radius: radPx, style: activeTheme:panelBorderStyle
		);
		acScroll:paint(ctx: ctx);
		if({ pushedVis }, { ctx:popVisual(); });
	}
}