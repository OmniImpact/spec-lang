#! specunit: suite
#! Comprehensive unit tests for base:loom (LoomRect, LoomLine, LoomCurve, LoomPolygon, LoomShadow) and DrawContext delegation.

Class of SpecUnitTest is TestLoom{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', Array],
		['base', 'fiber', [FiberTarget, RenderQuality]],
		['base', 'loom', [LoomCurve, LoomLine, LoomPolygon, LoomRect, LoomShadow]],
		['base', 'fabric', [DrawContext, PixelCanvas]]
	];

	replace [Str] is testGroup: ['stdlib', 'loom'];
	replace TestScope is testScope: TestScope:SURFACE;

	local Function of FiberTarget is targetOf(PixelCanvas is c){
		return FiberTarget(
			pixelsPtr: c:pixelsAddr(), width: c:width, height: c:height,
			hasClip: false, clipX: 0, clipY: 0, clipW: 0, clipH: 0
		);
	}

	Function is testLoomRectAndRoundRect(){
		local PixelCanvas is c: (width: 40, height: 40);
		c:clear(color: 0xFF000000);
		local FiberTarget is t: targetOf(c: c);

		LoomRect:fillRect(target: t, x: 2, y: 2, w: 10, h: 10, color: 0xFFFF0000);
		Assert:areEqualInt(0xFFFF0000, c:getPixel(x: 2, y: 2));
		Assert:areEqualInt(0xFFFF0000, c:getPixel(x: 11, y: 11));
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 12, y: 11));

		LoomRect:strokeRect(target: t, x: 15, y: 2, w: 10, h: 10, color: 0xFF00FF00, thickness: 2);
		Assert:areEqualInt(0xFF00FF00, c:getPixel(x: 15, y: 2));
		Assert:areEqualInt(0xFF00FF00, c:getPixel(x: 16, y: 3));
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 18, y: 5));

		LoomRect:fillRoundRect(target: t, x: 2, y: 16, w: 20, h: 20, radius: 6, color: 0xFF0000FF);
		Assert:areEqualInt(0xFF0000FF, c:getPixel(x: 12, y: 26));
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 2, y: 16));
	}

	Function is testLoomLinePolylineAndArrow(){
		local PixelCanvas is c: (width: 48, height: 48);
		c:clear(color: 0xFF000000);
		local FiberTarget is t: targetOf(c: c);

		LoomLine:drawLine(target: t, x0: 4, y0: 4, x1: 20, y1: 4, color: 0xFFFFFFFF, thickness: 2.0);
		Assert:areEqualInt(0xFFFFFFFF, c:getPixel(x: 12, y: 4));
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 12, y: 8));

		local Array of Int is xs: Array();
		local Array of Int is ys: Array();
		xs:add(item: 4);
		ys:add(item: 14);
		xs:add(item: 24);
		ys:add(item: 14);
		xs:add(item: 24);
		ys:add(item: 30);
		LoomLine:drawPolyline(target: t, xs: xs, ys: ys, color: 0xFF00FF00, thickness: 2.0, closed: true);
		Assert:areEqualInt(0xFF00FF00, c:getPixel(x: 14, y: 14));
		Assert:areEqualInt(0xFF00FF00, c:getPixel(x: 24, y: 22));
		# Closing edge midpoint (14, 22) should be lit
		Assert:isTrue(c:getPixel(x: 14, y: 22) != 0xFF000000);

		# Dashed line has lit segments and unlit gaps
		LoomLine:drawDashedLine(
			target: t, x0: 4, y0: 40, x1: 44, y1: 40, color: 0xFFFF0000,
			thickness: 2.0, dashLen: 6.0, gapLen: 6.0
		);
		Assert:isTrue(c:getPixel(x: 6, y: 40) != 0xFF000000);
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 13, y: 40));

		# Arrow draws shaft and head
		LoomLine:drawArrow(target: t, x0: 30, y0: 10, x1: 42, y1: 10, color: 0xFF00FFFF, thickness: 2.0, headSize: 5.0);
		Assert:isTrue(c:getPixel(x: 35, y: 10) != 0xFF000000);
	}

	Function is testLoomCurveCirclesEllipsesBeziers(){
		local PixelCanvas is c: (width: 64, height: 64);
		c:clear(color: 0xFF000000);
		local FiberTarget is t: targetOf(c: c);

		LoomCurve:fillCircle(target: t, cx: 16, cy: 16, r: 8, color: 0xFFFF0000);
		Assert:areEqualInt(0xFFFF0000, c:getPixel(x: 16, y: 16));
		Assert:areEqualInt(0xFFFF0000, c:getPixel(x: 16, y: 9));
		local Int is edgePx: (c:getPixel(x: 16, y: 8) >> 16) & 255;
		Assert:isTrue(edgePx > 100 && edgePx < 255);
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 16, y: 7));

		LoomCurve:strokeCircle(target: t, cx: 44, cy: 16, r: 6, color: 0xFF00FF00);
		Assert:areEqualInt(0xFF00FF00, c:getPixel(x: 50, y: 16));
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 44, y: 16));

		LoomCurve:fillEllipse(target: t, cx: 20, cy: 40, rx: 12, ry: 6, color: 0xFF0000FF);
		Assert:areEqualInt(0xFF0000FF, c:getPixel(x: 20, y: 40));
		Assert:areEqualInt(0xFF0000FF, c:getPixel(x: 31, y: 40));
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 20, y: 32));

		LoomCurve:strokeEllipse(target: t, cx: 48, cy: 40, rx: 10, ry: 5, color: 0xFFFFFF00, thickness: 2.0);
		Assert:isTrue(c:getPixel(x: 58, y: 40) != 0xFF000000);
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 48, y: 40));

		LoomCurve:drawQuadBezier(
			target: t, x0: 4, y0: 56, cx: 32, cy: 48, x1: 60, y1: 56, color: 0xFFFF00FF, thickness: 2.0, segments: 16
		);
		Assert:isTrue(c:getPixel(x: 4, y: 56) != 0xFF000000);
		Assert:isTrue(c:getPixel(x: 32, y: 52) != 0xFF000000);

		LoomCurve:drawCubicBezier(
			target: t, x0: 4, y0: 60, cx0: 20, cy0: 56, cx1: 44, cy1: 62, x1: 60, y1: 60,
			color: 0xFF00FFFF, thickness: 2.0, segments: 16
		);
		Assert:isTrue(c:getPixel(x: 60, y: 60) != 0xFF000000);
	}

	Function is testLoomPolygonFillAndStroke(){
		local PixelCanvas is c: (width: 48, height: 48);
		c:clear(color: 0xFF000000);
		local FiberTarget is t: targetOf(c: c);

		# Concave L-shaped polygon: (4,4)->(24,4)->(24,14)->(14,14)->(14,24)->(4,24)
		local Array of Int is xs: Array();
		local Array of Int is ys: Array();
		xs:add(item: 4);
		ys:add(item: 4);
		xs:add(item: 24);
		ys:add(item: 4);
		xs:add(item: 24);
		ys:add(item: 14);
		xs:add(item: 14);
		ys:add(item: 14);
		xs:add(item: 14);
		ys:add(item: 24);
		xs:add(item: 4);
		ys:add(item: 24);

		LoomPolygon:fillPolygon(target: t, xs: xs, ys: ys, color: 0xFF112233);
		Assert:areEqualInt(0xFF112233, c:getPixel(x: 8, y: 8));
		Assert:areEqualInt(0xFF112233, c:getPixel(x: 20, y: 8));
		Assert:areEqualInt(0xFF112233, c:getPixel(x: 8, y: 20));
		# Concave cutout region must remain background
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 20, y: 20));

		# Sampled gradient polygon
		local Array of Int is txs: Array();
		local Array of Int is tys: Array();
		txs:add(item: 28);
		tys:add(item: 28);
		txs:add(item: 44);
		tys:add(item: 28);
		txs:add(item: 44);
		tys:add(item: 44);
		txs:add(item: 28);
		tys:add(item: 44);
		LoomPolygon:fillPolygonSampled(
			target: t, xs: txs, ys: tys,
			sampleColor: Function of Int (Int is px, Int is py){
				return (255 << 24) | ((px & 255) << 16) | ((py & 255) << 8) | 0x80;
			}
		);
		local Int is sampled: c:getPixel(x: 36, y: 38);
		Assert:areEqualInt(0xFF242680, sampled);

		LoomPolygon:strokePolygon(target: t, xs: xs, ys: ys, color: 0xFFFFFFFF, thickness: 2.0);
		Assert:areEqualInt(0xFFFFFFFF, c:getPixel(x: 10, y: 4));
	}

	Function is testLoomShadowAndDrawContextDelegation(){
		local PixelCanvas is c: (width: 64, height: 64);
		c:clear(color: 0xFFFFFFFF);
		local FiberTarget is t: targetOf(c: c);

		LoomShadow:drawShadow(
			target: t, x: 16, y: 16, w: 24, h: 24, radius: 4,
			offsetX: 0, offsetY: 2, blurRadius: 6, color: 0x80000000, spread: 0
		);
		# Center of shadow should be darkened relative to white
		local Int is center: c:getPixel(x: 28, y: 28);
		Assert:isTrue(((center >> 16) & 255) < 200);
		# Outer blur halo should be slightly darkened
		local Int is halo: c:getPixel(x: 28, y: 15);
		Assert:isTrue(((halo >> 16) & 255) < 255);
		Assert:isTrue(LoomShadow:innerShadowFactor(sdShift: -10.0, blur: 6, blurF: 6.0) == 0.0);
		Assert:isTrue(LoomShadow:innerShadowFactor(sdShift: 0.0, blur: 6, blurF: 6.0) > 0.5);

		# Verify DrawContext exposes Loom primitives and honors pushVisual (translation + scale)
		c:clear(color: 0xFF000000);
		local DrawContext is ctx: (canvas: c);
		ctx:pushVisual(offsetX: 10.0, offsetY: 12.0, scaleX: 2.0, scaleY: 2.0, anchorX: 10.0, anchorY: 10.0);
		ctx:fillEllipse(cx: 10, cy: 10, rx: 5, ry: 4, color: 0xFFABCDEF);
		ctx:popVisual();
		Assert:areEqualInt(0xFFABCDEF, c:getPixel(x: 20, y: 22));
		# Scaled radius: rx=5 * 2 = 10 -> cx=20 + 9 = 29 should be filled, 20 + 11 = 31 should be background
		Assert:areEqualInt(0xFFABCDEF, c:getPixel(x: 29, y: 22));
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 31, y: 22));
		Assert:areEqualInt(0xFF000000, c:getPixel(x: 10, y: 10));

		# Verify RenderQuality:LOW disables AA (strictly binary) while HIGH blends perimeter
		c:clear(color: 0xFF000000);
		LoomCurve:fillCircle(target: t, cx: 16, cy: 16, r: 8, color: 0xFFFFFFFF, quality: RenderQuality:LOW);
		local Boolean is foundBinaryOnly: true;
		local Int is px: 7;
		while { px <= 25 } {
			local Int is col: c:getPixel(x: px, y: 10);
			if { col != 0xFF000000 && col != 0xFFFFFFFF } then { foundBinaryOnly: false; }
			px: px + 1;
		}
		Assert:isTrue(foundBinaryOnly);

		c:clear(color: 0xFF000000);
		LoomCurve:fillCircle(target: t, cx: 16, cy: 16, r: 8, color: 0xFFFFFFFF, quality: RenderQuality:HIGH);
		local Boolean is foundAaEdge: false;
		px: 7;
		while { px <= 25 } {
			local Int is col: c:getPixel(x: px, y: 10);
			if { col != 0xFF000000 && col != 0xFFFFFFFF } then { foundAaEdge: true; }
			px: px + 1;
		}
		Assert:isTrue(foundAaEdge);
	}
}
