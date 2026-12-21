#! Package base:compiler:ir
#! Typed representation of a specialized-generic dependency record stored in `.meta` manifests.

Class is SpecDepRecord{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	String is depName: '';
	String is depKey: '';
	String is tplPath: '';
	String is tplSha: '';
	Boolean is valid: false;

	replace Function is init(){
	}

	replace Function is init(String is depName, String is depKey, String is tplPath: '', String is tplSha: ''){
		:depName: depName;
		:depKey: depKey;
		:tplPath: tplPath;
		:tplSha: tplSha;
		valid: depName != '' && depKey != '';
	}

	## Returns the canonical `<depName>_<depKey>` identifier.
	Function of String is depId(){
		return "{{depName}}_{{depKey}}";
	}

	## Encodes this record into its `.meta` manifest wire line.
	Function of String is encode(){
		return "{{depName}}\t{{depKey}}\t{{tplPath}}\t{{tplSha}}";
	}

	## Parses a `.meta` manifest dependency line into a [SpecDepRecord].
	held Function of SpecDepRecord is decode(String is raw){
		local Int is t1: raw:indexOf(search: "\t", default: -1);
		if { t1 <= 0 } then { return SpecDepRecord(); }
		local Int is t2: raw:indexOfFrom(search: "\t", from: t1 + 1, default: -1);
		if { t2 <= t1 + 1 } then { return SpecDepRecord(); }
		local Int is t3: raw:indexOfFrom(search: "\t", from: t2 + 1, default: -1);
		local String is dName: raw:substring(start: 0, end: t1);
		local String is dKey: raw:substring(start: t1 + 1, end: t2);
		local String is tp: if({ t3 > t2 }, { raw:substring(start: t2 + 1, end: t3) }, { '' });
		local String is ts: if({ t3 > t2 }, { raw:substring(start: t3 + 1, end: raw:length()) }, { '' });
		return SpecDepRecord(depName: dName, depKey: dKey, tplPath: tp, tplSha: ts);
	}
}
