#! Package base:regex
#! Compiled, reusable regular expression pattern (`ArexPattern`).
##
## Uses a linear-time Pike VM (Thompson NFA with capture groups, lazy/greedy
## priority, word boundaries, flags, and optional Unicode codepoint mode) for all
## standard patterns, and dispatches to a backtracking VM only when opt-in
## lookaround or backreferences are used.

Class is ArexPattern{
	replace [String] is namespace: ['base', 'regex'];

	merge [[String]] is using: [
		['base', 'core', Str],
		['base', 'core', String],
		['base', 'struct', Array],
		['base', 'sys', 'thread', ThreadScope]
	];

	# NFA opcodes:
	#  0 = SPLIT (epsilon to out1, out2; out1 has higher priority)
	#  1 = LITERAL (arg1 = unit/codepoint, arg2 = caseFold, to out1)
	#  2 = ANY (arg2 = dotAll, to out1)
	#  3 = CLASS (arg1 = classId, arg2 = caseFold, to out1)
	#  4 = ANCHOR_START (arg2 = multiline, to out1)
	#  5 = ANCHOR_END (arg2 = multiline, to out1)
	#  6 = MATCH (accepting)
	#  7 = SAVE (arg1 = capture slot, to out1)
	#  8 = WORD_BOUNDARY (\b, to out1)
	#  9 = NON_WORD_BOUNDARY (\B, to out1)
	# 10 = LOOKAHEAD_POS (arg1 = subStart, to out1)
	# 11 = LOOKAHEAD_NEG (arg1 = subStart, to out1)
	# 12 = LOOKBEHIND_POS (arg1 = subStart, to out1)
	# 13 = LOOKBEHIND_NEG (arg1 = subStart, to out1)
	# 14 = BACKREF (arg1 = groupIndex, arg2 = caseFold, to out1)
	local Array of Int is ops: Array();
	local Array of Int is arg1s: Array();
	local Array of Int is arg2s: Array();
	local Array of Int is out1s: Array();
	local Array of Int is out2s: Array();

	local Array of Int is classNegated: Array();
	local Array of Int is classRangeCid: Array();
	local Array of Int is classRangeLo: Array();
	local Array of Int is classRangeHi: Array();

	local Str is pat: '';
	local String is patStr: '';
	local Int is pLen: 0;
	local Int is pos: 0;
	local Int is startState: 0;
	local Int is numGroups: 0;
	local Array of String is groupNames: Array();

	local Boolean is flagI: false;
	local Boolean is flagM: false;
	local Boolean is flagS: false;
	local Boolean is flagU: false;

	local Boolean is allowLookaround: false;
	local Boolean is allowBackref: false;
	local Boolean is hasLookaround: false;
	local Boolean is hasBackref: false;
	local Str is compileError: '';

	## Initializes a new [ArexPattern] instance.
	replace Function is init(){
		ops: Array();
		arg1s: Array();
		arg2s: Array();
		out1s: Array();
		out2s: Array();
		classNegated: Array();
		classRangeCid: Array();
		classRangeLo: Array();
		classRangeHi: Array();
		pat: '';
		pLen: 0;
		pos: 0;
		startState: 0;
		numGroups: 0;
		groupNames: Array(['']);
		flagI: false;
		flagM: false;
		flagS: false;
		flagU: false;
		allowLookaround: false;
		allowBackref: false;
		hasLookaround: false;
		hasBackref: false;
		compileError: '';
	}

	## Compiles [pattern] into a reusable [ArexPattern].
	held Function of ArexPattern is compile(
		Str is pattern,
		Str is flags: '',
		Boolean is enableLookaround: false,
		Boolean is enableBackreference: false
	){
		local ArexPattern is compiled: ArexPattern:init();
		compiled:configureAndCompile(
			pattern: pattern,
			flags: flags,
			enableLookaround: enableLookaround,
			enableBackreference: enableBackreference
		);
		return compiled;
	}

	## Executes configure and compile with [pattern], [flags], [enableLookaround], [enableBackreference].
	Function is configureAndCompile(
		Str is pattern,
		Str is flags,
		Boolean is enableLookaround,
		Boolean is enableBackreference
	){
		allowLookaround: enableLookaround;
		allowBackref: enableBackreference;
		applyFlagString(flags: flags, enable: true);
		compilePattern(pattern: pattern);
	}

	## Returns the original pattern source string.
	Function of Str is pattern(){
		return pat;
	}

	## True when compilation failed with a syntax or feature-gate error.
	Function of Boolean is hasError(){
		return compileError != '';
	}

	## Returns the compilation error message ('' when valid).
	Function of Str is errorMessage(){
		return compileError;
	}

	## Number of capturing groups in this pattern.
	Function of Int is groupCount(){
		return numGroups;
	}

	local Function is setError(Str is msg){
		if { compileError == '' } then {
			compileError: msg;
		}
	}

	local Function is applyFlagString(Str is flags, Boolean is enable){
		local Int is i: 0;
		local Int is flen: flags:length();
		while { i < flen } {
			local Int is b: flags:byteAt(index: i);
			if { b == 105 } then { flagI: enable; } # 'i'
			if { b == 109 } then { flagM: enable; } # 'm'
			if { b == 115 } then { flagS: enable; } # 's'
			if { b == 117 } then { flagU: enable; } # 'u'
			i: i + 1;
		}
	}

	local Function of Int is addNode(Int is op, Int is arg1, Int is arg2, Int is out1, Int is out2){
		local Int is id: ops:length();
		ops:add(item: op);
		arg1s:add(item: arg1);
		arg2s:add(item: arg2);
		out1s:add(item: out1);
		out2s:add(item: out2);
		return id;
	}

	local Function of Int is foldCodepoint(Int is cp){
		if { cp >= 65 && cp <= 90 } then { return cp + 32; }
		if { !flagU } then { return cp; }
		if({ (cp >= 192 && cp <= 214) || (cp >= 216 && cp <= 222) || (cp >= 913 && cp <= 937 && cp != 930) || (cp >= 1040 && cp <= 1071) ||
			(cp >= 65313 && cp <= 65338) }, {
			return cp + 32;
		});
		if { cp == 930 } then { return 962; }
		if { cp >= 256 && cp <= 310 && (cp & 1) == 0 } then { return cp + 1; }
		if { cp >= 1024 && cp <= 1039 } then { return cp + 80; }
		return cp;
	}

	local Function of Int is newClass(Int is negated){
		local Int is cid: classNegated:length();
		classNegated:add(item: negated);
		return cid;
	}

	local Function is addClassRange(Int is cid, Int is lo, Int is hi){
		classRangeCid:add(item: cid);
		classRangeLo:add(item: lo);
		classRangeHi:add(item: hi);
	}

	local Function is addDigitRanges(Int is cid){
		addClassRange(cid: cid, lo: 48, hi: 57);
	}

	local Function is addWordRanges(Int is cid){
		addClassRange(cid: cid, lo: 48, hi: 57);
		addClassRange(cid: cid, lo: 65, hi: 90);
		addClassRange(cid: cid, lo: 95, hi: 95);
		addClassRange(cid: cid, lo: 97, hi: 122);
		if { flagU } then {
			addClassRange(cid: cid, lo: 192, hi: 687);
			addClassRange(cid: cid, lo: 880, hi: 1153);
		}
	}

	local Function is addSpaceRanges(Int is cid){
		addClassRange(cid: cid, lo: 9, hi: 13);
		addClassRange(cid: cid, lo: 32, hi: 32);
		if { flagU } then {
			addClassRange(cid: cid, lo: 160, hi: 160);
			addClassRange(cid: cid, lo: 8192, hi: 8202);
			addClassRange(cid: cid, lo: 12288, hi: 12288);
		}
	}

	local Function of Boolean is classMatches(Int is cid, Int is cp, Int is caseFold){
		local Int is target: cp;
		if { caseFold == 1 } then {
			target: foldCodepoint(cp: cp);
		}
		local Int is n: classRangeCid:length();
		local Boolean is hit: false;
		local Int is i: 0;
		while { i < n } {
			if { classRangeCid:get(index: i) == cid } then {
				local Int is lo: classRangeLo:get(index: i);
				local Int is hi: classRangeHi:get(index: i);
				if { caseFold == 1 } then {
					lo: foldCodepoint(cp: lo);
					hi: foldCodepoint(cp: hi);
					if { lo > hi } then {
						local Int is tmp: lo;
						lo: hi;
						hi: tmp;
					}
				}
				if { target >= lo && target <= hi } then {
					hit: true;
					i: n;
				} else {
					i: i + 1;
				}
			} else {
				i: i + 1;
			}
		}
		if { classNegated:get(index: cid) == 1 } then {
			return !hit;
		}
		return hit;
	}

	local Function of Int is flagIVal(){
		if { flagI } then { return 1; }
		return 0;
	}

	local Function of Int is flagMVal(){
		if { flagM } then { return 1; }
		return 0;
	}

	local Function of Int is flagSVal(){
		if { flagS } then { return 1; }
		return 0;
	}

	local Function of Int is peekUnit(){
		if { pos >= pLen } then { return -1; }
		if { flagU } then {
			return patStr:codePointAt(byteIndex: pos, default: -1);
		}
		return pat:byteAt(index: pos);
	}

	local Function of Int is readUnit(){
		if { pos >= pLen } then { return -1; }
		if { flagU } then {
			local Int is cp: patStr:codePointAt(byteIndex: pos, default: -1);
			local Int is blen: patStr:codePointByteLen(byteIndex: pos);
			if { blen <= 0 } then { blen: 1; }
			pos: pos + blen;
			return cp;
		}
		local Int is b: pat:byteAt(index: pos);
		pos: pos + 1;
		return b;
	}

	local Function of Array of Int is makeFrag(Int is start, Int is exit){
		local Array of Int is f: Array();
		f:add(item: start);
		f:add(item: exit);
		return f;
	}

	local Function of Array of Int is emptyFrag(){
		local Int is s: addNode(op: 0, arg1: 0, arg2: 0, out1: -1, out2: -1);
		return makeFrag(start: s, exit: s);
	}

	local Function of Array of Int is singleNodeFrag(Int is op, Int is arg1, Int is arg2){
		local Int is exit: addNode(op: 0, arg1: 0, arg2: 0, out1: -1, out2: -1);
		local Int is start: addNode(op: op, arg1: arg1, arg2: arg2, out1: exit, out2: -1);
		return makeFrag(start: start, exit: exit);
	}

	local Function of Array of Int is concatFrag(Array of Int is a, Array of Int is b){
		out1s:set(index: a:get(index: 1), item: b:get(index: 0));
		return makeFrag(start: a:get(index: 0), exit: b:get(index: 1));
	}

	local Function of Array of Int is altFrag(Array of Int is a, Array of Int is b){
		local Int is start: addNode(op: 0, arg1: 0, arg2: 0, out1: a:get(index: 0), out2: b:get(index: 0));
		local Int is exit: addNode(op: 0, arg1: 0, arg2: 0, out1: -1, out2: -1);
		out1s:set(index: a:get(index: 1), item: exit);
		out1s:set(index: b:get(index: 1), item: exit);
		return makeFrag(start: start, exit: exit);
	}

	local Function of Array of Int is starFrag(Array of Int is a, Boolean is lazy){
		local Int is exit: addNode(op: 0, arg1: 0, arg2: 0, out1: -1, out2: -1);
		local Int is start: 0;
		if { lazy } then {
			start: addNode(op: 0, arg1: 0, arg2: 0, out1: exit, out2: a:get(index: 0));
		} else {
			start: addNode(op: 0, arg1: 0, arg2: 0, out1: a:get(index: 0), out2: exit);
		}
		out1s:set(index: a:get(index: 1), item: start);
		return makeFrag(start: start, exit: exit);
	}

	local Function of Array of Int is plusFrag(Array of Int is a, Boolean is lazy){
		local Int is exit: addNode(op: 0, arg1: 0, arg2: 0, out1: -1, out2: -1);
		local Int is loop: 0;
		if { lazy } then {
			loop: addNode(op: 0, arg1: 0, arg2: 0, out1: exit, out2: a:get(index: 0));
		} else {
			loop: addNode(op: 0, arg1: 0, arg2: 0, out1: a:get(index: 0), out2: exit);
		}
		out1s:set(index: a:get(index: 1), item: loop);
		return makeFrag(start: a:get(index: 0), exit: exit);
	}

	local Function of Array of Int is optFrag(Array of Int is a, Boolean is lazy){
		local Int is exit: addNode(op: 0, arg1: 0, arg2: 0, out1: -1, out2: -1);
		local Int is start: 0;
		if { lazy } then {
			start: addNode(op: 0, arg1: 0, arg2: 0, out1: exit, out2: a:get(index: 0));
		} else {
			start: addNode(op: 0, arg1: 0, arg2: 0, out1: a:get(index: 0), out2: exit);
		}
		out1s:set(index: a:get(index: 1), item: exit);
		return makeFrag(start: start, exit: exit);
	}

	local Function of Array of Int is wrapCaptureFrag(Array of Int is inner, Int is groupIdx){
		local Int is saveStart: addNode(op: 7, arg1: groupIdx * 2, arg2: 0, out1: inner:get(index: 0), out2: -1);
		local Int is exit: addNode(op: 0, arg1: 0, arg2: 0, out1: -1, out2: -1);
		local Int is saveEnd: addNode(op: 7, arg1: groupIdx * 2 + 1, arg2: 0, out1: exit, out2: -1);
		out1s:set(index: inner:get(index: 1), item: saveEnd);
		return makeFrag(start: saveStart, exit: exit);
	}

	local Function of Int is unescapeChar(Int is b){
		if { b == 110 } then { return 10; } # \n
		if { b == 114 } then { return 13; } # \r
		if { b == 116 } then { return 9; }  # \t
		return b;
	}

	local Function of Array of Int is parseEscapeAtom(){
		if { pos >= pLen } then {
			setError(msg: 'Trailing backslash in regex pattern.');
			return singleNodeFrag(op: 1, arg1: 92, arg2: 0);
		}
		local Int is b: readUnit();
		if { b == 98 } then { # \b
			return singleNodeFrag(op: 8, arg1: 0, arg2: 0);
		}
		if { b == 66 } then { # \B
			return singleNodeFrag(op: 9, arg1: 0, arg2: 0);
		}
		if { b >= 49 && b <= 57 } then { # \1 .. \9
			if { !allowBackref } then {
				setError(msg: 'Backreferences are disabled; call enableBackreference(true) to enable them.');
				return emptyFrag();
			}
			hasBackref: true;
			return singleNodeFrag(op: 14, arg1: b - 48, arg2: flagIVal());
		}
		if { b == 100 || b == 68 } then { # \d, \D
			local Int is neg: 0;
			if { b == 68 } then { neg: 1; }
			local Int is cid: newClass(negated: neg);
			addDigitRanges(cid: cid);
			return singleNodeFrag(op: 3, arg1: cid, arg2: 0);
		}
		if { b == 119 || b == 87 } then { # \w, \W
			local Int is neg: 0;
			if { b == 87 } then { neg: 1; }
			local Int is cid: newClass(negated: neg);
			addWordRanges(cid: cid);
			return singleNodeFrag(op: 3, arg1: cid, arg2: 0);
		}
		if { b == 115 || b == 83 } then { # \s, \S
			local Int is neg: 0;
			if { b == 83 } then { neg: 1; }
			local Int is cid: newClass(negated: neg);
			addSpaceRanges(cid: cid);
			return singleNodeFrag(op: 3, arg1: cid, arg2: 0);
		}
		local Int is ch: unescapeChar(b: b);
		local Int is cf: flagIVal();
		if { cf == 1 } then { ch: foldCodepoint(cp: ch); }
		return singleNodeFrag(op: 1, arg1: ch, arg2: cf);
	}

	local Function of Int is readClassChar(){
		local Int is b: readUnit();
		if { b == 92 } then {
			if { pos >= pLen } then {
				setError(msg: 'Trailing backslash inside character class.');
				return 92;
			}
			local Int is esc: readUnit();
			return unescapeChar(b: esc);
		}
		return b;
	}

	local Function of Array of Int is parseClassAtom(){
		local Int is negated: 0;
		if { peekUnit() == 94 } then { # '^'
			negated: 1;
			readUnit();
		}
		local Int is cid: newClass(negated: negated);
		local Boolean is first: true;
		while { pos < pLen } {
			local Int is b: peekUnit();
			if { b == 93 && !first } then { # ']'
				readUnit();
				return singleNodeFrag(op: 3, arg1: cid, arg2: flagIVal());
			}
			first: false;
			if { b == 92 && pos + 1 < pLen } then {
				local Int is nextB: pat:byteAt(index: pos + 1);
				if { nextB == 100 } then { # \d
					pos: pos + 2;
					addDigitRanges(cid: cid);
				} else {
					if { nextB == 119 } then { # \w
						pos: pos + 2;
						addWordRanges(cid: cid);
					} else {
						if { nextB == 115 } then { # \s
							pos: pos + 2;
							addSpaceRanges(cid: cid);
						} else {
							local Int is ch: readClassChar();
							if { peekUnit() == 45 && pos + 1 < pLen && pat:byteAt(index: pos + 1) != 93 } then {
								readUnit();
								local Int is hi: readClassChar();
								addClassRange(cid: cid, lo: ch, hi: hi);
							} else {
								addClassRange(cid: cid, lo: ch, hi: ch);
							}
						}
					}
				}
			} else {
				local Int is ch: readClassChar();
				if { peekUnit() == 45 && pos + 1 < pLen && pat:byteAt(index: pos + 1) != 93 } then {
					readUnit();
					local Int is hi: readClassChar();
					addClassRange(cid: cid, lo: ch, hi: hi);
				} else {
					addClassRange(cid: cid, lo: ch, hi: ch);
				}
			}
		}
		setError(msg: 'Unclosed character class \'[\' in regex pattern.');
		return singleNodeFrag(op: 3, arg1: cid, arg2: flagIVal());
	}

	local Function of Array of Int is parseGroupAtom(){
		if { peekUnit() == 63 } then { # '(?'
			readUnit();
			local Int is next: peekUnit();
			if { next == 58 } then { # '(?:' non-capturing
				readUnit();
				local Array of Int is inner: parseAlt();
				if { peekUnit() == 41 } then { readUnit(); } else { setError(msg: 'Unclosed group \'(\' in regex pattern.'); }
				return inner;
			}
			if { next == 61 || next == 33 } then { # '(?=' or '(?!'
				readUnit();
				if { !allowLookaround } then {
					setError(msg: 'Lookaround is disabled; call enableLookaround(true) to enable it.');
					parseAlt();
					if { peekUnit() == 41 } then { readUnit(); }
					return emptyFrag();
				}
				hasLookaround: true;
				local Int is laOp: 10;
				if { next == 33 } then { laOp: 11; }
				local Array of Int is sub: parseAlt();
				if { peekUnit() == 41 } then { readUnit(); } else { setError(msg: 'Unclosed lookahead group in regex pattern.'); }
				local Int is subMatch: addNode(op: 6, arg1: 0, arg2: 0, out1: -1, out2: -1);
				out1s:set(index: sub:get(index: 1), item: subMatch);
				return singleNodeFrag(op: laOp, arg1: sub:get(index: 0), arg2: 0);
			}
			if { next == 60 } then { # '(?<' -> lookbehind '(?<=' / '(?<!' OR named capture '(?<name>...)'
				readUnit();
				local Int is lbCh: peekUnit();
				if { lbCh == 61 || lbCh == 33 } then {
					readUnit();
					if { !allowLookaround } then {
						setError(msg: 'Lookaround is disabled; call enableLookaround(true) to enable it.');
						parseAlt();
						if { peekUnit() == 41 } then { readUnit(); }
						return emptyFrag();
					}
					hasLookaround: true;
					local Int is lbOp: 12;
					if { lbCh == 33 } then { lbOp: 13; }
					local Array of Int is sub: parseAlt();
					if { peekUnit() == 41 } then { readUnit(); } else { setError(msg: 'Unclosed lookbehind group in regex pattern.'); }
					local Int is subMatch: addNode(op: 6, arg1: 0, arg2: 0, out1: -1, out2: -1);
					out1s:set(index: sub:get(index: 1), item: subMatch);
					return singleNodeFrag(op: lbOp, arg1: sub:get(index: 0), arg2: 0);
				}
				# Named capturing group (?<name>...)
				local Array of String is gParts: Array();
				while { pos < pLen && peekUnit() != 62 } {
					local Int is ch: readUnit();
					gParts:add(item: String:fromCodePoint(code: ch));
				}
				local String is gName: gParts:join(separator: '');
				if { peekUnit() == 62 } then { readUnit(); } else { setError(msg: 'Unclosed named group \'(?<...>\' in regex pattern.'); }
				numGroups: numGroups + 1;
				local Int is gIdx: numGroups;
				groupNames:add(item: gName);
				local Array of Int is inner: parseAlt();
				if { peekUnit() == 41 } then { readUnit(); } else { setError(msg: 'Unclosed group \'(\' in regex pattern.'); }
				return wrapCaptureFrag(inner: inner, groupIdx: gIdx);
			}
			# Inline flags (?i), (?ims), (?i:...)
			local Boolean is savedI: flagI;
			local Boolean is savedM: flagM;
			local Boolean is savedS: flagS;
			local Boolean is savedU: flagU;
			local Boolean is negMode: false;
			local Boolean is flagLoop: true;
			while { flagLoop && pos < pLen } {
				local Int is fc: peekUnit();
				if { fc == 45 } then { # '-'
					negMode: true;
					readUnit();
				} else {
					if { fc == 105 } then { flagI: !negMode; readUnit(); } else {
						if { fc == 109 } then { flagM: !negMode; readUnit(); } else {
							if { fc == 115 } then { flagS: !negMode; readUnit(); } else {
								if { fc == 117 } then { flagU: !negMode; readUnit(); } else {
									flagLoop: false;
								}
							}
						}
					}
				}
			}
			if { peekUnit() == 58 } then { # '(?ims:...)' scoped flags
				readUnit();
				local Array of Int is inner: parseAlt();
				if { peekUnit() == 41 } then { readUnit(); } else { setError(msg: 'Unclosed group \'(\' in regex pattern.'); }
				flagI: savedI;
				flagM: savedM;
				flagS: savedS;
				flagU: savedU;
				return inner;
			}
			if { peekUnit() == 41 } then {
				readUnit();
				return emptyFrag();
			}
			setError(msg: 'Invalid inline group syntax \'(?...)\' in regex pattern.');
			return emptyFrag();
		}
		numGroups: numGroups + 1;
		local Int is gIdx: numGroups;
		groupNames:add(item: '');
		local Array of Int is inner: parseAlt();
		if { peekUnit() == 41 } then {
			readUnit();
		} else {
			setError(msg: 'Unclosed group \'(\' in regex pattern.');
		}
		return wrapCaptureFrag(inner: inner, groupIdx: gIdx);
	}

	local Function of Array of Int is parseAtom(){
		local Int is b: readUnit();
		if { b == 40 } then { # '('
			return parseGroupAtom();
		}
		if { b == 91 } then { # '['
			return parseClassAtom();
		}
		if { b == 92 } then { # '\'
			return parseEscapeAtom();
		}
		if { b == 46 } then { # '.'
			return singleNodeFrag(op: 2, arg1: 0, arg2: flagSVal());
		}
		if { b == 94 } then { # '^'
			return singleNodeFrag(op: 4, arg1: 0, arg2: flagMVal());
		}
		if { b == 36 } then { # '$'
			return singleNodeFrag(op: 5, arg1: 0, arg2: flagMVal());
		}
		local Int is cf: flagIVal();
		if { cf == 1 } then { b: foldCodepoint(cp: b); }
		return singleNodeFrag(op: 1, arg1: b, arg2: cf);
	}

	local Function of Array of Int is parseRepetitionSpan(Array of Int is baseFrag, Int is atomStart, Int is savedGroups){
		local Int is savePos: pos;
		pos: pos + 1; # skip '{'
		local Int is minVal: 0;
		local Boolean is hasMin: false;
		while { pos < pLen && pat:byteAt(index: pos) >= 48 && pat:byteAt(index: pos) <= 57 } {
			hasMin: true;
			minVal: minVal * 10 + (pat:byteAt(index: pos) - 48);
			pos: pos + 1;
		}
		if { !hasMin || pos >= pLen } then {
			pos: savePos;
			return baseFrag;
		}
		local Int is maxVal: minVal;
		local Boolean is unbounded: false;
		local Int is sep: pat:byteAt(index: pos);
		if { sep == 44 } then { # ','
			pos: pos + 1;
			if { pos < pLen && pat:byteAt(index: pos) == 125 } then { # '}'
				unbounded: true;
			} else {
				maxVal: 0;
				local Boolean is hasMax: false;
				while { pos < pLen && pat:byteAt(index: pos) >= 48 && pat:byteAt(index: pos) <= 57 } {
					hasMax: true;
					maxVal: maxVal * 10 + (pat:byteAt(index: pos) - 48);
					pos: pos + 1;
				}
				if { !hasMax } then {
					pos: savePos;
					return baseFrag;
				}
			}
		}
		if { pos >= pLen || pat:byteAt(index: pos) != 125 } then { # '}'
			pos: savePos;
			return baseFrag;
		}
		pos: pos + 1; # skip '}'
		if { !unbounded && maxVal < minVal } then {
			setError(msg: 'Invalid repetition range {min,max}: max < min.');
			return baseFrag;
		}
		local Boolean is lazy: false;
		if { pos < pLen && pat:byteAt(index: pos) == 63 } then {
			lazy: true;
			pos: pos + 1;
		}
		local Int is afterBracePos: pos;

		local Array of Int is res: baseFrag;
		if { minVal == 0 } then {
			res: emptyFrag();
		}
		local Int is count: 1;
		while { count < minVal } {
			pos: atomStart;
			numGroups: savedGroups;
			local Array of Int is copy: parseAtom();
			res: concatFrag(a: res, b: copy);
			count: count + 1;
		}
		if { unbounded } then {
			pos: atomStart;
			numGroups: savedGroups;
			local Array of Int is tail: starFrag(a: parseAtom(), lazy: lazy);
			res: concatFrag(a: res, b: tail);
		} else {
			local Int is optCount: minVal;
			if { minVal == 0 } then { optCount: 0; }
			while { optCount < maxVal } {
				pos: atomStart;
				numGroups: savedGroups;
				local Array of Int is optCopy: optFrag(a: parseAtom(), lazy: lazy);
				res: concatFrag(a: res, b: optCopy);
				optCount: optCount + 1;
			}
		}
		pos: afterBracePos;
		return res;
	}

	local Function of Array of Int is parseQuantified(){
		local Int is atomStart: pos;
		local Int is savedGroups: numGroups;
		local Array of Int is frag: parseAtom();
		local Boolean is more: true;
		while { more && pos < pLen } {
			local Int is q: pat:byteAt(index: pos);
			if { q == 42 } then { # '*'
				pos: pos + 1;
				local Boolean is lazy: false;
				if { pos < pLen && pat:byteAt(index: pos) == 63 } then { lazy: true; pos: pos + 1; }
				frag: starFrag(a: frag, lazy: lazy);
			} else {
				if { q == 43 } then { # '+'
					pos: pos + 1;
					local Boolean is lazy: false;
					if { pos < pLen && pat:byteAt(index: pos) == 63 } then { lazy: true; pos: pos + 1; }
					frag: plusFrag(a: frag, lazy: lazy);
				} else {
					if { q == 63 } then { # '?'
						pos: pos + 1;
						local Boolean is lazy: false;
						if { pos < pLen && pat:byteAt(index: pos) == 63 } then { lazy: true; pos: pos + 1; }
						frag: optFrag(a: frag, lazy: lazy);
					} else {
						if { q == 123 } then { # '{'
							local Int is before: pos;
							frag: parseRepetitionSpan(baseFrag: frag, atomStart: atomStart, savedGroups: savedGroups);
							if { pos == before } then {
								more: false;
							}
						} else {
							more: false;
						}
					}
				}
			}
		}
		return frag;
	}

	local Function of Array of Int is parseSeq(){
		local Array of Int is frag: emptyFrag();
		local Boolean is hasOne: false;
		local Boolean is more: true;
		while { more && pos < pLen } {
			local Int is b: pat:byteAt(index: pos);
			if { b == 41 || b == 124 } then { # ')' or '|'
				more: false;
			} else {
				if { b == 42 || b == 43 || b == 63 } then {
					setError(msg: 'Nothing to repeat before quantifier in regex pattern.');
					pos: pos + 1;
				} else {
					local Array of Int is nextFrag: parseQuantified();
					if { !hasOne } then {
						frag: nextFrag;
						hasOne: true;
					} else {
						frag: concatFrag(a: frag, b: nextFrag);
					}
				}
			}
		}
		return frag;
	}

	local Function of Array of Int is parseAlt(){
		local Array of Int is left: parseSeq();
		while { pos < pLen && pat:byteAt(index: pos) == 124 } { # '|'
			pos: pos + 1;
			local Array of Int is right: parseSeq();
			left: altFrag(a: left, b: right);
		}
		return left;
	}

	local Function is compilePattern(Str is pattern){
		pat: pattern;
		patStr: pattern:copy();
		pLen: pattern:length();
		pos: 0;
		local Array of Int is root: parseAlt();
		if { pos < pLen } then {
			setError(msg: 'Unmatched \')\' in regex pattern.');
		}
		local Array of Int is wrapped: wrapCaptureFrag(inner: root, groupIdx: 0);
		local Int is matchNode: addNode(op: 6, arg1: 0, arg2: 0, out1: -1, out2: -1);
		out1s:set(index: wrapped:get(index: 1), item: matchNode);
		startState: wrapped:get(index: 0);
	}

	# --- Input unit helpers (bytes vs Unicode codepoints when flagU is true) ---

	local Function is prepareUnits(Str is input, Array of Int is units, Array of Int is byteOffsets){
		local Int is blen: input:length();
		if { !flagU } then {
			local Int is i: 0;
			while { i < blen } {
				units:add(item: input:byteAt(index: i));
				byteOffsets:add(item: i);
				i: i + 1;
			}
			byteOffsets:add(item: blen);
			return;
		}
		local String is inStr: input:copy();
		local Int is i: 0;
		while { i < blen } {
			local Int is cp: inStr:codePointAt(byteIndex: i, default: 65533);
			local Int is clen: inStr:codePointByteLen(byteIndex: i);
			if { clen <= 0 } then { clen: 1; }
			units:add(item: cp);
			byteOffsets:add(item: i);
			i: i + clen;
		}
		byteOffsets:add(item: blen);
	}

	local Function of Boolean is isWordUnit(Int is cp){
		if { (cp >= 48 && cp <= 57) || (cp >= 65 && cp <= 90) || cp == 95 || (cp >= 97 && cp <= 122) } then {
			return true;
		}
		if { flagU && ((cp >= 192 && cp <= 687) || (cp >= 880 && cp <= 1153)) } then {
			return true;
		}
		return false;
	}

	local Function of Boolean is checkWordBoundary(Array of Int is units, Int is pos, Int is uLen, Boolean is wantBoundary){
		local Boolean is prevW: pos > 0 && isWordUnit(cp: units:get(index: pos - 1));
		local Boolean is currW: pos < uLen && isWordUnit(cp: units:get(index: pos));
		local Boolean is isBound: prevW != currW;
		if { wantBoundary } then { return isBound; }
		return !isBound;
	}

	local Function of Boolean is checkAnchorStart(Array of Int is units, Int is pos, Int is multiline){
		if { pos == 0 } then { return true; }
		if { multiline == 1 && units:get(index: pos - 1) == 10 } then { return true; }
		return false;
	}

	local Function of Boolean is checkAnchorEnd(Array of Int is units, Int is pos, Int is uLen, Int is multiline){
		if { pos == uLen } then { return true; }
		if { multiline == 1 && units:get(index: pos) == 10 } then { return true; }
		return false;
	}

	local Function of Boolean is unitMatchesNode(Int is s, Int is u){
		local Int is op: ops:get(index: s);
		if { op == 1 } then {
			local Int is target: u;
			if { arg2s:get(index: s) == 1 } then {
				target: foldCodepoint(cp: u);
			}
			return target == arg1s:get(index: s);
		}
		if { op == 2 } then {
			if { arg2s:get(index: s) == 1 } then { return true; }
			return u != 10;
		}
		if { op == 3 } then {
			return classMatches(cid: arg1s:get(index: s), cp: u, caseFold: arg2s:get(index: s));
		}
		return false;
	}

	# --- Pike VM (linear-time, ordered threads with capture slots & lazy priority) ---

	local Function is pikeAddThread(
		Int is state,
		Int is pos,
		Array of Int is units,
		Int is uLen,
		Array of Int is baseCaps,
		Int is capStride,
		Array of Int is listStates,
		Array of Int is listCaps,
		Array of Int is stamps,
		Int is stamp,
		Array of Int is stackStates,
		Array of Int is stackCaps
	){
		if { state < 0 } then { return; }
		stackStates:clear();
		stackCaps:clear();
		stackStates:add(item: state);
		local Int is ci: 0;
		while { ci < capStride } {
			stackCaps:add(item: baseCaps:get(index: ci));
			ci: ci + 1;
		}

		while { stackStates:length() > 0 } {
			local Int is top: stackStates:length() - 1;
			local Int is s: stackStates:get(index: top);
			stackStates:removeAt(index: top);

			local Array of Int is curC: Array();
			local Int is cBase: stackCaps:length() - capStride;
			ci: 0;
			while { ci < capStride } {
				curC:add(item: stackCaps:get(index: cBase + ci));
				ci: ci + 1;
			}
			ci: 0;
			while { ci < capStride } {
				stackCaps:removeAt(index: stackCaps:length() - 1);
				ci: ci + 1;
			}

			if { s >= 0 && stamps:get(index: s) != stamp } then {
				stamps:set(index: s, item: stamp);
				local Int is op: ops:get(index: s);
				if { op == 0 } then {
					local Int is o2: out2s:get(index: s);
					local Int is o1: out1s:get(index: s);
					if { o2 >= 0 } then {
						stackStates:add(item: o2);
						ci: 0;
						while { ci < capStride } {
							stackCaps:add(item: curC:get(index: ci));
							ci: ci + 1;
						}
					}
					if { o1 >= 0 } then {
						stackStates:add(item: o1);
						ci: 0;
						while { ci < capStride } {
							stackCaps:add(item: curC:get(index: ci));
							ci: ci + 1;
						}
					}
				} else {
					if { op == 7 } then { # SAVE
						local Int is slot: arg1s:get(index: s);
						local Int is o1: out1s:get(index: s);
						if { o1 >= 0 } then {
							curC:set(index: slot, item: pos);
							stackStates:add(item: o1);
							ci: 0;
							while { ci < capStride } {
								stackCaps:add(item: curC:get(index: ci));
								ci: ci + 1;
							}
						}
					} else {
						if { op == 4 || op == 5 || op == 8 || op == 9 } then {
							local Boolean is ok: false;
							if { op == 4 } then { ok: checkAnchorStart(units: units, pos: pos, multiline: arg2s:get(index: s)); }
							if { op == 5 } then { ok: checkAnchorEnd(units: units, pos: pos, uLen: uLen, multiline: arg2s:get(index: s)); }
							if { op == 8 } then { ok: checkWordBoundary(units: units, pos: pos, uLen: uLen, wantBoundary: true); }
							if { op == 9 } then { ok: checkWordBoundary(units: units, pos: pos, uLen: uLen, wantBoundary: false); }
							local Int is o1: out1s:get(index: s);
							if { ok && o1 >= 0 } then {
								stackStates:add(item: o1);
								ci: 0;
								while { ci < capStride } {
									stackCaps:add(item: curC:get(index: ci));
									ci: ci + 1;
								}
							}
						} else {
							listStates:add(item: s);
							ci: 0;
							while { ci < capStride } {
								listCaps:add(item: curC:get(index: ci));
								ci: ci + 1;
							}
						}
					}
				}
			}
		}
	}

	local Function of Int is stepPikeThreads(
		Array of Int is units,
		Int is idx,
		Int is uLen,
		Int is capStride,
		Array of Int is currStates,
		Array of Int is currCaps,
		Array of Int is nextStates,
		Array of Int is nextCaps,
		Array of Int is stamps,
		Int is stamp,
		Array of Int is stackStates,
		Array of Int is stackCaps
	){
		local Int is u: units:get(index: idx);
		local Int is nextStamp: stamp + 1;
		nextStates:clear();
		nextCaps:clear();
		local Int is k: 0;
		while { k < currStates:length() } {
			local Int is s: currStates:get(index: k);
			if { unitMatchesNode(s: s, u: u) } then {
				local Array of Int is tCaps: Array();
				local Int is cBase: k * capStride;
				local Int is ci: 0;
				while { ci < capStride } {
					tCaps:add(item: currCaps:get(index: cBase + ci));
					ci: ci + 1;
				}
				pikeAddThread(
					state: out1s:get(index: s),
					pos: idx + 1,
					units: units,
					uLen: uLen,
					baseCaps: tCaps,
					capStride: capStride,
					listStates: nextStates,
					listCaps: nextCaps,
					stamps: stamps,
					stamp: nextStamp,
					stackStates: stackStates,
					stackCaps: stackCaps
				);
			}
			k: k + 1;
		}
		currStates:clear();
		currCaps:clear();
		k: 0;
		while { k < nextStates:length() } {
			currStates:add(item: nextStates:get(index: k));
			k: k + 1;
		}
		local Int is ci2: 0;
		while { ci2 < nextCaps:length() } {
			currCaps:add(item: nextCaps:get(index: ci2));
			ci2: ci2 + 1;
		}
		return nextStamp;
	}

	local Function is truncateLowerPriorityThreads(Int is limitThreads, Int is capStride, Array of Int is currStates, Array of Int is currCaps){
		while { currStates:length() > limitThreads } {
			currStates:removeAt(index: currStates:length() - 1);
			local Int is ci: 0;
			while { ci < capStride } {
				currCaps:removeAt(index: currCaps:length() - 1);
				ci: ci + 1;
			}
		}
	}

	local Function of Array of Int is pikeMatchUnits(
		Array of Int is units,
		Int is startOffset,
		Boolean is anchorStart,
		Boolean is anchorEnd
	){
		local Int is uLen: units:length();
		local Int is numStates: ops:length();
		local Int is capStride: (numGroups + 1) * 2;

		local Array of Int is emptyCaps: Array();
		local Int is ci: 0;
		while { ci < capStride } {
			emptyCaps:add(item: -1);
			ci: ci + 1;
		}

		local Array of Int is currStates: Array();
		local Array of Int is currCaps: Array();
		local Array of Int is nextStates: Array();
		local Array of Int is nextCaps: Array();
		local Array of Int is stamps: Array();
		local Array of Int is stackStates: Array();
		local Array of Int is stackCaps: Array();

		local Int is i: 0;
		while { i < numStates } {
			stamps:add(item: 0);
			i: i + 1;
		}

		local Int is stamp: 1;
		local Boolean is found: false;
		local Array of Int is bestCaps: Array();
		ci: 0;
		while { ci < capStride } {
			bestCaps:add(item: -1);
			ci: ci + 1;
		}

		local Int is idx: startOffset;
		while { idx <= uLen } {
			if { (!anchorStart && !found) || (anchorStart && idx == 0) } then {
				stamp: stamp + 1;
				# Preserve existing thread deduplication by seeding after existing threads
				# (leftmost threads stay ahead of new threads!).
				local Int is ti: 0;
				while { ti < currStates:length() } {
					stamps:set(index: currStates:get(index: ti), item: stamp);
					ti: ti + 1;
				}
				pikeAddThread(
					state: startState,
					pos: idx,
					units: units,
					uLen: uLen,
					baseCaps: emptyCaps,
					capStride: capStride,
					listStates: currStates,
					listCaps: currCaps,
					stamps: stamps,
					stamp: stamp,
					stackStates: stackStates,
					stackCaps: stackCaps
				);
			}

			# Scan ordered threads: first MATCH wins for its priority, and cuts off lower-priority threads.
			local Int is limitThreads: currStates:length();
			local Int is k: 0;
			while { k < limitThreads } {
				local Int is s: currStates:get(index: k);
				if { ops:get(index: s) == 6 && (!anchorEnd || idx == uLen) } then {
					found: true;
					local Int is cBase: k * capStride;
					ci: 0;
					while { ci < capStride } {
						bestCaps:set(index: ci, item: currCaps:get(index: cBase + ci));
						ci: ci + 1;
					}
					limitThreads: k;
				}
				k: k + 1;
			}

			# Truncate lower-priority threads after a MATCH.
			if { limitThreads < currStates:length() } then {
				truncateLowerPriorityThreads(limitThreads: limitThreads, capStride: capStride, currStates: currStates, currCaps: currCaps);
			}

			if { currStates:length() == 0 && (found || anchorStart) } then {
				idx: uLen + 1;
			} else {
				if { idx < uLen } then {
					stamp: stepPikeThreads(
						units: units, idx: idx, uLen: uLen, capStride: capStride,
						currStates: currStates, currCaps: currCaps,
						nextStates: nextStates, nextCaps: nextCaps,
						stamps: stamps, stamp: stamp,
						stackStates: stackStates, stackCaps: stackCaps
					);
				}
				idx: idx + 1;
			}
		}

		local Array of Int is out: Array();
		if { found } then { out:add(item: 1); } else { out:add(item: 0); }
		ci: 0;
		while { ci < capStride } {
			out:add(item: bestCaps:get(index: ci));
			ci: ci + 1;
		}
		return out;
	}

	# --- Backtracking VM (used only when lookaround or backreferences are present) ---

	local Function of Boolean is btExec(
		Int is s,
		Int is pos,
		Array of Int is units,
		Int is uLen,
		Array of Int is caps,
		Int is exactEndPos
	){
		if { s < 0 } then { return false; }
		local Int is op: ops:get(index: s);
		if { op == 6 } then { # MATCH
			if { exactEndPos >= 0 && pos != exactEndPos } then { return false; }
			return true;
		}
		if { op == 0 } then { # SPLIT
			if { btExec(s: out1s:get(index: s), pos: pos, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos) } then {
				return true;
			}
			return btExec(s: out2s:get(index: s), pos: pos, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos);
		}
		if { op == 7 } then { # SAVE
			local Int is slot: arg1s:get(index: s);
			local Int is oldVal: caps:get(index: slot);
			caps:set(index: slot, item: pos);
			if { btExec(s: out1s:get(index: s), pos: pos, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos) } then {
				return true;
			}
			caps:set(index: slot, item: oldVal);
			return false;
		}
		if { op == 4 } then {
			if { !checkAnchorStart(units: units, pos: pos, multiline: arg2s:get(index: s)) } then { return false; }
			return btExec(s: out1s:get(index: s), pos: pos, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos);
		}
		if { op == 5 } then {
			if { !checkAnchorEnd(units: units, pos: pos, uLen: uLen, multiline: arg2s:get(index: s)) } then { return false; }
			return btExec(s: out1s:get(index: s), pos: pos, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos);
		}
		if { op == 8 || op == 9 } then {
			if { !checkWordBoundary(units: units, pos: pos, uLen: uLen, wantBoundary: op == 8) } then { return false; }
			return btExec(s: out1s:get(index: s), pos: pos, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos);
		}
		if { op == 10 || op == 11 } then { # LOOKAHEAD_POS / LOOKAHEAD_NEG
			local Int is subStart: arg1s:get(index: s);
			local Boolean is ok: btExec(s: subStart, pos: pos, units: units, uLen: uLen, caps: caps, exactEndPos: -1);
			if { op == 11 } then { ok: !ok; }
			if { !ok } then { return false; }
			return btExec(s: out1s:get(index: s), pos: pos, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos);
		}
		if { op == 12 || op == 13 } then { # LOOKBEHIND_POS / LOOKBEHIND_NEG
			local Int is subStart: arg1s:get(index: s);
			local Boolean is matchedLb: false;
			local Int is lbStart: pos;
			while { lbStart >= 0 && !matchedLb } {
				if { btExec(s: subStart, pos: lbStart, units: units, uLen: uLen, caps: caps, exactEndPos: pos) } then {
					matchedLb: true;
				} else {
					lbStart: lbStart - 1;
				}
			}
			local Boolean is ok: matchedLb;
			if { op == 13 } then { ok: !matchedLb; }
			if { !ok } then { return false; }
			return btExec(s: out1s:get(index: s), pos: pos, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos);
		}
		if { op == 14 } then { # BACKREF
			local Int is g: arg1s:get(index: s);
			if { g * 2 + 1 >= caps:length() } then { return false; }
			local Int is gs: caps:get(index: g * 2);
			local Int is ge: caps:get(index: g * 2 + 1);
			if { gs < 0 || ge < gs } then { return false; }
			local Int is glen: ge - gs;
			if { pos + glen > uLen } then { return false; }
			local Int is cf: arg2s:get(index: s);
			local Int is j: 0;
			while { j < glen } {
				local Int is u1: units:get(index: gs + j);
				local Int is u2: units:get(index: pos + j);
				if { cf == 1 } then {
					u1: foldCodepoint(cp: u1);
					u2: foldCodepoint(cp: u2);
				}
				if { u1 != u2 } then { return false; }
				j: j + 1;
			}
			return btExec(s: out1s:get(index: s), pos: pos + glen, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos);
		}
		if { pos >= uLen } then { return false; }
		if { !unitMatchesNode(s: s, u: units:get(index: pos)) } then { return false; }
		return btExec(s: out1s:get(index: s), pos: pos + 1, units: units, uLen: uLen, caps: caps, exactEndPos: exactEndPos);
	}

	local Function of Array of Int is btMatchUnits(
		Array of Int is units,
		Int is startOffset,
		Boolean is anchorStart,
		Boolean is anchorEnd
	){
		local Int is uLen: units:length();
		local Int is capStride: (numGroups + 1) * 2;
		local Array of Int is caps: Array();
		local Int is ci: 0;
		while { ci < capStride } {
			caps:add(item: -1);
			ci: ci + 1;
		}
		local Int is exactEnd: -1;
		if { anchorEnd } then { exactEnd: uLen; }
		local Int is maxStart: uLen;
		if { anchorStart } then { maxStart: 0; }
		local Int is sPos: startOffset;
		while { sPos <= maxStart } {
			ci: 0;
			while { ci < capStride } {
				caps:set(index: ci, item: -1);
				ci: ci + 1;
			}
			if { btExec(s: startState, pos: sPos, units: units, uLen: uLen, caps: caps, exactEndPos: exactEnd) } then {
				local Array of Int is out: Array([1]);
				ci: 0;
				while { ci < capStride } {
					out:add(item: caps:get(index: ci));
					ci: ci + 1;
				}
				return out;
			}
			sPos: sPos + 1;
		}
		local Array of Int is miss: Array([0]);
		ci: 0;
		while { ci < capStride } {
			miss:add(item: -1);
			ci: ci + 1;
		}
		return miss;
	}

	local Function of Array of Int is runUnitMatch(
		Array of Int is units,
		Int is startOffset,
		Boolean is anchorStart,
		Boolean is anchorEnd
	){
		if { hasLookaround || hasBackref } then {
			return btMatchUnits(units: units, startOffset: startOffset, anchorStart: anchorStart, anchorEnd: anchorEnd);
		}
		return pikeMatchUnits(units: units, startOffset: startOffset, anchorStart: anchorStart, anchorEnd: anchorEnd);
	}

	local Function of String is expandReplacement(Str is template, Str is input, Array of Int is matchRes, Array of Int is byteOffsets){
		local Int is tlen: template:length();
		local String is out: '';
		local Int is i: 0;
		while { i < tlen } {
			local Int is b: template:byteAt(index: i);
			if { b == 36 && i + 1 < tlen } then { # '$'
				local Int is nb: template:byteAt(index: i + 1);
				if { nb == 36 } then { # '$$'
					out: out . '$';
					i: i + 2;
				} else {
					if { nb >= 48 && nb <= 57 } then { # '$0'..'$9'
						local Int is g: nb - 48;
						if { g <= numGroups } then {
							local Int is us: matchRes:get(index: 1 + g * 2);
							local Int is ue: matchRes:get(index: 1 + g * 2 + 1);
							if { us >= 0 && ue >= us } then {
								local Int is bs: byteOffsets:get(index: us);
								local Int is be: byteOffsets:get(index: ue);
								out: out . input:substring(start: bs, end: be);
							}
						}
						i: i + 2;
					} else {
						out: out . template:substring(start: i, end: i + 1);
						i: i + 1;
					}
				}
			} else {
				out: out . template:substring(start: i, end: i + 1);
				i: i + 1;
			}
		}
		return out;
	}

	# --- Synchronous execution entry points ---

	Function is rContainsSync(Str is input, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Array of Int is matchRes: runUnitMatch(units: units, startOffset: 0, anchorStart: false, anchorEnd: false);
		local Boolean is matched: matchRes:get(index: 0) == 1;
		result(matched);
	}

	## Executes r equals sync with [input], [result].
	Function is rEqualsSync(Str is input, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Array of Int is matchRes: runUnitMatch(units: units, startOffset: 0, anchorStart: true, anchorEnd: true);
		local Boolean is matched: matchRes:get(index: 0) == 1;
		result(matched);
	}

	## Executes r starts with sync with [input], [result].
	Function is rStartsWithSync(Str is input, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Array of Int is matchRes: runUnitMatch(units: units, startOffset: 0, anchorStart: true, anchorEnd: false);
		local Boolean is matched: matchRes:get(index: 0) == 1;
		result(matched);
	}

	## Executes r ends with sync with [input], [result].
	Function is rEndsWithSync(Str is input, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Array of Int is matchRes: runUnitMatch(units: units, startOffset: 0, anchorStart: false, anchorEnd: true);
		local Boolean is matched: matchRes:get(index: 0) == 1;
		result(matched);
	}

	## Executes r find sync with [input], [result].
	Function is rFindSync(Str is input, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Array of Int is matchRes: runUnitMatch(units: units, startOffset: 0, anchorStart: false, anchorEnd: false);
		local Boolean is found: matchRes:get(index: 0) == 1;
		local Int is start: -1;
		local Int is end: -1;
		local Str is matchedText: '';
		if { found } then {
			start: byteOffsets:get(index: matchRes:get(index: 1));
			end: byteOffsets:get(index: matchRes:get(index: 2));
			matchedText: input:substring(start: start, end: end);
		}
		result(found, matchedText, start, end);
	}

	## Executes r captures sync with [input], [result].
	Function is rCapturesSync(Str is input, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Array of Int is matchRes: runUnitMatch(units: units, startOffset: 0, anchorStart: false, anchorEnd: false);
		local Boolean is found: matchRes:get(index: 0) == 1;
		local Array of Str is groups: Array();
		if { found } then {
			local Int is g: 0;
			while { g <= numGroups } {
				local Int is us: matchRes:get(index: 1 + g * 2);
				local Int is ue: matchRes:get(index: 1 + g * 2 + 1);
				if { us >= 0 && ue >= us } then {
					groups:add(item: input:substring(start: byteOffsets:get(index: us), end: byteOffsets:get(index: ue)));
				} else {
					groups:add(item: '');
				}
				g: g + 1;
			}
		}
		result(found, groups);
	}

	## Executes r count sync with [input], [result].
	Function is rCountSync(Str is input, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Int is uLen: units:length();
		local Int is cursor: 0;
		local Int is total: 0;
		local Boolean is running: true;
		while { running && cursor <= uLen } {
			local Array of Int is m: runUnitMatch(units: units, startOffset: cursor, anchorStart: false, anchorEnd: false);
			if { m:get(index: 0) == 1 } then {
				total: total + 1;
				local Int is s: m:get(index: 1);
				local Int is e: m:get(index: 2);
				if { e > s } then {
					cursor: e;
				} else {
					cursor: e + 1;
					if { e >= uLen } then { running: false; }
				}
			} else {
				running: false;
			}
		}
		result(total);
	}

	## Executes r find all sync with [input], [result].
	Function is rFindAllSync(Str is input, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Int is uLen: units:length();
		local Array of Str is matches: Array();
		local Int is cursor: 0;
		local Boolean is running: true;
		while { running && cursor <= uLen } {
			local Array of Int is m: runUnitMatch(units: units, startOffset: cursor, anchorStart: false, anchorEnd: false);
			if { m:get(index: 0) == 1 } then {
				local Int is s: m:get(index: 1);
				local Int is e: m:get(index: 2);
				matches:add(item: input:substring(start: byteOffsets:get(index: s), end: byteOffsets:get(index: e)));
				if { e > s } then {
					cursor: e;
				} else {
					cursor: e + 1;
					if { e >= uLen } then { running: false; }
				}
			} else {
				running: false;
			}
		}
		result(matches);
	}

	## Executes r split sync with [input], [result], [limit].
	Function is rSplitSync(Str is input, Function is result, Int is limit: -1){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Int is uLen: units:length();
		local Int is inLen: input:length();
		local Array of Str is parts: Array();
		if { limit == 1 } then {
			parts:add(item: input);
			result(parts);
			return;
		}
		local Int is cursor: 0;
		local Boolean is running: true;
		while { running && cursor <= uLen } {
			if { limit > 0 && parts:length() + 1 >= limit } then {
				parts:add(item: input:substring(start: byteOffsets:get(index: cursor), end: inLen));
				cursor: uLen + 1;
				running: false;
			} else {
				local Array of Int is m: runUnitMatch(units: units, startOffset: cursor, anchorStart: false, anchorEnd: false);
				if { m:get(index: 0) == 1 } then {
					local Int is s: m:get(index: 1);
					local Int is e: m:get(index: 2);
					parts:add(item: input:substring(start: byteOffsets:get(index: cursor), end: byteOffsets:get(index: s)));
					if { e > s } then {
						cursor: e;
					} else {
						cursor: e + 1;
						if { e >= uLen } then { running: false; }
					}
				} else {
					parts:add(item: input:substring(start: byteOffsets:get(index: cursor), end: inLen));
					cursor: uLen + 1;
					running: false;
				}
			}
		}
		if { cursor == uLen } then {
			parts:add(item: '');
		}
		result(parts);
	}

	## Executes r replace str sync with [input], [replacement], [all], [result].
	Function is rReplaceStrSync(Str is input, Str is replacement, Boolean is all, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Int is uLen: units:length();
		local Int is inLen: input:length();
		local Array of String is chunks: Array();
		local Int is cursor: 0;
		local Boolean is running: true;
		while { running && cursor <= uLen } {
			local Array of Int is m: runUnitMatch(units: units, startOffset: cursor, anchorStart: false, anchorEnd: false);
			if { m:get(index: 0) == 1 } then {
				local Int is s: m:get(index: 1);
				local Int is e: m:get(index: 2);
				chunks:add(item: input:substring(start: byteOffsets:get(index: cursor), end: byteOffsets:get(index: s)));
				chunks:add(item: expandReplacement(template: replacement, input: input, matchRes: m, byteOffsets: byteOffsets));
				if { e > s } then {
					cursor: e;
				} else {
					if { e < uLen } then {
						chunks:add(item: input:substring(start: byteOffsets:get(index: e), end: byteOffsets:get(index: e + 1)));
					}
					cursor: e + 1;
					if { e >= uLen } then { running: false; }
				}
				if { !all } then {
					running: false;
				}
			} else {
				running: false;
			}
		}
		if { cursor <= uLen } then {
			chunks:add(item: input:substring(start: byteOffsets:get(index: cursor), end: inLen));
		}
		local Str is out: chunks:join(separator: '');
		result(out);
	}

	## Executes r replace fn sync with [input], [replacer], [all], [result].
	Function is rReplaceFnSync(Str is input, Function is replacer, Boolean is all, Function is result){
		local Array of Int is units: Array();
		local Array of Int is byteOffsets: Array();
		prepareUnits(input: input, units: units, byteOffsets: byteOffsets);
		local Int is uLen: units:length();
		local Int is inLen: input:length();
		local Array of String is chunks: Array();
		local Int is cursor: 0;
		local Boolean is running: true;
		while { running && cursor <= uLen } {
			local Array of Int is m: runUnitMatch(units: units, startOffset: cursor, anchorStart: false, anchorEnd: false);
			if { m:get(index: 0) == 1 } then {
				local Int is s: m:get(index: 1);
				local Int is e: m:get(index: 2);
				local Int is bs: byteOffsets:get(index: s);
				local Int is be: byteOffsets:get(index: e);
				chunks:add(item: input:substring(start: byteOffsets:get(index: cursor), end: bs));
				local Str is matchedStr: input:substring(start: bs, end: be);
				local Str is rep: replacer(matchedStr, bs, be);
				chunks:add(item: rep as String);
				if { e > s } then {
					cursor: e;
				} else {
					if { e < uLen } then {
						chunks:add(item: input:substring(start: byteOffsets:get(index: e), end: byteOffsets:get(index: e + 1)));
					}
					cursor: e + 1;
					if { e >= uLen } then { running: false; }
				}
				if { !all } then {
					running: false;
				}
			} else {
				running: false;
			}
		}
		if { cursor <= uLen } then {
			chunks:add(item: input:substring(start: byteOffsets:get(index: cursor), end: inLen));
		}
		local Str is out: chunks:join(separator: '');
		result(out);
	}

	# --- Async instance methods on ArexPattern ---

	Function is rContains(Str is input, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rContainsSync(input: input, result: result);
		});
	}

	## Executes r equals with [input], [result].
	Function is rEquals(Str is input, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rEqualsSync(input: input, result: result);
		});
	}

	## Executes r starts with with [input], [result].
	Function is rStartsWith(Str is input, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rStartsWithSync(input: input, result: result);
		});
	}

	## Executes r ends with with [input], [result].
	Function is rEndsWith(Str is input, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rEndsWithSync(input: input, result: result);
		});
	}

	## Executes r find with [input], [result].
	Function is rFind(Str is input, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rFindSync(input: input, result: result);
		});
	}

	## Executes r captures with [input], [result].
	Function is rCaptures(Str is input, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rCapturesSync(input: input, result: result);
		});
	}

	## Executes r count with [input], [result].
	Function is rCount(Str is input, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rCountSync(input: input, result: result);
		});
	}

	## Executes r find all with [input], [result].
	Function is rFindAll(Str is input, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rFindAllSync(input: input, result: result);
		});
	}

	## Executes r split with [input], [result], [limit].
	Function is rSplit(Str is input, Function is result, Int is limit: -1){
		ThreadScope:dispatch(task: local Function(){
			rSplitSync(input: input, result: result, limit: limit);
		});
	}

	## Executes r replace with [input], [replacement], [result].
	Function is rReplace(Str is input, Str is replacement, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rReplaceStrSync(input: input, replacement: replacement, all: false, result: result);
		});
	}

	## Executes r replace with with [input], [replacer], [result].
	Function is rReplaceWith(Str is input, Function of Str is replacer, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rReplaceFnSync(input: input, replacer: replacer, all: false, result: result);
		});
	}

	## Executes r replace all with [input], [replacement], [result].
	Function is rReplaceAll(Str is input, Str is replacement, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rReplaceStrSync(input: input, replacement: replacement, all: true, result: result);
		});
	}

	## Executes r replace all with with [input], [replacer], [result].
	Function is rReplaceAllWith(Str is input, Function of Str is replacer, Function is result){
		ThreadScope:dispatch(task: local Function(){
			rReplaceFnSync(input: input, replacer: replacer, all: true, result: result);
		});
	}
}
