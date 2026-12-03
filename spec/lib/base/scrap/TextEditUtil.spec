#! Package base:scrap
#! Shared word-navigation, clipboard, and selection helpers for `base:suit` text widgets.

Class is TextEditUtil{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', SuitClipboard]
	];

	held TextEditUtil is shared: TextEditUtil();

	String is clipboard: '';
	Function is osWriteClipboard: local Function(String is _text){};
	Function of String is osReadClipboard: local Function of String(){ return ''; };

	## Executes write clipboard with [text].
	Function is writeClipboard(String is text){
		:clipboard: text;
		local Function is wcb: :osWriteClipboard;
		wcb(text);
		local Function is swcb: SuitClipboard:shared:osWrite;
		swcb(text);
	}

	## Computes/returns read clipboard (`String`).
	Function of String is readClipboard(){
		local Function of String is rcb: :osReadClipboard;
		local String is osText: rcb();
		if({ osText != '' }, { return osText; });
		local Function of String is srcb: SuitClipboard:shared:osRead;
		local String is suitText: srcb();
		if({ suitText != '' }, { return suitText; });
		return :clipboard;
	}

	## Returns `true` when is word code ([cp]).
	Function of Boolean is isWordCode(Int is cp){
		return (cp >= 48 && cp <= 57) || (cp >= 65 && cp <= 90) || (cp >= 97 && cp <= 122) || cp == 95;
	}

	## Computes/returns word left pos (`Int`) from [text], [pos].
	Function of Int is wordLeftPos(String is text, Int is pos){
		local Int is p: pos;
		if({ p <= 0 }, { return 0; });
		if({ p > text:length() }, { p: text:length(); });
		while({ p > 0 && !:isWordCode(cp: text:codePointAtRune(runeIndex: p - 1)) }, {
			p: p - 1;
		});
		while({ p > 0 && :isWordCode(cp: text:codePointAtRune(runeIndex: p - 1)) }, {
			p: p - 1;
		});
		return p;
	}

	## Computes/returns word right pos (`Int`) from [text], [pos].
	Function of Int is wordRightPos(String is text, Int is pos){
		local Int is n: text:length();
		local Int is p: pos;
		if({ p < 0 }, { p: 0; });
		if({ p >= n }, { return n; });
		while({ p < n && !:isWordCode(cp: text:codePointAtRune(runeIndex: p)) }, {
			p: p + 1;
		});
		while({ p < n && :isWordCode(cp: text:codePointAtRune(runeIndex: p)) }, {
			p: p + 1;
		});
		return p;
	}

	## Computes/returns word start at (`Int`) from [text], [pos].
	Function of Int is wordStartAt(String is text, Int is pos){
		local Int is n: text:length();
		if({ n == 0 }, { return 0; });
		local Int is p: pos;
		if({ p >= n }, { p: n - 1; });
		if({ p < 0 }, { p: 0; });
		local Int is cp: text:codePointAtRune(runeIndex: p);
		if({ !:isWordCode(cp: cp) && p > 0 && :isWordCode(cp: text:codePointAtRune(runeIndex: p - 1)) }, {
			p: p - 1;
			cp: text:codePointAtRune(runeIndex: p);
		});
		local Int is start: p;
		if({ :isWordCode(cp: cp) }, {
			while({ start > 0 && :isWordCode(cp: text:codePointAtRune(runeIndex: start - 1)) }, {
				start: start - 1;
			});
		});
		return start;
	}

	## Computes/returns word end at (`Int`) from [text], [pos].
	Function of Int is wordEndAt(String is text, Int is pos){
		local Int is n: text:length();
		if({ n == 0 }, { return 0; });
		local Int is p: pos;
		if({ p >= n }, { p: n - 1; });
		if({ p < 0 }, { p: 0; });
		local Int is cp: text:codePointAtRune(runeIndex: p);
		if({ !:isWordCode(cp: cp) && p > 0 && :isWordCode(cp: text:codePointAtRune(runeIndex: p - 1)) }, {
			p: p - 1;
			cp: text:codePointAtRune(runeIndex: p);
		});
		local Int is end: p + 1;
		if({ :isWordCode(cp: cp) }, {
			while({ end < n && :isWordCode(cp: text:codePointAtRune(runeIndex: end)) }, {
				end: end + 1;
			});
		});
		return end;
	}
}
