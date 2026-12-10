#! Package specserv:model
#! JSON-backed server configuration managing multiple sites and port allocation.

Class is ServerConfig{
	replace [String] is namespace: ['specserv', 'model'];

	merge [[String]] is using: [
		['specserv', 'model', SiteConfig],
		['base', 'data', [JsonMapOptions, JsonMapper]],
		['base', 'sys', as File()]
	];

	held Int is DEFAULT_BASE_PORT: 47321;

	[SiteConfig] is sites: [];

	## True when [port] is already used by any active/enabled site (or any site if [enabledOnly] is false).
	Function of Boolean is isPortUsed(Int is port, Boolean is enabledOnly: false){
		local Int is i: 0;
		while { i < sites:length() } {
			local SiteConfig is s: sites:get(index: i);
			if { s:port == port && (!enabledOnly || s:enabled) } then {
				return true;
			}
			i++;
		}
		return false;
	}

	## Returns the default port (47321) or the next higher port not used by any active site.
	Function of Int is nextAvailablePort(){
		local Int is cand: ServerConfig:DEFAULT_BASE_PORT;
		while { isPortUsed(port: cand, enabledOnly: false) } {
			cand++;
		}
		return cand;
	}

	## Adds a site for [directory], defaulting to [nextAvailablePort] when [port] <= 0 or already taken.
	Function of SiteConfig is addDirectory(String is name, String is directory, Int is port: 0, Boolean is enabled: true){
		local Int is chosenPort: if({ port > 0 && !isPortUsed(port: port, enabledOnly: false) }, { port }, { nextAvailablePort() });
		local String is cleanName: if({ name:trim() != '' }, { name:trim() }, { "Site {{sites:length() + 1}}" });
		local SiteConfig is site: (name: cleanName, directory: directory, port: chosenPort, enabled: enabled);
		sites:push(item: site);
		return site;
	}

	Function of Boolean is removeAt(Int is index){
		if { index < 0 || index >= sites:length() } then { return false; }
		local [SiteConfig] is next: [];
		times sites:length() { (Int is i)
			if { i != index } then { next:push(item: sites:get(index: i)); }
		}
		sites: next;
		return true;
	}

	Function of String is toJsonString(){
		return JsonMapper():serializePretty(source: :);
	}

	Function of Boolean is saveToFile(String is path){
		return fileWriteResult(path: path, content: "{{toJsonString()}}\n"):isOk();
	}

	Function of ServerConfig is loadFromJson(String is jsonText){
		local ServerConfig is rawCfg: ();
		local ServerConfig is cfg: ();
		if { JsonMapper():deserializeInto(text: jsonText, target: rawCfg, options: JsonMapOptions(strict: false)):isOk() } then {
			times rawCfg:sites:length() { (Int is i)
				local SiteConfig is s: rawCfg:sites:get(index: i);
				cfg:addDirectory(name: s:name, directory: s:directory, port: s:port, enabled: s:enabled);
			}
		}
		return cfg;
	}

	Function of ServerConfig is loadFromFile(String is path){
		if { !fileExists(path: path) } then {
			return ServerConfig();
		}
		local String is text: fileReadResult(path: path):unwrapOr(default: '');
		if { text:trim() == '' } then { return ServerConfig(); }
		return loadFromJson(jsonText: text);
	}
}
