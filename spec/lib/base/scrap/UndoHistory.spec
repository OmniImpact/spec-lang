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

	replace Function is init(
		Int is maxSteps: 100,
		Int is pauseMs: 750,
		Boolean is useLineCol: false
	){
		:maxSteps: Math:max(a: maxSteps, b: 1);
		:pauseMs: Math:max(a: pauseMs, b: 0);
		:useLineCol: useLineCol;
		:ops: Array();
		:cursor: 0;
	}

	Function is setLimit(Int is maxSteps){
		:maxSteps: Math:max(a: maxSteps, b: 1);
		while({ ops:length() > :maxSteps }, {
			ops:removeAt(index: 0);
			if({ cursor > 0 }, { :cursor: cursor - 1; });
		});
	}

	Function is setPauseMs(Int is ms){
		:pauseMs: Math:max(a: ms, b: 0);
	}

	Function is clear(){
		:ops: Array();
		:cursor: 0;
	}

	Function of Boolean is canUndo(){
		return cursor > 0;
	}

	Function of Boolean is canRedo(){
		return cursor < ops:length();
	}

	Function of Int is count(){
		return ops:length();
	}

	Function of Int is undoCount(){
		return cursor;
	}

	Function of Int is redoCount(){
		return ops:length() - cursor;
	}

	Function of Array of TextEditOp is entries(){
		return ops;
	}

	local Function of String is previewSnippet(String is raw){
		local String is s: raw:replaceAll(search: "\r", replacement: ''):replaceAll(search: "\n", replacement: '↵'):trim();
		if({ s:length() > 24 }, {
			return s:substring(start: 0, end: 24) . '…';
		});
		return s;
	}

	local Function of String is fullSummary(String is raw){
		return raw:replaceAll(search: "\r", replacement: ''):trim();
	}

	local Function of String is buildLabel(TextEditOp is op){
		local String is lnPrefix: if({ useLineCol || op:line > 0 }, { 'Ln ' . ((op:line + 1) as String) . ': ' }, { '' });
		if({ op:deletedText != '' && op:insertedText != '' }, {
			local String is sn: :previewSnippet(raw: op:insertedText);
			op:changeType: 'Replace';
			op:changeSummary: :fullSummary(raw: op:insertedText);
			return lnPrefix . 'Replace "' . sn . '"';
		});
		if({ op:insertedText != '' }, {
			if({ op:insertedText == "\n" }, {
				op:changeType: 'New line';
				op:changeSummary: '↵';
				return lnPrefix . 'New line';
			});
			local String is sn: :previewSnippet(raw: op:insertedText);
			op:changeType: 'Insert';
			op:changeSummary: :fullSummary(raw: op:insertedText);
			return lnPrefix . 'Type "' . sn . '"';
		});
		if({ op:deletedText != '' }, {
			if({ op:deletedText == "\n" }, {
				op:changeType: 'Join line';
				op:changeSummary: '↵';
				return lnPrefix . 'Join line';
			});
			local String is sn: :previewSnippet(raw: op:deletedText);
			op:changeType: 'Delete';
			op:changeSummary: :fullSummary(raw: op:deletedText);
			return lnPrefix . 'Delete "' . sn . '"';
		});
		op:changeType: 'Edit';
		op:changeSummary: '';
		return lnPrefix . 'Edit';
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
		if({ (next:timestampMs - prev:timestampMs) > pauseMs }, { return false; });
		if({ :hasNewline(s: next:insertedText) || :hasNewline(s: next:deletedText) }, { return false; });
		if({ :hasNewline(s: prev:insertedText) || :hasNewline(s: prev:deletedText) }, { return false; });
		if({ next:kind == 1 }, {
			if({ prev:deletedText != '' || next:deletedText != '' }, { return false; });
			if({ :isWhitespaceOnly(s: next:insertedText) || :isWhitespaceOnly(s: prev:insertedText) }, { return false; });
			if({ useLineCol }, {
				return next:col == (prev:col + prev:insertedText:length());
			});
			return next:offset == (prev:offset + prev:insertedText:length());
		});
		if({ next:kind == 2 }, {
			if({ prev:insertedText != '' || next:insertedText != '' }, { return false; });
			if({ useLineCol }, {
				return (next:col + next:deletedText:length()) == prev:col;
			});
			return (next:offset + next:deletedText:length()) == prev:offset;
		});
		if({ next:kind == 3 }, {
			if({ prev:insertedText != '' || next:insertedText != '' }, { return false; });
			if({ useLineCol }, {
				return next:col == prev:col;
			});
			return next:offset == prev:offset;
		});
		return false;
	}

	Function is record(TextEditOp is op){
		if({ op:deletedText == '' && op:insertedText == '' }, { return; });
		if({ op:timestampMs <= 0 }, { op:timestampMs: clock:nowMs(); });
		while({ ops:length() > cursor }, {
			ops:removeAt(index: ops:length() - 1);
		});
		if({ cursor > 0 }, {
			local TextEditOp is prev: ops:get(index: cursor - 1);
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
				prev:label: :buildLabel(op: prev);
				return;
			});
		});
		op:label: :buildLabel(op: op);
		ops:add(item: op);
		:cursor: ops:length();
		while({ ops:length() > :maxSteps }, {
			ops:removeAt(index: 0);
			if({ cursor > 0 }, { :cursor: cursor - 1; });
		});
	}

	Function of TextEditOp is stepUndo(){
		if({ cursor <= 0 }, { return TextEditOp(); });
		:cursor: cursor - 1;
		return ops:get(index: cursor);
	}

	Function of TextEditOp is stepRedo(){
		if({ cursor >= ops:length() }, { return TextEditOp(); });
		local TextEditOp is op: ops:get(index: cursor);
		:cursor: cursor + 1;
		return op;
	}

	Function of Array of String is entryLabels(){
		local Array of String is out: Array();
		times(count: ops:length(), worker: local Function(Int is i){
			out:add(item: ops:get(index: i):label);
		});
		return out;
	}
}
