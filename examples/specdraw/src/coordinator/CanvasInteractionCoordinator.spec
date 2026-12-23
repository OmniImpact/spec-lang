#! Package specdraw:coordinator
#! Handles canvas pointer, drag, node-editing, gradient-handle, pinch, and shortcut interactions.

## Sub-coordinator managing interactive canvas editing, tool drafting, and viewport gestures.
Class is CanvasInteractionCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', [Array, List]],
		['base', 'sys', [as Defer(), as Time()]],
		['base', 'fabric', PixelCanvas],
		['base', 'media', [MediaImage, MediaImageCache]],
		['specdraw', 'model', [
			BoxHandle, CanvasKey, DragMode, DrawDoc, DrawShape, DrawTool, FillKind,
			GradHandle, HandlePart, NodeMode, PinchPhase, ShapeKind, ShapeNode
		]],
		['specdraw', 'util', [SpecDrawConsts, TextLayoutUtil]],
		['specdraw', 'coordinator', [GradHandleHelper, PropertiesCoordinator]],
		['specdraw', 'coordinator', 'interfaces', [IDocHost, NoOpDocHost]]
	];

	local IDocHost is host;
	local PropertiesCoordinator is propsCoord;

	Function() is onUndo: local Function(){};
	Function() is onRedo: local Function(){};
	Function() is onDeleteSelected: local Function(){};
	Function() is onNewDrawing: local Function(){};
	Function(DrawTool) is onSetTool: local Function(DrawTool is _t){};
	Function(Int) is onToggleSelection: local Function(Int is _id){};
	Function of Boolean(Int) is checkShapeSelected: local Function of Boolean(Int is _id){ return false; };
	Function of Array of Int() is getSelectedBounds: local Function of Array of Int(){ return Array(); };
	Function of Float() is getZoomFactor: local Function of Float(){ return 1.0; };
	Function of Float() is getZoomPercent: local Function of Float(){ return 100.0; };
	Function(Float) is onSetZoomPercent: local Function(Float is _p){};
	Function(Int) is onCtrlScroll: local Function(Int is _d){};
	Function() is onBumpLayersRev: local Function(){};
	Function() is onBumpDocRev: local Function(){};

	DrawTool is activeToolVal: DrawTool:SELECT;
	String is pendingImageHref: '';
	Int is pendingImageNatW: 0;
	Int is pendingImageNatH: 0;
	Int is panXVal: 0;
	Int is panYVal: 0;
	local Float is pinchStartZoom: 100.0;

	Boolean is rotateMode: false;
	Boolean is drafting: false;
	DrawShape is draft: ();
	DragMode is dragMode: DragMode:NONE;
	GradHandle is gradDragHandle: GradHandle:NONE;
	local BoxHandle is resizeHandle: BoxHandle:NONE;
	local Int is editNodeIdx: -1;
	local HandlePart is editHandlePart: HandlePart:ANCHOR;
	local Int is lastNodeClickMs: 0;
	local Int is lastNodeClickShapeId: -1;
	local Int is lastNodeClickIdx: -1;
	local Boolean is curvingHandle: false;
	local Boolean is movedDuringDrag: false;
	local Boolean is wasSelectedBeforeDown: false;
	local Int is dragStartX: 0;
	local Int is dragStartY: 0;
	local Int is lastDragX: 0;
	local Int is lastDragY: 0;
	local Int is origX: 0;
	local Int is origY: 0;
	local Int is origW: 0;
	local Int is origH: 0;
	local Int is rotateCenterX: 0;
	local Int is rotateCenterY: 0;
	local Float is rotateStartRad: 0.0;
	local Float is lastRotateRad: 0.0;
	local [Int] is resizeOrigIds: [];
	local [Int] is resizeOrigXs: [];
	local [Int] is resizeOrigYs: [];
	local [Int] is resizeOrigWs: [];
	local [Int] is resizeOrigHs: [];
	local String is pendingDragUndo: '';
	local Int is editingShapeIdVal: -1;
	local Int is editingCaretVal: 0;
	local String is pendingTextUndo: '';
	local String is origTextContent: '';
	local Int is lastTextClickMs: 0;
	local Int is lastTextClickShapeId: -1;

	## Initializes [CanvasInteractionCoordinator] with [host] and [propsCoord].
	replace Function is init(IDocHost is host, PropertiesCoordinator is propsCoord){
		:host: host;
		:propsCoord: propsCoord;
	}

	## Resets transient drafting/drag flags when switching tools.
	Function is resetDragState(){
		commitTextEdit();
		drafting: false;
		dragMode: DragMode:NONE;
		curvingHandle: false;
	}

	Function of Boolean is isEditingText(){ return editingShapeIdVal > 0; }
	Function of Int is editingTextShapeId(){ return editingShapeIdVal; }
	Function of Int is editingCaretPos(){ return editingCaretVal; }

	local Function is beginTextEdit(DrawShape is s){
		if { !s:isTextKind() } then { return; }
		pendingTextUndo: host:captureUndoSnapshot();
		origTextContent: s:textContent;
		editingShapeIdVal: s:id;
		editingCaretVal: s:textContent:length();
		rotateMode: false;
		host:emitStatus(text: 'Editing text (Esc or click outside to finish)');
		host:bumpCanvasRevision();
	}

	Function is commitTextEdit(){
		if { editingShapeIdVal <= 0 || !host:hasActiveDoc() } then {
			editingShapeIdVal: -1;
			return;
		}
		local DrawDoc is doc: host:currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: editingShapeIdVal);
		editingShapeIdVal: -1;
		if { s:id > 0 } then {
			if { s:textContent:trim():length() == 0 } then {
				s:textContent: 'Text';
			}
			if { s:textContent != origTextContent && pendingTextUndo != '' } then {
				host:pushUndoSnapshot(snap: pendingTextUndo);
				markDocVisualDirty(doc: doc);
			}
		}
		pendingTextUndo: '';
		origTextContent: '';
		host:syncAllEmitters();
	}

	## Clears coordinator-bound callbacks and host reference on teardown to break retain cycles.
	Function is clearCallbacks(){
		host: NoOpDocHost() as IDocHost;
		onUndo: local Function(){};
		onRedo: local Function(){};
		onDeleteSelected: local Function(){};
		onNewDrawing: local Function(){};
		onSetTool: local Function(DrawTool is _t){};
		onToggleSelection: local Function(Int is _id){};
		checkShapeSelected: local Function of Boolean(Int is _id){ return false; };
		getSelectedBounds: local Function of Array of Int(){ return Array(); };
		getZoomFactor: local Function of Float(){ return 1.0; };
		getZoomPercent: local Function of Float(){ return 100.0; };
		onSetZoomPercent: local Function(Float is _p){};
		onCtrlScroll: local Function(Int is _d){};
		onBumpLayersRev: local Function(){};
		onBumpDocRev: local Function(){};
	}

	## Handles a screen-space pan drag delta; returns `true` when consumed.
	Function of Boolean is onPanDelta(Int is dx, Int is dy){
		if { dragMode != DragMode:PAN } then { return false; }
		panXVal: panXVal + dx;
		panYVal: panYVal + dy;
		host:bumpCanvasRevision();
		return true;
	}

	## Handles scroll wheel input, zooming when Ctrl is held on the vertical axis.
	Function of Boolean is onScrollInput(Int is axis, Int is delta, Boolean is ctrlHeld){
		if { axis == 0 && ctrlHeld } then {
			local Function(Int) is cb: onCtrlScroll;
			cb(delta);
			return true;
		}
		return false;
	}

	## Handles keyboard shortcuts for inline text editing, undo/redo, node draft commit/cancel, and delete.
	Function of Boolean is onKeyInput(CanvasKey is key, Boolean is pressed, Boolean is ctrlHeld, Boolean is shiftHeld){
		if { !pressed } then { return false; }
		if { editingShapeIdVal > 0 } then {
			if { key == CanvasKey:ESC } then {
				commitTextEdit();
				return true;
			}
			return handleInlineTextKey(key: key, ctrlHeld: ctrlHeld);
		}
		if { ctrlHeld && key == CanvasKey:Z } then {
			if { shiftHeld } then {
				local Function() is rcb: onRedo;
				rcb();
			} else {
				local Function() is ucb: onUndo;
				ucb();
			}
			return true;
		}
		if { key == CanvasKey:ENTER } then {
			finishNodeDraft();
			return true;
		}
		if { key == CanvasKey:ESC } then {
			cancelNodeDraft();
			return true;
		}
		if { key == CanvasKey:DELETE || key == CanvasKey:BACKSPACE } then {
			local Function() is dcb: onDeleteSelected;
			dcb();
			return true;
		}
		return false;
	}

	## Handles text codepoint input when inline text editing is active.
	Function of Boolean is onTextInput(Int is codepoint, Boolean is ctrlHeld, Boolean is altHeld){
		if { editingShapeIdVal <= 0 || !host:hasActiveDoc() } then { return false; }
		if { codepoint < 32 || ctrlHeld || altHeld } then { return false; }
		local String is ch: String:fromCodePoint(code: codepoint);
		if { ch == '' } then { return false; }
		local DrawDoc is doc: host:currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: editingShapeIdVal);
		if { s:id <= 0 } then { editingShapeIdVal: -1; return false; }
		insertInlineText(doc: doc, s: s, inserted: ch);
		return true;
	}

	local Function is insertInlineText(DrawDoc is doc, DrawShape is s, String is inserted){
		local Int is len: s:textContent:length();
		if { editingCaretVal < 0 } then { editingCaretVal: 0; }
		if { editingCaretVal > len } then { editingCaretVal: len; }
		local String is pre: s:textContent:substring(start: 0, end: editingCaretVal);
		local String is post: s:textContent:substring(start: editingCaretVal, end: len);
		s:textContent: "{{pre}}{{inserted}}{{post}}";
		editingCaretVal: editingCaretVal + inserted:length();
		markDocVisualDirty(doc: doc);
		propsCoord:sync();
	}

	local Function of Boolean is handleInlineTextKey(CanvasKey is key, Boolean is ctrlHeld){
		if { !host:hasActiveDoc() } then { return false; }
		local DrawDoc is doc: host:currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: editingShapeIdVal);
		if { s:id <= 0 } then { editingShapeIdVal: -1; return false; }
		local Int is len: s:textContent:length();
		if { editingCaretVal < 0 } then { editingCaretVal: 0; }
		if { editingCaretVal > len } then { editingCaretVal: len; }
		if { key == CanvasKey:ENTER } then {
			insertInlineText(doc: doc, s: s, inserted: "\n");
			return true;
		}
		if { key == CanvasKey:LEFT } then {
			editingCaretVal: TextLayoutUtil:prevRuneBytePos(text: s:textContent, bytePos: editingCaretVal);
			host:bumpCanvasRevision();
			return true;
		}
		if { key == CanvasKey:RIGHT } then {
			editingCaretVal: TextLayoutUtil:nextRuneBytePos(text: s:textContent, bytePos: editingCaretVal);
			host:bumpCanvasRevision();
			return true;
		}
		if { key == CanvasKey:HOME } then {
			editingCaretVal: 0;
			host:bumpCanvasRevision();
			return true;
		}
		if { key == CanvasKey:END } then {
			editingCaretVal: len;
			host:bumpCanvasRevision();
			return true;
		}
		if { key == CanvasKey:BACKSPACE && editingCaretVal > 0 } then {
			local Int is prevPos: TextLayoutUtil:prevRuneBytePos(text: s:textContent, bytePos: editingCaretVal);
			local String is pre: s:textContent:substring(start: 0, end: prevPos);
			local String is post: s:textContent:substring(start: editingCaretVal, end: len);
			s:textContent: "{{pre}}{{post}}";
			editingCaretVal: prevPos;
			markDocVisualDirty(doc: doc);
			propsCoord:sync();
			return true;
		}
		if { key == CanvasKey:DELETE && editingCaretVal < len } then {
			local Int is nextPos: TextLayoutUtil:nextRuneBytePos(text: s:textContent, bytePos: editingCaretVal);
			local String is pre: s:textContent:substring(start: 0, end: editingCaretVal);
			local String is post: s:textContent:substring(start: nextPos, end: len);
			s:textContent: "{{pre}}{{post}}";
			markDocVisualDirty(doc: doc);
			propsCoord:sync();
			return true;
		}
		return !ctrlHeld;
	}

	## Handles touchpad/touchscreen pinch gestures.
	Function of Boolean is onPinch(Int is phase, Int is scalePermille, Int is dx, Int is dy){
		if { !host:hasActiveDoc() } then { return false; }
		local PinchPhase is p: PinchPhase:fromInt(phase: phase);
		return match p when [
			PinchPhase:BEGIN: {
				local Function of Float() is gzp: getZoomPercent;
				pinchStartZoom: gzp();
				true
			},
			PinchPhase:UPDATE: {
				local Float is factor: (scalePermille as Float) / 1000.0;
				if { factor > 0.01 } then {
					local Function(Float) is szp: onSetZoomPercent;
					szp(pinchStartZoom * factor);
				}
				if { dx != 0 || dy != 0 } then {
					panXVal: panXVal + dx;
					panYVal: panYVal + dy;
					host:bumpCanvasRevision();
				}
				true
			},
			PinchPhase:END: { true },
			else: { false }
		];
	}

	## Handles an OS file drop onto the canvas at document coordinates ([docX], [docY]).
	Function of Boolean is onFileDrop(String is path, Int is docX, Int is docY){
		if { path:length() == 0 } then { return false; }
		if { !host:hasActiveDoc() } then {
			local Function() is ndcb: onNewDrawing;
			ndcb();
		}
		local PixelCanvas is pc: MediaImageCache:shared:getOrDecode(href: path);
		if { pc:pixelsAddr() == 0 || (pc:width <= 1 && pc:height <= 1 && !MediaImage:isSupportedImagePath(path: path)) } then {
			host:emitStatus(text: "Unsupported dropped file: {{path}}");
			return false;
		}
		local String is dataUri: MediaImage:fileToDataUri(path: path);
		local String is href: if({ dataUri != '' }, { dataUri }, { path });
		if { dataUri != '' } then {
			MediaImageCache:shared:cacheCanvas(href: dataUri, pc: pc);
		}
		host:lockDoc();
		Defer:push(action: host:unlockDoc);
		local DrawDoc is doc: host:currentDoc();
		local Int is iw: pc:width;
		local Int is ih: pc:height;
		local Int is maxW: (doc:width * 60) / 100;
		local Int is maxH: (doc:height * 60) / 100;
		if { maxW < 64 } then { maxW: 64; }
		if { maxH < 64 } then { maxH: 64; }
		if { iw > maxW || ih > maxH } then {
			local Float is sW: (maxW as Float) / (iw as Float);
			local Float is sH: (maxH as Float) / (ih as Float);
			local Float is sc: if({ sW < sH }, { sW }, { sH });
			iw: Math:round(value: (iw as Float) * sc) as Int;
			ih: Math:round(value: (ih as Float) * sc) as Int;
		}
		if { iw < SpecDrawConsts:MIN_SHAPE_SIZE_PX } then { iw: SpecDrawConsts:MIN_SHAPE_SIZE_PX; }
		if { ih < SpecDrawConsts:MIN_SHAPE_SIZE_PX } then { ih: SpecDrawConsts:MIN_SHAPE_SIZE_PX; }
		local Int is sx: snapCoord(v: docX - iw / 2);
		local Int is sy: snapCoord(v: docY - ih / 2);
		host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
		local Int is sid: doc:addShape(kind: ShapeKind:IMAGE, x: sx, y: sy, w: iw, h: ih);
		local DrawShape is placed: doc:findShapeById(shapeId: sid);
		if { placed:id > 0 } then {
			placed:imageHref: href;
			placed:imageNatW: pc:width;
			placed:imageNatH: pc:height;
		}
		host:setSingleSelection(id: sid);
		host:setPagePropSelected(selected: false);
		host:emitStatus(text: "Dropped image #{{sid}} ({{iw}}x{{ih}})");
		host:syncAllEmitters();
		return true;
	}

	## Handles pointer-down in document coordinates.
	Function is onPointerDown(Int is docX, Int is docY, Boolean is shift: false){
		if { !host:hasActiveDoc() } then { return; }
		host:lockDoc();
		Defer:push(action: host:unlockDoc);
		if { editingShapeIdVal > 0 } then {
			local DrawShape is edShape: host:currentDoc():findShapeById(shapeId: editingShapeIdVal);
			if { edShape:id > 0 && edShape:containsPoint(px: docX, py: docY) } then {
				return;
			}
			commitTextEdit();
		}
		if { activeToolVal == DrawTool:TOUCH } then {
			dragMode: DragMode:PAN;
			return;
		}
		if { tryToolDraftDown(docX: docX, docY: docY) } then { return; }
		local DrawDoc is doc: host:currentDoc();
		local DrawShape is sel: doc:findShapeById(shapeId: host:primarySelectedShapeId());
		if { tryStartGradientOrManipulateDrag(sel: sel, docX: docX, docY: docY) } then { return; }

		local Int is selCount: host:selectedShapeIds():length();
		local Boolean is skipBoxHandles: activeToolVal == DrawTool:MANIPULATE
			&& selCount == 1 && sel:id > 0
			&& (sel:kind == ShapeKind:POLYGON || sel:kind == ShapeKind:CURVE);
		local Function of Array of Int() is sbFn: getSelectedBounds;
		local Array of Int is sb: sbFn();
		if { sb:length() == 4 && !skipBoxHandles } then {
			local Int is bx: sb:get(index: 0);
			local Int is by: sb:get(index: 1);
			local Int is bw: sb:get(index: 2);
			local Int is bh: sb:get(index: 3);
			if { rotateMode } then {
				local BoxHandle is rCorner: hitTestRotateCorner(bx: bx, by: by, bw: bw, bh: bh, px: docX, py: docY);
				if { rCorner != BoxHandle:NONE } then {
					pendingDragUndo: host:captureUndoSnapshot();
					dragMode: DragMode:ROTATE;
					rotateCenterX: bx + bw / 2;
					rotateCenterY: by + bh / 2;
					rotateStartRad: Math:atan2(y: (docY - rotateCenterY) as Float, x: (docX - rotateCenterX) as Float);
					lastRotateRad: 0.0;
					dragStartX: docX;
					dragStartY: docY;
					return;
				}
			} else {
				local BoxHandle is hKind: hitTestBoxHandle(bx: bx, by: by, bw: bw, bh: bh, px: docX, py: docY);
				if { hKind != BoxHandle:NONE } then {
					pendingDragUndo: host:captureUndoSnapshot();
					dragMode: DragMode:RESIZE_SELECTION;
					resizeHandle: hKind;
					dragStartX: docX;
					dragStartY: docY;
					origX: bx;
					origY: by;
					origW: bw;
					origH: bh;
					snapshotResizeOrigins(doc: doc);
					return;
				}
			}
		}

		local DrawShape is hit: doc:hitTestTopVisibleShape(px: docX, py: docY);
		if { hit:id > 0 } then {
			if { shift } then {
				local Function(Int) is tcb: onToggleSelection;
				tcb(hit:id);
				host:setPagePropSelected(selected: false);
				dragMode: DragMode:NONE;
				host:emitStatus(text: "Selected {{host:selectedShapeIds():length()}} shape(s)");
				propsCoord:sync();
				notifyLayersAndCanvas();
				return;
			}
			local Function of Boolean(Int) is selFn: checkShapeSelected;
			local Boolean is alreadySel: selFn(hit:id);
			local Int is nowMs: Time:monotonicMs();
			if { !shift && hit:isTextKind() && hit:id == lastTextClickShapeId && (nowMs - lastTextClickMs) <= 450 } then {
				lastTextClickMs: 0;
				lastTextClickShapeId: -1;
				host:setSingleSelection(id: hit:id);
				host:setPagePropSelected(selected: false);
				beginTextEdit(s: hit);
				propsCoord:sync();
				return;
			}
			lastTextClickMs: nowMs;
			lastTextClickShapeId: hit:id;
			if { !alreadySel } then {
				host:setSingleSelection(id: hit:id);
			}
			host:setPagePropSelected(selected: false);
			pendingDragUndo: host:captureUndoSnapshot();
			dragMode: DragMode:MOVE_SELECTION;
			movedDuringDrag: false;
			wasSelectedBeforeDown: alreadySel;
			dragStartX: docX;
			dragStartY: docY;
			lastDragX: snapCoord(v: docX);
			lastDragY: snapCoord(v: docY);
			host:emitStatus(text: "Selected #{{hit:id}} ({{hit:w}}x{{hit:h}})");
			propsCoord:sync();
			notifyLayersAndCanvas();
			return;
		}
		if { !shift } then {
			host:clearSelection();
		}
		dragMode: DragMode:NONE;
		propsCoord:sync();
		notifyLayersAndCanvas();
	}

	## Handles pointer-move in document coordinates.
	Function is onPointerMove(Int is docX, Int is docY){
		if { !host:hasActiveDoc() || dragMode == DragMode:NONE } then { return; }
		host:lockDoc();
		Defer:push(action: host:unlockDoc);
		if { dragMode == DragMode:NODE_DRAFT && drafting } then {
			moveNodeDraft(docX: docX, docY: docY);
			return;
		}
		if { dragMode == DragMode:CREATE_SHAPE && drafting } then {
			updateRectDraft(docX: docX, docY: docY);
			return;
		}
		local DrawDoc is doc: host:currentDoc();
		if { host:selectedShapeIds():length() == 0 } then { return; }
		if { dragMode == DragMode:GRADIENT_HANDLE } then {
			local DrawShape is gs: doc:findShapeById(shapeId: host:primarySelectedShapeId());
			if { gs:id <= 0 } then { return; }
			gradDragHandle: GradHandleHelper:applyDrag(
				shape: gs,
				handle: gradDragHandle,
				docX: docX,
				docY: docY,
				onMoveStop: local Function of Int(Int is stopIdx, Float is t){
					propsCoord:setGradStopOffset(index: stopIdx, offset01: t, commitUndo: false);
					return propsCoord:currentGradStopIndex();
				}
			);
			markDocVisualDirty(doc: doc);
			propsCoord:sync();
			return;
		}
		if { dragMode == DragMode:EDIT_HANDLE } then {
			local DrawShape is s: doc:findShapeById(shapeId: host:primarySelectedShapeId());
			if { s:id <= 0 } then { return; }
			applyManipulateDrag(shape: s, docX: snapCoord(v: docX), docY: snapCoord(v: docY));
			markDocVisualDirty(doc: doc);
			return;
		}
		local Int is dx: docX - dragStartX;
		local Int is dy: docY - dragStartY;
		if { dragMode == DragMode:MOVE_SELECTION } then {
			local Int is adx: if({ dx >= 0 }, { dx }, { -dx });
			local Int is ady: if({ dy >= 0 }, { dy }, { -dy });
			if { !movedDuringDrag && adx + ady < 3 } then { return; }
			movedDuringDrag: true;
			local Int is sx: snapCoord(v: docX);
			local Int is sy: snapCoord(v: docY);
			local Int is stepDx: sx - lastDragX;
			local Int is stepDy: sy - lastDragY;
			host:selectedShapeIds():each(action: local Function(Int is sid){
				local DrawShape is s: doc:findShapeById(shapeId: sid);
				if { s:id > 0 } then { s:moveBy(dx: stepDx, dy: stepDy); }
			});
			lastDragX: sx;
			lastDragY: sy;
			host:emitStatus(text: "Moved {{host:selectedShapeIds():length()}} shape(s)");
			markDocVisualDirty(doc: doc);
			return;
		}
		if { dragMode == DragMode:RESIZE_SELECTION } then {
			local Int is sdx: snapCoord(v: docX) - snapCoord(v: dragStartX);
			local Int is sdy: snapCoord(v: docY) - snapCoord(v: dragStartY);
			applyResizeMulti(doc: doc, handle: resizeHandle, dx: sdx, dy: sdy);
			host:emitStatus(text: "Resized {{host:selectedShapeIds():length()}} shape(s)");
			markDocVisualDirty(doc: doc);
			return;
		}
		if { dragMode == DragMode:ROTATE } then {
			local Float is curRad: Math:atan2(y: (docY - rotateCenterY) as Float, x: (docX - rotateCenterX) as Float);
			local Float is totalRad: curRad - rotateStartRad;
			local Float is deltaRad: totalRad - lastRotateRad;
			lastRotateRad: totalRad;
			local Float is rcx: rotateCenterX as Float;
			local Float is rcy: rotateCenterY as Float;
			host:selectedShapeIds():each(action: local Function(Int is sid){
				local DrawShape is s: doc:findShapeById(shapeId: sid);
				if { s:id > 0 } then { s:rotateBy(cx: rcx, cy: rcy, angleRad: deltaRad); }
			});
			local Int is deg: ((totalRad * 180.0 / pi()) + 0.5) as Int;
			host:emitStatus(text: "Rotate {{deg}}°");
			markDocVisualDirty(doc: doc);
		}
	}

	## Handles pointer-up in document coordinates.
	Function is onPointerUp(Int is docX, Int is docY){
		if { !host:hasActiveDoc() } then {
			dragMode: DragMode:NONE;
			drafting: false;
			curvingHandle: false;
			return;
		}
		host:lockDoc();
		Defer:push(action: host:unlockDoc);
		if { dragMode == DragMode:NODE_DRAFT && drafting } then {
			curvingHandle: false;
			return;
		}
		if { dragMode == DragMode:CREATE_SHAPE && drafting } then {
			onPointerMove(docX: docX, docY: docY);
			drafting: false;
			dragMode: DragMode:NONE;
			if { draft:kind == ShapeKind:TEXT_BOX && draft:w < 12 && draft:h < 12 } then {
				draft:w: 200;
				draft:h: 100;
			}
			if { draft:w >= SpecDrawConsts:MIN_SHAPE_SIZE_PX && draft:h >= SpecDrawConsts:MIN_SHAPE_SIZE_PX } then {
				host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
				local DrawDoc is doc: host:currentDoc();
				local Int is sid: doc:addShape(kind: draft:kind, x: draft:x, y: draft:y, w: draft:w, h: draft:h);
				if { draft:kind == ShapeKind:TEXT_BOX } then {
					local DrawShape is placedTxt: doc:findShapeById(shapeId: sid);
					if { placedTxt:id > 0 } then {
						host:setSingleSelection(id: sid);
						host:setPagePropSelected(selected: false);
						local Function(DrawTool) is stcb: onSetTool;
						stcb(DrawTool:SELECT);
						placedTxt:strokeWidth: 0;
						placedTxt:textContent: '';
						beginTextEdit(s: placedTxt);
						host:syncAllEmitters();
						return;
					}
				}
				if { draft:kind == ShapeKind:IMAGE } then {
					local DrawShape is placed: doc:findShapeById(shapeId: sid);
					if { placed:id > 0 } then {
						placed:imageHref: draft:imageHref;
						placed:imageNatW: draft:imageNatW;
						placed:imageNatH: draft:imageNatH;
					}
					pendingImageHref: '';
					pendingImageNatW: 0;
					pendingImageNatH: 0;
					local Function(DrawTool) is stcb: onSetTool;
					stcb(DrawTool:SELECT);
				}
				host:setSingleSelection(id: sid);
				host:setPagePropSelected(selected: false);
				host:emitStatus(text: "Created shape #{{sid}} ({{draft:w}}x{{draft:h}})");
				host:syncAllEmitters();
			} else {
				host:bumpCanvasRevision();
			}
			return;
		}
		if { dragMode == DragMode:MOVE_SELECTION } then {
			dragMode: DragMode:NONE;
			if { !movedDuringDrag && wasSelectedBeforeDown } then {
				rotateMode: !rotateMode;
				pendingDragUndo: '';
				host:emitStatus(text: if({ rotateMode }, { 'Rotate mode: drag corner handles' }, { 'Resize mode' }));
				host:bumpCanvasRevision();
				return;
			}
			if { movedDuringDrag } then {
				commitDragUndo();
			}
			return;
		}
		if { dragMode == DragMode:RESIZE_SELECTION
			|| dragMode == DragMode:EDIT_HANDLE
			|| dragMode == DragMode:ROTATE
			|| dragMode == DragMode:GRADIENT_HANDLE } then {
			dragMode: DragMode:NONE;
			gradDragHandle: GradHandle:NONE;
			commitDragUndo();
			return;
		}
		if { dragMode == DragMode:PAN } then {
			dragMode: DragMode:NONE;
		}
	}

	## Commits an in-progress polygon or curve node draft, if active.
	Function is finishNodeDraft(){
		if { !host:hasActiveDoc() || !drafting || dragMode != DragMode:NODE_DRAFT } then { return; }
		if { draft:nodes:length() >= 2 } then {
			draft:nodes:removeAt(index: draft:nodes:length() - 1);
		}
		local Int is minPts: if({ draft:kind == ShapeKind:POLYGON }, { 3 }, { 2 });
		drafting: false;
		dragMode: DragMode:NONE;
		curvingHandle: false;
		if { draft:nodes:length() < minPts } then {
			host:bumpCanvasRevision();
			return;
		}
		host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
		local DrawDoc is doc: host:currentDoc();
		local Int is sid: doc:addNodeShape(kind: draft:kind, nodes: draft:nodes, closed: draft:closed);
		host:setSingleSelection(id: sid);
		host:setPagePropSelected(selected: false);
		host:emitStatus(text: "Created {{shapeKindLabel(kind: draft:kind)}} #{{sid}}");
		host:syncAllEmitters();
	}

	## Cancels an in-progress polygon or curve node draft, if active.
	Function is cancelNodeDraft(){
		if { !drafting } then { return; }
		drafting: false;
		dragMode: DragMode:NONE;
		curvingHandle: false;
		host:bumpCanvasRevision();
	}

	local Function is notifyLayersAndCanvas(){
		local Function() is lcb: onBumpLayersRev;
		lcb();
		host:bumpCanvasRevision();
	}

	local Function is markDocVisualDirty(DrawDoc is doc){
		doc:dirty: true;
		local Function() is dcb: onBumpDocRev;
		dcb();
		host:bumpCanvasRevision();
	}

	local Function is commitDragUndo(){
		host:pushUndoSnapshot(snap: pendingDragUndo);
		pendingDragUndo: '';
		local Function() is dcb: onBumpDocRev;
		dcb();
		host:syncAllEmitters();
	}

	local Function of String is shapeKindLabel(ShapeKind is kind){
		return match kind when [
			ShapeKind:CIRCLE: { 'Circle' },
			ShapeKind:POLYGON: { 'Polygon' },
			ShapeKind:CURVE: { 'Curve' },
			ShapeKind:IMAGE: { 'Image' },
			ShapeKind:TEXT: { 'Text' },
			ShapeKind:TEXT_BOX: { 'Text Box' },
			else: { 'Rectangle' }
		];
	}

	local Function of Int is snapCoord(Int is v){
		if { !host:hasActiveDoc() } then { return v; }
		local DrawDoc is doc: host:currentDoc();
		if { !doc:snapToGrid || doc:gridSpacing < SpecDrawConsts:MIN_GRID_SPACING } then { return v; }
		local Int is sp: doc:gridSpacing;
		local Int is rem: v % sp;
		if { rem < 0 } then { rem: rem + sp; }
		local Int is base: v - rem;
		if { rem * 2 >= sp } then { return base + sp; }
		return base;
	}

	local Function of Boolean is nearPt(Int is ax, Int is ay, Int is bx, Int is by, Int is tol){
		local Int is dx: if({ ax > bx }, { ax - bx }, { bx - ax });
		local Int is dy: if({ ay > by }, { ay - by }, { by - ay });
		return dx <= tol && dy <= tol;
	}

	local Function of Int is handleHitRadius(){
		local Function of Float() is zf: getZoomFactor;
		local Float is z: zf();
		local Int is r: (((SpecDrawConsts:HANDLE_HIT_PX as Float) / if({ z > 0.05 }, { z }, { 1.0 })) + 0.5) as Int;
		return if({ r < 3 }, { 3 }, { r });
	}

	local Function of Boolean is tryToolDraftDown(Int is docX, Int is docY){
		local Int is sx: snapCoord(v: docX);
		local Int is sy: snapCoord(v: docY);
		if { activeToolVal == DrawTool:IMAGE && pendingImageHref != '' } then {
			drafting: true;
			dragMode: DragMode:CREATE_SHAPE;
			dragStartX: sx;
			dragStartY: sy;
			draft: DrawShape(
				id: 0, kind: ShapeKind:IMAGE, x: sx, y: sy, w: 0, h: 0,
				imageHref: pendingImageHref, imageNatW: pendingImageNatW, imageNatH: pendingImageNatH
			);
			host:clearSelection();
			host:bumpCanvasRevision();
			return true;
		}
		if { activeToolVal == DrawTool:TEXT } then {
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			local DrawDoc is doc: host:currentDoc();
			local Int is sid: doc:addShape(kind: ShapeKind:TEXT, x: sx, y: sy, w: 60, h: 30);
			local DrawShape is placedTxt: doc:findShapeById(shapeId: sid);
			if { placedTxt:id > 0 } then {
				host:setSingleSelection(id: sid);
				host:setPagePropSelected(selected: false);
				local Function(DrawTool) is stcb: onSetTool;
				stcb(DrawTool:SELECT);
				placedTxt:strokeWidth: 0;
				placedTxt:textContent: '';
				beginTextEdit(s: placedTxt);
				host:syncAllEmitters();
			}
			return true;
		}
		if { activeToolVal == DrawTool:RECTANGLE || activeToolVal == DrawTool:CIRCLE || activeToolVal == DrawTool:TEXT_BOX } then {
			local ShapeKind is kind: match activeToolVal when [
				DrawTool:CIRCLE: { ShapeKind:CIRCLE },
				DrawTool:TEXT_BOX: { ShapeKind:TEXT_BOX },
				else: { ShapeKind:RECTANGLE }
			];
			drafting: true;
			dragMode: DragMode:CREATE_SHAPE;
			dragStartX: sx;
			dragStartY: sy;
			draft: DrawShape(id: 0, kind: kind, x: sx, y: sy, w: 0, h: 0);
			host:clearSelection();
			host:bumpCanvasRevision();
			return true;
		}
		if { activeToolVal == DrawTool:POLYGON || activeToolVal == DrawTool:CURVE } then {
			local ShapeKind is nk: if({ activeToolVal == DrawTool:POLYGON }, { ShapeKind:POLYGON }, { ShapeKind:CURVE });
			if { !drafting || dragMode != DragMode:NODE_DRAFT } then {
				drafting: true;
				dragMode: DragMode:NODE_DRAFT;
				curvingHandle: activeToolVal == DrawTool:CURVE;
				local Array of ShapeNode is initNodes: Array([
					ShapeNode(x: sx as Float, y: sy as Float),
					ShapeNode(x: sx as Float, y: sy as Float)
				]);
				draft: DrawShape(id: 0, kind: nk, closed: nk == ShapeKind:POLYGON, nodes: initNodes);
				host:clearSelection();
				host:emitStatus(text: 'Click points, Enter or click start to finish');
				host:bumpCanvasRevision();
				return true;
			}
			local Int is nCount: draft:nodes:length();
			if { nCount >= 4 } then {
				local ShapeNode is first: draft:nodes:get(index: 0);
				if { nearPt(ax: docX, ay: docY, bx: (first:x + 0.5) as Int, by: (first:y + 0.5) as Int, tol: 10) } then {
					draft:closed: true;
					finishNodeDraft();
					return true;
				}
			}
			if { nCount >= 1 } then {
				local ShapeNode is tail: draft:nodes:get(index: nCount - 1);
				tail:x: sx as Float;
				tail:y: sy as Float;
				tail:cx1: sx as Float;
				tail:cy1: sy as Float;
				tail:cx2: sx as Float;
				tail:cy2: sy as Float;
			}
			draft:nodes:add(item: ShapeNode(x: sx as Float, y: sy as Float));
			curvingHandle: activeToolVal == DrawTool:CURVE;
			host:bumpCanvasRevision();
			return true;
		}
		return false;
	}

	local Function is moveNodeDraft(Int is docX, Int is docY){
		local Int is sx: snapCoord(v: docX);
		local Int is sy: snapCoord(v: docY);
		local Int is nCount: draft:nodes:length();
		if { curvingHandle && nCount >= 2 } then {
			local ShapeNode is anchor: draft:nodes:get(index: nCount - 2);
			local Float is dx: (sx as Float) - anchor:x;
			local Float is dy: (sy as Float) - anchor:y;
			anchor:smooth: true;
			anchor:cx2: sx as Float;
			anchor:cy2: sy as Float;
			anchor:cx1: anchor:x - dx;
			anchor:cy1: anchor:y - dy;
		}
		if { nCount >= 1 } then {
			local ShapeNode is tail: draft:nodes:get(index: nCount - 1);
			tail:x: sx as Float;
			tail:y: sy as Float;
			tail:cx1: sx as Float;
			tail:cy1: sy as Float;
			tail:cx2: sx as Float;
			tail:cy2: sy as Float;
		}
		host:bumpCanvasRevision();
	}

	local Function is updateRectDraft(Int is docX, Int is docY){
		local Int is sx: snapCoord(v: docX);
		local Int is sy: snapCoord(v: docY);
		local Int is rx: if({ sx < dragStartX }, { sx }, { dragStartX });
		local Int is ry: if({ sy < dragStartY }, { sy }, { dragStartY });
		local Int is rw: if({ sx > dragStartX }, { sx - dragStartX }, { dragStartX - sx });
		local Int is rh: if({ sy > dragStartY }, { sy - dragStartY }, { dragStartY - sy });
		if { draft:kind == ShapeKind:IMAGE && draft:imageNatW > 0 && draft:imageNatH > 0 } then {
			local Float is aspect: (draft:imageNatW as Float) / (draft:imageNatH as Float);
			if { (rw as Float) >= (rh as Float) * aspect } then {
				rh: Math:round(value: (rw as Float) / aspect) as Int;
			} else {
				rw: Math:round(value: (rh as Float) * aspect) as Int;
			}
			rx: if({ sx < dragStartX }, { dragStartX - rw }, { dragStartX });
			ry: if({ sy < dragStartY }, { dragStartY - rh }, { dragStartY });
		}
		draft:x: rx;
		draft:y: ry;
		draft:w: rw;
		draft:h: rh;
		host:bumpCanvasRevision();
	}

	local Function of Boolean is tryStartGradientOrManipulateDrag(DrawShape is sel, Int is docX, Int is docY){
		local Int is selCount: host:selectedShapeIds():length();
		local Boolean is gradTool: activeToolVal == DrawTool:SELECT || activeToolVal == DrawTool:MANIPULATE;
		if { gradTool && selCount == 1 && sel:id > 0 && sel:fillKind != FillKind:SOLID } then {
			local GradHandle is gh: GradHandleHelper:hitTest(shape: sel, px: docX, py: docY, hitRadius: handleHitRadius());
			if { gh != GradHandle:NONE } then {
				pendingDragUndo: host:captureUndoSnapshot();
				dragMode: DragMode:GRADIENT_HANDLE;
				gradDragHandle: gh;
				dragStartX: docX;
				dragStartY: docY;
				match gh when [
					GradHandle:STOP: { (Int is stopIdx)
						propsCoord:setActiveGradStopIndex(index: stopIdx);
					},
					else: {}
				]
				return true;
			}
		}
		if { activeToolVal == DrawTool:MANIPULATE && selCount == 1 && sel:id > 0 } then {
			if { hitTestManipulateHandle(shape: sel, px: docX, py: docY) } then {
				if { editHandlePart == HandlePart:ANCHOR && (sel:kind == ShapeKind:POLYGON || sel:kind == ShapeKind:CURVE) } then {
					local Int is nowMs: Time:monotonicMs();
					if { lastNodeClickShapeId == sel:id && lastNodeClickIdx == editNodeIdx && (nowMs - lastNodeClickMs) <= 400 } then {
						lastNodeClickMs: 0;
						cycleNodeMode(shape: sel, nodeIdx: editNodeIdx);
						return true;
					}
					lastNodeClickMs: nowMs;
					lastNodeClickShapeId: sel:id;
					lastNodeClickIdx: editNodeIdx;
				}
				pendingDragUndo: host:captureUndoSnapshot();
				dragMode: DragMode:EDIT_HANDLE;
				dragStartX: docX;
				dragStartY: docY;
				return true;
			}
		}
		return false;
	}

	local Function of Boolean is hitTestManipulateHandle(DrawShape is shape, Int is px, Int is py){
		local Int is hitR: handleHitRadius();
		local Int is anchorTol: hitR + 2;
		if { shape:kind == ShapeKind:RECTANGLE } then {
			if { nearPt(ax: px, ay: py, bx: shape:x + shape:cornerRadius, by: shape:y + shape:cornerRadius, tol: anchorTol) } then {
				editNodeIdx: -1;
				editHandlePart: HandlePart:CORNER_RADIUS;
				return true;
			}
			return false;
		}
		if { shape:kind == ShapeKind:POLYGON || shape:kind == ShapeKind:CURVE } then {
			local Boolean is hit: false;
			times shape:nodes:length() { (Int is i)
				if { !hit } then {
					local ShapeNode is nd: shape:nodes:get(index: i);
					if { shape:kind == ShapeKind:CURVE && nd:hasHandles() } then {
						if { nearPt(ax: px, ay: py, bx: (nd:cx1 + 0.5) as Int, by: (nd:cy1 + 0.5) as Int, tol: hitR) } then {
							editNodeIdx: i;
							editHandlePart: HandlePart:CTRL_IN;
							hit: true;
						} else if { nearPt(ax: px, ay: py, bx: (nd:cx2 + 0.5) as Int, by: (nd:cy2 + 0.5) as Int, tol: hitR) } then {
							editNodeIdx: i;
							editHandlePart: HandlePart:CTRL_OUT;
							hit: true;
						}
					}
					if { !hit && nearPt(ax: px, ay: py, bx: (nd:x + 0.5) as Int, by: (nd:y + 0.5) as Int, tol: anchorTol) } then {
						editNodeIdx: i;
						editHandlePart: HandlePart:ANCHOR;
						hit: true;
					}
				}
			}
			return hit;
		}
		return false;
	}

	local Function is mirrorSmoothHandle(
		ShapeNode is nd, Float is movedX, Float is movedY, Boolean is movedIn
	){
		if { nd:nodeMode() != NodeMode:SMOOTH } then { return; }
		local Float is dx: nd:x - movedX;
		local Float is dy: nd:y - movedY;
		local Float is movedLen: Math:sqrt(value: dx * dx + dy * dy);
		if { movedLen <= 0.001 } then { return; }
		local Float is ox: if({ movedIn }, { nd:cx2 - nd:x }, { nd:cx1 - nd:x });
		local Float is oy: if({ movedIn }, { nd:cy2 - nd:y }, { nd:cy1 - nd:y });
		local Float is otherLen: Math:sqrt(value: ox * ox + oy * oy);
		local Float is useLen: if({ otherLen > 0.001 }, { otherLen }, { movedLen });
		local Float is nx: nd:x + (dx / movedLen) * useLen;
		local Float is ny: nd:y + (dy / movedLen) * useLen;
		if { movedIn } then {
			nd:cx2: nx;
			nd:cy2: ny;
		} else {
			nd:cx1: nx;
			nd:cy1: ny;
		}
	}

	local Function is applyManipulateDrag(DrawShape is shape, Int is docX, Int is docY){
		if { editHandlePart == HandlePart:CORNER_RADIUS && shape:kind == ShapeKind:RECTANGLE } then {
			local Int is rx: docX - shape:x;
			local Int is ry: docY - shape:y;
			local Int is nextR: if({ rx < ry }, { rx }, { ry });
			local Int is maxR: if({ shape:w < shape:h }, { shape:w / 2 }, { shape:h / 2 });
			if { nextR < 0 } then { nextR: 0; }
			if { nextR > maxR } then { nextR: maxR; }
			shape:cornerRadius: nextR;
			propsCoord:emitCornerRadius(radius: nextR);
			host:emitStatus(text: "Shape #{{shape:id}} corner radius: {{nextR}}");
			return;
		}
		if { editNodeIdx < 0 || editNodeIdx >= shape:nodes:length() } then { return; }
		local ShapeNode is nd: shape:nodes:get(index: editNodeIdx);
		match editHandlePart when [
			HandlePart:ANCHOR: {
				nd:moveBy(dx: (docX as Float) - nd:x, dy: (docY as Float) - nd:y);
			},
			HandlePart:CTRL_IN: {
				nd:cx1: docX as Float;
				nd:cy1: docY as Float;
				mirrorSmoothHandle(nd: nd, movedX: nd:cx1, movedY: nd:cy1, movedIn: true);
			},
			else: {
				nd:cx2: docX as Float;
				nd:cy2: docY as Float;
				mirrorSmoothHandle(nd: nd, movedX: nd:cx2, movedY: nd:cy2, movedIn: false);
			}
		]
		shape:recomputeBoundsFromNodes();
		host:emitStatus(text: "Edited node {{editNodeIdx}} of #{{shape:id}}");
	}

	local Function is cycleNodeMode(DrawShape is shape, Int is nodeIdx){
		local Int is n: shape:nodes:length();
		if { nodeIdx < 0 || nodeIdx >= n } then { return; }
		host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
		local ShapeNode is nd: shape:nodes:get(index: nodeIdx);
		local NodeMode is nextMode: nd:nodeMode():next();
		match nextMode when [
			NodeMode:POINT: {
				nd:setNodeMode(nm: NodeMode:POINT);
				nd:cx1: nd:x;
				nd:cy1: nd:y;
				nd:cx2: nd:x;
				nd:cy2: nd:y;
				host:emitStatus(text: "Node {{nodeIdx}}: Point");
			},
			NodeMode:SHARP: {
				if { shape:kind == ShapeKind:POLYGON } then { shape:kind: ShapeKind:CURVE; }
				nd:setNodeMode(nm: NodeMode:SHARP);
				initDefaultNodeHandles(shape: shape, nodeIdx: nodeIdx);
				host:emitStatus(text: "Node {{nodeIdx}}: Sharp");
			},
			else: {
				if { shape:kind == ShapeKind:POLYGON } then { shape:kind: ShapeKind:CURVE; }
				nd:setNodeMode(nm: NodeMode:SMOOTH);
				initDefaultNodeHandles(shape: shape, nodeIdx: nodeIdx);
				alignSmoothNodeHandles(nd: nd);
				host:emitStatus(text: "Node {{nodeIdx}}: Smooth");
			}
		]
		shape:recomputeBoundsFromNodes();
		host:currentDoc():dirty: true;
		host:syncAllEmitters();
	}

	local Function is initDefaultNodeHandles(DrawShape is shape, Int is nodeIdx){
		local Int is n: shape:nodes:length();
		local ShapeNode is nd: shape:nodes:get(index: nodeIdx);
		if { nd:cx1 == nd:x && nd:cy1 == nd:y } then {
			if { n >= 2 && (shape:closed || nodeIdx > 0) } then {
				local ShapeNode is prev: shape:nodes:get(index: (nodeIdx - 1 + n) % n);
				nd:cx1: nd:x + (prev:x - nd:x) * 0.25;
				nd:cy1: nd:y + (prev:y - nd:y) * 0.25;
			} else {
				nd:cx1: nd:x - 20.0;
				nd:cy1: nd:y;
			}
		}
		if { nd:cx2 == nd:x && nd:cy2 == nd:y } then {
			if { n >= 2 && (shape:closed || nodeIdx + 1 < n) } then {
				local ShapeNode is nxt: shape:nodes:get(index: (nodeIdx + 1) % n);
				nd:cx2: nd:x + (nxt:x - nd:x) * 0.25;
				nd:cy2: nd:y + (nxt:y - nd:y) * 0.25;
			} else {
				nd:cx2: nd:x + 20.0;
				nd:cy2: nd:y;
			}
		}
	}

	local Function is alignSmoothNodeHandles(ShapeNode is nd){
		local Float is v1x: nd:x - nd:cx1;
		local Float is v1y: nd:y - nd:cy1;
		local Float is v2x: nd:cx2 - nd:x;
		local Float is v2y: nd:cy2 - nd:y;
		local Float is l1: Math:sqrt(value: v1x * v1x + v1y * v1y);
		local Float is l2: Math:sqrt(value: v2x * v2x + v2y * v2y);
		local Float is tx: if({ l1 > 0.001 }, { v1x / l1 }, { 0.0 }) + if({ l2 > 0.001 }, { v2x / l2 }, { 0.0 });
		local Float is ty: if({ l1 > 0.001 }, { v1y / l1 }, { 0.0 }) + if({ l2 > 0.001 }, { v2y / l2 }, { 0.0 });
		local Float is tl: Math:sqrt(value: tx * tx + ty * ty);
		if { tl <= 0.001 } then {
			tx: 1.0;
			ty: 0.0;
			tl: 1.0;
		}
		local Float is ux: tx / tl;
		local Float is uy: ty / tl;
		local Float is useL1: if({ l1 > 0.001 }, { l1 }, { 20.0 });
		local Float is useL2: if({ l2 > 0.001 }, { l2 }, { 20.0 });
		nd:cx1: nd:x - ux * useL1;
		nd:cy1: nd:y - uy * useL1;
		nd:cx2: nd:x + ux * useL2;
		nd:cy2: nd:y + uy * useL2;
	}

	local Function of BoxHandle is hitTestBoxHandle(Int is bx, Int is by, Int is bw, Int is bh, Int is px, Int is py){
		local Int is x0: bx;
		local Int is y0: by;
		local Int is x2: bx + bw;
		local Int is y2: by + bh;
		local Int is xm: x0 + bw / 2;
		local Int is ym: y0 + bh / 2;
		local Int is r: handleHitRadius();
		if { nearPt(ax: px, ay: py, bx: x0, by: y0, tol: r) } then { return BoxHandle:NW; }
		if { nearPt(ax: px, ay: py, bx: xm, by: y0, tol: r) } then { return BoxHandle:N; }
		if { nearPt(ax: px, ay: py, bx: x2, by: y0, tol: r) } then { return BoxHandle:NE; }
		if { nearPt(ax: px, ay: py, bx: x2, by: ym, tol: r) } then { return BoxHandle:E; }
		if { nearPt(ax: px, ay: py, bx: x2, by: y2, tol: r) } then { return BoxHandle:SE; }
		if { nearPt(ax: px, ay: py, bx: xm, by: y2, tol: r) } then { return BoxHandle:S; }
		if { nearPt(ax: px, ay: py, bx: x0, by: y2, tol: r) } then { return BoxHandle:SW; }
		if { nearPt(ax: px, ay: py, bx: x0, by: ym, tol: r) } then { return BoxHandle:W; }
		return BoxHandle:NONE;
	}

	local Function of BoxHandle is hitTestRotateCorner(Int is bx, Int is by, Int is bw, Int is bh, Int is px, Int is py){
		local Int is r: handleHitRadius() + 2;
		if { nearPt(ax: px, ay: py, bx: bx, by: by, tol: r) } then { return BoxHandle:NW; }
		if { nearPt(ax: px, ay: py, bx: bx + bw, by: by, tol: r) } then { return BoxHandle:NE; }
		if { nearPt(ax: px, ay: py, bx: bx + bw, by: by + bh, tol: r) } then { return BoxHandle:SE; }
		if { nearPt(ax: px, ay: py, bx: bx, by: by + bh, tol: r) } then { return BoxHandle:SW; }
		return BoxHandle:NONE;
	}

	local Function is snapshotResizeOrigins(DrawDoc is doc){
		resizeOrigIds:clear();
		resizeOrigXs:clear();
		resizeOrigYs:clear();
		resizeOrigWs:clear();
		resizeOrigHs:clear();
		host:selectedShapeIds():each(action: local Function(Int is sid){
			local DrawShape is s: doc:findShapeById(shapeId: sid);
			if { s:id > 0 } then {
				resizeOrigIds:push(item: s:id);
				resizeOrigXs:push(item: s:x);
				resizeOrigYs:push(item: s:y);
				resizeOrigWs:push(item: s:w);
				resizeOrigHs:push(item: s:h);
			}
		});
	}

	local Function is applyResizeMulti(DrawDoc is doc, BoxHandle is handle, Int is dx, Int is dy){
		local Int is minS: SpecDrawConsts:MIN_SHAPE_SIZE_PX;
		local Int is nx: origX;
		local Int is ny: origY;
		local Int is nw: origW;
		local Int is nh: origH;
		if { handle == BoxHandle:NW || handle == BoxHandle:SW || handle == BoxHandle:W } then {
			local Int is maxX: origX + origW - minS;
			nx: origX + dx;
			if { nx > maxX } then { nx: maxX; }
			nw: origX + origW - nx;
		}
		if { handle == BoxHandle:NE || handle == BoxHandle:E || handle == BoxHandle:SE } then {
			nw: origW + dx;
			if { nw < minS } then { nw: minS; }
		}
		if { handle == BoxHandle:NW || handle == BoxHandle:N || handle == BoxHandle:NE } then {
			local Int is maxY: origY + origH - minS;
			ny: origY + dy;
			if { ny > maxY } then { ny: maxY; }
			nh: origY + origH - ny;
		}
		if { handle == BoxHandle:SE || handle == BoxHandle:S || handle == BoxHandle:SW } then {
			nh: origH + dy;
			if { nh < minS } then { nh: minS; }
		}
		local Float is sx: if({ origW > 0 }, { (nw as Float) / (origW as Float) }, { 1.0 });
		local Float is sy: if({ origH > 0 }, { (nh as Float) / (origH as Float) }, { 1.0 });
		times resizeOrigIds:length() { (Int is i)
			local DrawShape is s: doc:findShapeById(shapeId: resizeOrigIds:get(index: i, default: 0));
			if { s:id > 0 } then {
				local Int is ox0: resizeOrigXs:get(index: i, default: 0);
				local Int is oy0: resizeOrigYs:get(index: i, default: 0);
				local Int is ow0: resizeOrigWs:get(index: i, default: 0);
				local Int is oh0: resizeOrigHs:get(index: i, default: 0);
				local Int is snx: nx + (((ox0 - origX) as Float) * sx + 0.5) as Int;
				local Int is sny: ny + (((oy0 - origY) as Float) * sy + 0.5) as Int;
				local Int is snw: ((ow0 as Float) * sx + 0.5) as Int;
				local Int is snh: ((oh0 as Float) * sy + 0.5) as Int;
				if { snw < 1 } then { snw: 1; }
				if { snh < 1 } then { snh: 1; }
				s:resizeTo(nx: snx, ny: sny, nw: snw, nh: snh);
			}
		}
	}
}
