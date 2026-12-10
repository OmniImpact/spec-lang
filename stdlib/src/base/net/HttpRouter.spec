#! Package base:net
#! Parameterized HTTP router supporting static paths, `:param` segments, `*` wildcards,
#! route prefixes/groups, and automatic `405 Method Not Allowed` detection.

Class is HttpRouter{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'net', [HttpRequest, HttpResponse]],
		['base', 'struct', Array],
		['base', 'sys', as Mem()]
	];

	local Array of String is methods: Array();
	local Array of String is patterns: Array();
	local Array of Function is handlers: Array();

	## Initializes a new empty [HttpRouter].
	replace Function is init(){
		methods: Array();
		patterns: Array();
		handlers: Array();
	}

	## Registers [handler] (`Function of HttpResponse(HttpRequest is req)`) for [method] and [pattern].
	Function is route(String is method, String is pattern, Function is handler){
		methods:add(item: method:toUpper());
		patterns:add(item: pattern);
		handlers:add(item: handler);
	}

	## Registers a `GET` route for [pattern].
	Function is get(String is pattern, Function is handler){
		route(method: 'GET', pattern: pattern, handler: handler);
	}

	## Registers a `POST` route for [pattern].
	Function is post(String is pattern, Function is handler){
		route(method: 'POST', pattern: pattern, handler: handler);
	}

	## Registers a `PUT` route for [pattern].
	Function is put(String is pattern, Function is handler){
		route(method: 'PUT', pattern: pattern, handler: handler);
	}

	## Registers a `PATCH` route for [pattern].
	Function is patch(String is pattern, Function is handler){
		route(method: 'PATCH', pattern: pattern, handler: handler);
	}

	## Registers a `DELETE` route for [pattern].
	Function is delete(String is pattern, Function is handler){
		route(method: 'DELETE', pattern: pattern, handler: handler);
	}

	## Registers an `OPTIONS` route for [pattern].
	Function is options(String is pattern, Function is handler){
		route(method: 'OPTIONS', pattern: pattern, handler: handler);
	}

	## Mounts all routes from [sub] under [prefix] (e.g. `/api/v1`).
	Function is mount(String is prefix, HttpRouter is sub){
		local String is cleanPrefix: prefix;
		while { cleanPrefix:endsWith(suffix: '/') && cleanPrefix:length() > 1 } {
			cleanPrefix: cleanPrefix:substring(start: 0, end: cleanPrefix:length() - 1);
		}
		if { cleanPrefix == '/' } then { cleanPrefix: ''; }
		local Int is i: 0;
		while { i < sub:routeCount() } {
			local String is subPat: sub:patternAt(index: i);
			local String is fullPat: if({ subPat:startsWith(prefix: '/') }, { cleanPrefix . subPat }, { "{{cleanPrefix}}/{{subPat}}" });
			route(method: sub:methodAt(index: i), pattern: fullPat, handler: sub:handlerAt(index: i));
			i: i + 1;
		}
	}

	## Registers a group of routes under [prefix] by invoking [build] with a child [HttpRouter].
	Function is group(String is prefix, Function is build){
		local HttpRouter is sub: ();
		if { Mem:hasClosure(cb: build) } then {
			build(sub);
		}
		mount(prefix: prefix, sub: sub);
	}

	## Returns the number of registered routes.
	Function of Int is routeCount(){
		return patterns:length();
	}

	## Returns the HTTP method registered at [index].
	Function of String is methodAt(Int is index){
		return methods:get(index: index, default: 'GET');
	}

	## Returns the path pattern registered at [index].
	Function of String is patternAt(Int is index){
		return patterns:get(index: index, default: '/');
	}

	## Returns the handler closure registered at [index].
	Function of Function is handlerAt(Int is index){
		return handlers:get(index: index);
	}

	local Function of Array of String is splitSegments(String is path){
		local Array of String is out: Array();
		local Array of String is raw: path:split(delimiter: '/');
		local Int is i: 0;
		while { i < raw:length() } {
			local String is seg: raw:get(index: i, default: '');
			if { seg != '' } then {
				out:add(item: seg);
			}
			i: i + 1;
		}
		return out;
	}

	local Function of Boolean is matchPattern(String is pattern, String is reqPath, Map of String is paramsOut){
		if { pattern == reqPath } then { return true; }
		local Array of String is pSegs: splitSegments(path: pattern);
		local Array of String is rSegs: splitSegments(path: reqPath);
		local Int is pi: 0;
		while { pi < pSegs:length() } {
			local String is pSeg: pSegs:get(index: pi, default: '');
			if { pSeg == '*' } then {
				local Array of String is rest: Array();
				local Int is ri: pi;
				while { ri < rSegs:length() } {
					rest:add(item: rSegs:get(index: ri, default: ''));
					ri: ri + 1;
				}
				paramsOut:set(key: '*', value: rest:join(separator: '/'));
				return true;
			}
			if { pi >= rSegs:length() } then { return false; }
			local String is rSeg: rSegs:get(index: pi, default: '');
			if { pSeg:startsWith(prefix: ':') } then {
				local String is name: pSeg:substring(start: 1, end: pSeg:length());
				paramsOut:set(key: name, value: rSeg);
			} else {
				if { pSeg != rSeg } then { return false; }
			}
			pi: pi + 1;
		}
		return pSegs:length() == rSegs:length();
	}

	## Dispatches [req] against registered routes, populating `req:params` on match.
	## Returns `405 Method Not Allowed` with an `Allow` header if the path matches another method,
	## or invokes [fallback] when no route matches.
	Function of HttpResponse is dispatch(HttpRequest is req, Function is fallback){
		local String is reqPath: req:path();
		local String is reqMethod: req:method:toUpper();
		local Array of String is allowed: Array();
		local Int is i: 0;
		while { i < patterns:length() } {
			local Map of String is candidateParams: Map();
			local String is pat: patterns:get(index: i, default: '');
			if { matchPattern(pattern: pat, reqPath: reqPath, paramsOut: candidateParams) } then {
				local String is m: methods:get(index: i, default: '');
				if { m == reqMethod || m == '*' } then {
					req:params: candidateParams;
					local Function is h: handlers:get(index: i);
					if { Mem:hasClosure(cb: h) } then {
						return h(req) as HttpResponse;
					}
				} else {
					allowed:add(item: m);
				}
			}
			i: i + 1;
		}
		if { allowed:length() > 0 } then {
			local HttpResponse is r405: (status: 405, statusText: 'Method Not Allowed', body: 'Method Not Allowed');
			r405:headers:set(key: 'Allow', value: allowed:join(separator: ', '));
			return r405;
		}
		if { Mem:hasClosure(cb: fallback) } then {
			return fallback(req) as HttpResponse;
		}
		return HttpResponse(status: 404, statusText: 'Not Found', body: 'Not Found');
	}
}
