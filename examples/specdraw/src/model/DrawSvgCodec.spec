#! Package specdraw:model
#! SVG 1.1 importer and exporter converting between SVG XML and [DrawDoc] shapes/gradients.

## Decodes SVG files (including paths, transforms, and gradients) into [DrawDoc], and exports [DrawDoc] to SVG.
Class is DrawSvgCodec{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'sys', [as Defer(), as Mem()]],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'math', as Math()],
		['base', 'struct', [Array, Map]],
		['base', 'data', [Xml, XmlNode]],
		['base', 'fabric', [Color, GradientSpread, GradientStop]],
		['specdraw', 'model', [DrawDoc, DrawLayer, DrawShape, DrawSvgPathParser, DrawTextAlign, FillKind, ShapeKind, ShapeNode]]
	];

	## Decodes [svgText] into a [DrawDoc] with [fallbackTitle] and [filePath].
	Function of DrawDoc is decodeSvg(String is svgText, String is fallbackTitle: 'Untitled', String is filePath: ''){
		local DrawDoc is doc: (title: fallbackTitle, filePath: filePath, width: 800, height: 600);
		if { svgText:trim():length() == 0 } then { return doc; }

		local XmlNode is root: Xml():parseOrEmpty(input: svgText);
		if { root:isText || root:tag == '' } then { return doc; }

		local DrawSvgPathParser is pp: ();
		local Map of DrawShape is gradDefs: Map();
		local Array of Float is rootMat: Array([1.0, 0.0, 0.0, 1.0, 0.0, 0.0]);
		local Map of String is rootStyle: Map();
		rootStyle:set(key: 'fill', value: '#000000');
		rootStyle:set(key: 'stroke', value: 'none');
		rootStyle:set(key: 'stroke-width', value: '1');
		rootStyle:set(key: 'opacity', value: '1');

		local Array of String is pendingD: Array();
		local Array of Array of Float is pendingMat: Array();
		local Array of Map of String is pendingStyle: Array();
		local Array of Int is pendingOrder: Array();
		local Array of Array of DrawShape is nonPathSlots: Array();

		walkXmlNode(
			node: root, doc: doc, mat: rootMat, style: rootStyle,
			gradDefs: gradDefs, activeGradId: '', pp: pp,
			pendingD: pendingD, pendingMat: pendingMat, pendingStyle: pendingStyle,
			pendingOrder: pendingOrder, nonPathSlots: nonPathSlots
		);
		finalizeDecodedShapes(
			doc: doc, gradDefs: gradDefs, pp: pp,
			pendingD: pendingD, pendingMat: pendingMat, pendingStyle: pendingStyle,
			pendingOrder: pendingOrder, nonPathSlots: nonPathSlots
		);
		doc:dirty: false;
		return doc;
	}

	local Function is walkXmlNode(
		XmlNode is node,
		DrawDoc is doc,
		Array of Float is mat,
		Map of String is style,
		Map of DrawShape is gradDefs,
		String is activeGradId,
		DrawSvgPathParser is pp,
		Array of String is pendingD,
		Array of Array of Float is pendingMat,
		Array of Map of String is pendingStyle,
		Array of Int is pendingOrder,
		Array of Array of DrawShape is nonPathSlots
	){
		if { node:isText } then { return; }
		local String is tagName: node:tag:toLower();
		local Map of String is attrs: node:attrs;
		local Array of Float is nextMat: mat;
		local Map of String is nextStyle: style;
		local String is nextGradId: activeGradId;

		if { tagName == 'svg' } then {
			local Array of Array of Float is matWrap: Array([mat]);
			applySvgRoot(doc: doc, attrs: attrs, matStack: matWrap, pp: pp);
			nextMat: matWrap:get(index: 0);
			nextStyle: mergeStyle(parent: style, attrs: attrs);
		} else {
			if { tagName == 'lineargradient' || tagName == 'radialgradient' } then {
				local String is gid: attrs:get(key: 'id', default: '');
				if { gid:length() > 0 } then {
					local DrawShape is gTmpl: buildGradTemplate(
						isRadial: tagName == 'radialgradient', attrs: attrs, pp: pp
					);
					gradDefs:set(key: gid, value: gTmpl);
					nextGradId: gid;
				}
			} else {
				if { tagName == 'stop' && activeGradId:length() > 0 } then {
					local DrawShape is gTmpl: gradDefs:get(key: activeGradId, default: DrawShape());
					addGradStop(tmpl: gTmpl, attrs: attrs, pp: pp);
				} else {
					nextStyle: mergeStyle(parent: style, attrs: attrs);
					if { attrs:has(key: 'transform') } then {
						nextMat: mulMat(a: mat, b: parseTransform(tr: attrs:get(key: 'transform', default: ''), pp: pp));
					}
					if { tagName != 'g' && tagName != 'defs' } then {
						if { tagName == 'text' } then {
							local Array of DrawShape is tSlot: Array();
							decodeTextElement(
								node: node, style: nextStyle, mat: nextMat,
								gradDefs: gradDefs, pp: pp, outShapes: tSlot
							);
							if { tSlot:length() > 0 } then {
								pendingOrder:add(item: -1);
								nonPathSlots:add(item: tSlot);
							}
							return;
						} else if { tagName == 'path' } then {
							local String is d: attrs:get(key: 'd', default: '');
							if { d:length() > 0 } then {
								pendingD:add(item: d);
								pendingMat:add(item: nextMat);
								pendingStyle:add(item: nextStyle);
								pendingOrder:add(item: nonPathSlots:length());
								nonPathSlots:add(item: Array());
							}
						} else {
							local Array of DrawShape is slot: Array();
							decodeNonPathElement(
								tagName: tagName, attrs: attrs,
								style: nextStyle, mat: nextMat, gradDefs: gradDefs, pp: pp, outShapes: slot
							);
							if { slot:length() > 0 } then {
								pendingOrder:add(item: -1);
								nonPathSlots:add(item: slot);
							}
						}
					}
				}
			}
		}

		local Int is ci: 0;
		while { ci < node:children:length() } {
			walkXmlNode(
				node: node:children:get(index: ci),
				doc: doc, mat: nextMat, style: nextStyle,
				gradDefs: gradDefs, activeGradId: nextGradId, pp: pp,
				pendingD: pendingD, pendingMat: pendingMat, pendingStyle: pendingStyle,
				pendingOrder: pendingOrder, nonPathSlots: nonPathSlots
			);
			ci: ci + 1;
		}
	}

	local Function is finalizeDecodedShapes(
		DrawDoc is doc,
		Map of DrawShape is gradDefs,
		DrawSvgPathParser is pp,
		Array of String is pendingD,
		Array of Array of Float is pendingMat,
		Array of Map of String is pendingStyle,
		Array of Int is pendingOrder,
		Array of Array of DrawShape is nonPathSlots
	){
		local Int is pCount: pendingD:length();
		if { pCount > 0 } then {
			if { pCount >= 16 } then {
				local Int is jobPtr: Mem:alloc(bytes: pCount * 24);
				Defer:push(action: local Function(){
					Mem:free(ptr: jobPtr);
				});
				local Int is ji: 0;
				while { ji < pCount } {
					local Int is base: ji * 24;
					Mem:storeI64(ptr: jobPtr, byteOffset: base, val: Mem:objToAddr(obj: pendingD:get(index: ji)));
					Mem:storeI64(ptr: jobPtr, byteOffset: base + 8, val: Mem:objToAddr(obj: pendingMat:get(index: ji)));
					Mem:storeI64(ptr: jobPtr, byteOffset: base + 16, val: Mem:objToAddr(obj: nonPathSlots:get(index: pendingOrder:get(index: ji))));
					ji: ji + 1;
				}
				local Int is workers: if({ pCount >= 64 }, { 8 }, { 4 });
				local Int is chunkSz: (pCount + workers - 1) / workers;
				ThreadScope:open(
					onError: local Function of Boolean(SpecError is _err){ return false; },
					body: local Function(ThreadScope is scope){
						local Int is wi: 0;
						while { wi < workers } {
							local Int is cStart: wi * chunkSz;
							local Int is cEnd: cStart + chunkSz;
							if { cEnd > pCount } then { cEnd: pCount; }
							if { cEnd > cStart } then {
								scope:spawn(task: local Function(){
									local DrawSvgPathParser is wPp: ();
									local Int is k: cStart;
									while { k < cEnd } {
										local Int is base: k * 24;
										local String is dStr: Mem:addrToObj(addr: Mem:loadI64(ptr: jobPtr, byteOffset: base), default: '') as String;
										local Array of Float is mArr: Mem:addrToObj(addr: Mem:loadI64(ptr: jobPtr, byteOffset: base + 8), default: Array()) as Array;
										local Array of DrawShape is outArr: Mem:addrToObj(addr: Mem:loadI64(ptr: jobPtr, byteOffset: base + 16), default: Array()) as Array;
										wPp:parsePath(d: dStr, mat: mArr, outShapes: outArr);
										k: k + 1;
									}
								});
							}
							wi: wi + 1;
						}
					}
				);
			} else {
				local Int is pi: 0;
				while { pi < pCount } {
					local Array of DrawShape is outArr: nonPathSlots:get(index: pendingOrder:get(index: pi));
					pp:parsePath(d: pendingD:get(index: pi), mat: pendingMat:get(index: pi), outShapes: outArr);
					pi: pi + 1;
				}
			}
			local Int is si: 0;
			while { si < pCount } {
				local Array of DrawShape is subpaths: nonPathSlots:get(index: pendingOrder:get(index: si));
				local Map of String is st: pendingStyle:get(index: si);
				local Array of Float is mt: pendingMat:get(index: si);
				local Int is k: 0;
				while { k < subpaths:length() } {
					applyStyleToShape(shape: subpaths:get(index: k), style: st, mat: mt, gradDefs: gradDefs, pp: pp);
					k: k + 1;
				}
				si: si + 1;
			}
		}
		local Int is slotIdx: 0;
		while { slotIdx < nonPathSlots:length() } {
			local Array of DrawShape is slot: nonPathSlots:get(index: slotIdx);
			local Int is k: 0;
			while { k < slot:length() } {
				appendDecodedShape(doc: doc, shape: slot:get(index: k));
				k: k + 1;
			}
			slotIdx: slotIdx + 1;
		}
	}

	local Function is applySvgRoot(
		DrawDoc is doc,
		Map of String is attrs,
		Array of Array of Float is matStack,
		DrawSvgPathParser is pp
	){
		local Float is vx: 0.0;
		local Float is vy: 0.0;
		local Float is vw: 800.0;
		local Float is vh: 600.0;
		local Boolean is hasVb: false;
		if { attrs:has(key: 'viewBox') } then {
			local String is vb: attrs:get(key: 'viewBox', default: '');
			local Array of Int is pOut: Array([0]);
			vx: pp:readNum(s: vb, posOut: pOut);
			vy: pp:readNum(s: vb, posOut: pOut);
			vw: pp:readNum(s: vb, posOut: pOut);
			vh: pp:readNum(s: vb, posOut: pOut);
			if { vw > 0.0 && vh > 0.0 } then { hasVb: true; }
		}
		local Float is outW: if({ hasVb }, { vw }, { 800.0 });
		local Float is outH: if({ hasVb }, { vh }, { 600.0 });
		if { attrs:has(key: 'width') } then {
			local Float is pw: parseLength(s: attrs:get(key: 'width', default: ''), pp: pp, ref: outW);
			if { pw > 1.0 } then { outW: pw; }
		}
		if { attrs:has(key: 'height') } then {
			local Float is ph: parseLength(s: attrs:get(key: 'height', default: ''), pp: pp, ref: outH);
			if { ph > 1.0 } then { outH: ph; }
		}
		doc:width: (outW + 0.5) as Int;
		doc:height: (outH + 0.5) as Int;
		if { hasVb } then {
			local Float is sx: outW / vw;
			local Float is sy: outH / vh;
			matStack:set(index: 0, item: Array([sx, 0.0, 0.0, sy, -vx * sx, -vy * sy]));
		}
	}

	local Function of Float is mapX(Array of Float is mat, Float is x, Float is y){
		return mat:get(index: 0) * x + mat:get(index: 2) * y + mat:get(index: 4);
	}

	local Function of Float is mapY(Array of Float is mat, Float is x, Float is y){
		return mat:get(index: 1) * x + mat:get(index: 3) * y + mat:get(index: 5);
	}

	local Function of Float is matScaleX(Array of Float is mat){
		return Math:sqrt(value: mat:get(index: 0) * mat:get(index: 0) + mat:get(index: 1) * mat:get(index: 1));
	}

	local Function of Float is matScaleY(Array of Float is mat){
		return Math:sqrt(value: mat:get(index: 2) * mat:get(index: 2) + mat:get(index: 3) * mat:get(index: 3));
	}

	local Function is decodeImageElement(
		Map of String is attrs,
		Array of Float is mat,
		Array of DrawShape is outShapes,
		DrawSvgPathParser is pp
	){
		local Float is ix: pp:parseFloatStr(tok: attrs:get(key: 'x', default: '0'));
		local Float is iy: pp:parseFloatStr(tok: attrs:get(key: 'y', default: '0'));
		local Float is iw: pp:parseFloatStr(tok: attrs:get(key: 'width', default: '0'));
		local Float is ih: pp:parseFloatStr(tok: attrs:get(key: 'height', default: '0'));
		if { iw <= 0.0 || ih <= 0.0 } then { return; }
		local String is href: attrs:get(key: 'href', default: '');
		if { href == '' } then { href: attrs:get(key: 'xlink:href', default: ''); }
		if { href == '' } then { return; }
		local Float is x0: mapX(mat: mat, x: ix, y: iy);
		local Float is y0: mapY(mat: mat, x: ix, y: iy);
		local Float is sx: matScaleX(mat: mat);
		local Float is sy: matScaleY(mat: mat);
		local DrawShape is sh: (
			kind: ShapeKind:IMAGE,
			x: Math:round(value: x0) as Int,
			y: Math:round(value: y0) as Int,
			w: Math:round(value: iw * sx) as Int,
			h: Math:round(value: ih * sy) as Int,
			imageHref: href
		);
		outShapes:add(item: sh);
	}

	local Function is decodeNonPathElement(
		String is tagName,
		Map of String is attrs,
		Map of String is style,
		Array of Float is mat,
		Map of DrawShape is gradDefs,
		DrawSvgPathParser is pp,
		Array of DrawShape is outShapes
	){
		if { tagName == 'rect' } then {
			local Float is rx: pp:parseFloatStr(tok: attrs:get(key: 'x', default: '0'));
			local Float is ry: pp:parseFloatStr(tok: attrs:get(key: 'y', default: '0'));
			local Float is rw: pp:parseFloatStr(tok: attrs:get(key: 'width', default: '0'));
			local Float is rh: pp:parseFloatStr(tok: attrs:get(key: 'height', default: '0'));
			if { rw <= 0.0 || rh <= 0.0 } then { return; }
			local Float is rad: pp:parseFloatStr(tok: attrs:get(key: 'rx', default: attrs:get(key: 'ry', default: '0')));
			local Float is x0: mapX(mat: mat, x: rx, y: ry);
			local Float is y0: mapY(mat: mat, x: rx, y: ry);
			local Float is sx: matScaleX(mat: mat);
			local Float is sy: matScaleY(mat: mat);
			local DrawShape is sh: (
				kind: ShapeKind:RECTANGLE,
				x: Math:round(value: x0) as Int,
				y: Math:round(value: y0) as Int,
				w: Math:round(value: rw * sx) as Int,
				h: Math:round(value: rh * sy) as Int,
				cornerRadius: Math:round(value: rad * sx) as Int
			);
			applyStyleToShape(shape: sh, style: style, mat: mat, gradDefs: gradDefs, pp: pp);
			outShapes:add(item: sh);
			return;
		}
		if { tagName == 'image' } then {
			decodeImageElement(attrs: attrs, mat: mat, outShapes: outShapes, pp: pp);
			return;
		}
		if { tagName == 'circle' || tagName == 'ellipse' } then {
			local Float is cx: pp:parseFloatStr(tok: attrs:get(key: 'cx', default: '0'));
			local Float is cy: pp:parseFloatStr(tok: attrs:get(key: 'cy', default: '0'));
			local Float is erx: pp:parseFloatStr(tok: attrs:get(key: if({ tagName == 'circle' }, { 'r' }, { 'rx' }), default: '0'));
			local Float is ery: pp:parseFloatStr(tok: attrs:get(key: if({ tagName == 'circle' }, { 'r' }, { 'ry' }), default: '0'));
			if { erx <= 0.0 || ery <= 0.0 } then { return; }
			local Float is tcx: mapX(mat: mat, x: cx, y: cy);
			local Float is tcy: mapY(mat: mat, x: cx, y: cy);
			local Float is sx: matScaleX(mat: mat);
			local Float is sy: matScaleY(mat: mat);
			local Int is wPx: Math:round(value: erx * 2.0 * sx) as Int;
			local Int is hPx: Math:round(value: ery * 2.0 * sy) as Int;
			local DrawShape is sh: (
				kind: ShapeKind:CIRCLE,
				x: Math:round(value: tcx) as Int - wPx / 2,
				y: Math:round(value: tcy) as Int - hPx / 2,
				w: wPx,
				h: hPx
			);
			applyStyleToShape(shape: sh, style: style, mat: mat, gradDefs: gradDefs, pp: pp);
			outShapes:add(item: sh);
			return;
		}
		if { tagName == 'polygon' || tagName == 'polyline' } then {
			local String is pts: attrs:get(key: 'points', default: '');
			local Array of Int is pOut: Array([0]);
			local Array of ShapeNode is nodes: Array();
			while { pOut:get(index: 0) < pts:length() } {
				local Int is before: pOut:get(index: 0);
				local Float is px: pp:readNum(s: pts, posOut: pOut);
				if { pOut:get(index: 0) == before } then {
					pOut:set(index: 0, item: pts:length());
				} else {
					local Float is py: pp:readNum(s: pts, posOut: pOut);
					local Float is tx: mat:get(index: 0) * px + mat:get(index: 2) * py + mat:get(index: 4);
					local Float is ty: mat:get(index: 1) * px + mat:get(index: 3) * py + mat:get(index: 5);
					nodes:add(item: ShapeNode(x: tx, y: ty));
				}
			}
			if { nodes:length() >= 2 } then {
				local DrawShape is sh: (kind: ShapeKind:POLYGON, closed: tagName == 'polygon', nodes: nodes);
				sh:recomputeBoundsFromNodes();
				applyStyleToShape(shape: sh, style: style, mat: mat, gradDefs: gradDefs, pp: pp);
				outShapes:add(item: sh);
			}
			return;
		}
		if { tagName == 'line' } then {
			local Float is x1: pp:parseFloatStr(tok: attrs:get(key: 'x1', default: '0'));
			local Float is y1: pp:parseFloatStr(tok: attrs:get(key: 'y1', default: '0'));
			local Float is x2: pp:parseFloatStr(tok: attrs:get(key: 'x2', default: '0'));
			local Float is y2: pp:parseFloatStr(tok: attrs:get(key: 'y2', default: '0'));
			local Array of ShapeNode is nodes: Array([
				ShapeNode(
					x: mat:get(index: 0) * x1 + mat:get(index: 2) * y1 + mat:get(index: 4),
					y: mat:get(index: 1) * x1 + mat:get(index: 3) * y1 + mat:get(index: 5)
				),
				ShapeNode(
					x: mat:get(index: 0) * x2 + mat:get(index: 2) * y2 + mat:get(index: 4),
					y: mat:get(index: 1) * x2 + mat:get(index: 3) * y2 + mat:get(index: 5)
				)
			]);
			local DrawShape is sh: (kind: ShapeKind:POLYGON, closed: false, nodes: nodes);
			sh:recomputeBoundsFromNodes();
			applyStyleToShape(shape: sh, style: style, mat: mat, gradDefs: gradDefs, pp: pp);
			outShapes:add(item: sh);
		}
	}

	local Function is decodeTextElement(
		XmlNode is node,
		Map of String is style,
		Array of Float is mat,
		Map of DrawShape is gradDefs,
		DrawSvgPathParser is pp,
		Array of DrawShape is outShapes
	){
		local Map of String is attrs: node:attrs;
		local Float is rx: pp:parseFloatStr(tok: attrs:get(key: 'x', default: '0'));
		local Float is ry: pp:parseFloatStr(tok: attrs:get(key: 'y', default: '0'));
		local Float is fsRaw: pp:parseFloatStr(tok: style:get(key: 'font-size', default: attrs:get(key: 'font-size', default: '24')));
		local Int is fs: Math:round(value: fsRaw * matScaleY(mat: mat)) as Int;
		if { fs < 6 } then { fs: 24; }
		local String is fw: style:get(key: 'font-weight', default: attrs:get(key: 'font-weight', default: 'normal'));
		local String is fst: style:get(key: 'font-style', default: attrs:get(key: 'font-style', default: 'normal'));
		local String is ff: style:get(key: 'font-family', default: attrs:get(key: 'font-family', default: ''));
		local String is ta: style:get(key: 'text-anchor', default: attrs:get(key: 'text-anchor', default: 'start'));
		local DrawTextAlign is align: DrawTextAlign:LEFT;
		if { ta == 'middle' } then { align: DrawTextAlign:CENTER; }
		if { ta == 'end' } then { align: DrawTextAlign:RIGHT; }

		local String is kindAttr: attrs:get(key: 'data-spec-text-kind', default: 'text');
		local ShapeKind is tKind: if({ kindAttr == 'textbox' }, { ShapeKind:TEXT_BOX }, { ShapeKind:TEXT });
		local Int is boxW: pp:parseFloatStr(tok: attrs:get(key: 'data-spec-box-w', default: '0')) as Int;
		local Int is boxH: pp:parseFloatStr(tok: attrs:get(key: 'data-spec-box-h', default: '0')) as Int;

		local [Byte] is textBuf: [];
		local Int is tspanCount: 0;
		each node:children { (XmlNode is ch)
			if { ch:isText } then {
				local String is t: ch:text:trim();
				if { t:length() > 0 } then {
					if { textBuf:length() > 0 } then { textBuf:appendString(value: "\n"); }
					textBuf:appendString(value: ch:text);
				}
			} else if { ch:tag:toLower() == 'tspan' } then {
				if { tspanCount > 0 } then { textBuf:appendString(value: "\n"); }
				textBuf:appendString(value: ch:textContent());
				tspanCount: tspanCount + 1;
			}
		}
		local String is content: textBuf:toString();
		if { content:length() == 0 } then { content: 'Text'; }

		local Int is tx: Math:round(value: mapX(mat: mat, x: rx, y: ry)) as Int;
		local Int is ty: Math:round(value: mapY(mat: mat, x: rx, y: ry)) as Int - fs;
		if { boxW <= 0 } then {
			boxW: ((content:length() as Float) * (fs as Float) * 0.6 + 8.0) as Int;
		}
		if { boxH <= 0 } then {
			local Int is lineCnt: content:split(delimiter: "\n"):length();
			boxH: lineCnt * ((fs as Float) * 1.25 + 0.5) as Int;
		}
		if { tKind == ShapeKind:TEXT_BOX } then {
			if { align == DrawTextAlign:CENTER } then { tx: tx - boxW / 2; }
			if { align == DrawTextAlign:RIGHT } then { tx: tx - boxW; }
		}
		local DrawShape is sh: (
			kind: tKind,
			x: tx,
			y: ty,
			w: boxW,
			h: boxH,
			strokeWidth: 0,
			textContent: content,
			fontSize: fs,
			textBold: fw == 'bold' || fw == '700',
			textItalic: fst == 'italic',
			textMono: ff:toLower():contains(needle: 'mono'),
			textAlign: align
		);
		applyStyleToShape(shape: sh, style: style, mat: mat, gradDefs: gradDefs, pp: pp);
		outShapes:add(item: sh);
	}

	local Function is appendDecodedShape(DrawDoc is doc, DrawShape is shape){
		local Int is sid: doc:nextShapeId;
		doc:nextShapeId: doc:nextShapeId + 1;
		shape:id: sid;
		doc:activeLayer():shapes:add(item: shape);
	}

	local Function is applyStyleToShape(
		DrawShape is shape,
		Map of String is style,
		Array of Float is mat,
		Map of DrawShape is gradDefs,
		DrawSvgPathParser is pp
	){
		local Float is op: pp:parseFloatStr(tok: style:get(key: 'opacity', default: '1'));
		local Float is fOp: pp:parseFloatStr(tok: style:get(key: 'fill-opacity', default: '1')) * op;
		local Float is sOp: pp:parseFloatStr(tok: style:get(key: 'stroke-opacity', default: '1')) * op;
		local String is fillStr: style:get(key: 'fill', default: '#000000'):trim();
		if { fillStr:startsWith(prefix: 'url(#') && fillStr:endsWith(suffix: ')') } then {
			local String is gid: fillStr:substring(start: 5, end: fillStr:length() - 1):trim();
			local DrawShape is tmpl: gradDefs:get(key: gid, default: DrawShape());
			if { tmpl:fillKind != FillKind:SOLID } then {
				shape:fillKind: tmpl:fillKind;
				shape:gradX1: tmpl:gradX1;
				shape:gradY1: tmpl:gradY1;
				shape:gradX2: tmpl:gradX2;
				shape:gradY2: tmpl:gradY2;
				shape:gradCx: tmpl:gradCx;
				shape:gradCy: tmpl:gradCy;
				shape:gradR: tmpl:gradR;
				shape:gradFx: tmpl:gradFx;
				shape:gradFy: tmpl:gradFy;
				shape:hasCustomGradCoords: true;
				shape:gradSpread: tmpl:gradSpread;
				shape:gradStops: tmpl:gradStops;
				shape:fillColor: tmpl:fillColor;
				shape:fillColor2: tmpl:fillColor2;
			} else {
				shape:fillColor: parseColor(s: fillStr, opacity: fOp);
			}
		} else {
			shape:fillColor: parseColor(s: fillStr, opacity: fOp);
		}
		local String is strokeStr: style:get(key: 'stroke', default: 'none'):trim();
		shape:strokeColor: parseColor(s: strokeStr, opacity: sOp);
		if { strokeStr:toLower() == 'none' || ((shape:strokeColor >> 24) & 255) == 0 } then {
			shape:strokeWidth: 0;
		} else {
			local Float is rawSw: pp:parseFloatStr(tok: style:get(key: 'stroke-width', default: '1'));
			local Float is det: mat:get(index: 0) * mat:get(index: 3) - mat:get(index: 1) * mat:get(index: 2);
			local Float is scale: Math:sqrt(value: if({ det < 0.0 }, { -det }, { det }));
			local Int is sw: Math:round(value: rawSw * scale) as Int;
			shape:strokeWidth: if({ rawSw > 0.0 && sw < 1 }, { 1 }, { sw });
		}
	}

	local Function of DrawShape is buildGradTemplate(Boolean is isRadial, Map of String is attrs, DrawSvgPathParser is pp){
		local DrawShape is tmpl: ();
		local String is specKind: attrs:get(key: 'data-spec-gradient', default: ''):toLower();
		if { specKind == 'conical' } then {
			tmpl:fillKind: FillKind:CONICAL_GRADIENT;
		} else {
			tmpl:fillKind: if({ isRadial }, { FillKind:RADIAL_GRADIENT }, { FillKind:LINEAR_GRADIENT });
		}
		tmpl:gradX1: parseCoord01(s: attrs:get(key: 'x1', default: '0'), pp: pp);
		tmpl:gradY1: parseCoord01(s: attrs:get(key: 'y1', default: '0'), pp: pp);
		tmpl:gradX2: parseCoord01(s: attrs:get(key: 'x2', default: '1'), pp: pp);
		tmpl:gradY2: parseCoord01(s: attrs:get(key: 'y2', default: '0'), pp: pp);
		tmpl:gradCx: parseCoord01(s: attrs:get(key: 'cx', default: '0.5'), pp: pp);
		tmpl:gradCy: parseCoord01(s: attrs:get(key: 'cy', default: '0.5'), pp: pp);
		tmpl:gradR: parseCoord01(s: attrs:get(key: 'r', default: '0.5'), pp: pp);
		tmpl:gradRx: parseCoord01(s: attrs:get(key: 'data-spec-rx', default: attrs:get(key: 'r', default: '0.5')), pp: pp);
		tmpl:gradRy: parseCoord01(s: attrs:get(key: 'data-spec-ry', default: attrs:get(key: 'r', default: '0.5')), pp: pp);
		tmpl:gradFx: parseCoord01(s: attrs:get(key: 'fx', default: attrs:get(key: 'cx', default: '0.5')), pp: pp);
		tmpl:gradFy: parseCoord01(s: attrs:get(key: 'fy', default: attrs:get(key: 'cy', default: '0.5')), pp: pp);
		tmpl:gradAngleDeg: pp:parseFloatStr(tok: attrs:get(key: 'data-spec-angle', default: '0'));
		local String is sp: attrs:get(key: 'spreadMethod', default: 'pad'):toLower();
		if { sp == 'reflect' } then { tmpl:gradSpread: GradientSpread:REFLECT; }
		if { sp == 'repeat' } then { tmpl:gradSpread: GradientSpread:REPEAT; }
		return tmpl;
	}

	local Function is addGradStop(DrawShape is tmpl, Map of String is attrs, DrawSvgPathParser is pp){
		local Float is off: parseCoord01(s: attrs:get(key: 'offset', default: '0'), pp: pp);
		local Float is op: pp:parseFloatStr(tok: attrs:get(key: 'stop-opacity', default: '1'));
		local Int is argb: parseColor(s: attrs:get(key: 'stop-color', default: '#000000'), opacity: op);
		local Color is col: DrawShape:argbToColor(argb: argb);
		tmpl:gradStops:add(item: GradientStop(offset: off, color: col));
		if { tmpl:gradStops:length() == 1 } then { tmpl:fillColor: argb; }
		tmpl:fillColor2: argb;
	}

	local Function of Float is parseCoord01(String is s, DrawSvgPathParser is pp){
		local String is t: s:trim();
		if { t:endsWith(suffix: '%') } then {
			return pp:parseFloatStr(tok: t:substring(start: 0, end: t:length() - 1)) / 100.0;
		}
		return pp:parseFloatStr(tok: t);
	}

	local Function of Float is parseLength(String is s, DrawSvgPathParser is pp, Float is ref){
		local String is t: s:trim();
		if { t:length() == 0 } then { return ref; }
		if { t:endsWith(suffix: '%') } then {
			return ref * pp:parseFloatStr(tok: t:substring(start: 0, end: t:length() - 1)) / 100.0;
		}
		return pp:parseFloatStr(tok: t);
	}

	local Function of Array of Float is parseTransform(String is tr, DrawSvgPathParser is pp){
		local Array of Float is res: Array([1.0, 0.0, 0.0, 1.0, 0.0, 0.0]);
		local Int is pos: 0;
		while { pos < tr:length() } {
			local Int is lp: tr:indexOfFrom(search: '(', from: pos, default: -1);
			if { lp < 0 } then { return res; }
			local Int is rp: tr:indexOfFrom(search: ')', from: lp + 1, default: -1);
			if { rp < 0 } then { return res; }
			local String is fn: tr:substring(start: pos, end: lp):trim():toLower();
			local String is argsStr: tr:substring(start: lp + 1, end: rp);
			local Array of Int is pOut: Array([0]);
			local Array of Float is m: Array([1.0, 0.0, 0.0, 1.0, 0.0, 0.0]);
			if { fn == 'matrix' } then {
				m:set(index: 0, item: pp:readNum(s: argsStr, posOut: pOut));
				m:set(index: 1, item: pp:readNum(s: argsStr, posOut: pOut));
				m:set(index: 2, item: pp:readNum(s: argsStr, posOut: pOut));
				m:set(index: 3, item: pp:readNum(s: argsStr, posOut: pOut));
				m:set(index: 4, item: pp:readNum(s: argsStr, posOut: pOut));
				m:set(index: 5, item: pp:readNum(s: argsStr, posOut: pOut));
			} else {
				if { fn == 'translate' } then {
					m:set(index: 4, item: pp:readNum(s: argsStr, posOut: pOut));
					m:set(index: 5, item: pp:readNum(s: argsStr, posOut: pOut));
				} else {
					if { fn == 'scale' } then {
						local Float is sx: pp:readNum(s: argsStr, posOut: pOut);
						local Int is beforeY: pOut:get(index: 0);
						local Float is sy: pp:readNum(s: argsStr, posOut: pOut);
						if { pOut:get(index: 0) == beforeY } then { sy: sx; }
						m:set(index: 0, item: sx);
						m:set(index: 3, item: sy);
					} else {
						if { fn == 'rotate' } then {
							local Float is rad: pp:readNum(s: argsStr, posOut: pOut) * pi() / 180.0;
							local Float is c: Math:cos(value: rad);
							local Float is s: Math:sin(value: rad);
							m:set(index: 0, item: c);
							m:set(index: 1, item: s);
							m:set(index: 2, item: -s);
							m:set(index: 3, item: c);
						}
					}
				}
			}
			res: mulMat(a: res, b: m);
			pos: rp + 1;
		}
		return res;
	}

	local Function of Array of Float is mulMat(Array of Float is a, Array of Float is b){
		local Float is a0: a:get(index: 0); local Float is a1: a:get(index: 1);
		local Float is a2: a:get(index: 2); local Float is a3: a:get(index: 3);
		local Float is a4: a:get(index: 4); local Float is a5: a:get(index: 5);
		local Float is b0: b:get(index: 0); local Float is b1: b:get(index: 1);
		local Float is b2: b:get(index: 2); local Float is b3: b:get(index: 3);
		local Float is b4: b:get(index: 4); local Float is b5: b:get(index: 5);
		return Array([
			a0 * b0 + a2 * b1,
			a1 * b0 + a3 * b1,
			a0 * b2 + a2 * b3,
			a1 * b2 + a3 * b3,
			a0 * b4 + a2 * b5 + a4,
			a1 * b4 + a3 * b5 + a5
		]);
	}

	local Function of Map of String is mergeStyle(Map of String is parent, Map of String is attrs){
		local Map of String is out: Map();
		out:set(key: 'fill', value: parent:get(key: 'fill', default: '#000000'));
		out:set(key: 'stroke', value: parent:get(key: 'stroke', default: 'none'));
		out:set(key: 'stroke-width', value: parent:get(key: 'stroke-width', default: '1'));
		out:set(key: 'opacity', value: parent:get(key: 'opacity', default: '1'));
		out:set(key: 'fill-opacity', value: parent:get(key: 'fill-opacity', default: '1'));
		out:set(key: 'stroke-opacity', value: parent:get(key: 'stroke-opacity', default: '1'));
		if { attrs:has(key: 'fill') } then { out:set(key: 'fill', value: attrs:get(key: 'fill', default: '#000000')); }
		if { attrs:has(key: 'stroke') } then { out:set(key: 'stroke', value: attrs:get(key: 'stroke', default: 'none')); }
		if { attrs:has(key: 'stroke-width') } then { out:set(key: 'stroke-width', value: attrs:get(key: 'stroke-width', default: '1')); }
		if { attrs:has(key: 'opacity') } then { out:set(key: 'opacity', value: attrs:get(key: 'opacity', default: '1')); }
		if { attrs:has(key: 'fill-opacity') } then { out:set(key: 'fill-opacity', value: attrs:get(key: 'fill-opacity', default: '1')); }
		if { attrs:has(key: 'stroke-opacity') } then { out:set(key: 'stroke-opacity', value: attrs:get(key: 'stroke-opacity', default: '1')); }
		if { attrs:has(key: 'style') } then {
			local Array of String is decls: attrs:get(key: 'style', default: ''):split(delimiter: ';');
			decls:each(action: local Function(String is decl){
				local Int is colon: decl:indexOf(search: ':', default: -1);
				if { colon > 0 } then {
					local String is k: decl:substring(start: 0, end: colon):trim():toLower();
					local String is v: decl:substring(start: colon + 1, end: decl:length()):trim();
					if { k:length() > 0 && v:length() > 0 } then { out:set(key: k, value: v); }
				}
			});
		}
		return out;
	}

	local Function of Int is parseColor(String is s, Float is opacity){
		local String is t: s:trim():toLower();
		if { t:length() == 0 || t == 'none' || t == 'transparent' } then { return 0; }
		local Int is a: Math:round(value: Color:clamp01(v: opacity) * 255.0) as Int;
		if { t:startsWith(prefix: '#') } then {
			local String is hex: t:substring(start: 1, end: t:length());
			if { hex:length() == 3 } then {
				local Int is r: hexVal(ch: hex:charCodeAt(index: 0, default: 48)) * 17;
				local Int is g: hexVal(ch: hex:charCodeAt(index: 1, default: 48)) * 17;
				local Int is b: hexVal(ch: hex:charCodeAt(index: 2, default: 48)) * 17;
				return (a << 24) | (r << 16) | (g << 8) | b;
			}
			if { hex:length() >= 6 } then {
				local Int is r: hexVal(ch: hex:charCodeAt(index: 0, default: 48)) * 16 + hexVal(ch: hex:charCodeAt(index: 1, default: 48));
				local Int is g: hexVal(ch: hex:charCodeAt(index: 2, default: 48)) * 16 + hexVal(ch: hex:charCodeAt(index: 3, default: 48));
				local Int is b: hexVal(ch: hex:charCodeAt(index: 4, default: 48)) * 16 + hexVal(ch: hex:charCodeAt(index: 5, default: 48));
				return (a << 24) | (r << 16) | (g << 8) | b;
			}
		}
		if { t == 'black' } then { return (a << 24); }
		if { t == 'white' } then { return (a << 24) | 0x00FFFFFF; }
		if { t == 'red' } then { return (a << 24) | 0x00FF0000; }
		if { t == 'green' } then { return (a << 24) | 0x00008000; }
		if { t == 'blue' } then { return (a << 24) | 0x000000FF; }
		if { t == 'yellow' } then { return (a << 24) | 0x00FFFF00; }
		if { t == 'orange' } then { return (a << 24) | 0x00FFA500; }
		if { t == 'gray' || t == 'grey' } then { return (a << 24) | 0x00808080; }
		return (a << 24);
	}

	local Function of Int is hexVal(Int is ch){
		if { ch >= 48 && ch <= 57 } then { return ch - 48; }
		if { ch >= 97 && ch <= 102 } then { return 10 + (ch - 97); }
		if { ch >= 65 && ch <= 70 } then { return 10 + (ch - 65); }
		return 0;
	}

	## Encodes [doc] into SVG 1.1 XML text.
	Function of String is encodeSvg(DrawDoc is doc){
		local Array of String is lines: Array();
		lines:add(item: '<?xml version="1.0" encoding="UTF-8"?>');
		lines:add(item: "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 {{doc:width}} {{doc:height}}\" width=\"{{doc:width}}\" height=\"{{doc:height}}\">");
		local Array of String is defsLines: Array();
		local Array of String is bodyLines: Array();

		if { ((doc:backgroundColor >> 24) & 255) > 0 } then {
			bodyLines:add(item: "  <rect width=\"{{doc:width}}\" height=\"{{doc:height}}\" fill=\"{{argbToHex(argb: doc:backgroundColor)}}\"/>");
		}
		local [Int] is gradIdxBox: [1];
		local Int is li: 0;
		while { li < doc:layers:length() } {
			local DrawLayer is layer: doc:layers:get(index: li);
			encodeSvgLayer(layer: layer, indent: '  ', gradIdxBox: gradIdxBox, defsLines: defsLines, bodyLines: bodyLines);
			li: li + 1;
		}
		if { defsLines:length() > 0 } then {
			lines:add(item: '  <defs>');
			defsLines:each(action: local Function(String is dl){ lines:add(item: dl); });
			lines:add(item: '  </defs>');
		}
		bodyLines:each(action: local Function(String is bl){ lines:add(item: bl); });
		lines:add(item: '</svg>');
		return lines:join(separator: "\n");
	}

	local Function of String is xmlEscape(String is s){
		return s
			:replaceAll(search: '&', replacement: '&amp;')
			:replaceAll(search: '"', replacement: '&quot;')
			:replaceAll(search: '<', replacement: '&lt;')
			:replaceAll(search: '>', replacement: '&gt;');
	}

	local Function is encodeSvgLayer(
		DrawLayer is layer,
		String is indent,
		[Int] is gradIdxBox,
		Array of String is defsLines,
		Array of String is bodyLines
	){
		local String is visAttr: if({ layer:visible }, { '' }, { ' visibility="hidden"' });
		bodyLines:add(item: "{{indent}}<g id=\"layer-{{layer:id}}\"{{visAttr}}>");
		local String is childIndent: "{{indent}}  ";
		if { layer:isGroup } then {
			layer:children:each(action: local Function(DrawLayer is child){
				encodeSvgLayer(
					layer: child, indent: childIndent, gradIdxBox: gradIdxBox,
					defsLines: defsLines, bodyLines: bodyLines
				);
			});
		} else {
			layer:shapes:each(action: local Function(DrawShape is s){
				encodeSvgShape(
					s: s, indent: childIndent, gradIdxBox: gradIdxBox,
					defsLines: defsLines, bodyLines: bodyLines
				);
			});
		}
		bodyLines:add(item: "{{indent}}</g>");
	}

	local Function is encodeSvgShape(
		DrawShape is s,
		String is indent,
		[Int] is gradIdxBox,
		Array of String is defsLines,
		Array of String is bodyLines
	){
		local String is fillAttr: argbToHex(argb: s:fillColor);
		if { s:fillKind == FillKind:LINEAR_GRADIENT
			|| s:fillKind == FillKind:RADIAL_GRADIENT
			|| s:fillKind == FillKind:CONICAL_GRADIENT } then {
			local Int is gNum: gradIdxBox:get(index: 0, default: 1);
			local String is gid: "grad-{{gNum}}";
			gradIdxBox:set(index: 0, item: gNum + 1);
			emitGradDef(gid: gid, s: s, defsLines: defsLines);
			fillAttr: "url(#{{gid}})";
		}
		local String is strokeAttr: if({ s:strokeWidth > 0 }, { argbToHex(argb: s:strokeColor) }, { 'none' });
		local String is styleAttrs: "fill=\"{{fillAttr}}\" stroke=\"{{strokeAttr}}\" stroke-width=\"{{s:strokeWidth}}\"";
		match s:kind when [
			ShapeKind:RECTANGLE: {
				local String is rxAttr: if({ s:cornerRadius > 0 }, { " rx=\"{{s:cornerRadius}}\"" }, { '' });
				bodyLines:add(item: "{{indent}}<rect x=\"{{s:x}}\" y=\"{{s:y}}\" width=\"{{s:w}}\" height=\"{{s:h}}\"{{rxAttr}} {{styleAttrs}}/>");
			},
			ShapeKind:CIRCLE: {
				local Int is rx: s:w / 2;
				local Int is ry: s:h / 2;
				local Int is cx: s:x + rx;
				local Int is cy: s:y + ry;
				bodyLines:add(item: "{{indent}}<ellipse cx=\"{{cx}}\" cy=\"{{cy}}\" rx=\"{{rx}}\" ry=\"{{ry}}\" {{styleAttrs}}/>");
			},
			ShapeKind:IMAGE: {
				if { s:imageHref != '' } then {
					local String is escHref: xmlEscape(s: s:imageHref);
					bodyLines:add(item: "{{indent}}<image x=\"{{s:x}}\" y=\"{{s:y}}\" width=\"{{s:w}}\" height=\"{{s:h}}\" href=\"{{escHref}}\"/>");
				}
			},
			ShapeKind:POLYGON: {
				local [Byte] is ptsJoined: [];
				local Boolean is firstPt: true;
				s:nodes:each(action: local Function(ShapeNode is nd){
					if { !firstPt } then { ptsJoined:appendString(value: ' '); }
					ptsJoined:appendString(value: "{{nd:x}},{{nd:y}}");
					firstPt: false;
				});
				local String is tag: if({ s:closed }, { 'polygon' }, { 'polyline' });
				bodyLines:add(item: "{{indent}}<{{tag}} points=\"{{ptsJoined:toString()}}\" {{styleAttrs}}/>");
			},
			ShapeKind:TEXT: {
				encodeSvgText(s: s, indent: indent, styleAttrs: styleAttrs, bodyLines: bodyLines);
			},
			ShapeKind:TEXT_BOX: {
				encodeSvgText(s: s, indent: indent, styleAttrs: styleAttrs, bodyLines: bodyLines);
			},
			else: {
				local String is d: encodeCurveD(nodes: s:nodes, closed: s:closed);
				if { d:length() > 0 } then {
					bodyLines:add(item: "{{indent}}<path d=\"{{d}}\" {{styleAttrs}}/>");
				}
			}
		]
	}

	local Function is encodeSvgText(DrawShape is s, String is indent, String is styleAttrs, Array of String is bodyLines){
		local Int is fs: if({ s:fontSize > 4 }, { s:fontSize }, { 4 });
		local Int is lh: ((fs as Float) * 1.25 + 0.5) as Int;
		local String is anchor: 'start';
		local Int is ax: s:x;
		if { s:textAlign == DrawTextAlign:CENTER } then {
			anchor: 'middle';
			ax: s:x + s:w / 2;
		} else if { s:textAlign == DrawTextAlign:RIGHT } then {
			anchor: 'end';
			ax: s:x + s:w;
		}
		local Int is baseY: s:y + fs;
		local String is fontAttrs: "font-size=\"{{fs}}\" text-anchor=\"{{anchor}}\"";
		if { s:textBold } then { fontAttrs: "{{fontAttrs}} font-weight=\"bold\""; }
		if { s:textItalic } then { fontAttrs: "{{fontAttrs}} font-style=\"italic\""; }
		if { s:textMono } then { fontAttrs: "{{fontAttrs}} font-family=\"monospace\""; }
		local String is kindAttr: if({ s:kind == ShapeKind:TEXT_BOX }, { 'textbox' }, { 'text' });
		local String is metaAttrs: "data-spec-text-kind=\"{{kindAttr}}\" data-spec-box-w=\"{{s:w}}\" data-spec-box-h=\"{{s:h}}\"";
		local Array of String is lines: wrapLinesForSvg(s: s);
		local [Byte] is tspans: [];
		local Int is li: 0;
		while { li < lines:length() } {
			local String is escLine: xmlEscape(s: lines:get(index: li));
			local String is dyStr: if({ li == 0 }, { '0' }, { "{{lh}}" });
			tspans:appendString(value: "<tspan x=\"{{ax}}\" dy=\"{{dyStr}}\">{{escLine}}</tspan>");
			li: li + 1;
		}
		bodyLines:add(item: "{{indent}}<text x=\"{{ax}}\" y=\"{{baseY}}\" {{fontAttrs}} {{metaAttrs}} {{styleAttrs}}>{{tspans:toString()}}</text>");
	}

	local Function of Array of String is wrapLinesForSvg(DrawShape is s){
		local Array of String is paragraphs: s:textContent:split(delimiter: "\n");
		if { s:kind != ShapeKind:TEXT_BOX || s:w <= 8 } then { return paragraphs; }
		local Int is fs: if({ s:fontSize > 4 }, { s:fontSize }, { 4 });
		local Array of String is out: Array();
		paragraphs:each(action: local Function(String is para){
			if { para:length() == 0 } then {
				out:add(item: '');
				return;
			}
			local Array of String is words: para:split(delimiter: ' ');
			local String is cur: '';
			words:each(action: local Function(String is w){
				local String is cand: if({ cur:length() == 0 }, { w }, { "{{cur}} {{w}}" });
				local Int is estW: ((cand:length() as Float) * (fs as Float) * 0.58 + 0.5) as Int;
				if { cur:length() == 0 || estW <= s:w } then {
					cur: cand;
				} else {
					out:add(item: cur);
					cur: w;
				}
			});
			out:add(item: cur);
		});
		return out;
	}

	local Function is emitGradDef(String is gid, DrawShape is s, Array of String is defsLines){
		local Boolean is isRadialTag: s:fillKind == FillKind:RADIAL_GRADIENT || s:fillKind == FillKind:CONICAL_GRADIENT;
		match s:fillKind when [
			FillKind:CONICAL_GRADIENT: {
				defsLines:add(item: "    <radialGradient id=\"{{gid}}\" cx=\"{{s:gradCx}}\" cy=\"{{s:gradCy}}\" r=\"{{s:gradR}}\" data-spec-gradient=\"conical\" data-spec-angle=\"{{s:gradAngleDeg}}\">");
			},
			FillKind:RADIAL_GRADIENT: {
				defsLines:add(item: "    <radialGradient id=\"{{gid}}\" cx=\"{{s:gradCx}}\" cy=\"{{s:gradCy}}\" r=\"{{s:gradR}}\" fx=\"{{s:gradFx}}\" fy=\"{{s:gradFy}}\" data-spec-rx=\"{{s:gradRx}}\" data-spec-ry=\"{{s:gradRy}}\" data-spec-angle=\"{{s:gradAngleDeg}}\">");
			},
			else: {
				defsLines:add(item: "    <linearGradient id=\"{{gid}}\" x1=\"{{s:gradX1}}\" y1=\"{{s:gradY1}}\" x2=\"{{s:gradX2}}\" y2=\"{{s:gradY2}}\">");
			}
		]
		if { s:gradStops:length() >= 2 } then {
			s:gradStops:each(action: local Function(GradientStop is st){
				defsLines:add(item: "      <stop offset=\"{{st:offset}}\" stop-color=\"{{argbToHex(argb: st:color:toArgb())}}\"/>");
			});
		} else {
			defsLines:add(item: "      <stop offset=\"0\" stop-color=\"{{argbToHex(argb: s:fillColor)}}\"/>");
			defsLines:add(item: "      <stop offset=\"1\" stop-color=\"{{argbToHex(argb: s:fillColor2)}}\"/>");
		}
		defsLines:add(item: if({ isRadialTag }, { '    </radialGradient>' }, { '    </linearGradient>' }));
	}

	local Function of String is encodeCurveD(Array of ShapeNode is nodes, Boolean is closed){
		local Int is n: nodes:length();
		if { n == 0 } then { return ''; }
		local Array of String is parts: Array();
		local ShapeNode is n0: nodes:get(index: 0);
		parts:add(item: "M {{n0:x}} {{n0:y}}");
		local Int is spans: if({ closed && n >= 2 }, { n }, { n - 1 });
		local Int is i: 0;
		while { i < spans } {
			local ShapeNode is a: nodes:get(index: i);
			local ShapeNode is b: nodes:get(index: (i + 1) % n);
			if { a:hasHandles() || b:hasHandles() } then {
				parts:add(item: "C {{a:cx2}} {{a:cy2}} {{b:cx1}} {{b:cy1}} {{b:x}} {{b:y}}");
			} else {
				parts:add(item: "L {{b:x}} {{b:y}}");
			}
			i: i + 1;
		}
		if { closed } then { parts:add(item: 'Z'); }
		return parts:join(separator: ' ');
	}

	local Function of String is argbToHex(Int is argb){
		if { ((argb >> 24) & 255) == 0 } then { return 'none'; }
		local String is hexChars: '0123456789ABCDEF';
		local Array of String is out: Array(['#']);
		local Int is shift: 20;
		while { shift >= 0 } {
			local Int is nib: (argb >> shift) & 15;
			out:add(item: hexChars:substring(start: nib, end: nib + 1));
			shift: shift - 4;
		}
		return out:join(separator: '');
	}
}
