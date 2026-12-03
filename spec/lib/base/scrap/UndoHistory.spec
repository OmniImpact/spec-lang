#! Package base:scrap
#! Bounded diff-based undo/redo history with time-based same-line edit coalescing.

Class is UndoHistory{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'sys', Time],
		['base', 'scrap', TextEditOp]
	];

	Int is maxSteps: 100;
	Int is pauseMs: 750;
	Boolean is useLineCol: false;
	Array of TextEditOp is ops: Array();
	Int is cursor: 0;
	Time is clock: Time();

	## Initializes a new [UndoHistory] instance with [maxSteps], [pauseMs], [useLineCol].
	replace Function is init(Int is maxSteps: 100, Int is pauseMs: 750, Boolean is useLineCol: false){
		:maxSteps: Math:max(a: maxSteps, b: 1);
		:pauseMs: Math:max(a: pauseMs, b: 0);
		:useLineCol: useLineCol;
		:ops: Array();
		:cursor: 0;
	}

	## Sets limit using [maxSteps].
	Function is setLimit(Int is maxSteps){
		:maxSteps: Math:max(a: maxSteps, b: 1);
		while({ :ops:length() > :maxSteps }, {
			:ops:removeAt(index: 0);
			if({ :cursor > 0 }, { :cursor: :cursor - 1; });
		});
	}

	## Sets pause ms using [ms].
	Function is setPauseMs(Int is ms){
		:pauseMs: Math:max(a: ms, b: 0);
	}

	## Executes clear.
	Function is clear(){
		:ops: Array();
		:cursor: 0;
	}

	## Returns `true` when can undo.
	Function of Boolean is canUndo(){
		return :cursor > 0;
	}

	## Returns `true` when can redo.
	Function of Boolean is canRedo(){
		return :cursor < :ops:length();
	}

	## Computes/returns count (`Int`).
	Function of Int is count(){
		return :ops:length();
	}

	local Function of Boolean is hasNewline(String is s){
		return s:indexOf(search: "\n", default: -1) >= 0 || s:indexOf(search: "\r", default: -1) >= 0;
	}

	local Function of Boolean is isWhitespaceOnly(String is s){
		return s == ' ' || s == "\t";
	}

	local Function of Boolean is canCoalesce(TextEditOp is prev, TextEditOp is next){
		if({ next:kind == 0 || prev:kind != next:kind }, { return false; });
		if({ next:line != prev:line }, { return false; });
		if({ (next:timestampMs - prev:timestampMs) > :pauseMs }, { return false; });
		if({ :hasNewline(s: next:insertedText) || :hasNewline(s: next:deletedText) }, { return false; });
		if({ :hasNewline(s: prev:insertedText) || :hasNewline(s: prev:deletedText) }, { return false; });
		if({ next:kind == 1 }, {
			if({ prev:deletedText != '' || next:deletedText != '' }, { return false; });
			if({ :isWhitespaceOnly(s: next:insertedText) || :isWhitespaceOnly(s: prev:insertedText) }, { return false; });
			if({ :useLineCol }, {
				return next:col == (prev:col + prev:insertedText:length());
			});
			return next:offset == (prev:offset + prev:insertedText:length());
		});
		if({ next:kind == 2 }, {
			if({ prev:insertedText != '' || next:insertedText != '' }, { return false; });
			if({ :useLineCol }, {
				return (next:col + next:deletedText:length()) == prev:col;
			});
			return (next:offset + next:deletedText:length()) == prev:offset;
		});
		if({ next:kind == 3 }, {
			if({ prev:insertedText != '' || next:insertedText != '' }, { return false; });
			if({ :useLineCol }, {
				return next:col == prev:col;
			});
			return next:offset == prev:offset;
		});
		return false;
	}

	## Executes record with [op].
	Function is record(TextEditOp is op){
		if({ op:deletedText == '' && op:insertedText == '' }, { return; });
		if({ op:timestampMs <= 0 }, { op:timestampMs: :clock:nowMs(); });
		while({ :ops:length() > :cursor }, {
			:ops:removeAt(index: :ops:length() - 1);
		});
		if({ :cursor > 0 }, {
			local TextEditOp is prev: :ops:get(index: :cursor - 1);
			if({ :canCoalesce(prev: prev, next: op) }, {
				if({ op:kind == 1 }, {
					prev:insertedText: prev:insertedText . op:insertedText;
				});
				if({ op:kind == 2 }, {
					prev:deletedText: op:deletedText . prev:deletedText;
					prev:offset: op:offset;
					prev:col: op:col;
				});
				if({ op:kind == 3 }, {
					prev:deletedText: prev:deletedText . op:deletedText;
				});
				prev:afterCursor: op:afterCursor;
				prev:afterAnchor: op:afterAnchor;
				prev:afterLine: op:afterLine;
				prev:afterCol: op:afterCol;
				prev:afterAnchorLine: op:afterAnchorLine;
				prev:afterAnchorCol: op:afterAnchorCol;
				prev:afterHasSel: op:afterHasSel;
				prev:timestampMs: op:timestampMs;
				return;
			});
		});
		:ops:add(item: op);
		:cursor: :ops:length();
		while({ :ops:length() > :maxSteps }, {
			:ops:removeAt(index: 0);
			if({ :cursor > 0 }, { :cursor: :cursor - 1; });
		});
	}

	## Computes/returns step undo (`TextEditOp`).
	Function of TextEditOp is stepUndo(){
		if({ :cursor <= 0 }, { return TextEditOp(); });
		:cursor: :cursor - 1;
		return :ops:get(index: :cursor);
	}

	## Computes/returns step redo (`TextEditOp`).
	Function of TextEditOp is stepRedo(){
		if({ :cursor >= :ops:length() }, { return TextEditOp(); });
		local TextEditOp is op: :ops:get(index: :cursor);
		:cursor: :cursor + 1;
		return op;
	}
}
