#! Package base:theo
#! 2D virtual terminal cell buffer with clipping and drawing primitives.

Class is TheoBuffer{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', TheoCell],
		['base', 'theo', TheoColor]
	];

	Int is width: 80;
	Int is height: 24;
	Array of TheoCell is cells: Array();

	Int is clipX: 0;
	Int is clipY: 0;
	Int is clipW: 80;
	Int is clipH: 24;

	## Initializes a new [TheoBuffer] instance with [width], [height].
	replace Function is init(Int is width: 80, Int is height: 24){
		resize(width: width, height: height);
	}

	## Executes resize with [width], [height].
	Function is resize(Int is width, Int is height){
		local Int is w: if({ width < 1 }, { 1 }, { width });
		local Int is h: if({ height < 1 }, { 1 }, { height });
		:width: w;
		:height: h;
		clipX: 0;
		clipY: 0;
		clipW: w;
		clipH: h;
		cells: Array();
		local Int is total: w * h;
		local Int is i: 0;
		while { i < total } {
			cells:add(item: TheoCell());
			i: i + 1;
		}
	}

	## Sets clip using [x], [y], [w], [h].
	Function is setClip(Int is x, Int is y, Int is w, Int is h){
		local Int is x0: if({ x < 0 }, { 0 }, { x });
		local Int is y0: if({ y < 0 }, { 0 }, { y });
		local Int is x1: x + w;
		local Int is y1: y + h;
		if { x1 > width } then { x1: width; }
		if { y1 > height } then { y1: height; }
		clipX: x0;
		clipY: y0;
		clipW: if({ x1 > x0 }, { x1 - x0 }, { 0 });
		clipH: if({ y1 > y0 }, { y1 - y0 }, { 0 });
	}

	## Executes clear clip.
	Function is clearClip(){
		clipX: 0;
		clipY: 0;
		clipW: width;
		clipH: height;
	}

	## Executes clear.
	Function is clear(){
		local Int is i: 0;
		local Int is n: cells:length();
		local TheoColor is none: TheoColor:none();
		while { i < n } {
			local TheoCell is c: cells:get(index: i);
			c:ch: ' ';
			c:fg: none;
			c:bg: none;
			c:fgOwned: false;
			c:bgOwned: false;
			c:bold: false;
			c:underline: false;
			c:reverse: false;
			i: i + 1;
		}
	}

	## Computes/returns cell at (`TheoCell`) from [x], [y].
	Function of TheoCell is cellAt(Int is x, Int is y){ cells:get(index: y * width + x) }

	## Sets cell using [x], [y], [ch], [fg].
	Function is setCell(
		Int is x,
		Int is y,
		String is ch,
		TheoColor is fg: TheoColor:none(),
		TheoColor is bg: TheoColor:none(),
		Boolean is bold: false,
		Boolean is underline: false,
		Boolean is reverse: false
	){
		if { x < clipX || x >= clipX + clipW || y < clipY || y >= clipY + clipH } then {
			return;
		}
		if { x < 0 || x >= width || y < 0 || y >= height } then {
			return;
		}
		local TheoCell is c: cells:get(index: y * width + x);
		c:ch: ch;
		# Caller-supplied colors may be shared across many cells (e.g. [fillRect]), so they are never mutated in place.
		if { fg:isSet() } then {
			c:fg: fg;
			c:fgOwned: false;
		}
		if { bg:isSet() } then {
			c:bg: bg;
			c:bgOwned: false;
		}
		c:bold: bold;
		c:underline: underline;
		c:reverse: reverse;
	}

	## Sets a cell using unboxed packed 32-bit RGB colors ([Color32]).
	##
	## Reuses the cell's RGB [TheoColor]s in place only when this method created them (`fgOwned` / `bgOwned`);
	## colors assigned through [setCell] may be shared with other cells and are replaced instead of mutated.
	Function is setCellRgb(Int is x, Int is y, String is ch, Int is fgRgb, Int is bgRgb, Boolean is bold: false){
		if { x < clipX || x >= clipX + clipW || y < clipY || y >= clipY + clipH } then {
			return;
		}
		if { x < 0 || x >= width || y < 0 || y >= height } then {
			return;
		}
		local TheoCell is c: cells:get(index: y * width + x);
		c:ch: ch;
		local Int is fr: (fgRgb >> 16) & 255;
		local Int is fg: (fgRgb >> 8) & 255;
		local Int is fb: fgRgb & 255;
		if { c:fgOwned && c:fg:kind == 2 } then {
			c:fg:c1: fr;
			c:fg:c2: fg;
			c:fg:c3: fb;
		} else {
			c:fg: TheoColor:rgb(r: fr, g: fg, b: fb);
			c:fgOwned: true;
		}
		local Int is br: (bgRgb >> 16) & 255;
		local Int is bg: (bgRgb >> 8) & 255;
		local Int is bb: bgRgb & 255;
		if { c:bgOwned && c:bg:kind == 2 } then {
			c:bg:c1: br;
			c:bg:c2: bg;
			c:bg:c3: bb;
		} else {
			c:bg: TheoColor:rgb(r: br, g: bg, b: bb);
			c:bgOwned: true;
		}
		c:bold: bold;
		c:underline: false;
		c:reverse: false;
	}

	## Blits a `w * (h * 2)` packed [Color32] pixel list into `h` half-block (`'▀'`) rows at `(x, y)`.
	Function is blitRgb(Int is x, Int is y, Int is w, Int is h, [Int] is pixels){
		if { w <= 0 || h <= 0 || pixels:length() < w * h * 2 } then { return; }
		local Int is cy: 0;
		while { cy < h } {
			local Int is topOff: (cy * 2) * w;
			local Int is botOff: (cy * 2 + 1) * w;
			local Int is cx: 0;
			while { cx < w } {
				setCellRgb(
					x: x + cx,
					y: y + cy,
					ch: '▀',
					fgRgb: pixels:get(index: topOff + cx),
					bgRgb: pixels:get(index: botOff + cx)
				);
				cx: cx + 1;
			}
			cy: cy + 1;
		}
	}

	## Executes fill rect with [x], [y], [w], [h], ....
	Function is fillRect(Int is x, Int is y, Int is w, Int is h, TheoColor is fg: TheoColor:none(), TheoColor is bg: TheoColor:none()){
		local Int is ry: 0;
		while { ry < h } {
			local Int is rx: 0;
			while { rx < w } {
				setCell(x: x + rx, y: y + ry, ch: ' ', fg: fg, bg: bg);
				rx: rx + 1;
			}
			ry: ry + 1;
		}
	}

	## Executes draw text with [x], [y], [text], [fg].
	Function is drawText(
		Int is x,
		Int is y,
		String is text,
		TheoColor is fg: TheoColor:none(),
		TheoColor is bg: TheoColor:none(),
		Boolean is bold: false,
		Boolean is underline: false,
		Boolean is reverse: false
	){
		local Int is n: text:length();
		local Int is i: 0;
		local Int is col: 0;
		while { i < n } {
			local Int is b: text:byteAt(index: i, default: 32);
			local Int is step: 1;
			if { b >= 240 && b < 248 } then { step: 4; } else {
				if { b >= 224 && b < 240 } then { step: 3; } else {
					if { b >= 192 && b < 224 } then { step: 2; }
				}
			}
			local Int is endIdx: i + step;
			if { endIdx > n } then { endIdx: n; }
			local String is ch: text:substring(start: i, end: endIdx);
			setCell(x: x + col, y: y, ch: ch, fg: fg, bg: bg, bold: bold, underline: underline, reverse: reverse);
			col: col + 1;
			i: endIdx;
		}
	}

	## Executes draw box with [x], [y], [w], [h], ....
	Function is drawBox(
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		TheoColor is borderColor: TheoColor:none(),
		TheoColor is bg: TheoColor:none(),
		Boolean is rounded: true
	){
		if { w < 2 || h < 2 } then { return; }
		local String is tl: if({ rounded }, { '╭' }, { '┌' });
		local String is tr: if({ rounded }, { '╮' }, { '┐' });
		local String is bl: if({ rounded }, { '╰' }, { '└' });
		local String is br: if({ rounded }, { '╯' }, { '┘' });
		setCell(x: x, y: y, ch: tl, fg: borderColor, bg: bg);
		setCell(x: x + w - 1, y: y, ch: tr, fg: borderColor, bg: bg);
		setCell(x: x, y: y + h - 1, ch: bl, fg: borderColor, bg: bg);
		setCell(x: x + w - 1, y: y + h - 1, ch: br, fg: borderColor, bg: bg);
		local Int is ix: 1;
		while { ix < w - 1 } {
			setCell(x: x + ix, y: y, ch: '─', fg: borderColor, bg: bg);
			setCell(x: x + ix, y: y + h - 1, ch: '─', fg: borderColor, bg: bg);
			ix: ix + 1;
		}
		local Int is iy: 1;
		while { iy < h - 1 } {
			setCell(x: x, y: y + iy, ch: '│', fg: borderColor, bg: bg);
			setCell(x: x + w - 1, y: y + iy, ch: '│', fg: borderColor, bg: bg);
			iy: iy + 1;
		}
	}

	## Renders row [y] as plain unstyled text (useful for unit-test assertions).
	Function of String is rowText(Int is y){
		if { y < 0 || y >= height } then { return ''; }
		local Array of String is parts: Array();
		local Int is x: 0;
		while { x < width } {
			parts:add(item: cellAt(x: x, y: y):ch);
			x: x + 1;
		}
		return parts:join(separator: '');
	}
}
