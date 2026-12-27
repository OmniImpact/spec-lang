#! Package base:net
#! HTTP/1.1 request descriptor with method, URL, headers, body, route parameters,
#! query/cookie/form/JSON helpers, and middleware locals.

Class is HttpRequest{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', [JsonError, JsonMapOptions]],
		['base', 'data', as Json()],
		['base', 'data', as JsonMapper()],
		['base', 'net', Url],
		['base', 'struct', Array]
	];

	String is method: 'GET';
	String is url: '';
	Map of String is headers: Map();
	Map of String is params: Map();
	Map of Any is locals: Map();
	String is body: '';
	Int is timeoutMs: 15000;
	Int is maxRedirects: 5;

	## Initializes a new [HttpRequest] instance with [method], [url], [body], [timeoutMs], and [maxRedirects].
	replace Function is init(String is method: 'GET', String is url: '', String is body: '', Int is timeoutMs: 15000, Int is maxRedirects: 5){
		:method: method;
		:url: url;
		headers: Map();
		params: Map();
		locals: Map();
		:body: body;
		:timeoutMs: timeoutMs;
		:maxRedirects: maxRedirects;
	}

	## Sets header [name] to [value] and returns this request for chaining.
	Function of HttpRequest is setHeader(String is name, String is value){
		headers:set(key: name, value: value);
		return :;
	}

	## Looks up a request header case-insensitively.
	Function of String is header(String is name, String is default: ''){
		local String is low: name:toLower();
		if { headers:has(key: low) } then {
			return headers:getString(key: low, default: default);
		}
		return headers:getString(key: name, default: default);
	}

	## Sets the request [body] and `Content-Type` header.
	Function of HttpRequest is withBody(String is body, String is contentType: 'application/json'){
		:body: body;
		headers:set(key: 'Content-Type', value: contentType);
		return :;
	}

	## Sets the request timeout in milliseconds.
	Function of HttpRequest is withTimeout(Int is timeoutMs){
		:timeoutMs: timeoutMs;
		return :;
	}

	## Returns the URL path component without any `?query` suffix.
	Function of String is path(){
		local Int is qIdx: url:indexOf(search: '?', default: -1);
		if { qIdx >= 0 } then {
			return url:substring(start: 0, end: qIdx);
		}
		return url;
	}

	## Returns the raw query string portion after `?`, or `''` if none.
	Function of String is queryString(){
		local Int is qIdx: url:indexOf(search: '?', default: -1);
		if { qIdx >= 0 } then {
			return url:substring(start: qIdx + 1, end: url:length());
		}
		return '';
	}

	## Parses and returns all URL query parameters as a decoded `Map of String`.
	Function of Map of String is queryParams(){
		return Url:parseQuery(query: queryString());
	}

	## Returns the decoded query parameter [name], or [default] if absent.
	Function of String is query(String is name, String is default: ''){
		return queryParams():get(key: name, default: default);
	}

	## Returns the matched route parameter [name] (e.g. `:id`), or [default] if absent.
	Function of String is param(String is name, String is default: ''){
		return params:getString(key: name, default: default);
	}

	## Parses the `Cookie` header into a `Map of String`.
	Function of Map of String is cookies(){
		local Map of String is out: Map();
		local String is raw: header(name: 'cookie');
		if { raw == '' } then { return out; }
		local Array of String is parts: raw:split(delimiter: ';');
		local Int is i: 0;
		while { i < parts:length() } {
			local String is p: parts:get(index: i, default: ''):trim();
			local Int is eq: p:indexOf(search: '=', default: -1);
			if { eq > 0 } then {
				local String is k: p:substring(start: 0, end: eq):trim();
				local String is v: p:substring(start: eq + 1, end: p:length()):trim();
				out:set(key: k, value: v);
			}
			i: i + 1;
		}
		return out;
	}

	## Returns the cookie value for [name], or [default] if absent.
	Function of String is cookie(String is name, String is default: ''){
		return cookies():get(key: name, default: default);
	}

	## Extracts the Bearer token from the `Authorization` header, or `''` if absent.
	Function of String is bearerToken(){
		local String is auth: header(name: 'authorization'):trim();
		if { auth:length() > 7 && auth:substring(start: 0, end: 7):toLower() == 'bearer ' } then {
			return auth:substring(start: 7, end: auth:length()):trim();
		}
		return '';
	}

	## Parses an `application/x-www-form-urlencoded` body into a decoded `Map of String`.
	Function of Map of String is formParams(){
		return Url:parseQuery(query: body);
	}

	## Parses the request body as a JSON object (`Result[Map of Any, JsonError]`).
	Function of Result[Map of Any, JsonError] is jsonMap(){
		return Json:parseMapResult(text: body);
	}

	## Deserializes the JSON request body deterministically into [target] via [JsonMapper].
	Function of Result[Boolean, JsonError] is jsonInto(Any is target, JsonMapOptions is options: ()){
		return JsonMapper:deserializeInto(text: body, target: target, options: options);
	}
}
