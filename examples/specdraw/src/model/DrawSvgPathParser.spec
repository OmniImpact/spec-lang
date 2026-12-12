#! Package specdraw:model
#! SVG `d` path parser converting path commands into transformed [DrawShape] curve subpaths.

## Parses SVG path `d` strings into [DrawShape] (`ShapeKind:CURVE`) instances.
Class is DrawSvgPathParser{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['specdraw', 'model', [DrawShape, ShapeKind, ShapeNode]]
	];

	## Parses [d] using affine matrix [mat] (`[a, b, c, d, e, f]`) and appends subpaths to [outShapes].
	Function is parsePath(
		String is d,
		Array of Float is mat,
		Array of DrawShape is outShapes
	){
		local Int is len: d:length();
		local Int is pos: 0;
		local Float is curX: 0.0;
		local Float is curY: 0.0;
		local Float is startX: 0.0;
		local Float is startY: 0.0;
		local Float is lastCpX: 0.0;
		local Float is lastCpY: 0.0;
		local Int is prevCmd: 0;
		local Int is cmd: 0;

		local Array of ShapeNode is curNodes: Array();
		local Boolean is curClosed: false;

		while { pos < len } {
			pos: skipWsComma(s: d, pos: pos);
			if { pos >= len } then {
				pos: len;
			} else {
				local Int is ch: d:charCodeAt(index: pos, default: 0);
				if { isAlpha(ch: ch) } then {
					cmd: ch;
					pos: pos + 1;
				} else {
					if { cmd == 0 } then {
						pos: pos + 1;
					} else {
						if { cmd == 77 } then { cmd: 76; }
						if { cmd == 109 } then { cmd: 108; }
					}
				}

				if { cmd == 90 || cmd == 122 } then {
					curClosed: true;
					curX: startX;
					curY: startY;
					lastCpX: curX;
					lastCpY: curY;
					prevCmd: cmd;
					cmd: 0;
				} else {
					if { cmd == 77 || cmd == 109 } then {
						if { curNodes:length() >= 2 } then {
							emitSubpath(nodes: curNodes, closed: curClosed, outShapes: outShapes);
							curNodes: Array();
							curClosed: false;
						} else {
							curNodes:clear();
							curClosed: false;
						}
						local Array of Int is pOut: Array([pos]);
						local Float is nx: readNum(s: d, posOut: pOut);
						local Float is ny: readNum(s: d, posOut: pOut);
						pos: pOut:get(index: 0);
						if { cmd == 109 } then {
							curX: curX + nx;
							curY: curY + ny;
						} else {
							curX: nx;
							curY: ny;
						}
						startX: curX;
						startY: curY;
						lastCpX: curX;
						lastCpY: curY;
						curNodes:add(item: makeNode(x: curX, y: curY, mat: mat));
						prevCmd: cmd;
					} else {
						if { cmd == 76 || cmd == 108 } then {
							local Array of Int is pOut: Array([pos]);
							local Float is nx: readNum(s: d, posOut: pOut);
							local Float is ny: readNum(s: d, posOut: pOut);
							pos: pOut:get(index: 0);
							if { cmd == 108 } then {
								curX: curX + nx;
								curY: curY + ny;
							} else {
								curX: nx;
								curY: ny;
							}
							lastCpX: curX;
							lastCpY: curY;
							curNodes:add(item: makeNode(x: curX, y: curY, mat: mat));
							prevCmd: cmd;
						} else {
							if { cmd == 72 || cmd == 104 } then {
								local Array of Int is pOut: Array([pos]);
								local Float is nx: readNum(s: d, posOut: pOut);
								pos: pOut:get(index: 0);
								curX: if({ cmd == 104 }, { curX + nx }, { nx });
								lastCpX: curX;
								lastCpY: curY;
								curNodes:add(item: makeNode(x: curX, y: curY, mat: mat));
								prevCmd: cmd;
							} else {
								if { cmd == 86 || cmd == 118 } then {
									local Array of Int is pOut: Array([pos]);
									local Float is ny: readNum(s: d, posOut: pOut);
									pos: pOut:get(index: 0);
									curY: if({ cmd == 118 }, { curY + ny }, { ny });
									lastCpX: curX;
									lastCpY: curY;
									curNodes:add(item: makeNode(x: curX, y: curY, mat: mat));
									prevCmd: cmd;
								} else {
									if { cmd == 67 || cmd == 99 } then {
										local Array of Int is pOut: Array([pos]);
										local Float is x1: readNum(s: d, posOut: pOut);
										local Float is y1: readNum(s: d, posOut: pOut);
										local Float is x2: readNum(s: d, posOut: pOut);
										local Float is y2: readNum(s: d, posOut: pOut);
										local Float is x3: readNum(s: d, posOut: pOut);
										local Float is y3: readNum(s: d, posOut: pOut);
										pos: pOut:get(index: 0);
										if { cmd == 99 } then {
											x1: curX + x1; y1: curY + y1;
											x2: curX + x2; y2: curY + y2;
											x3: curX + x3; y3: curY + y3;
										}
										appendCubic(nodes: curNodes, c1x: x1, c1y: y1, c2x: x2, c2y: y2, ex: x3, ey: y3, mat: mat);
										lastCpX: x2;
										lastCpY: y2;
										curX: x3;
										curY: y3;
										prevCmd: cmd;
									} else {
										if { cmd == 83 || cmd == 115 } then {
											local Array of Int is pOut: Array([pos]);
											local Float is x2: readNum(s: d, posOut: pOut);
											local Float is y2: readNum(s: d, posOut: pOut);
											local Float is x3: readNum(s: d, posOut: pOut);
											local Float is y3: readNum(s: d, posOut: pOut);
											pos: pOut:get(index: 0);
											if { cmd == 115 } then {
												x2: curX + x2; y2: curY + y2;
												x3: curX + x3; y3: curY + y3;
											}
											local Float is x1: curX;
											local Float is y1: curY;
											if { prevCmd == 67 || prevCmd == 99 || prevCmd == 83 || prevCmd == 115 } then {
												x1: 2.0 * curX - lastCpX;
												y1: 2.0 * curY - lastCpY;
											}
											appendCubic(nodes: curNodes, c1x: x1, c1y: y1, c2x: x2, c2y: y2, ex: x3, ey: y3, mat: mat);
											lastCpX: x2;
											lastCpY: y2;
											curX: x3;
											curY: y3;
											prevCmd: cmd;
										} else {
											if { cmd == 81 || cmd == 113 } then {
												local Array of Int is pOut: Array([pos]);
												local Float is qx: readNum(s: d, posOut: pOut);
												local Float is qy: readNum(s: d, posOut: pOut);
												local Float is ex: readNum(s: d, posOut: pOut);
												local Float is ey: readNum(s: d, posOut: pOut);
												pos: pOut:get(index: 0);
												if { cmd == 113 } then {
													qx: curX + qx; qy: curY + qy;
													ex: curX + ex; ey: curY + ey;
												}
												local Float is c1x: curX + (qx - curX) * (2.0 / 3.0);
												local Float is c1y: curY + (qy - curY) * (2.0 / 3.0);
												local Float is c2x: ex + (qx - ex) * (2.0 / 3.0);
												local Float is c2y: ey + (qy - ey) * (2.0 / 3.0);
												appendCubic(nodes: curNodes, c1x: c1x, c1y: c1y, c2x: c2x, c2y: c2y, ex: ex, ey: ey, mat: mat);
												lastCpX: qx;
												lastCpY: qy;
												curX: ex;
												curY: ey;
												prevCmd: cmd;
											} else {
												if { cmd == 84 || cmd == 116 } then {
													local Array of Int is pOut: Array([pos]);
													local Float is ex: readNum(s: d, posOut: pOut);
													local Float is ey: readNum(s: d, posOut: pOut);
													pos: pOut:get(index: 0);
													if { cmd == 116 } then {
														ex: curX + ex; ey: curY + ey;
													}
													local Float is qx: curX;
													local Float is qy: curY;
													if { prevCmd == 81 || prevCmd == 113 || prevCmd == 84 || prevCmd == 116 } then {
														qx: 2.0 * curX - lastCpX;
														qy: 2.0 * curY - lastCpY;
													}
													local Float is c1x: curX + (qx - curX) * (2.0 / 3.0);
													local Float is c1y: curY + (qy - curY) * (2.0 / 3.0);
													local Float is c2x: ex + (qx - ex) * (2.0 / 3.0);
													local Float is c2y: ey + (qy - ey) * (2.0 / 3.0);
													appendCubic(nodes: curNodes, c1x: c1x, c1y: c1y, c2x: c2x, c2y: c2y, ex: ex, ey: ey, mat: mat);
													lastCpX: qx;
													lastCpY: qy;
													curX: ex;
													curY: ey;
													prevCmd: cmd;
												} else {
													if { cmd == 65 || cmd == 97 } then {
														local Array of Int is pOut: Array([pos]);
														local Float is _rx: readNum(s: d, posOut: pOut);
														local Float is _ry: readNum(s: d, posOut: pOut);
														local Float is _rot: readNum(s: d, posOut: pOut);
														local Float is _large: readNum(s: d, posOut: pOut);
														local Float is _sweep: readNum(s: d, posOut: pOut);
														local Float is ex: readNum(s: d, posOut: pOut);
														local Float is ey: readNum(s: d, posOut: pOut);
														pos: pOut:get(index: 0);
														if { cmd == 97 } then {
															ex: curX + ex; ey: curY + ey;
														}
														curX: ex;
														curY: ey;
														lastCpX: curX;
														lastCpY: curY;
														curNodes:add(item: makeNode(x: curX, y: curY, mat: mat));
														prevCmd: cmd;
													} else {
														pos: pos + 1;
													}
												}
											}
										}
									}
								}
							}
						}
					}
				}
			}
		}
		if { curNodes:length() >= 2 } then {
			emitSubpath(nodes: curNodes, closed: curClosed, outShapes: outShapes);
		}
	}

	local Function is appendCubic(
		Array of ShapeNode is nodes,
		Float is c1x, Float is c1y,
		Float is c2x, Float is c2y,
		Float is ex, Float is ey,
		Array of Float is mat
	){
		if { nodes:length() > 0 } then {
			local ShapeNode is prev: nodes:get(index: nodes:length() - 1);
			local Int is tx1: txX(x: c1x, y: c1y, mat: mat);
			local Int is ty1: txY(x: c1x, y: c1y, mat: mat);
			prev:cx2: tx1;
			prev:cy2: ty1;
			prev:smooth: true;
		}
		local Int is tex: txX(x: ex, y: ey, mat: mat);
		local Int is tey: txY(x: ex, y: ey, mat: mat);
		local Int is tc2x: txX(x: c2x, y: c2y, mat: mat);
		local Int is tc2y: txY(x: c2x, y: c2y, mat: mat);
		nodes:add(item: ShapeNode(
			x: tex, y: tey,
			cx1: tc2x, cy1: tc2y,
			cx2: tex, cy2: tey,
			smooth: true
		));
	}

	local Function is emitSubpath(Array of ShapeNode is nodes, Boolean is closed, Array of DrawShape is outShapes){
		if { closed && nodes:length() >= 3 } then {
			local ShapeNode is first: nodes:get(index: 0);
			local ShapeNode is last: nodes:get(index: nodes:length() - 1);
			if { first:x == last:x && first:y == last:y } then {
				first:cx1: last:cx1;
				first:cy1: last:cy1;
				if { last:smooth } then { first:smooth: true; }
				nodes:removeAt(index: nodes:length() - 1);
			}
		}
		local DrawShape is shape: (kind: ShapeKind:CURVE, closed: closed, nodes: nodes);
		shape:recomputeBoundsFromNodes();
		outShapes:add(item: shape);
	}

	local Function of ShapeNode is makeNode(Float is x, Float is y, Array of Float is mat){
		return ShapeNode(x: txX(x: x, y: y, mat: mat), y: txY(x: x, y: y, mat: mat));
	}

	local Function of Int is txX(Float is x, Float is y, Array of Float is mat){
		local Float is v: mat:get(index: 0) * x + mat:get(index: 2) * y + mat:get(index: 4);
		return Math:round(value: v) as Int;
	}

	local Function of Int is txY(Float is x, Float is y, Array of Float is mat){
		local Float is v: mat:get(index: 1) * x + mat:get(index: 3) * y + mat:get(index: 5);
		return Math:round(value: v) as Int;
	}

	local Function of Boolean is isAlpha(Int is ch){
		return (ch >= 65 && ch <= 90) || (ch >= 97 && ch <= 122);
	}

	local Function of Int is skipWsComma(String is s, Int is pos){
		local Int is p: pos;
		while { p < s:length() } {
			local Int is c: s:charCodeAt(index: p, default: 0);
			if { c == 32 || c == 9 || c == 10 || c == 13 || c == 44 } then {
				p: p + 1;
			} else {
				return p;
			}
		}
		return p;
	}

	## Reads a floating-point number from [s] starting at [posOut[0]], updating [posOut[0]].
	Function of Float is readNum(String is s, Array of Int is posOut){
		local Int is p: skipWsComma(s: s, pos: posOut:get(index: 0));
		local Int is start: p;
		local Int is len: s:length();
		if { p < len } then {
			local Int is c0: s:charCodeAt(index: p, default: 0);
			if { c0 == 45 || c0 == 43 } then { p: p + 1; }
		}
		local Boolean is seenDot: false;
		local Boolean is seenExp: false;
		local Boolean is running: true;
		while { p < len && running } {
			local Int is c: s:charCodeAt(index: p, default: 0);
			if { c >= 48 && c <= 57 } then {
				p: p + 1;
			} else {
				if { c == 46 && !seenDot && !seenExp } then {
					seenDot: true;
					p: p + 1;
				} else {
					if { (c == 101 || c == 69) && !seenExp && p > start } then {
						seenExp: true;
						p: p + 1;
						if { p < len } then {
							local Int is ec: s:charCodeAt(index: p, default: 0);
							if { ec == 45 || ec == 43 } then { p: p + 1; }
						}
					} else {
						running: false;
					}
				}
			}
		}
		posOut:set(index: 0, item: p);
		if { p <= start } then { return 0.0; }
		return parseFloatStr(tok: s:substring(start: start, end: p));
	}

	## Parses a decimal/scientific float string [tok].
	Function of Float is parseFloatStr(String is tok){
		local String is t: tok:trim();
		if { t:length() == 0 } then { return 0.0; }
		local Int is i: 0;
		local Float is sign: 1.0;
		local Int is c0: t:charCodeAt(index: 0, default: 0);
		if { c0 == 45 } then { sign: -1.0; i: 1; }
		if { c0 == 43 } then { i: 1; }
		local Float is intPart: 0.0;
		while { i < t:length() && t:charCodeAt(index: i, default: 0) >= 48 && t:charCodeAt(index: i, default: 0) <= 57 } {
			intPart: intPart * 10.0 + ((t:charCodeAt(index: i, default: 0) - 48) as Float);
			i: i + 1;
		}
		local Float is fracPart: 0.0;
		local Float is fracDiv: 1.0;
		if { i < t:length() && t:charCodeAt(index: i, default: 0) == 46 } then {
			i: i + 1;
			while { i < t:length() && t:charCodeAt(index: i, default: 0) >= 48 && t:charCodeAt(index: i, default: 0) <= 57 } {
				fracPart: fracPart * 10.0 + ((t:charCodeAt(index: i, default: 0) - 48) as Float);
				fracDiv: fracDiv * 10.0;
				i: i + 1;
			}
		}
		local Float is val: sign * (intPart + fracPart / fracDiv);
		if { i < t:length() && (t:charCodeAt(index: i, default: 0) == 101 || t:charCodeAt(index: i, default: 0) == 69) } then {
			i: i + 1;
			local Int is eSign: 1;
			if { i < t:length() && t:charCodeAt(index: i, default: 0) == 45 } then { eSign: -1; i: i + 1; }
			else { if { i < t:length() && t:charCodeAt(index: i, default: 0) == 43 } then { i: i + 1; } }
			local Int is expVal: 0;
			while { i < t:length() && t:charCodeAt(index: i, default: 0) >= 48 && t:charCodeAt(index: i, default: 0) <= 57 } {
				expVal: expVal * 10 + (t:charCodeAt(index: i, default: 0) - 48);
				i: i + 1;
			}
			local Int is ei: 0;
			while { ei < expVal } {
				val: if({ eSign > 0 }, { val * 10.0 }, { val / 10.0 });
				ei: ei + 1;
			}
		}
		return val;
	}
}
