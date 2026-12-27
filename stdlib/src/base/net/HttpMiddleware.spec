#! Package base:net
#! Reusable HTTP middleware factories (CORS, Bearer JWT auth, Gzip compression, body size guard).

Class is HttpMiddleware{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'compress', as Gzip()],
		['base', 'core', [Result, SpecError]],
		['base', 'math', 'crypto', CryptoError],
		['base', 'math', 'crypto', as Jwt()],
		['base', 'net', [HttpRequest, HttpResponse]],
		['base', 'struct', [Array, List]]
	];

	## Returns a CORS middleware that answers `OPTIONS` preflight requests with `204`
	## and attaches `Access-Control-*` headers to responses.
	Function of Function of HttpResponse(HttpRequest, Function) is cors(
		String is allowOrigin: '*',
		String is allowMethods: 'GET, POST, PUT, PATCH, DELETE, OPTIONS',
		String is allowHeaders: 'Content-Type, Authorization',
		Boolean is allowCredentials: false
	){
		return local Function of HttpResponse(HttpRequest is req, Function is next){
			local HttpResponse is resp: if({ req:method:toUpper() == 'OPTIONS' }, {
				HttpResponse:noContent()
			}, {
				next(req) as HttpResponse
			});
			resp:headers:set(key: 'Access-Control-Allow-Origin', value: allowOrigin);
			resp:headers:set(key: 'Access-Control-Allow-Methods', value: allowMethods);
			resp:headers:set(key: 'Access-Control-Allow-Headers', value: allowHeaders);
			if { allowCredentials } then {
				resp:headers:set(key: 'Access-Control-Allow-Credentials', value: 'true');
			}
			return resp;
		};
	}

	## Returns a Bearer HS256 JWT authentication middleware that stores verified claims
	## in `req:locals[localKey]` or rejects with `401 Unauthorized` JSON.
	Function of Function of HttpResponse(HttpRequest, Function) is bearerJwtHs256(
		String is secret,
		String is localKey: 'claims',
		Int is nowEpochSec: 0
	){
		return local Function of HttpResponse(HttpRequest is req, Function is next){
			local String is token: req:bearerToken();
			if { token == '' } then {
				return HttpResponse:errorJson(status: 401, message: 'Missing Bearer token');
			}
			local Map of Any is claims: Map();
			local String is errMsg: '';
			match Jwt:verifyHs256(token: token, secret: secret, nowEpochSec: nowEpochSec) when [
				Result:Ok: local Function(Map of Any is m){ claims: m; },
				Result:Err: local Function(SpecError of CryptoError is e){ errMsg: e:description; }
			];
			if { errMsg != '' } then {
				return HttpResponse:errorJson(status: 401, message: errMsg);
			}
			req:locals:set(key: localKey, value: claims);
			return next(req) as HttpResponse;
		};
	}

	## Returns a Gzip response-compression middleware that compresses responses of at least
	## [minBytes] bytes when the client sends `Accept-Encoding: gzip`.
	Function of Function of HttpResponse(HttpRequest, Function) is gzip(Int is minBytes: 256){
		return local Function of HttpResponse(HttpRequest is req, Function is next){
			local HttpResponse is resp: next(req) as HttpResponse;
			if { resp:body:byteLength() < minBytes } then { return resp; }
			if { resp:header(name: 'content-encoding') != '' } then { return resp; }
			local String is ae: req:header(name: 'accept-encoding'):toLower();
			if { !ae:contains(needle: 'gzip') } then { return resp; }
			local Array of Int is gzBytes: Gzip:compressString(text: resp:body);
			local [Byte] is out;
			local Int is i: 0;
			while { i < gzBytes:length() } {
				out:push((gzBytes:get(index: i, default: 0) & 255) as Byte);
				i: i + 1;
			}
			resp:body: out:toString();
			resp:headers:set(key: 'Content-Encoding', value: 'gzip');
			resp:headers:set(key: 'Vary', value: 'Accept-Encoding');
			return resp;
		};
	}

	## Returns a middleware that rejects request bodies exceeding [limit] bytes with `413`.
	Function of Function of HttpResponse(HttpRequest, Function) is maxBodyBytes(Int is limit){
		return local Function of HttpResponse(HttpRequest is req, Function is next){
			if { req:body:byteLength() > limit } then {
				return HttpResponse:errorJson(status: 413, message: 'Payload Too Large');
			}
			return next(req) as HttpResponse;
		};
	}
}
