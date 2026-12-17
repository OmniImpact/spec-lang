#! Package theojack:util
#! JSON persistence for TheoJack user options in the OS-standard config directory
#! serialized and deserialized deterministically via [JsonMapper].

Class of IOptionsStore is OptionsStorage{
	replace [String] is namespace: ['theojack', 'util'];

	merge [[String]] is using: [
		['base', 'data', [JsonMapOptions, JsonMapper]],
		['base', 'struct', Array],
		['base', 'sys', [as File(), as Process(), as Uri()]],
		['theojack', 'coordinator', 'interfaces', IOptionsStore],
		['theojack', 'model', CardStyle]
	];

	String is filePath: '';
	CardStyle is cardStyle: CardStyle:WIREFRAME;
	Int is startingAmount: 500;
	Int is numRounds: 10;

	replace Function is init(String is filePath: ''){
		if { filePath != '' } then {
			:filePath: filePath;
		} else {
			:filePath: "{{appConfigDir(appName: 'theojack')}}/options.json";
		}
		load();
	}

	local Function is ensureParentDir(){
		local String is rawDir: fromFilePath(filePath: filePath):dirPath();
		if { rawDir == '' || rawDir == '.' || rawDir == '/' } then { return; }
		local String is dir: Uri(scheme: 'file', path: rawDir):toNativeFilePath();
		if { osName() == 'windows' } then {
			execute(command: 'cmd', args: Array(['/c', "if not exist \"{{dir}}\" mkdir \"{{dir}}\""]));
		} else {
			execute(command: 'mkdir', args: Array(['-p', dir]));
		}
	}

	replace Function of CardStyle is styleFromName(String is name){
		if { name == CardStyle:BLACK:value() } then { return CardStyle:BLACK; }
		if { name == CardStyle:WHITE:value() } then { return CardStyle:WHITE; }
		if { name == CardStyle:METALLIC:value() } then { return CardStyle:METALLIC; }
		return CardStyle:WIREFRAME;
	}

	Function is load(){
		cardStyle: CardStyle:WIREFRAME;
		startingAmount: 500;
		numRounds: 10;
		local String is raw: fileRead(path: filePath, default: '');
		if { raw == '' } then { return; }
		local TheoJackOptionsData is data: ();
		if { JsonMapper():deserializeInto(text: raw, target: data, options: JsonMapOptions(strict: false)):isOk() } then {
			cardStyle: styleFromName(name: data:cardStyle);
			if { data:startingAmount > 0 } then { startingAmount: data:startingAmount; }
			if { data:numRounds > 0 } then { numRounds: data:numRounds; }
		}
	}

	Function of CardStyle is loadCardStyle(){
		load();
		return cardStyle;
	}

	replace Function is save(CardStyle is style, Int is startingAmount: 500, Int is numRounds: 10){
		cardStyle: style;
		:startingAmount: startingAmount;
		:numRounds: numRounds;
		ensureParentDir();
		local TheoJackOptionsData is data: (
			cardStyle: style:value(),
			startingAmount: startingAmount,
			numRounds: numRounds
		);
		fileWrite(path: filePath, content: JsonMapper():serialize(source: data));
	}

	Function is saveCardStyle(CardStyle is style){
		save(style: style, startingAmount: startingAmount, numRounds: numRounds);
	}
}

Class is TheoJackOptionsData{
	replace [String] is namespace: ['theojack', 'util'];

	String is cardStyle: 'wireframe';
	Int is startingAmount: 500;
	Int is numRounds: 10;
}
