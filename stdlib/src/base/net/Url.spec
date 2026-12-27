#! Package base:net
#! URL parser, query-string codec, percent-encoder/decoder, and relative-reference resolver
#! for HTTP, HTTPS, WS, and WSS URLs.

Class is Url{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'struct', [Array, List]]
	];

	String is scheme: 'http';
	String is host: '';
	Int is port: 80;
	String is path: '/';
	String is query: '';

	## Parses an HTTP, HTTPS, WS, or WSS URL string into a [Url] instance.
	held Function of Url is parse(String is raw){
		return Url:init():parseRaw(raw: raw);
	}

	local Function of Url is parseRaw(String is raw){
		local String is sc: 'http';
		local String is rest: raw:trim();
		if { rest:startsWith(prefix: 'https://') } then {
			sc: 'https';
			rest: rest:substring(start: 8, end: rest:length());
		} else {
			if { rest:startsWith(prefix: 'http://') } then {
				sc: 'http';
				rest: rest:substring(start: 7, end: rest:length());
			} else {
				if { rest:startsWith(prefix: 'wss://') } then {
					sc: 'wss';
					rest: rest:substring(start: 6, end: rest:length());
				} else {
					if { rest:startsWith(prefix: 'ws://') } then {
						sc: 'ws';
						rest: rest:substring(start: 5, end: rest:length());
					}
				}
			}
		}

		# Strip fragment (#...)
		local Int is hashIdx: rest:indexOf(search: '#', default: -1);
		if { hashIdx >= 0 } then {
			rest: rest:substring(start: 0, end: hashIdx);
		}

		local Int is slashIdx: rest:indexOf(search: '/', default: -1);
		local Int is qIdx: rest:indexOf(search: '?', default: -1);
		local Int is authEnd: rest:length();
		if { slashIdx >= 0 && slashIdx < authEnd } then { authEnd: slashIdx; }
		if { qIdx >= 0 && qIdx < authEnd } then { authEnd: qIdx; }

		local String is authority: rest:substring(start: 0, end: authEnd);
		local String is pathAndQuery: rest:substring(start: authEnd, end: rest:length());

		local String is h: authority;
		local Int is p: if({ sc == 'https' || sc == 'wss' }, { 443 }, { 80 });
		local Int is colonIdx: authority:indexOf(search: ':', default: -1);
		if { colonIdx >= 0 } then {
			h: authority:substring(start: 0, end: colonIdx);
			p: authority:substring(start: colonIdx + 1, end: authority:length()):parseInt(default: p);
		}

		local String is pth: '/';
		local String is qry: '';
		if { pathAndQuery:length() > 0 } then {
			local Int is pqIdx: pathAndQuery:indexOf(search: '?', default: -1);
			if { pqIdx >= 0 } then {
				pth: pathAndQuery:substring(start: 0, end: pqIdx);
				qry: pathAndQuery:substring(start: pqIdx + 1, end: pathAndQuery:length());
			} else {
				pth: pathAndQuery;
			}
			if { pth == '' } then { pth: '/'; }
		}

		scheme: sc;
		host: h;
		port: p;
		path: pth;
		query: qry;
		return :;
	}

	## Returns `true` when this URL uses HTTPS.
	Function of Boolean is isHttps(){
		return scheme == 'https';
	}

	## Returns `true` when this URL uses a TLS-secured scheme (`https` or `wss`).
	Function of Boolean is isSecure(){
		return scheme == 'https' || scheme == 'wss';
	}

	## Returns `true` when this URL uses a WebSocket scheme (`ws` or `wss`).
	Function of Boolean is isWebSocket(){
		return scheme == 'ws' || scheme == 'wss';
	}

	## Returns the HTTP/1.1 request-target (`path` or `path?query`).
	Function of String is requestTarget(){
		if { query != '' } then {
			return path . '?' . query;
		}
		return path;
	}

	## Returns the HTTP `Host` header value (omitting default ports 80/443).
	Function of String is hostHeader(){
		if { (isSecure() && port == 443) || (!isSecure() && port == 80) } then {
			return host;
		}
		return "{{host}}:{{port}}";
	}

	## Returns parsed query parameters for this URL as a `Map of String`.
	Function of Map of String is queryParams(){
		return parseQueryImpl(query: query);
	}

	local Function of Boolean is isUnreserved(Int is b){
		if { b >= 65 && b <= 90 } then { return true; }
		if { b >= 97 && b <= 122 } then { return true; }
		if { b >= 48 && b <= 57 } then { return true; }
		return b == 45 || b == 95 || b == 46 || b == 126;
	}

	local Function of Int is hexVal(Int is b){
		if { b >= 48 && b <= 57 } then { return b - 48; }
		if { b >= 65 && b <= 70 } then { return b - 65 + 10; }
		if { b >= 97 && b <= 102 } then { return b - 97 + 10; }
		return -1;
	}

	local Function of String is percentEncodeImpl(String is s){
		local String is hexChars: '0123456789ABCDEF';
		local Array of String is parts: Array();
		local Int is n: s:byteLength();
		local Int is i: 0;
		while { i < n } {
			local Int is b: s:byteAt(index: i, default: 0) & 255;
			if { isUnreserved(b: b) } then {
				local [Byte] is one;
				one:push((b & 255) as Byte);
				parts:add(item: one:toString());
			} else {
				local Int is hi: (b >> 4) & 15;
				local Int is lo: b & 15;
				local String is h1: hexChars:substring(start: hi, end: hi + 1);
				local String is h2: hexChars:substring(start: lo, end: lo + 1);
				parts:add(item: "%{{h1}}{{h2}}");
			}
			i: i + 1;
		}
		return parts:join(separator: '');
	}

	## Percent-encodes [s] per RFC 3986 (unreserved characters `A-Z a-z 0-9 - _ . ~` pass through).
	held Function of String is percentEncode(String is s){
		return Url:init():percentEncodeImpl(s: s);
	}

	local Function of String is percentDecodeImpl(String is s, Boolean is plusAsSpace){
		local [Byte] is out;
		local Int is n: s:byteLength();
		local Int is i: 0;
		while { i < n } {
			local Int is b: s:byteAt(index: i, default: 0) & 255;
			if { b == 37 && (i + 2) < n } then {
				local Int is hi: hexVal(b: s:byteAt(index: i + 1, default: 0));
				local Int is lo: hexVal(b: s:byteAt(index: i + 2, default: 0));
				if { hi >= 0 && lo >= 0 } then {
					out:push((((hi << 4) | lo) & 255) as Byte);
					i: i + 3;
				} else {
					out:push((b & 255) as Byte);
					i: i + 1;
				}
			} else {
				if { plusAsSpace && b == 43 } then {
					out:push(32 as Byte);
				} else {
					out:push((b & 255) as Byte);
				}
				i: i + 1;
			}
		}
		return out:toString();
	}

	## Percent-decodes [s] (treating `+` as space when [plusAsSpace] is `true`).
	held Function of String is percentDecode(String is s, Boolean is plusAsSpace: false){
		return Url:init():percentDecodeImpl(s: s, plusAsSpace: plusAsSpace);
	}

	local Function of Map of String is parseQueryImpl(String is query){
		local Map of String is out: Map();
		local String is q: query:trim();
		if { q:startsWith(prefix: '?') } then {
			q: q:substring(start: 1, end: q:length());
		}
		if { q == '' } then { return out; }
		local Array of String is pairs: q:split(delimiter: '&');
		local Int is i: 0;
		while { i < pairs:length() } {
			local String is pair: pairs:get(index: i, default: '');
			if { pair != '' } then {
				local Int is eq: pair:indexOf(search: '=', default: -1);
				if { eq >= 0 } then {
					local String is k: percentDecodeImpl(s: pair:substring(start: 0, end: eq), plusAsSpace: true);
					local String is v: percentDecodeImpl(s: pair:substring(start: eq + 1, end: pair:length()), plusAsSpace: true);
					out:set(key: k, value: v);
				} else {
					out:set(key: percentDecodeImpl(s: pair, plusAsSpace: true), value: '');
				}
			}
			i: i + 1;
		}
		return out;
	}

	## Parses a URL query string (`a=1&b=hello+world`) into a decoded `Map of String`.
	held Function of Map of String is parseQuery(String is query){
		return Url:init():parseQueryImpl(query: query);
	}

	local Function of String is encodeQueryImpl(Map of String is params){
		local Array of String is keys: params:keys();
		local Array of String is parts: Array();
		local Int is i: 0;
		while { i < keys:length() } {
			local String is k: keys:get(index: i, default: '');
			local String is v: params:get(key: k, default: '');
			local String is ek: percentEncodeImpl(s: k);
			local String is ev: percentEncodeImpl(s: v);
			parts:add(item: "{{ek}}={{ev}}");
			i: i + 1;
		}
		return parts:join(separator: '&');
	}

	## Encodes [params] into a `key=value&...` query string using RFC 3986 percent-encoding.
	held Function of String is encodeQuery(Map of String is params){
		return Url:init():encodeQueryImpl(params: params);
	}

	## Resolves a redirect [location] (absolute, scheme-relative, or path-relative)
	## against this base URL.
	Function of Url is resolve(String is location){
		local String is loc: location:trim();
		if { loc:startsWith(prefix: 'http://') || loc:startsWith(prefix: 'https://') } then {
			return Url:parse(raw: loc);
		}
		if { loc:startsWith(prefix: '//') } then {
			return Url:parse(raw: scheme . ':' . loc);
		}
		if { loc:startsWith(prefix: '/') } then {
			return Url:parse(raw: "{{scheme}}://{{hostHeader()}}{{loc}}");
		}
		local Int is lastSlash: 0;
		local Int is si: 0;
		while { si < path:length() } {
			if { path:byteAt(index: si, default: 0) == 47 } then {
				lastSlash: si;
			}
			si: si + 1;
		}
		local String is baseDir: path:substring(start: 0, end: lastSlash + 1);
		return Url:parse(raw: "{{scheme}}://{{hostHeader()}}{{baseDir}}{{loc}}");
	}

	## Returns a string representation of this [Url].
	replace Function of String is toString(){
		return "{{scheme}}://{{hostHeader()}}{{requestTarget()}}";
	}
}
