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
	Int is animStartIdx: -1;
	Int is animEndIdx: -1;
	Boolean is animCollapsing: false;
	AnimTrack is revealT: AnimTrack(initial: 1.0);
	local String is lastClickId: '';
	local Int is lastClickMs: 0;

	Function is onNodeSelect: local Function(TreeNode is _node){};
	Function is onNodeActivate: local Function(TreeNode is _node){};
	Function is onNodeToggle: local Function(TreeNode is _node, Int is _rowIdx){};

	## Initializes a new [TreeBody] instance with [onNodeSelect].
	replace Function is init(
		Function is onNodeSelect: local Function(TreeNode is _node){},
		Function is onNodeActivate: local Function(TreeNode is _node){},
		Function is onNodeToggle: local Function(TreeNode is _node, Int is _rowIdx){}
	){
		:onNodeSelect: onNodeSelect;
		:onNodeActivate: onNodeActivate;
		:onNodeToggle: onNodeToggle;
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
			i: i + 1;
		}

		if { subClipped } then {
			ctx:popVisual();
			ctx:clearClip();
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

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Int is nextHov: :rowAt(x: pe:x, y: pe:y);
			local Boolean is ch: nextHov != hoverIdx;
			hoverIdx: nextHov;
			return ch;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			local Int is idx: :rowAt(x: pe:x, y: pe:y);
			if { idx < 0 || idx >= flatNodes:length() } then { return false; }
			local TreeNode is n: flatNodes:get(index: idx);
			selectedId: n:id;
			local Function is scb: onNodeSelect;
			scb(n);

			if { n:expandable } then {
				lastClickId: '';
				lastClickMs: 0;
				local Function is tcb: onNodeToggle;
				tcb(n, idx);
				return true;
			}

			local Int is nowMs: Time:monotonicMs();
			local Boolean is isDouble: (lastClickId == n:id) && (nowMs - lastClickMs <= 450);
			if { isDouble } then {
				lastClickId: '';
				lastClickMs: 0;
				local Function is acb: onNodeActivate;
				acb(n);
			} else {
				lastClickId: n:id;
				lastClickMs: nowMs;
			}
			return true;
		}
		return false;
	}
}
