#! Package specwidgets:util
#! Stateless renderer painting a [WidgetDoc] onto a [DrawContext] at any zoom and offset.

## Renders [WidgetDoc] surfaces, gradients, lines, and text onto a [DrawContext].
Class is WidgetRenderer{
	replace [String] is namespace: ['specwidgets', 'util'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', [Array, Map]],
		['base', 'fabric', [Color, DrawContext, FillStyle, GradientBounds, LinearFill, RadialFill, SolidFill, StrokeStyle]],
		['specwidgets', 'model', [ItemPlacement, SurfaceFillKind, WidgetAlign, WidgetDoc, WidgetItem, WidgetItemKind, WidgetTextAlign]]
	];

	## Paints [doc] onto [ctx] at pixel origin ([originX], [originY]) with [scale] (zoom * dpiScale).
	## When [showGuides] is `true`, draws the widget bounds, grid, and selection highlight.
	Function is render(
		DrawContext is ctx,
		WidgetDoc is doc,
		Float is originX,
		Float is originY,
		Float is scale,
		Map of String is textOverrides,
		Boolean is showGuides,
		Int is selectedItemIdx,
		Int is selectedPlacementIdx,
		Array of Int is selectedItemIndices: Array()
	){
		local Int is docW: toPx(v: doc:widthPt as Float, scale: scale);
		local Int is docH: toPx(v: doc:heightPt as Float, scale: scale);
		local Int is ox: toPx(v: originX, scale: 1.0);
		local Int is oy: toPx(v: originY, scale: 1.0);

		if { showGuides } then {
			ctx:fillRect(x: ox, y: oy, w: docW, h: docH, color: SpecWidgetsConsts:COLOR_WIDGET_PAPER);
			if { doc:showGrid && doc:gridSizePt >= 4 } then {
				drawGrid(ctx: ctx, doc: doc, ox: ox, oy: oy, docW: docW, docH: docH, scale: scale);
			}
		}

		renderItemsOnly(ctx: ctx, doc: doc, originX: originX, originY: originY, scale: scale, textOverrides: textOverrides);

		if { showGuides } then {
			ctx:strokeRect(x: ox, y: oy, w: docW, h: docH, color: SpecWidgetsConsts:COLOR_WIDGET_FRAME, thickness: 1);
			local Int is idx: 0;
			while { idx < doc:items:length() } {
				local WidgetItem is item: doc:items:get(index: idx);
				local Int is pi: 0;
				while { pi < item:placements:length() } {
					local Boolean is isMultiSel: pi == 0 && containsInt(arr: selectedItemIndices, target: idx);
					local Boolean is isSel: (idx == selectedItemIdx && pi == selectedPlacementIdx) || isMultiSel;
					if { isSel } then {
						drawSelectionAt(ctx: ctx, item: item, p: item:placements:get(index: pi), ox: ox, oy: oy, scale: scale);
					}
					pi: pi + 1;
				}
				idx: idx + 1;
			}
		}
	}

	## Paints only [doc]'s widget items (clipped to [doc] bounds) for use inside a `CanvasLayer`.
	Function is renderItemsOnly(
		DrawContext is ctx,
		WidgetDoc is doc,
		Float is originX,
		Float is originY,
		Float is scale,
		Map of String is textOverrides
	){
		local Int is docW: toPx(v: doc:widthPt as Float, scale: scale);
		local Int is docH: toPx(v: doc:heightPt as Float, scale: scale);
		local Int is ox: toPx(v: originX, scale: 1.0);
		local Int is oy: toPx(v: originY, scale: 1.0);
		ctx:setClip(x: ox, y: oy, w: docW, h: docH);
		local Int is idx: 0;
		while { idx < doc:items:length() } {
			local WidgetItem is item: doc:items:get(index: idx);
			local Int is pi: 0;
			while { pi < item:placements:length() } {
				local ItemPlacement is p: item:placements:get(index: pi);
				drawItemAt(
					ctx: ctx,
					item: item,
					p: p,
					ox: ox,
					oy: oy,
					docW: docW,
					docH: docH,
					scale: scale,
					textOverrides: textOverrides
				);
				pi: pi + 1;
			}
			idx: idx + 1;
		}
		ctx:clearClip();
	}

	local Function is drawGrid(DrawContext is ctx, WidgetDoc is doc, Int is ox, Int is oy, Int is docW, Int is docH, Float is scale){
		local Float is step: doc:gridSizePt as Float;
		local Float is gx: step;
		while { gx < (doc:widthPt as Float) } {
			local Int is px: ox + toPx(v: gx, scale: scale);
			ctx:drawLine(x0: px, y0: oy, x1: px, y1: oy + docH, color: SpecWidgetsConsts:COLOR_GRID_LINE, thickness: 1.0);
			gx: gx + step;
		}
		local Float is gy: step;
		while { gy < (doc:heightPt as Float) } {
			local Int is py: oy + toPx(v: gy, scale: scale);
			ctx:drawLine(x0: ox, y0: py, x1: ox + docW, y1: py, color: SpecWidgetsConsts:COLOR_GRID_LINE, thickness: 1.0);
			gy: gy + step;
		}
	}

	local Function is drawItemAt(
		DrawContext is ctx,
		WidgetItem is item,
		ItemPlacement is p,
		Int is ox,
		Int is oy,
		Int is docW,
		Int is docH,
		Float is scale,
		Map of String is textOverrides
	){
		local Int is x: ox + toPx(v: p:x, scale: scale);
		local Int is y: oy + toPx(v: p:y, scale: scale);
		match item:kind when [
			WidgetItemKind:SURFACE: {
				local Int is w: maxInt(a: 1, b: toPx(v: item:width, scale: scale));
				local Int is h: maxInt(a: 1, b: toPx(v: item:height, scale: scale));
				local Int is rad: toPx(v: item:cornerRadius, scale: scale);
				local FillStyle is fill: buildFillStyle(item: item);
				ctx:drawStyledBoxFill(
					x: x,
					y: y,
					w: w,
					h: h,
					fill: fill,
					borderColor: item:borderColorArgb,
					thickness: maxInt(a: 0, b: toPx(v: item:borderWidth, scale: scale)),
					radius: rad,
					style: item:borderStyle,
					shadowOffsetX: toPx(v: item:shadowOffsetX, scale: scale),
					shadowOffsetY: toPx(v: item:shadowOffsetY, scale: scale),
					shadowBlur: toPx(v: item:shadowBlur, scale: scale),
					shadowColor: item:shadowColorArgb,
					shadowSpread: toPx(v: item:shadowSpread, scale: scale),
					thicknessF: item:borderWidth * scale
				);
			},
			WidgetItemKind:LINE: {
				local Int is x1: ox + toPx(v: item:lineEndXFor(p: p), scale: scale);
				local Int is y1: oy + toPx(v: item:lineEndYFor(p: p), scale: scale);
				drawStyledLine(
					ctx: ctx,
					x0: x,
					y0: y,
					x1: x1,
					y1: y1,
					color: item:lineColorArgb,
					thickness: item:lineThickness * scale,
					style: item:lineStyle
				);
			},
			WidgetItemKind:TEXT: {
				local String is resolvedText: if({ item:controllable }, {
					textOverrides:get(key: item:controlKey, default: item:text)
				}, {
					item:text
				});
				local String is resolvedPrefix: resolveAffix(
					overrides: textOverrides, varKey: item:prefixVarKey, fallback: item:prefixText
				);
				local String is resolvedSuffix: resolveAffix(
					overrides: textOverrides, varKey: item:suffixVarKey, fallback: item:suffixText
				);
				local Int is boxW: maxInt(a: 16, b: toPx(v: item:width, scale: scale));
				local Int is boxH: maxInt(a: 16, b: toPx(v: item:height, scale: scale));
				local Int is pxH: maxInt(a: 8, b: toPx(v: item:fontSize, scale: scale));
				local Int is outPx: maxInt(a: 0, b: toPx(v: item:textOutlinePt, scale: scale));
				local Int is shX: toPx(v: item:textShadowOffsetX, scale: scale);
				local Int is shY: toPx(v: item:textShadowOffsetY, scale: scale);
				local Int is shBlur: maxInt(a: 0, b: toPx(v: item:textShadowBlur, scale: scale));

				local Int is clipX0: maxInt(a: ox, b: x);
				local Int is clipY0: maxInt(a: oy, b: y);
				local Int is clipX1: minInt(a: ox + docW, b: x + boxW);
				local Int is clipY1: minInt(a: oy + docH, b: y + boxH);
				if { clipX1 > clipX0 && clipY1 > clipY0 } then {
					ctx:setClip(x: clipX0, y: clipY0, w: clipX1 - clipX0, h: clipY1 - clipY0);
					drawTextBox(
						ctx: ctx,
						item: item,
						resolvedText: resolvedText,
						resolvedPrefix: resolvedPrefix,
						resolvedSuffix: resolvedSuffix,
						x: x,
						y: y,
						boxW: boxW,
						boxH: boxH,
						pxH: pxH,
						outPx: outPx,
						shX: shX,
						shY: shY,
						shBlur: shBlur
					);
					ctx:clearClip();
				}
			}
		]
	}

	local Function is drawSelectionAt(
		DrawContext is ctx,
		WidgetItem is item,
		ItemPlacement is p,
		Int is ox,
		Int is oy,
		Float is scale
	){
		local Int is x: ox + toPx(v: p:x, scale: scale);
		local Int is y: oy + toPx(v: p:y, scale: scale);
		match item:kind when [
			WidgetItemKind:SURFACE: {
				local Int is w: maxInt(a: 1, b: toPx(v: item:width, scale: scale));
				local Int is h: maxInt(a: 1, b: toPx(v: item:height, scale: scale));
				local Int is rad: toPx(v: item:cornerRadius, scale: scale);
				ctx:strokeRoundRect(x: x - 2, y: y - 2, w: w + 4, h: h + 4, radius: rad + 2, color: SpecWidgetsConsts:COLOR_SELECTION, thickness: 2);
				drawHandle(ctx: ctx, hx: x, hy: y);
				drawHandle(ctx: ctx, hx: x + w, hy: y);
				drawHandle(ctx: ctx, hx: x + w, hy: y + h);
				drawHandle(ctx: ctx, hx: x, hy: y + h);
			},
			WidgetItemKind:LINE: {
				local Int is x1: ox + toPx(v: item:lineEndXFor(p: p), scale: scale);
				local Int is y1: oy + toPx(v: item:lineEndYFor(p: p), scale: scale);
				drawHandle(ctx: ctx, hx: x, hy: y);
				drawHandle(ctx: ctx, hx: x1, hy: y1);
			},
			WidgetItemKind:TEXT: {
				local Int is boxW: maxInt(a: 16, b: toPx(v: item:width, scale: scale));
				local Int is boxH: maxInt(a: 16, b: toPx(v: item:height, scale: scale));
				ctx:strokeRect(x: x, y: y, w: boxW, h: boxH, color: SpecWidgetsConsts:COLOR_SELECTION, thickness: 1);
				drawHandle(ctx: ctx, hx: x, hy: y);
				drawHandle(ctx: ctx, hx: x + boxW, hy: y);
				drawHandle(ctx: ctx, hx: x + boxW, hy: y + boxH);
				drawHandle(ctx: ctx, hx: x, hy: y + boxH);
			}
		]
	}

	local Function of String is resolveAffix(Map of String is overrides, String is varKey, String is fallback){
		if { varKey:length() > 0 && overrides:has(key: varKey) } then {
			local String is val: overrides:get(key: varKey, default: '');
			if { val:length() > 0 } then { return val; }
		}
		return fallback;
	}

	local Function is drawTextBox(
		DrawContext is ctx,
		WidgetItem is item,
		String is resolvedText,
		String is resolvedPrefix,
		String is resolvedSuffix,
		Int is x,
		Int is y,
		Int is boxW,
		Int is boxH,
		Int is pxH,
		Int is outPx,
		Int is shX,
		Int is shY,
		Int is shBlur
	){
		local Int is lineH: maxInt(a: 12, b: ctx:measureTextHeight(pixelHeight: pxH, bold: item:bold));
		local Boolean is hasPrefix: item:controllable && resolvedPrefix:length() > 0;
		local Boolean is hasSuffix: item:controllable && resolvedSuffix:length() > 0;
		local String is drawPrefix: if({ hasPrefix && resolvedText:length() > 0 && !resolvedPrefix:sEndsWith(suffix: ' ') }, {
			"{{resolvedPrefix}} "
		}, {
			if({ hasPrefix }, { resolvedPrefix }, { '' })
		});
		local String is drawSuffix: if({ hasSuffix && (resolvedText:length() > 0 || hasPrefix) && !resolvedSuffix:sStartsWith(prefix: ' ') }, {
			" {{resolvedSuffix}}"
		}, {
			if({ hasSuffix }, { resolvedSuffix }, { '' })
		});
		if { !item:textWrap || hasPrefix || hasSuffix } then {
			local Int is preW: if({ hasPrefix }, { ctx:measureTextWidth(text: drawPrefix, pixelHeight: pxH, bold: item:prefixBold) }, { 0 });
			local Int is bodyW: ctx:measureTextWidth(text: resolvedText, pixelHeight: pxH, bold: item:bold);
			local Int is sufW: if({ hasSuffix }, { ctx:measureTextWidth(text: drawSuffix, pixelHeight: pxH, bold: item:suffixBold) }, { 0 });
			local Int is totalW: preW + bodyW + sufW;
			if { !item:textWrap || totalW <= boxW } then {
				local Int is curX: alignedX(x: x, boxW: boxW, lineW: totalW, hAlign: item:textHAlign);
				local Int is curY: alignedY(y: y, boxH: boxH, totalH: lineH, vAlign: item:textVAlign);
				if { hasPrefix } then {
					drawStyledSpan(
						ctx: ctx, x: curX, y: curY, text: drawPrefix, item: item,
						pxH: pxH, bold: item:prefixBold, outPx: outPx, shX: shX, shY: shY, shBlur: shBlur
					);
					curX: curX + preW;
				}
				drawStyledSpan(
					ctx: ctx, x: curX, y: curY, text: resolvedText, item: item,
					pxH: pxH, bold: item:bold, outPx: outPx, shX: shX, shY: shY, shBlur: shBlur
				);
				curX: curX + bodyW;
				if { hasSuffix } then {
					drawStyledSpan(
						ctx: ctx, x: curX, y: curY, text: drawSuffix, item: item,
						pxH: pxH, bold: item:suffixBold, outPx: outPx, shX: shX, shY: shY, shBlur: shBlur
					);
				}
				return;
			}
		}

		local String is full: if({ item:controllable }, { "{{drawPrefix}}{{resolvedText}}{{drawSuffix}}" }, { resolvedText });
		local Array of String is lines: wrapLines(ctx: ctx, text: full, maxW: boxW, pxH: pxH, bold: item:bold);
		local Int is totalH: lines:length() * lineH;
		local Int is curY: alignedY(y: y, boxH: boxH, totalH: totalH, vAlign: item:textVAlign);
		lines:each(action: local Function(String is lineStr){
			local Int is lw: ctx:measureTextWidth(text: lineStr, pixelHeight: pxH, bold: item:bold);
			local Int is lx: alignedX(x: x, boxW: boxW, lineW: lw, hAlign: item:textHAlign);
			drawStyledSpan(ctx: ctx, x: lx, y: curY, text: lineStr, item: item, pxH: pxH, bold: item:bold, outPx: outPx, shX: shX, shY: shY, shBlur: shBlur);
			curY: curY + lineH;
		});
	}

	local Function is drawStyledSpan(
		DrawContext is ctx,
		Int is x,
		Int is y,
		String is text,
		WidgetItem is item,
		Int is pxH,
		Boolean is bold,
		Int is outPx,
		Int is shX,
		Int is shY,
		Int is shBlur
	){
		ctx:drawTextStyled(
			x: x,
			y: y,
			text: text,
			color: item:textColorArgb,
			pixelHeight: pxH,
			bold: bold,
			outlinePx: outPx,
			outlineColor: item:textOutlineColorArgb,
			shadowOffsetX: shX,
			shadowOffsetY: shY,
			shadowBlur: shBlur,
			shadowColor: item:textShadowColorArgb
		);
	}

	local Function of Array of String is wrapLines(DrawContext is ctx, String is text, Int is maxW, Int is pxH, Boolean is bold){
		local Array of String is out: Array();
		local Array of String is words: text:split(delimiter: ' ');
		local String is cur: '';
		words:each(action: local Function(String is w){
			if { cur:length() == 0 } then {
				cur: w;
			} else {
				local String is cand: "{{cur}} {{w}}";
				if { ctx:measureTextWidth(text: cand, pixelHeight: pxH, bold: bold) <= maxW } then {
					cur: cand;
				} else {
					out:add(item: cur);
					cur: w;
				}
			}
		});
		if { cur:length() > 0 || out:length() == 0 } then {
			out:add(item: cur);
		}
		return out;
	}

	local Function of Int is alignedX(Int is x, Int is boxW, Int is lineW, WidgetTextAlign is hAlign){
		match hAlign when [
			WidgetTextAlign:CENTER: { return x + ((boxW - lineW) / 2); },
			WidgetTextAlign:RIGHT: { return x + (boxW - lineW); },
			else: { return x; }
		]
	}

	local Function of Int is alignedY(Int is y, Int is boxH, Int is totalH, WidgetAlign is vAlign){
		match vAlign when [
			WidgetAlign:CENTER: { return y + ((boxH - totalH) / 2); },
			WidgetAlign:END: { return y + (boxH - totalH); },
			else: { return y; }
		]
	}

	local Function of Int is minInt(Int is a, Int is b){
		return if({ a < b }, { a }, { b });
	}

	local Function is drawHandle(DrawContext is ctx, Int is hx, Int is hy){
		ctx:fillRect(x: hx - 4, y: hy - 4, w: 8, h: 8, color: -1);
		ctx:strokeRect(x: hx - 4, y: hy - 4, w: 8, h: 8, color: SpecWidgetsConsts:COLOR_SELECTION, thickness: 1);
	}

	local Function of FillStyle is buildFillStyle(WidgetItem is item){
		local Color is cA: Color:fromArgb(argb: item:fillColorArgb);
		local Color is cB: Color:fromArgb(argb: item:gradientColorBArgb);
		if { item:fillKind == SurfaceFillKind:LINEAR } then {
			return LinearFill(
				bounds: GradientBounds:INSCRIBE,
				colorA: cA,
				colorB: cB,
				angleDeg: item:gradientAngleDeg,
				blendWidth: item:gradientBlendWidth,
				reflected: item:gradientReflected
			) as FillStyle;
		}
		if { item:fillKind == SurfaceFillKind:RADIAL } then {
			return RadialFill(
				bounds: GradientBounds:INSCRIBE,
				colorA: cA,
				colorB: cB,
				blendWidth: item:gradientBlendWidth,
				reflected: item:gradientReflected
			) as FillStyle;
		}
		return SolidFill(colorA: cA) as FillStyle;
	}

	local Function is drawStyledLine(
		DrawContext is ctx,
		Int is x0,
		Int is y0,
		Int is x1,
		Int is y1,
		Int is color,
		Float is thickness,
		StrokeStyle is style
	){
		if { style == StrokeStyle:NONE || thickness <= 0.0 || color == 0 } then { return; }
		local Float is effT: max(a: 1.0, b: thickness);
		if { style == StrokeStyle:SINGLE } then {
			ctx:drawLine(x0: x0, y0: y0, x1: x1, y1: y1, color: color, thickness: effT);
			return;
		}
		local Float is dx: (x1 - x0) as Float;
		local Float is dy: (y1 - y0) as Float;
		local Float is len: sqrt(value: dx * dx + dy * dy);
		if { len < 0.001 } then {
			ctx:drawLine(x0: x0, y0: y0, x1: x1, y1: y1, color: color, thickness: effT);
			return;
		}
		local Float is ux: dx / len;
		local Float is uy: dy / len;
		if { style == StrokeStyle:DOTTED } then {
			local Float is dashLen: max(a: 2.0, b: effT * 1.5);
			local Float is stepLen: max(a: 4.0, b: dashLen * 2.2);
			local Float is dist: 0.0;
			while { dist < len } {
				local Float is segEnd: min(a: len, b: dist + dashLen);
				ctx:drawLine(
					x0: x0 + toPx(v: ux * dist, scale: 1.0),
					y0: y0 + toPx(v: uy * dist, scale: 1.0),
					x1: x0 + toPx(v: ux * segEnd, scale: 1.0),
					y1: y0 + toPx(v: uy * segEnd, scale: 1.0),
					color: color,
					thickness: effT
				);
				dist: dist + stepLen;
			}
			return;
		}
		local Float is nx: 0.0 - uy;
		local Float is ny: ux;
		local Float is off: max(a: 1.0, b: effT * 0.45);
		local Float is subT: max(a: 1.0, b: effT * 0.45);
		local Int is cA: color;
		local Int is cB: color;
		if { style != StrokeStyle:DOUBLE } then {
			local Color is bc: Color:fromArgb(argb: color);
			local Int is lightC: bc:lighten(amount: 0.38):toArgb();
			local Int is darkC: bc:darken(amount: 0.42):toArgb();
			if { style == StrokeStyle:GROOVE || style == StrokeStyle:INSET } then {
				cA: darkC;
				cB: lightC;
			} else {
				cA: lightC;
				cB: darkC;
			}
		}
		local Int is oxA: toPx(v: nx * off, scale: 1.0);
		local Int is oyA: toPx(v: ny * off, scale: 1.0);
		local Int is oxB: toPx(v: 0.0 - nx * off, scale: 1.0);
		local Int is oyB: toPx(v: 0.0 - ny * off, scale: 1.0);
		ctx:drawLine(x0: x0 + oxA, y0: y0 + oyA, x1: x1 + oxA, y1: y1 + oyA, color: cA, thickness: subT);
		ctx:drawLine(x0: x0 + oxB, y0: y0 + oyB, x1: x1 + oxB, y1: y1 + oyB, color: cB, thickness: subT);
	}

	local Function of Int is toPx(Float is v, Float is scale){
		local Float is scaled: v * scale;
		return if({ scaled >= 0.0 }, { (scaled + 0.5) as Int }, { (scaled - 0.5) as Int });
	}

	local Function of Int is maxInt(Int is a, Int is b){
		return if({ a > b }, { a }, { b });
	}

	local Function of Boolean is containsInt(Array of Int is arr, Int is target){
		local Int is i: 0;
		while { i < arr:length() } {
			if { arr:get(index: i) == target } then { return true; }
			i: i + 1;
		}
		return false;
	}

	## Computes shadow and border bleed padding `[left, top, right, bottom]` in points for [doc].
	held Function of Array of Float is shadowMarginsPt(WidgetDoc is doc){
		local Float is left: 0.0;
		local Float is top: 0.0;
		local Float is right: 1.0;
		local Float is bottom: 1.0;
		local Int is docW: doc:widthPt;
		local Int is docH: doc:heightPt;
		times doc:items:length() { (Int is i)
			local WidgetItem is it: doc:items:get(index: i);
			local Float is reach: if({ it:shadowColorArgb != 0 }, { it:shadowBlur + it:shadowSpread }, { 0.0 });
			local Float is borderBleed: if({ it:borderWidth > it:lineThickness }, { it:borderWidth }, { it:lineThickness });
			local Float is sxOff: if({ it:shadowColorArgb != 0 }, { it:shadowOffsetX }, { 0.0 });
			local Float is syOff: if({ it:shadowColorArgb != 0 }, { it:shadowOffsetY }, { 0.0 });
			times it:placements:length() { (Int is pi)
				local ItemPlacement is pl: it:placements:get(index: pi);
				local Float is x0: pl:x + sxOff - reach - borderBleed;
				local Float is y0: pl:y + syOff - reach - borderBleed;
				local Float is x1: pl:x + it:width + sxOff + reach + borderBleed;
				local Float is y1: pl:y + it:height + syOff + reach + borderBleed;
				if { x0 < 0.0 && (0.0 - x0) > left } then { left: 0.0 - x0; }
				if { y0 < 0.0 && (0.0 - y0) > top } then { top: 0.0 - y0; }
				if { x1 > (docW as Float) && (x1 - (docW as Float)) > right } then { right: x1 - (docW as Float); }
				if { y1 > (docH as Float) && (y1 - (docH as Float)) > bottom } then { bottom: y1 - (docH as Float); }
			}
		}
		return Array([left, top, right, bottom]);
	}
}
