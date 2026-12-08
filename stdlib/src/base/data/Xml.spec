#! Package base:data
#! XML and HTML DOM parser producing [XmlNode] trees.

Class of SpecLintOverrides is Xml{
	replace [String] is namespace: ['base', 'data'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', [XmlError, XmlNode]],
		['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]]
	];

	replace [LintOverride] is lintOverrides: [
		LintOverride(rule: LintRuleId:RAISE_ERROR_FOR_CONTROL_FLOW, targets: [LintTarget:Member(name: 'fail')])
	];

	local Int is pos: 0;
	local Int is len: 0;
	local Boolean is htmlMode: false;

	local Function is fail(String is msg){
		raiseError(error: SpecError(kind: XmlError:SYNTAX_ERROR, description: msg));
	}

	local Function of Boolean is isSpace(String is ch){
		return ch == ' ' || ch == "\t" || ch == "\n" || ch == "\r";
	}

	local Function of Boolean is isNameChar(String is ch){
		if { ch == '' } then { return false; }
		return !isSpace(ch: ch) && ch != '>' && ch != '<' && ch != '/' && ch != '=' && ch != '"' && ch != '\'';
	}

	local Function of Boolean is isVoidHtmlTag(String is tag){
		local String is lt: tag:toLower();
		return lt == 'meta' || lt == 'link' || lt == 'br' || lt == 'hr'
			|| lt == 'img' || lt == 'input' || lt == 'source' || lt == 'area'
			|| lt == 'base' || lt == 'col' || lt == 'embed' || lt == 'param'
			|| lt == 'track' || lt == 'wbr';
	}

	local Function is skipSpaces(String is src){
		while { pos < len && isSpace(ch: src:charAt(index: pos, default: '')) } {
			pos++;
		}
	}

	local Function of String is decodeEntities(String is raw){
		if { !raw:contains(needle: '&') } then { return raw; }
		local String is out: '';
		local Int is n: raw:length();
		local Int is i: 0;
		while { i < n } {
			local String is ch: raw:charAt(index: i, default: '');
			if { ch == '&' } then {
				local Int is semi: raw:indexOfFrom(search: ';', from: i + 1, default: -1);
				if { semi > i + 1 && semi - i <= 12 } then {
					local String is ent: raw:substring(start: i + 1, end: semi);
					local String is decoded: match(on: ent, when: [
						'amp': { '&' },
						'lt': { '<' },
						'gt': { '>' },
						'quot': { '"' },
						'apos': { '\'' },
						'nbsp': { ' ' },
						else: { '' }
					]);
					if { decoded != '' } then {
						out: out . decoded;
						i: semi + 1;
					} else {
						if { ent:startsWith(prefix: '#x') || ent:startsWith(prefix: '#X') } then {
							local Int is cp: ent:substring(start: 2, end: ent:length()):parseInt(base: 16, default: -1);
							if { cp >= 32 && cp < 127 } then {
								out: out . String:fromCharCode(code: cp);
								i: semi + 1;
							} else {
								out: out . ch;
								i++;
							}
						} else {
							if { ent:startsWith(prefix: '#') } then {
								local Int is cp: ent:substring(start: 1, end: ent:length()):parseInt(default: -1);
								if { cp >= 32 && cp < 127 } then {
									out: out . String:fromCharCode(code: cp);
									i: semi + 1;
								} else {
									out: out . ch;
									i++;
								}
							} else {
								out: out . ch;
								i++;
							}
						}
					}
				} else {
					out: out . ch;
					i++;
				}
			} else {
				out: out . ch;
				i++;
			}
		}
		return out;
	}

	local Function of String is readName(String is src){
		local Int is start: pos;
		while { pos < len && isNameChar(ch: src:charAt(index: pos, default: '')) } {
			pos++;
		}
		return src:substring(start: start, end: pos);
	}

	local Function is skipMisc(String is src){
		local Boolean is progressed: true;
		while { progressed && pos < len } {
			progressed: false;
			skipSpaces(src: src);
			if { pos + 4 <= len && src:substring(start: pos, end: pos + 4) == '<!--' } then {
				local Int is endC: src:indexOfFrom(search: '-->', from: pos + 4, default: -1);
				if { endC < 0 } then {
					if { !htmlMode } then { fail(msg: 'Unterminated XML comment'); }
					pos: len;
				} else {
					pos: endC + 3;
				}
				progressed: true;
			} else {
				if { pos + 2 <= len && src:substring(start: pos, end: pos + 2) == '<?' } then {
					local Int is endP: src:indexOfFrom(search: '?>', from: pos + 2, default: -1);
					if { endP < 0 } then {
						if { !htmlMode } then { fail(msg: 'Unterminated processing instruction'); }
						pos: len;
					} else {
						pos: endP + 2;
					}
					progressed: true;
				} else {
					if { pos + 2 <= len && src:substring(start: pos, end: pos + 2) == '<!' && !(pos + 9 <= len && src:substring(start: pos, end: pos + 9) == '<![CDATA[') } then {
						local Int is endD: src:indexOfFrom(search: '>', from: pos + 2, default: -1);
						if { endD < 0 } then {
							if { !htmlMode } then { fail(msg: 'Unterminated declaration'); }
							pos: len;
						} else {
							pos: endD + 1;
						}
						progressed: true;
					}
				}
			}
		}
	}

	local Function is parseAttributes(String is src, XmlNode is node){
		while { pos < len } {
			skipSpaces(src: src);
			if { pos >= len } then { return; }
			local String is ch: src:charAt(index: pos, default: '');
			if { ch == '>' || ch == '/' } then { return; }
			local String is attrName: readName(src: src);
			if { attrName == '' } then {
				if { !htmlMode } then { fail(msg: "Invalid attribute name at offset {{pos}}"); }
				pos++;
			} else {
				skipSpaces(src: src);
				if { pos < len && src:charAt(index: pos, default: '') == '=' } then {
					pos++;
					skipSpaces(src: src);
					node:attrs:set(key: attrName, value: readAttrValue(src: src));
				} else {
					node:attrs:set(key: attrName, value: '');
				}
			}
		}
	}

	local Function of String is readAttrValue(String is src){
		if { pos >= len } then { return ''; }
		local String is q: src:charAt(index: pos, default: '');
		if { q == '"' || q == '\'' } then {
			pos++;
			local Int is endQ: src:indexOfFrom(search: q, from: pos, default: -1);
			if { endQ < 0 } then {
				if { !htmlMode } then { fail(msg: 'Unterminated attribute value'); }
				local String is v: decodeEntities(raw: src:substring(start: pos, end: len));
				pos: len;
				return v;
			}
			local String is v2: decodeEntities(raw: src:substring(start: pos, end: endQ));
			pos: endQ + 1;
			return v2;
		}
		local Int is vStart: pos;
		while { pos < len && !isSpace(ch: src:charAt(index: pos, default: '')) && src:charAt(index: pos, default: '') != '>' } {
			pos++;
		}
		return decodeEntities(raw: src:substring(start: vStart, end: pos));
	}

	local Function of XmlNode is parseElement(String is src, [String] is openStack){
		pos++; # skip '<'
		local String is tag: readName(src: src);
		if { tag == '' } then {
			if { !htmlMode } then { fail(msg: "Expected tag name at offset {{pos}}"); }
			return XmlNode();
		}
		local XmlNode is node: XmlNode:element(tag: tag);
		parseAttributes(src: src, node: node);
		skipSpaces(src: src);
		local Boolean is selfClosing: false;
		if { pos < len && src:charAt(index: pos, default: '') == '/' } then {
			selfClosing: true;
			pos++;
		}
		if { pos < len && src:charAt(index: pos, default: '') == '>' } then {
			pos++;
		} else {
			if { !htmlMode } then { fail(msg: "Expected '>' for tag <{{tag}}>"); }
		}

		if { selfClosing || (htmlMode && isVoidHtmlTag(tag: tag)) } then {
			return node;
		}

		local String is tagLower: tag:toLower();
		if { htmlMode && (tagLower == 'script' || tagLower == 'style') } then {
			local String is closeTag: "</{{tagLower}}>";
			local String is lowerSlice: src:substring(start: pos, end: len):toLower();
			local Int is endIdx: lowerSlice:indexOf(search: closeTag, default: -1);
			if { endIdx >= 0 } then {
				local String is rawBody: src:substring(start: pos, end: pos + endIdx);
				if { rawBody != '' } then {
					node:addChild(node: XmlNode:textNode(text: rawBody));
				}
				pos: pos + endIdx + closeTag:length();
			} else {
				pos: len;
			}
			return node;
		}

		openStack:push(item: tag);
		local Boolean is done: false;
		while { !done && pos < len } {
			local String is ch: src:charAt(index: pos, default: '');
			if { ch == '<' } then {
				if { pos + 9 <= len && src:substring(start: pos, end: pos + 9) == '<![CDATA[' } then {
					local Int is endCd: src:indexOfFrom(search: ']]>', from: pos + 9, default: -1);
					if { endCd < 0 } then {
						if { !htmlMode } then { fail(msg: 'Unterminated CDATA section'); }
						node:addChild(node: XmlNode:textNode(text: src:substring(start: pos + 9, end: len)));
						pos: len;
					} else {
						node:addChild(node: XmlNode:textNode(text: src:substring(start: pos + 9, end: endCd)));
						pos: endCd + 3;
					}
				} else {
					if { pos + 4 <= len && src:substring(start: pos, end: pos + 4) == '<!--' } then {
						skipMisc(src: src);
					} else {
						if { pos + 2 <= len && src:substring(start: pos, end: pos + 2) == '</' } then {
							local Int is savePos: pos;
							pos: pos + 2;
							local String is closeName: readName(src: src);
							skipSpaces(src: src);
							if { pos < len && src:charAt(index: pos, default: '') == '>' } then {
								pos++;
							}
							if { closeName == tag || (htmlMode && closeName:toLower() == tagLower) } then {
								openStack:pop();
								done: true;
							} else {
								done: handleMismatchedClose(closeName: closeName, tag: tag, savePos: savePos, openStack: openStack);
							}
						} else {
							if { pos + 2 <= len && (src:substring(start: pos, end: pos + 2) == '<?' || src:substring(start: pos, end: pos + 2) == '<!') } then {
								skipMisc(src: src);
							} else {
								local XmlNode is child: parseElement(src: src, openStack: openStack);
								if { child:tag != '' } then {
									node:addChild(node: child);
								}
							}
						}
					}
				}
			} else {
				local Int is nextLt: src:indexOfFrom(search: '<', from: pos, default: -1);
				local Int is tEnd: if({ nextLt < 0 }, { len }, { nextLt });
				local String is txt: decodeEntities(raw: src:substring(start: pos, end: tEnd));
				if { txt != '' } then {
					node:addChild(node: XmlNode:textNode(text: txt));
				}
				pos: tEnd;
			}
		}

		if { !done } then {
			if { !htmlMode } then {
				fail(msg: "Unclosed tag <{{tag}}>");
			}
			if { openStack:length() > 0 } then { openStack:pop(); }
		}
		return node;
	}

	local Function of Boolean is handleMismatchedClose(String is closeName, String is tag, Int is savePos, [String] is openStack){
		if { !htmlMode } then {
			fail(msg: "Mismatched closing tag </{{closeName}}>, expected </{{tag}}>");
		}
		local Boolean is matchesAncestor: false;
		local String is closeLower: closeName:toLower();
		times openStack:length() { (Int is si)
			if { openStack:get(index: si):toLower() == closeLower } then {
				matchesAncestor: true;
			}
		}
		if { matchesAncestor } then {
			pos: savePos;
			openStack:pop();
			return true;
		}
		return false;
	}

	local Function is parseHtmlSegment(String is input, XmlNode is doc, [String] is stack){
		if { input:charAt(index: pos, default: '') == '<' } then {
			if { pos + 2 <= len && input:substring(start: pos, end: pos + 2) == '</' } then {
				local Int is endC: input:indexOfFrom(search: '>', from: pos + 2, default: -1);
				pos: if({ endC < 0 }, { len }, { endC + 1 });
				return;
			}
			local XmlNode is el: parseElement(src: input, openStack: stack);
			if { el:tag != '' } then { doc:addChild(node: el); }
			return;
		}
		local Int is nextLt: input:indexOfFrom(search: '<', from: pos, default: -1);
		local Int is tEnd: if({ nextLt < 0 }, { len }, { nextLt });
		local String is txt: decodeEntities(raw: input:substring(start: pos, end: tEnd));
		if { txt:trim() != '' } then { doc:addChild(node: XmlNode:textNode(text: txt)); }
		pos: tEnd;
	}

	local Function of XmlNode is parseInternal(String is input, Boolean is isHtml){
		pos: 0;
		len: input:length();
		htmlMode: isHtml;
		skipMisc(src: input);
		if { pos >= len } then {
			if { !isHtml } then { fail(msg: 'Empty XML input'); }
			return XmlNode:element(tag: 'document');
		}
		if { isHtml } then {
			local XmlNode is doc: XmlNode:element(tag: 'document');
			local [String] is stack: [];
			while { pos < len } {
				skipMisc(src: input);
				if { pos < len } then {
					parseHtmlSegment(input: input, doc: doc, stack: stack);
				}
			}
			if { doc:children:length() == 1 } then {
				return doc:children:get(index: 0);
			}
			return doc;
		}

		local [String] is stack: [];
		if { input:charAt(index: pos, default: '') != '<' } then {
			fail(msg: 'Expected root XML element');
		}
		local XmlNode is root: parseElement(src: input, openStack: stack);
		skipMisc(src: input);
		if { pos < len } then {
			fail(msg: "Unexpected trailing content at offset {{pos}}");
		}
		return root;
	}

	## Parses strict XML [input], returning `Result:Ok(XmlNode)` or `Result:Err(SpecError of XmlError)`.
	Function of Result[XmlNode, XmlError] is parse(String is input){
		local SpecError of XmlError is failErr: (kind: XmlError:SYNTAX_ERROR, description: '');
		local XmlNode is root: try(
			body: local Function of XmlNode(){
				return parseInternal(input: input, isHtml: false);
			},
			guard: local Function of XmlNode(SpecError of XmlError is err){
				failErr: err;
				return XmlNode();
			}
		);
		if { failErr:description == '' } then {
			local Result[XmlNode, XmlError] is okR: Result:Ok(value: root);
			return okR;
		}
		local Result[XmlNode, XmlError] is errR: Result:Err(error: failErr);
		return errR;
	}

	## Parses strict XML [input], returning an empty [XmlNode] on syntax error.
	Function of XmlNode is parseOrEmpty(String is input){
		return try({
			parseInternal(input: input, isHtml: false)
		}, guard: local Function of XmlNode(SpecError is _err){
			XmlNode()
		});
	}

	## Parses HTML5-style [input] leniently (void tags, raw script/style, unclosed tags) into an [XmlNode] tree.
	Function of XmlNode is parseHtml(String is input){
		return parseInternal(input: input, isHtml: true);
	}
}
