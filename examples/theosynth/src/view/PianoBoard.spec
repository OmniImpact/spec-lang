#! Package theosynth:view
#! Main 3-row octave white-key piano keyboard widget bound to [ISynthCoordinator].

## Focusable 3-octave piano keyboard widget supporting mouse hold/drag and Play Mode focus.
Class of Widget is PianoBoard{
	replace [String] is namespace: ['theosynth', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theosynth', 'coordinator', 'interfaces', [ISynthCoordinator, PianoKeyDisplay]]
	];

	ISynthCoordinator is coord;
	FocusTarget is focusTarget: (initial: true);

	## Initializes the piano board with its hoisted [ISynthCoordinator] and [focusTarget].
	##
	## @param coord: Synthesizer coordinator contract.
	## @param focusTarget: Focus target for Play Mode traversal.
	replace Function is init(ISynthCoordinator is coord, FocusTarget is focusTarget: (initial: true)){
		:coord: coord;
		:focusTarget: focusTarget;
		focusTarget:onFocus(handler: {
			coord:syncFocusPlayMode(focused: true);
		});
	}

	## Returns vertical flex weight (`1.0`) so the board fills available space.
	##
	## @return: Flex weight.
	replace Function of Float is flexWeight(){ 1.0 }

	## Measures preferred width up to [maxW].
	##
	## @param maxW: Maximum available width in cells.
	## @return: Measured width.
	replace Function of Int is measureWidth(Int is maxW){ maxW }

	## Measures preferred height up to [maxH].
	##
	## @param maxW: Maximum available width in cells.
	## @param maxH: Maximum available height in cells.
	## @return: Measured height.
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ maxH }

	## Computes individual key tile width based on [boxW].
	##
	## @return: Key width in terminal columns (`5..11`).
	local Function of Int is keyWidth(){
		local Int is avail: boxW - 12;
		local Int is kw: avail / 7;
		if { kw < 5 } then { return 5; }
		if { kw > 11 } then { return 11; }
		return kw;
	}

	## Computes individual key tile height based on [boxH].
	##
	## @return: Key height in terminal rows (`3..6`).
	local Function of Int is keyHeight(){
		local Int is avail: boxH - 5;
		local Int is kh: avail / 3;
		if { kh < 3 } then { return 3; }
		if { kh > 6 } then { return 6; }
		return kh;
	}

	## Computes the left X coordinate of the 3-octave keyboard grid.
	##
	## @return: Grid origin X coordinate.
	local Function of Int is boardOriginX(){
		local Int is totalW: 7 + keyWidth() * 7;
		local Int is ox: boxX + (boxW - totalW) / 2;
		if { ox < boxX + 2 } then { return boxX + 2; }
		return ox;
	}

	## Computes the top Y coordinate of the 3-octave keyboard grid.
	##
	## @return: Grid origin Y coordinate.
	local Function of Int is boardOriginY(){
		local Int is totalH: keyHeight() * 3 + 2;
		local Int is oy: boxY + 1 + (boxH - 2 - totalH) / 2;
		if { oy < boxY + 2 } then { return boxY + 2; }
		return oy;
	}

	## Paints a single key tile [pk] at `(kx, ky)` with dimensions `(kw, kh)`.
	##
	## @param buf: Target [TheoBuffer].
	## @param pk: [PianoKey] metadata.
	## @param kx: Tile left X coordinate.
	## @param ky: Tile top Y coordinate.
	## @param kw: Tile width.
	## @param kh: Tile height.
	local Function is paintKeyTile(TheoBuffer is buf, PianoKeyDisplay is pk, Int is kx, Int is ky, Int is kw, Int is kh){
		local Boolean is active: pk:active;
		local TheoColor is fg: TheoColor:rgb(r: 22, g: 24, b: 30);
		local TheoColor is bg: TheoColor:rgb(r: 235, g: 237, b: 242);
		if { active } then {
			fg: TheoColor:rgb(r: 15, g: 20, b: 28);
			bg: TheoColor:rgb(r: 95, g: 210, b: 255);
		}
		local TheoColor is borderCol: TheoColor:rgb(r: 120, g: 128, b: 145);
		if { active } then {
			borderCol: TheoColor:rgb(r: 255, g: 255, b: 255);
		}

		buf:fillRect(x: kx, y: ky, w: kw, h: kh, fg: fg, bg: bg);
		if { kw >= 3 && kh >= 3 } then {
			buf:drawBox(x: kx, y: ky, w: kw, h: kh, borderColor: borderCol, bg: bg, rounded: false);
		}
		local Int is noteRow: if({ kh >= 3 }, { ky + 1 }, { ky });
		local Int is keyRow: if({ kh >= 4 }, { ky + kh - 2 }, { noteRow + 1 });
		if { noteRow < ky + kh } then {
			buf:drawText(x: kx + 1, y: noteRow, text: pk:noteName, fg: fg, bg: bg, bold: true);
		}
		if { keyRow < ky + kh && keyRow != noteRow } then {
			buf:drawText(x: kx + 1, y: keyRow, text: pk:keyChar, fg: fg, bg: bg, bold: active);
		}
	}

	## Paints the Play Mode border, title bar, octave labels, and all 21 piano keys.
	##
	## @param buf: Target [TheoBuffer].
	## @param renderer: Active [TheoRenderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW <= 0 || boxH <= 0 } then { return; }
		local Boolean is focused: focusTarget:focused;

		buf:fillRect(x: boxX, y: boxY, w: boxW, h: boxH, fg: activeTheme:foreground, bg: activeTheme:background);
		local TheoColor is panelBorder: activeTheme:borderColor;
		if { focused } then {
			panelBorder: TheoColor:rgb(r: 95, g: 210, b: 255);
		}
		buf:drawBox(x: boxX, y: boxY, w: boxW, h: boxH, borderColor: panelBorder, bg: activeTheme:background, rounded: true);

		local String is modeLabel: if({ focused }, { 'PLAY MODE' }, { 'CONTROLS' });
		local String is title: " TheoSynth [{{modeLabel}}] (Ctrl+P) · {{coord:lastNoteLabel()}} ";
		if { boxW > 4 } then {
			local String is shownTitle: if({ title:runeCount() > boxW - 4 }, { title:sliceRunes(start: 0, end: boxW - 4) }, { title });
			buf:drawText(x: boxX + 2, y: boxY, text: shownTitle, fg: panelBorder, bg: activeTheme:background, bold: focused);
		}

		local Int is kw: keyWidth();
		local Int is kh: keyHeight();
		local Int is ox: boardOriginX();
		local Int is oy: boardOriginY();
		local Int is r: 0;
		each coord:octaveLabels() { (String is rowLabel)
			local Int is ry: oy + r * (kh + 1);
			buf:drawText(x: ox, y: ry + kh / 2, text: rowLabel, fg: activeTheme:foreground, bg: activeTheme:background, bold: true);
			r++;
		}
		each coord:keyDisplays() { (PianoKeyDisplay is pk)
			local Int is ry: oy + pk:row * (kh + 1);
			local Int is kx: ox + 7 + pk:col * kw;
			paintKeyTile(buf: buf, pk: pk, kx: kx, ky: ry, kw: kw - 1, kh: kh);
		}
	}

	## Hit-tests `(x, y)` against the 3x7 piano key grid, returning `-1` on miss.
	##
	## @param x: Terminal column.
	## @param y: Terminal row.
	## @return: Key index `0..20`, or `-1`.
	local Function of Int is keyIndexAt(Int is x, Int is y){
		if { !containsPoint(x: x, y: y) } then { return -1; }
		local Int is kw: keyWidth();
		local Int is kh: keyHeight();
		local Int is ox: boardOriginX() + 7;
		local Int is oy: boardOriginY();
		local Int is r: 0;
		while { r < 3 } {
			local Int is ry: oy + r * (kh + 1);
			if { y >= ry && y < ry + kh } then {
				local Int is relX: x - ox;
				if { relX >= 0 } then {
					local Int is col: relX / kw;
					if { col >= 0 && col < 7 } then {
						return r * 7 + col;
					}
				}
			}
			r++;
		}
		return -1;
	}

	## Handles mouse press, drag-move, and release across piano key tiles.
	##
	## @param event: Incoming [MouseEvent].
	## @return: `true` if handled.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		local Boolean is inside: containsPoint(x: event:x, y: event:y);
		if { event:isLeftPress() && inside } then {
			focusTarget:requestFocus();
		}
		coord:handleBoardMouse(
			isRelease: event:isRelease(),
			isMove: event:isMove(),
			isLeftPress: event:isLeftPress(),
			button: event:button,
			idx: keyIndexAt(x: event:x, y: event:y),
			inside: inside
		);
	}

	## Registers [focusTarget] with Theo's focus traversal list.
	##
	## @param targets: Output focus target list.
	## @param owners: Output owning widget list.
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		targets:add(item: focusTarget);
		owners:add(item: :);
	}

	## Releases focus target listeners owned by this board.
	replace Function is dispose(){
		signalBag:clear();
		focusTarget:dispose();
	}
}
