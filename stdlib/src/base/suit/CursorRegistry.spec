#! Package base:suit
#! Thread-safe registry mapping custom cursor IDs (`>= 100`) to [ICursor]s and cached frames.

## Manages registered [ICursor] instances and caches their rendered [SuitCanvas] frames.
Class is CursorRegistry{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', [as Defer(), SpinLock]],
		['base', 'suit', [BitmapCursor, ICursor, SuitCanvas]]
	];

	local SpinLock is lock: ();
	local [ICursor] is cursors: [];
	local [Int] is ids: [];
	local [SuitCanvas] is frames: [];
	local [Float] is cachedScales: [];
	local [Boolean] is hasFrames: [];
	local Int is nextId: 100;

	## Registers [cursor] and returns its unique cursor ID (`>= 100`) for [Node:cursorAt].
	Function of Int is register(ICursor is cursor){
		lock:lock();
		Defer:push(action: local Function(){ lock:unlock(); });
		local Int is id: nextId;
		nextId: nextId + 1;
		ids:push(item: id);
		cursors:push(item: cursor);
		frames:push(item: SuitCanvas(width: 0, height: 0));
		cachedScales:push(item: 0.0);
		hasFrames:push(item: false);
		return id;
	}

	## Unregisters the custom cursor with [id].
	Function is unregister(Int is id){
		lock:lock();
		Defer:push(action: local Function(){ lock:unlock(); });
		local Int is idx: indexOf(id: id);
		if { idx < 0 } then { return; }
		local Int is last: ids:length() - 1;
		if { idx != last } then {
			ids:set(index: idx, item: ids:get(index: last, default: 0));
			cursors:set(index: idx, item: cursors:get(index: last, default: cursors:get(index: 0, default: cursorPlaceholder())));
			frames:set(index: idx, item: frames:get(index: last, default: SuitCanvas(width: 0, height: 0)));
			cachedScales:set(index: idx, item: cachedScales:get(index: last, default: 0.0));
			hasFrames:set(index: idx, item: hasFrames:get(index: last, default: false));
		}
		ids:pop();
		cursors:pop();
		frames:pop();
		cachedScales:pop();
		hasFrames:pop();
	}

	## Returns `true` if [id] is a registered custom cursor.
	Function of Boolean is has(Int is id){
		lock:lock();
		Defer:push(action: local Function(){ lock:unlock(); });
		return indexOf(id: id) >= 0;
	}

	## Ensures the cached frame for [id] is up to date for [scale] and [nowMs], populating [outMeta]
	## with `[isSoftware, hotX, hotY, dirty, animated, pixelsAddr, width, height]`.
	Function of Boolean is resolve(
		Int is id,
		Float is scale,
		Int is nowMs,
		Boolean is forceStep,
		[Int] is outMeta
	){
		lock:lock();
		Defer:push(action: local Function(){ lock:unlock(); });
		local Int is idx: indexOf(id: id);
		if { idx < 0 } then { return false; }
		local ICursor is cur: cursors:get(index: idx, default: cursorPlaceholder());
		local SuitCanvas is frame: frames:get(index: idx, default: SuitCanvas(width: 0, height: 0));
		local Float is prevScale: cachedScales:get(index: idx, default: 0.0);
		local Boolean is hasFrame: hasFrames:get(index: idx, default: false);
		local Boolean is scaleChanged: prevScale != scale;
		local Boolean is stepped: cur:isAnimated() && cur:step(nowMs: nowMs);
		local Boolean is dirty: !hasFrame || scaleChanged || stepped || (forceStep && cur:isAnimated());
		if { dirty } then {
			cur:renderFrame(target: frame, scale: scale, nowMs: nowMs);
			cachedScales:set(index: idx, item: scale);
			hasFrames:set(index: idx, item: true);
		}
		local Float is s: if({ scale > 0.25 }, { scale }, { 1.0 });
		local Int is hx: ((cur:hotX() as Float) * s + 0.5) as Int;
		local Int is hy: ((cur:hotY() as Float) * s + 0.5) as Int;
		outMeta:clear();
		outMeta:push(item: if({ cur:isSoftwareCursor() }, { 1 }, { 0 }));
		outMeta:push(item: hx);
		outMeta:push(item: hy);
		outMeta:push(item: if({ dirty }, { 1 }, { 0 }));
		outMeta:push(item: if({ cur:isAnimated() }, { 1 }, { 0 }));
		outMeta:push(item: frame:pixelsAddr());
		outMeta:push(item: frame:width);
		outMeta:push(item: frame:height);
		return true;
	}

	local Function of Int is indexOf(Int is id){
		local Int is i: 0;
		while { i < ids:length() } {
			if { ids:get(index: i, default: 0) == id } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	local Function of ICursor is cursorPlaceholder(){
		return BitmapCursor();
	}
}
