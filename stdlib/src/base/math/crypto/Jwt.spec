#! Package base:math:crypto
#! RFC 7519 JSON Web Token (JWT) signing and verification for HS256 and EdDSA.

Class is Jwt{
	replace [String] is namespace: ['base', 'math', 'crypto'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', JsonError],
		['base', 'data', as Json()],
		['base', 'math', 'crypto', CryptoError],
		['base', 'math', 'crypto', as Base64Url()],
		['base', 'math', 'crypto', as CryptoRandom()],
		['base', 'math', 'crypto', as Ed25519()],
		['base', 'math', 'crypto', as Sha256()],
		['base', 'struct', Array]
	];

	local Function of Array of Int is strToBytes(String is text){
		local Array of Int is out: Array();
		local Int is i: 0;
		while { i < text:byteLength() } {
			out:add(item: text:byteAt(index: i, default: 0) & 255);
			i: i + 1;
		}
		return out;
	}

	local Function of Result[Map of Any, CryptoError] is validateTimeClaims(Map of Any is payload, Int is nowEpochSec){
		if { nowEpochSec > 0 } then {
			if { payload:has(key: 'exp') } then {
				local Int is exp: Json:getInt(obj: payload, key: 'exp', default: 0);
				if { nowEpochSec >= exp } then {
					return Result:Err(error: SpecError(kind: CryptoError:TOKEN_EXPIRED, description: 'JWT token has expired'));
				}
			}
			if { payload:has(key: 'nbf') } then {
				local Int is nbf: Json:getInt(obj: payload, key: 'nbf', default: 0);
				if { nowEpochSec < nbf } then {
					return Result:Err(error: SpecError(kind: CryptoError:TOKEN_NOT_YET_VALID, description: 'JWT token is not yet valid'));
				}
			}
		}
		return Result:Ok(value: payload);
	}

	local Function of Result[Map of Any, CryptoError] is parseJsonSegment(String is b64Part){
		local String is jsonStr: Base64Url:decodeString(text: b64Part);
		local Map of Any is parsed: Map();
		local String is errMsg: '';
		match Json:parseMapResult(text: jsonStr) when [
			Result:Ok: local Function(Map of Any is m){ parsed: m; },
			Result:Err: local Function(SpecError of JsonError is e){ errMsg: e:description; }
		];
		if { errMsg != '' } then {
			return Result:Err(error: SpecError(kind: CryptoError:INVALID_FORMAT, description: "Invalid JWT JSON segment: {{errMsg}}"));
		}
		return Result:Ok(value: parsed);
	}

	## Signs [claims] as an HS256 (HMAC-SHA256) JWT using [secret].
	Function of String is signHs256(Map of Any is claims, String is secret){
		local Map of Any is hdr: (table: ['alg': 'HS256', 'typ': 'JWT']);
		local String is hdrB64: Base64Url:encodeString(text: Json:stringify(value: hdr));
		local String is payB64: Base64Url:encodeString(text: Json:stringify(value: claims));
		local String is signingInput: "{{hdrB64}}.{{payB64}}";
		local Array of Int is sig: Sha256:hmac(key: strToBytes(text: secret), msg: strToBytes(text: signingInput));
		local String is sigB64: Base64Url:encode(data: sig);
		return "{{signingInput}}.{{sigB64}}";
	}

	## Verifies an HS256 JWT [token] against [secret], checking `exp`/`nbf` when [nowEpochSec] > 0.
	Function of Result[Map of Any, CryptoError] is verifyHs256(String is token, String is secret, Int is nowEpochSec: 0){
		local Array of String is parts: token:split(delimiter: '.');
		if { parts:length() != 3 } then {
			return Result:Err(error: SpecError(kind: CryptoError:INVALID_FORMAT, description: 'JWT must have 3 dot-separated segments'));
		}
		local String is hdrB64: parts:get(index: 0, default: '');
		local String is payB64: parts:get(index: 1, default: '');
		local String is sigB64: parts:get(index: 2, default: '');

		local Map of Any is hdr: parseJsonSegment(b64Part: hdrB64):try();
		local String is alg: Json:getString(obj: hdr, key: 'alg');
		if { alg != 'HS256' } then {
			return Result:Err(error: SpecError(kind: CryptoError:UNSUPPORTED_ALG, description: "Expected alg HS256, got {{alg}}"));
		}

		local String is signingInput: "{{hdrB64}}.{{payB64}}";
		local Array of Int is expected: Sha256:hmac(key: strToBytes(text: secret), msg: strToBytes(text: signingInput));
		local Array of Int is actual: Base64Url:decode(text: sigB64);
		if { !CryptoRandom:constantTimeEquals(a: actual, b: expected) } then {
			return Result:Err(error: SpecError(kind: CryptoError:INVALID_SIGNATURE, description: 'JWT HS256 signature mismatch'));
		}

		local Map of Any is payload: parseJsonSegment(b64Part: payB64):try();
		return validateTimeClaims(payload: payload, nowEpochSec: nowEpochSec);
	}

	## Signs [claims] as an EdDSA (Ed25519) JWT using a 32-byte [ed25519Seed].
	Function of String is signEdDsa(Map of Any is claims, Array of Int is ed25519Seed){
		local Map of Any is hdr: (table: ['alg': 'EdDSA', 'typ': 'JWT']);
		local String is hdrB64: Base64Url:encodeString(text: Json:stringify(value: hdr));
		local String is payB64: Base64Url:encodeString(text: Json:stringify(value: claims));
		local String is signingInput: "{{hdrB64}}.{{payB64}}";
		local Array of Int is sig: Ed25519:sign(seed: ed25519Seed, msg: strToBytes(text: signingInput));
		local String is sigB64: Base64Url:encode(data: sig);
		return "{{signingInput}}.{{sigB64}}";
	}

	## Verifies an EdDSA (Ed25519) JWT [token] against a 32-byte [ed25519PubKey],
	## checking `exp`/`nbf` when [nowEpochSec] > 0.
	Function of Result[Map of Any, CryptoError] is verifyEdDsa(
		String is token,
		Array of Int is ed25519PubKey,
		Int is nowEpochSec: 0
	){
		local Array of String is parts: token:split(delimiter: '.');
		if { parts:length() != 3 } then {
			return Result:Err(error: SpecError(kind: CryptoError:INVALID_FORMAT, description: 'JWT must have 3 dot-separated segments'));
		}
		local String is hdrB64: parts:get(index: 0, default: '');
		local String is payB64: parts:get(index: 1, default: '');
		local String is sigB64: parts:get(index: 2, default: '');

		local Map of Any is hdr: parseJsonSegment(b64Part: hdrB64):try();
		local String is alg: Json:getString(obj: hdr, key: 'alg');
		if { alg != 'EdDSA' } then {
			return Result:Err(error: SpecError(kind: CryptoError:UNSUPPORTED_ALG, description: "Expected alg EdDSA, got {{alg}}"));
		}

		local String is signingInput: "{{hdrB64}}.{{payB64}}";
		local Array of Int is sig: Base64Url:decode(text: sigB64);
		if { !Ed25519:verify(pubKey: ed25519PubKey, msg: strToBytes(text: signingInput), sig: sig) } then {
			return Result:Err(error: SpecError(kind: CryptoError:INVALID_SIGNATURE, description: 'JWT EdDSA signature invalid'));
		}

		local Map of Any is payload: parseJsonSegment(b64Part: payB64):try();
		return validateTimeClaims(payload: payload, nowEpochSec: nowEpochSec);
	}

	## Decodes a JWT payload without verifying its signature (for key lookup or debugging only).
	Function of Result[Map of Any, CryptoError] is decodePayload(String is token){
		local Array of String is parts: token:split(delimiter: '.');
		if { parts:length() != 3 } then {
			return Result:Err(error: SpecError(kind: CryptoError:INVALID_FORMAT, description: 'JWT must have 3 dot-separated segments'));
		}
		return parseJsonSegment(b64Part: parts:get(index: 1, default: ''));
	}
}
