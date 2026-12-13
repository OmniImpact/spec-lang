#! Package base:wardrobe
#! Scrollable flat-projected tree body used inside [TreeView] (wrapped in a compact [ScrollView]).
#! Renders solid vertical guide lines, `+`/`-` boxes via [Line], dotted horizontal leaf connectors
#! via [StrokeStyle:DOTTED], and animated subtree expand/collapse.

Class of Node is TreeBody{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'sys', as Time()],
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [DrawContext, StrokeStyle, AnimTrack]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', [ParsedEvent, as Line()]],
		['base', 'wardrobe', TreeNode]
	];

	Array of TreeNode is flatNodes: Array();
	Array of Int is flatDepths: Array();
	Array of Boolean is flatIsLast: Array();
	Array of Array of Boolean is flatAncestors: Array();
	String is selectedId: '';
	Int is hoverIdx: -1;
	String is plusIconSvg: '';
	String is minusIconSvg: '';
	String is eyeOnIconSvg: '';
	String is eyeOffIconSvg: '';
	Boolean is reorderable: false;
	Int is animStartIdx: -1;
	Int is animEndIdx: -1;
	Boolean is animCollapsing: false;
	AnimTrack is revealT: (initial: 1.0);
	local String is lastClickId: '';
	local Int is lastClickMs: 0;
	local Int is dragPressIdx: -1;
	local Int is dragPressY: 0;
	local Boolean is dragStarted: false;
	local Int is dropRowIdx: -1;
	local Int is dropZone: -1;

	Function is onNodeSelect: local Function(TreeNode is _node){};
	Function is onNodeActivate: local Function(TreeNode is _node){};
	Function is onNodeToggle: local Function(TreeNode is _node, Int is _rowIdx){};
	Function is onNodeAction: local Function(TreeNode is _node){};
	Function is onNodeReorder: local Function(TreeNode is _src, TreeNode is _dst, Int is _zone){};

	## Initializes a new [TreeBody] instance with [onNodeSelect].
	replace Function is init(
		Function is onNodeSelect: local Function(TreeNode is _node){},
		Function is onNodeActivate: local Function(TreeNode is _node){},
		Function is onNodeToggle: local Function(TreeNode is _node, Int is _rowIdx){},
		Function is onNodeAction: local Function(TreeNode is _node){},
		Function is onNodeReorder: local Function(TreeNode is _src, TreeNode is _dst, Int is _zone){}
	){
		:onNodeSelect: onNodeSelect;
		:onNodeActivate: onNodeActivate;
		:onNodeToggle: onNodeToggle;
		:onNodeAction: onNodeAction;
		:onNodeReorder: onNodeReorder;
	}

	## Computes/returns row height px (`Int`).
	Function of Int is rowHeightPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is fpx: :px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is pad: :px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is h: fpx + pad * 2 + 2;
		return if({ h < 16 }, { 16 }, { h });
	}

	local Function of Int is indentPx(){
		local Int is ind: :px(pt: 12.0 * activeTheme:sizes:uiScaleFactor);
		return if({ ind < 10 }, { 10 }, { ind });
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		return revealT:step(nowMs: nowMs);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is rowH: :rowHeightPx();
		local Int is fpx: :px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is ind: :indentPx();
		local Int is padX: :px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		if { padX < 2 } then { padX: 2; }
		local Int is maxW: c:minW;
		local Int is i: 0;
		while { i < flatNodes:length() } {
			local TreeNode is n: flatNodes:get(index: i);
			local Int is d: flatDepths:get(index: i);
			local Int is iconSpace: if({ n:iconSvg:length() > 0 }, { fpx + 4 }, { 0 });
			local Int is labelX: padX + (d + 1) * ind + 2 + iconSpace;
			local Int is rw: labelX + DrawContext:measureWidth(text: n:label, pixelHeight: fpx) + padX * 2;
			if { rw > maxW } then { maxW: rw; }
			i: i + 1;
		}
		local Int is totalH: flatNodes:length() * rowH;
		return Size(width: c:clampW(w: maxW), height: c:clampH(h: totalH));
	}

	## Paints this node onto [ctx].
	local Function is paintTreeExpandBox(
		DrawContext is ctx,
		Int is bx,
		Int is by,
		Int is cx,
		Int is cy,
		Int is boxSz,
		Int is linePx,
		Int is curLineCol,
		Int is curFg,
		Boolean is expanded
	){
		Line:draw(ctx: ctx, x: bx, y: by, length: boxSz, thickness: linePx, color: curLineCol, orientation: Line:HORIZONTAL);
		Line:draw(ctx: ctx, x: bx, y: by + boxSz - linePx, length: boxSz, thickness: linePx, color: curLineCol, orientation: Line:HORIZONTAL);
		Line:draw(ctx: ctx, x: bx, y: by, length: boxSz, thickness: linePx, color: curLineCol, orientation: Line:VERTICAL);
		Line:draw(ctx: ctx, x: bx + boxSz - linePx, y: by, length: boxSz, thickness: linePx, color: curLineCol, orientation: Line:VERTICAL);
		local Int is innerW: boxSz - linePx * 2;
		local Int is arm: innerW / 2;
		if { (arm & 1) == 0 } then { arm: arm + 1; }
		if { arm > innerW - 2 } then { arm: innerW - 2; }
		if { arm < 3 } then { arm: 3; }
		local Int is armThick: linePx;
		if { armThick > 1 && (armThick & 1) == 0 } then { armThick: armThick - 1; }
		if { armThick < 1 } then { armThick: 1; }
		local Int is armOff: (boxSz - arm) / 2;
		Line:draw(ctx: ctx, x: bx + armOff, y: cy - armThick / 2, length: arm, thickness: armThick, color: curFg, orientation: Line:HORIZONTAL);
		if { !expanded } then {
			Line:draw(ctx: ctx, x: cx - armThick / 2, y: by + armOff, length: arm, thickness: armThick, color: curFg, orientation: Line:VERTICAL);
		}
	}

	local Function is paintRowHighlight(DrawContext is ctx, Int is ry, Int is rowH, Float is sf, Boolean is isSel, Boolean is isHov){
		if { isSel } then {
			activeTheme:highlight:render(ctx: ctx, x: bounds:x, y: ry, w: bounds:width, h: rowH, scaleFactor: sf, effect: activeTheme:effects:active);
			return;
		}
		if { isHov } then {
			activeTheme:highlight:render(ctx: ctx, x: bounds:x, y: ry, w: bounds:width, h: rowH, scaleFactor: sf);
		}
	}

	local Function is paintTreeGuides(
		DrawContext is ctx,
		Int is i,
		Int is ry,
		Int is rowH,
		Int is padX,
		Int is ind,
		Int is linePx,
		Int is curLineCol,
		Int is d,
		Boolean is isLast,
		Array of Boolean is anc
	){
		local Int is cy: ry + rowH / 2;
		local Int is ad: 0;
		while { ad < d && ad < anc:length() } {
			if { anc:get(index: ad) } then {
				local Int is ax: bounds:x + padX + ad * ind + ind / 2;
				Line:draw(ctx: ctx, x: ax, y: ry, length: rowH, thickness: linePx, color: curLineCol, orientation: Line:VERTICAL, style: StrokeStyle:SINGLE);
			}
			ad: ad + 1;
		}
		local Int is cx: bounds:x + padX + d * ind + ind / 2;
		if { d > 0 || i > 0 } then {
			Line:draw(ctx: ctx, x: cx, y: ry, length: cy - ry + linePx, thickness: linePx, color: curLineCol, orientation: Line:VERTICAL, style: StrokeStyle:SINGLE);
		}
		if { !isLast } then {
			Line:draw(ctx: ctx, x: cx, y: cy, length: ry + rowH - cy, thickness: linePx, color: curLineCol, orientation: Line:VERTICAL, style: StrokeStyle:SINGLE);
		}
	}

	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is rowH: :rowHeightPx();
		local Int is fpx: :px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
		local Int is ind: :indentPx();
		local Int is padX: :px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		if { padX < 2 } then { padX: 2; }

		local Int is boxSz: :px(pt: 9.0 * uiSf);
		if { boxSz < 9 } then { boxSz: 9; }
		if { (boxSz & 1) == 0 } then { boxSz: boxSz + 1; }
		local Int is halfBox: boxSz / 2;

		local Int is linePx: :px(pt: 1.0 * uiSf);
		if { linePx < 1 } then { linePx: 1; }

		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is lineCol: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 145):toArgb();
		local Int is panelBg: activeTheme:panel:background:fill:baseColorA():toArgb();

		local Int is totalNodes: flatNodes:length();
		local Boolean is hasSubAnim: animStartIdx >= 0 && animEndIdx > animStartIdx && animEndIdx <= totalNodes;
		local Int is fullSubH: if({ hasSubAnim }, { (animEndIdx - animStartIdx) * rowH }, { 0 });
		local Int is visSubH: if({ hasSubAnim }, { ((fullSubH as Float) * :revealT:current + 0.5) as Int }, { 0 });
		local Int is shiftUp: fullSubH - visSubH;

		local Int is i: 0;
		local Boolean is subClipped: false;
		while { i < totalNodes } {
			if { hasSubAnim && i == animStartIdx && !subClipped } then {
				local Int is subTop: bounds:y + animStartIdx * rowH;
				ctx:setClip(x: bounds:x, y: subTop, w: bounds:width, h: visSubH);
				ctx:pushVisual(opacity: revealT:current);
				subClipped: true;
			}
			if { subClipped && i >= animEndIdx } then {
				ctx:popVisual();
				ctx:clearClip();
				subClipped: false;
			}

			local Int is ry: bounds:y + (i * rowH) - if({ hasSubAnim && i >= animStartIdx }, { shiftUp }, { 0 });
			local TreeNode is n: flatNodes:get(index: i);
			local Int is d: flatDepths:get(index: i);
			local Boolean is isLast: flatIsLast:get(index: i);
			local Array of Boolean is anc: flatAncestors:get(index: i);
			local Boolean is isSel: selectedId != '' && n:id == selectedId;
			local Boolean is isHov: i == hoverIdx && !isSel;

			local Int is rowBg: panelBg;
			paintRowHighlight(ctx: ctx, ry: ry, rowH: rowH, sf: sf, isSel: isSel, isHov: isHov);

			local Int is curLineCol: lineCol;
			local Int is curFg: fg;
			local Int is cy: ry + rowH / 2;
			paintTreeGuides(ctx: ctx, i: i, ry: ry, rowH: rowH, padX: padX, ind: ind, linePx: linePx, curLineCol: curLineCol, d: d, isLast: isLast, anc: anc);
			local Int is cx: bounds:x + padX + d * ind + ind / 2;

			local Int is labelX: bounds:x + padX + (d + 1) * ind + 2;
			local Int is hEnd: labelX - 4;
			if { n:expandable } then {
				if { hEnd > cx } then {
					Line:draw(ctx: ctx, x: cx, y: cy, length: hEnd - cx, thickness: linePx, color: curLineCol, orientation: Line:HORIZONTAL, style: StrokeStyle:SINGLE);
				}
				local Int is bx: cx - halfBox;
				local Int is by: cy - halfBox;
				ctx:fillRect(x: bx, y: by, w: boxSz, h: boxSz, color: rowBg);
				local String is boxSvg: if({ n:expanded }, { minusIconSvg }, { plusIconSvg });
				if { boxSvg:length() > 0 } then {
					SvgRenderer:shared:draw(ctx: ctx, svgSrc: boxSvg, x: bx, y: by, widthPx: boxSz, heightPx: boxSz, tintColor: curFg, useTint: true);
				} else {
					paintTreeExpandBox(ctx: ctx, bx: bx, by: by, cx: cx, cy: cy, boxSz: boxSz, linePx: linePx, curLineCol: curLineCol, curFg: curFg, expanded: n:expanded);
				}
			} else {
				# Dotted horizontal line connecting vertical line to leaf label
				local Int is dotStart: cx + linePx * 2;
				if { hEnd > dotStart } then {
					Line:draw(
						ctx: ctx,
						x: dotStart,
						y: cy,
						length: hEnd - dotStart,
						thickness: linePx,
						color: curLineCol,
						orientation: Line:HORIZONTAL,
						style: StrokeStyle:DOTTED
					);
				}
			}

			local Int is curLabelX: labelX;
			if { n:iconSvg:length() > 0 } then {
				SvgRenderer:shared:draw(
					ctx: ctx,
					svgSrc: n:iconSvg,
					x: curLabelX,
					y: ry + (rowH - fpx) / 2,
					widthPx: fpx,
					heightPx: fpx,
					tintColor: curFg,
					useTint: true
				);
				curLabelX: curLabelX + fpx + 4;
			}

			ctx:drawText(x: curLabelX, y: ry + (rowH - th) / 2, text: n:label, color: curFg, pixelHeight: fpx, bold: n:expandable);
			paintRowToggle(ctx: ctx, n: n, ry: ry, rowH: rowH, fpx: fpx, padX: padX, curFg: curFg);
			i: i + 1;
		}

		if { subClipped } then {
			ctx:popVisual();
			ctx:clearClip();
		}
		paintDropIndicator(ctx: ctx, rowH: rowH);
	}

	local Function is paintRowToggle(DrawContext is ctx, TreeNode is n, Int is ry, Int is rowH, Int is fpx, Int is padX, Int is curFg){
		if { !n:hasToggle } then { return; }
		local String is eyeSvg: if({ n:toggled }, { eyeOnIconSvg }, { eyeOffIconSvg });
		local Int is eyeCol: if({ n:toggled }, { curFg }, { activeTheme:foreground:edge:color:toArgb() });
		local Int is eyeX: bounds:x + bounds:width - fpx - padX;
		local Int is eyeY: ry + (rowH - fpx) / 2;
		if { eyeSvg:length() > 0 } then {
			SvgRenderer:shared:draw(
				ctx: ctx, svgSrc: eyeSvg, x: eyeX, y: eyeY,
				widthPx: fpx, heightPx: fpx, tintColor: eyeCol, useTint: true
			);
		} else {
			local Int is dotR: if({ fpx / 4 >= 2 }, { fpx / 4 }, { 2 });
			ctx:fillCircle(cx: eyeX + fpx / 2, cy: eyeY + fpx / 2, r: dotR, color: eyeCol);
		}
	}

	local Function is paintDropIndicator(DrawContext is ctx, Int is rowH){
		if { !dragStarted || dropRowIdx < 0 || dropRowIdx == dragPressIdx } then { return; }
		local Int is accCol: activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb();
		local Int is dry: bounds:y + dropRowIdx * rowH;
		if { dropZone == 0 } then {
			ctx:strokeRect(x: bounds:x + 1, y: dry + 1, w: bounds:width - 2, h: rowH - 2, color: accCol, thickness: 2);
		} else {
			local Int is ly: if({ dropZone < 0 }, { dry }, { dry + rowH - 2 });
			ctx:fillRect(x: bounds:x + 2, y: ly, w: bounds:width - 4, h: 2, color: accCol);
		}
	}

	local Function of Int is rowAt(Int is x, Int is y){
		if { !bounds:contains(px: x, py: y) } then { return -1; }
		local Int is rowH: :rowHeightPx();
		if { rowH <= 0 } then { return -1; }
		local Int is effY: y;
		if { animStartIdx >= 0 && animEndIdx > animStartIdx } then {
			local Int is subTop: bounds:y + animStartIdx * rowH;
			local Int is fullSubH: (animEndIdx - animStartIdx) * rowH;
			local Int is visSubH: ((fullSubH as Float) * :revealT:current + 0.5) as Int;
			if { y >= subTop + visSubH } then {
				effY: y + (fullSubH - visSubH);
			}
		}
		local Int is idx: (effY - bounds:y) / rowH;
		if { idx >= 0 && idx < flatNodes:length() } then { return idx; }
		return -1;
	}

	local Function of Boolean is handleDragMotion(Int is x, Int is y){
		local Int is dy: if({ y >= dragPressY }, { y - dragPressY }, { dragPressY - y });
		if { !dragStarted && dy >= 5 } then {
			dragStarted: true;
		}
		if { !dragStarted } then { return false; }
		local Int is targetIdx: :rowAt(x: x, y: y);
		dropRowIdx: targetIdx;
		if { targetIdx >= 0 && targetIdx < flatNodes:length() } then {
			local Int is rowH: :rowHeightPx();
			local Int is relY: y - (bounds:y + targetIdx * rowH);
			local TreeNode is tn: flatNodes:get(index: targetIdx);
			if { tn:canDropInto } then {
				if { relY < rowH / 4 } then { dropZone: -1; }
				else if { relY > (rowH * 3) / 4 } then { dropZone: 1; }
				else { dropZone: 0; }
			} else {
				dropZone: if({ relY < rowH / 2 }, { -1 }, { 1 });
			}
		}
		:invalidate();
		return true;
	}

	local Function of Boolean is handleLeftRelease(Int is x, Int is y){
		if { dragStarted } then {
			local Int is srcIdx: dragPressIdx;
			local Int is dstIdx: dropRowIdx;
			local Int is zone: dropZone;
			dragPressIdx: -1;
			dragStarted: false;
			dropRowIdx: -1;
			:invalidate();
			if { srcIdx >= 0 && srcIdx < flatNodes:length() && dstIdx >= 0 && dstIdx < flatNodes:length() && srcIdx != dstIdx } then {
				local Function is rcb: onNodeReorder;
				rcb(flatNodes:get(index: srcIdx), flatNodes:get(index: dstIdx), zone);
			}
			return true;
		}
		dragPressIdx: -1;
		local Int is idx: :rowAt(x: x, y: y);
		if { idx < 0 || idx >= flatNodes:length() } then { return false; }
		local TreeNode is n: flatNodes:get(index: idx);
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is fpx: :px(pt: activeTheme:sizes:baseTextPt * sf);
		local Int is padX: :px(pt: 6.0 * uiSf);
		if { n:hasToggle && x >= bounds:x + bounds:width - fpx - padX * 2 } then {
			local Function is actCb: onNodeAction;
			actCb(n);
			return true;
		}
		local Int is d: flatDepths:get(index: idx);
		local Int is ind: :px(pt: 16.0 * uiSf);
		local Int is toggleMaxX: bounds:x + padX + (d + 1) * ind + 2;
		if { n:expandable && x <= toggleMaxX } then {
			lastClickId: '';
			lastClickMs: 0;
			local Function is tcb: onNodeToggle;
			tcb(n, idx);
			return true;
		}
		selectedId: n:id;
		local Function is scb: onNodeSelect;
		scb(n);
		local Int is nowMs: Time:monotonicMs();
		local Boolean is isDouble: (lastClickId == n:id) && (nowMs - lastClickMs <= 450);
		if { isDouble } then {
			lastClickId: '';
			lastClickMs: 0;
			if { n:expandable } then {
				local Function is tcb: onNodeToggle;
				tcb(n, idx);
			} else {
				local Function is acb: onNodeActivate;
				acb(n);
			}
		} else {
			lastClickId: n:id;
			lastClickMs: nowMs;
		}
		return true;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			if { reorderable && dragPressIdx >= 0 && handleDragMotion(x: pe:x, y: pe:y) } then {
				return true;
			}
			local Int is nextHov: :rowAt(x: pe:x, y: pe:y);
			local Boolean is ch: nextHov != hoverIdx;
			hoverIdx: nextHov;
			return ch;
		}
		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed } then {
			local Int is pidx: :rowAt(x: pe:x, y: pe:y);
			if { pidx >= 0 } then {
				dragPressIdx: pidx;
				dragPressY: pe:y;
				dragStarted: false;
				dropRowIdx: -1;
				return true;
			}
			return false;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			return handleLeftRelease(x: pe:x, y: pe:y);
		}
		return false;
	}
}
