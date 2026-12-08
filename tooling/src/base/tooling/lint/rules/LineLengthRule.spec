#! Package base:tooling:lint:rules
#! Flags lines exceeding 160 characters (excluding doc comments, `using` imports, and long string/SVG data literals).

Class of LintRule is LineLengthRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', [LintRule, SourceMasker]]
	];

	replace Function of String is id(){
		return 'line-length';
	}

	replace Function of String is description(){
		return 'Flags source lines exceeding 160 characters.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function is checkSource(String is source, [LintIssue] is issues){
		local Array of String is lines: source:lines();
		local SourceMasker is masker: ();
		local Int is li: 0;
		while { li < lines:length() } {
			local String is raw: lines:get(index: li);
			if { raw:length() > 160 } then {
				local String is trimmed: raw:trim();
				local Boolean is skip: trimmed:startsWith(prefix: '##')
					|| trimmed:startsWith(prefix: '#!')
					|| trimmed:startsWith(prefix: '#')
					|| trimmed:startsWith(prefix: "['")
					|| trimmed:contains(needle: '<svg')
					|| trimmed:contains(needle: '<path')
					|| trimmed:contains(needle: 'http://')
					|| trimmed:contains(needle: 'https://')
					|| trimmed:contains(needle: 'file://');
				if { !skip } then {
					local String is masked: masker:maskLine(line: raw);
					# Skip lines whose excess length comes from long string/path/message literals.
					local Int is nonStrChars: masked:replaceAll(search: ' ', replacement: ''):length();
					if { nonStrChars > 120 && nonStrChars * 2 > trimmed:length() } then {
						issues:push(item: LintIssue(
							line: li + 1,
							isWarning: isWarning(),
							message: "Line exceeds 160 characters ({{raw:length()}} chars)."
						));
					}
				}
			}
			li++;
		}
	}
}
