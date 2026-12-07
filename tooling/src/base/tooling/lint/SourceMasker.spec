#! Package base:tooling:lint
#! Stateful source masking for indentation, brace, and whitespace lint rules.

Class is SourceMasker{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	## Quote state carried across lines: '' outside any string, or the
	## active quote — `'` a raw string, `"` a template string, `'''` a raw
	## multi-line heredoc, or ```` ``` ```` a template multi-line heredoc.
	String is quote: '';

	replace Function is init(){
		quote: '';
	}

	## Resets state before masking a new source file.
	Function is reset(){
		quote: '';
	}

	## Returns whether the current position is inside a multi-line string.
	Function of Boolean is isInsideString(){
		return quote != '';
	}

	## Masks strings and comments in a single line with spaces, preserving length.
	##
	## @param line: Raw source line.
	## @return: Masked line with identical length.
	Function of String is maskLine(String is line){
		local String is out: '';
		local Int is i: 0;
		while { i < line:length() } {
			local String is ch: line:charAt(index: i, default: '');
			if { quote != '' } then {
				if { quote == "'''" && matchTripleChar(line: line, index: i, target: '\'') } then {
					quote: '';
					out: out . '   ';
					i: i + 2;
				} else {
					if { quote == '```' && matchTripleChar(line: line, index: i, target: '`') } then {
						quote: '';
						out: out . '   ';
						i: i + 2;
					} else {
						if { quote != "'''" && ch == "\\" } then {
							out: out . '  ';
							i: i + 1;
						} else {
							if { ch == quote } then {
								quote: '';
								out: out . ' ';
							} else {
								out: out . ' ';
							}
						}
					}
				}
			} else {
				match(on: ch, when: [
					['"', '\'']: {
						if { matchTripleChar(line: line, index: i, target: '\'') } then {
							quote: "'''";
							out: out . '   ';
							i: i + 2;
						} else {
							quote: ch;
							out: out . ' ';
						}
					},
					'`': {
						if { matchTripleChar(line: line, index: i, target: '`') } then {
							quote: '```';
							out: out . '   ';
							i: i + 2;
						} else {
							out: out . ch;
						}
					},
					'#': {
						i: line:length();
					},
					else: {
						out: out . ch;
					}
				]);
			}
			i: i + 1;
		}
		return out;
	}

	## True when [index] starts a triple-[target] sequence in [line].
	Function of Boolean is matchTripleChar(String is line, Int is index, String is target){
		return index + 2 < line:length()
			&& line:charAt(index: index, default: '') == target
			&& line:charAt(index: index + 1, default: '') == target
			&& line:charAt(index: index + 2, default: '') == target;
	}

	## True when [index] starts a `'''` sequence in [line].
	Function of Boolean is matchTriple(String is line, Int is index){
		return matchTripleChar(line: line, index: index, target: '\'');
	}
}
