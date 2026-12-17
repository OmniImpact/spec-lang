#! Package theojack:util
#! Loads TheoJack rules from JSON into pure [RuleItem] models.

Class of IRulesStore is RulesLoader{
	replace [String] is namespace: ['theojack', 'util'];

	merge [[String]] is using: [
		['base', 'data', as Json()],
		['base', 'struct', Map],
		['base', 'sys', [Bundle, as File()]],
		['theojack', 'coordinator', 'interfaces', IRulesStore],
		['theojack', 'model', [Card, RuleItem, RuleKind]]
	];

	String is filePath: 'rules.json';

	Function of String is resolvePath(){
		if { fileExists(path: filePath) } then { return filePath; }
		if { fileExists(path: 'examples/theojack/rules.json') } then { return 'examples/theojack/rules.json'; }
		return filePath;
	}

	replace Function of [RuleItem] is loadItems(){
		local [RuleItem] is out: [];
		local String is raw: '';
		local String is diskPath: resolvePath();
		if { fileExists(path: diskPath) } then {
			raw: fileRead(path: diskPath, default: '');
		}
		if { raw == '' } then {
			raw: Bundle():readText(path: filePath, default: '');
		}
		if { raw == '' } then { return out; }
		local Array of Any is items: parseArrayText(text: raw);
		local Card is parser: ();
		times items:length() { (Int is i)
			local Map of Any is entry: items:get(index: i);
			local String is typeName: if({ entry:has(key: 'type') }, { asString(val: entry:getChecked(key: 'type')) }, { '' });
			local RuleKind is kind: RuleKind:of(value: typeName);
			local Boolean is known: kind:value() == typeName;
			if { known && (kind == RuleKind:HEADER || kind == RuleKind:TEXT) && entry:has(key: 'content') } then {
				out:push(item: RuleItem(
					kind: kind,
					text: asString(val: entry:getChecked(key: 'content'))
				));
			}
			if { known && kind == RuleKind:BULLET && entry:has(key: 'content') } then {
				local Array of Any is lines: entry:getChecked(key: 'content');
				local [String] is bullets: [];
				times lines:length() { (Int is bi)
					bullets:push(item: asString(val: lines:get(index: bi)));
				}
				out:push(item: RuleItem(kind: RuleKind:BULLET, bullets: bullets));
			}
			if { known && kind == RuleKind:CARDS && entry:has(key: 'content') } then {
				local Array of Any is codes: entry:getChecked(key: 'content');
				local [Card] is cards: [];
				times codes:length() { (Int is ci)
					cards:push(item: parser:fromNotation(code: asString(val: codes:get(index: ci))));
				}
				out:push(item: RuleItem(kind: RuleKind:CARDS, cards: cards));
			}
		}
		return out;
	}
}
