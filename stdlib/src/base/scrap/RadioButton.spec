#! Package base:scrap
#! Interactive radio button with animated hover and selection indicator.

Class of Node is RadioButton{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode]],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, Material, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	String is label: '';
	Boolean is selected: false;

	## Returns the semantic accessibility role (`RADIO`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:RADIO; }

	## Returns the radio button label (falling back to [tooltip]).
	replace Function of String is accessibleLabel(){ return if({ label != '' }, { label }, { tooltip }); }
	Boolean is hovered: false;
	Boolean is focused: false;
	Function is onSelect: local Function(){};

	## Initializes a new [RadioButton] instance with [label], [selected], [enabled], [onSelect].
	replace Function is init(
		String is label: '',
		Boolean is selected: false,
		Boolean is enabled: true,
		Function is onSelect: local Function(){},
		String is tooltip: ''
	){
		:label: label;
		:selected: selected;
		:enabled: enabled;
		:onSelect: onSelect;
		:tooltip: tooltip;
		anim:offsetX:stop(snapVal: if({ selected }, { 1.0 }, { 0.0 }));
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return enabled; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	## Sets selected using [next].
	Function is setSelected(Boolean is next){
		if { selected != next } then {
			selected: next;
			anim:offsetX:animateTo(target: if({ next }, { 1.0 }, { 0.0 }), durationMs: 140);
			invalidate();
		}
	}

	local Function of Int is circleSizePx(){
		local Int is px: :px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor);
		return if({ px < 12 }, { 12 }, { px });
	}

	local Function of Array of String is wrapLabelLines(String is src, Int is maxPx, Int is ph){
		local Array of String is lines: Array();
		if { src == '' } then { return lines; }
		if { maxPx <= 0 || DrawContext:measureWidth(text: src, pixelHeight: ph) <= maxPx } then {
			lines:add(item: src);
			return lines;
		}
		local Array of String is words: src:split(delimiter: ' ');
		local String is cur: '';
		local Int is wi: 0;
		while { wi < words:length() } {
			local String is w: words:get(index: wi);
			local String is cand: if({ cur == '' }, { w }, { "{{cur}} {{w}}" });
			if { cur != '' && DrawContext:measureWidth(text: cand, pixelHeight: ph) > maxPx } then {
				lines:add(item: cur);
				cur: w;
			} else {
				cur: cand;
			}
			wi: wi + 1;
		}
		if { cur != '' } then { lines:add(item: cur); }
		return lines;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is dia: circleSizePx();
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padSmall: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is textW: 0;
		local Int is textH: 0;
		if { label != '' } then {
			local Int is availTextW: if({ c:isBoundedW() }, { c:maxW - dia - padX - padSmall }, { 0 });
			local Array of String is lines: wrapLabelLines(src: label, maxPx: availTextW, ph: ph);
			local Int is maxLw: 0;
			local Int is i: 0;
			while { i < lines:length() } {
				local Int is lw: DrawContext:measureWidth(text: lines:get(index: i), pixelHeight: ph);
				if { lw > maxLw } then { maxLw: lw; }
				i: i + 1;
			}
			textW: padX + maxLw;
			textH: lines:length() * DrawContext:measureHeight(pixelHeight: ph);
		}
		local Int is h: if({ textH > dia }, { textH }, { dia }) + (padSmall * 2);
		local Int is w: dia + textW + padSmall;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is dia: circleSizePx();
		local Int is bx: bounds:x;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padSmall: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is availTextW: bounds:width - dia - padX - padSmall;
		local Array of String is lines: wrapLabelLines(src: label, maxPx: availTextW, ph: ph);
		local Int is lineCount: lines:length();
		local Int is textBlockH: lineCount * th;
		local Int is textStartY: bounds:y + ((bounds:height - textBlockH) / 2);
		local Int is by: if({ lineCount > 1 }, {
			textStartY + ((th - dia) / 2)
		}, {
			bounds:y + ((bounds:height - dia) / 2)
		});

		local EffectConfig is fx: if({ enabled }, {
			blendInteractiveEffect(effects: activeTheme:effects, active: selected)
		}, { EffectConfig() });
		local Material is btn: activeTheme:button;
		local MaterialEdge is ed: btn:resolvedEdge();
		local Float is radPt: if({ sf > 0.0 }, { ((dia as Float) * 0.5) / sf }, { (dia as Float) * 0.5 });
		local Material is circMat: (
			name: 'radioOuter',
			background: btn:resolvedBackground(),
			edge: MaterialEdge(style: ed:style, thicknessPt: ed:thicknessPt, color: ed:color, cornerRadiusPt: radPt),
			layer: btn:resolvedLayer()
		);
		if { btn:hasAnchor() } then { circMat:setAnchor(anchor: btn:anchorMaterial()); }
		circMat:render(ctx: ctx, x: bx, y: by, w: dia, h: dia, scaleFactor: sf, effect: fx, useCache: false);

		local Int is btnPx: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 0 });

		local Float is effSel: anim:offsetX:current;
		if { effSel > 0.01 } then {
			local Int is inset: (dia * 22) / 100;
			local Int is minInset: btnPx + 1;
			if { inset < minInset } then { inset: minInset; }
			local Int is maxInset: (dia - 4) / 2;
			if { maxInset < 1 } then { maxInset: 1; }
			if { inset > maxInset } then { inset: maxInset; }
			local Int is fullDot: dia - (inset * 2);
			local Int is dot: if({ effSel >= 0.999 }, { fullDot }, { ((fullDot as Float) * effSel + 0.5) as Int });
			if { dot > 0 } then {
				local Int is dx: bx + ((dia - dot) / 2);
				local Int is dy: by + ((dia - dot) / 2);
				if { enabled && effSel >= 0.999 } then {
					local Float is dotRadPt: if({ sf > 0.0 }, { ((dot as Float) * 0.5) / sf }, { (dot as Float) * 0.5 });
					local Material is acc: activeTheme:accent;
					local Material is dotMat: (
						name: 'radioDot',
						background: acc:resolvedBackground(),
						edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: dotRadPt),
						layer: MaterialLayer()
					);
					if { acc:hasAnchor() } then { dotMat:setAnchor(anchor: acc:anchorMaterial()); }
					dotMat:render(ctx: ctx, x: dx, y: dy, w: dot, h: dot, scaleFactor: sf, effect: fx, useCache: false);
				} else {
					local Color is baseDot: if({ enabled }, {
						activeTheme:accent:resolvedBackground():fill:baseColorA()
					}, {
						activeTheme:foreground:edge:color
					});
					local Int is dotCol: if({ effSel < 0.999 }, {
						baseDot:withAlpha(a: effSel):toArgb()
					}, { baseDot:toArgb() });
					ctx:fillRoundRect(x: dx, y: dy, w: dot, h: dot, radius: dot / 2, color: dotCol);
				}
			}
		}

		if { lineCount > 0 } then {
			local Int is fg: if({ enabled }, {
				activeTheme:foreground:background:fill:baseColorA():toArgb()
			}, {
				activeTheme:foreground:edge:color:toArgb()
			});
			local Int is li: 0;
			while { li < lineCount } {
				ctx:drawText(
					x: bx + dia + padX,
					y: textStartY + (li * th),
					text: lines:get(index: li),
					color: fg,
					pixelHeight: ph
				);
				li: li + 1;
			}
		}
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is inside: enabled && containsPoint(x: pe:x, y: pe:y);
			if { inside != hovered } then {
				hovered: inside;
				anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 110);
			}
			return false;
		}
		if { !enabled } then { return false; }
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
			setSelected(next: true);
			onSelect();
			return true;
		}
		if { pe:kind == 4 && pe:pressed && focused && (KeyCode:isEnter(key: pe:key) || pe:key == KeyCode:SPACE) } then {
			setSelected(next: true);
			onSelect();
			return true;
		}
		return false;
	}
}
