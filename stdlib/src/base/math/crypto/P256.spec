#! Package base:math:crypto
#! Pure-Spec NIST P-256 (secp256r1 / prime256v1) ECDSA signing and verification
#! (FIPS 186-4, SEC1, ASN.1 DER encoding for TLS 1.3 ecdsa_secp256r1_sha256).

Class is P256{
	replace [String] is namespace: ['base', 'math', 'crypto'];

	merge [[String]] is using: [
		['base', 'math', 'crypto', as CryptoRandom()],
		['base', 'math', 'crypto', as Sha256()],
		['base', 'struct', Array]
	];

	# 256-bit unsigned integers are represented as 16 little-endian 16-bit limbs (0..65535).
	# Prime p = 2^256 - 2^224 + 2^192 + 2^96 - 1
	#   0xFFFFFFFF_00000001_00000000_00000000_00000000_FFFFFFFF_FFFFFFFF_FFFFFFFF
	local Function of Array of Int is curveP(){
		return Array([
			65535, 65535, 65535, 65535, 65535, 65535, 0, 0,
			0, 0, 0, 0, 1, 0, 65535, 65535
		]);
	}

	# Group order n = 0xFFFFFFFF_00000000_FFFFFFFF_FFFFFFFF_BCE6FAAD_A7179E84_F3B9CAC2_FC632551
	local Function of Array of Int is curveN(){
		return Array([
			9553, 64611, 51906, 62393, 40580, 42775, 64173, 48358,
			65535, 65535, 65535, 65535, 0, 0, 65535, 65535
		]);
	}

	# Curve parameter b = 0x5AC635D8_AA3A93E7_B3EBBD55_769886BC_651D06B0_CC53B0F6_3BCE3C3E_27D2604B
	# Generator Gx = 0x6B17D1F2_E12C4247_F8BCE6E5_63A440F2_77037D81_2DEB33A0_F4A13945_D898C296
	local Function of Array of Int is curveGx(){
		return Array([
			49814, 55448, 14661, 62625, 13216, 11755, 32129, 30467,
			16626, 25508, 59109, 63676, 16967, 57644, 53746, 27415
		]);
	}

	# Generator Gy = 0x4FE342E2_FE1A7F9B_8EE7EB4A_7C0F9E16_2BCE3357_6B315ECE_CBB64068_37BF51F5
	local Function of Array of Int is curveGy(){
		return Array([
			20981, 14271, 16488, 52150, 24270, 27441, 13143, 11214,
			40470, 31759, 60234, 36583, 32667, 65050, 17122, 20451
		]);
	}

	local Function of Array of Int is zero256(){
		return Array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
	}

	local Function of Array of Int is one256(){
		return Array([1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
	}

	local Function of Boolean is isZero(Array of Int is a){
		local Int is i: 0;
		while { i < 16 } {
			if { a:get(index: i, default: 0) != 0 } then { return false; }
			i: i + 1;
		}
		return true;
	}

	local Function of Int is cmp256(Array of Int is a, Array of Int is b){
		local Int is i: 15;
		while { i >= 0 } {
			local Int is av: a:get(index: i, default: 0);
			local Int is bv: b:get(index: i, default: 0);
			if { av < bv } then { return -1; }
			if { av > bv } then { return 1; }
			i: i - 1;
		}
		return 0;
	}

	local Function of Array of Int is bytesToLimbs(Array of Int is be32){
		local Array of Int is out: zero256();
		local Int is n: be32:length();
		local Int is i: 0;
		while { i < 16 } {
			local Int is hiIdx: n - 2 - i * 2;
			local Int is loIdx: n - 1 - i * 2;
			local Int is hi: if({ hiIdx >= 0 && hiIdx < n }, { be32:get(index: hiIdx, default: 0) & 255 }, { 0 });
			local Int is lo: if({ loIdx >= 0 && loIdx < n }, { be32:get(index: loIdx, default: 0) & 255 }, { 0 });
			out:set(index: i, item: (hi << 8) | lo);
			i: i + 1;
		}
		return out;
	}

	local Function of Array of Int is limbsToBytes(Array of Int is a){
		local Array of Int is out: Array();
		local Int is i: 15;
		while { i >= 0 } {
			local Int is w: a:get(index: i, default: 0);
			out:add(item: (w >> 8) & 255);
			out:add(item: w & 255);
			i: i - 1;
		}
		return out;
	}

	local Function of Array of Int is addRaw(Array of Int is a, Array of Int is b, Array of Int is carryOut){
		local Array of Int is out: zero256();
		local Int is carry: 0;
		local Int is i: 0;
		while { i < 16 } {
			local Int is s: a:get(index: i, default: 0) + b:get(index: i, default: 0) + carry;
			out:set(index: i, item: s & 65535);
			carry: s >> 16;
			i: i + 1;
		}
		carryOut:add(item: carry);
		return out;
	}

	local Function of Array of Int is subRaw(Array of Int is a, Array of Int is b, Array of Int is borrowOut){
		local Array of Int is out: zero256();
		local Int is borrow: 0;
		local Int is i: 0;
		while { i < 16 } {
			local Int is d: a:get(index: i, default: 0) - b:get(index: i, default: 0) - borrow;
			if { d < 0 } then {
				d: d + 65536;
				borrow: 1;
			} else {
				borrow: 0;
			}
			out:set(index: i, item: d & 65535);
			i: i + 1;
		}
		borrowOut:add(item: borrow);
		return out;
	}

	local Function of Array of Int is modAdd(Array of Int is a, Array of Int is b, Array of Int is m){
		local Array of Int is c: Array();
		local Array of Int is s: addRaw(a: a, b: b, carryOut: c);
		if { c:get(index: 0, default: 0) != 0 || cmp256(a: s, b: m) >= 0 } then {
			local Array of Int is br: Array();
			return subRaw(a: s, b: m, borrowOut: br);
		}
		return s;
	}

	local Function of Array of Int is modSub(Array of Int is a, Array of Int is b, Array of Int is m){
		local Array of Int is br: Array();
		local Array of Int is d: subRaw(a: a, b: b, borrowOut: br);
		if { br:get(index: 0, default: 0) != 0 } then {
			local Array of Int is c: Array();
			return addRaw(a: d, b: m, carryOut: c);
		}
		return d;
	}

	local Function of Array of Int is modDouble(Array of Int is a, Array of Int is m){
		return modAdd(a: a, b: a, m: m);
	}

	## Computes (a * b) mod m using 512-bit schoolbook multiply + bit-level reduction.
	local Function of Array of Int is modMul(Array of Int is a, Array of Int is b, Array of Int is m){
		local Array of Int is prod: Array();
		local Int is pi: 0;
		while { pi < 32 } { prod:add(item: 0); pi: pi + 1; }

		local Int is i: 0;
		while { i < 16 } {
			local Int is ai: a:get(index: i, default: 0);
			if { ai != 0 } then {
				local Int is carry: 0;
				local Int is j: 0;
				while { j < 16 } {
					local Int is v: prod:get(index: i + j, default: 0) + ai * b:get(index: j, default: 0) + carry;
					prod:set(index: i + j, item: v & 65535);
					carry: v >> 16;
					j: j + 1;
				}
				prod:set(index: i + 16, item: prod:get(index: i + 16, default: 0) + carry);
			}
			i: i + 1;
		}

		local Array of Int is rem: zero256();
		local Int is limb: 31;
		while { limb >= 0 } {
			local Int is w: prod:get(index: limb, default: 0);
			local Int is bit: 15;
			while { bit >= 0 } {
				local Int is carry: (w >> bit) & 1;
				local Int is k: 0;
				while { k < 16 } {
					local Int is next: (rem:get(index: k, default: 0) << 1) | carry;
					rem:set(index: k, item: next & 65535);
					carry: next >> 16;
					k: k + 1;
				}
				if { carry != 0 || cmp256(a: rem, b: m) >= 0 } then {
					local Array of Int is br: Array();
					rem: subRaw(a: rem, b: m, borrowOut: br);
				}
				bit: bit - 1;
			}
			limb: limb - 1;
		}
		return rem;
	}

	local Function of Array of Int is modPow(Array of Int is base, Array of Int is exp, Array of Int is m){
		local Array of Int is res: one256();
		local Array of Int is cur: base;
		local Int is limb: 0;
		while { limb < 16 } {
			local Int is w: exp:get(index: limb, default: 0);
			local Int is bit: 0;
			while { bit < 16 } {
				if { ((w >> bit) & 1) != 0 } then {
					res: modMul(a: res, b: cur, m: m);
				}
				cur: modMul(a: cur, b: cur, m: m);
				bit: bit + 1;
			}
			limb: limb + 1;
		}
		return res;
	}

	## Modular inverse via Fermat's Little Theorem: a^(m-2) mod m (m is prime).
	local Function of Array of Int is modInv(Array of Int is a, Array of Int is m){
		local Array of Int is two: Array([2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
		local Array of Int is br: Array();
		local Array of Int is exp: subRaw(a: m, b: two, borrowOut: br);
		return modPow(base: a, exp: exp, m: m);
	}

	## Jacobian point doubling for a = -3 on P-256: returns [X3, Y3, Z3].
	local Function of Array of Array of Int is pointDouble(Array of Array of Int is pt, Array of Int is p){
		local Array of Int is x1: pt:get(index: 0);
		local Array of Int is y1: pt:get(index: 1);
		local Array of Int is z1: pt:get(index: 2);
		if { isZero(a: z1) || isZero(a: y1) } then {
			return Array([one256(), one256(), zero256()]);
		}
		local Array of Int is delta: modMul(a: z1, b: z1, m: p);
		local Array of Int is gamma: modMul(a: y1, b: y1, m: p);
		local Array of Int is beta: modMul(a: x1, b: gamma, m: p);
		# alpha = 3 * (X1 - delta) * (X1 + delta)
		local Array of Int is t1: modSub(a: x1, b: delta, m: p);
		local Array of Int is t2: modAdd(a: x1, b: delta, m: p);
		local Array of Int is prod: modMul(a: t1, b: t2, m: p);
		local Array of Int is alpha: modAdd(a: modDouble(a: prod, m: p), b: prod, m: p);

		local Array of Int is beta4: modDouble(a: modDouble(a: beta, m: p), m: p);
		local Array of Int is beta8: modDouble(a: beta4, m: p);
		local Array of Int is x3: modSub(a: modMul(a: alpha, b: alpha, m: p), b: beta8, m: p);

		local Array of Int is y1z1: modMul(a: y1, b: z1, m: p);
		local Array of Int is z3: modDouble(a: y1z1, m: p);

		local Array of Int is g2: modMul(a: gamma, b: gamma, m: p);
		local Array of Int is g8: modDouble(a: modDouble(a: modDouble(a: g2, m: p), m: p), m: p);
		local Array of Int is y3: modSub(a: modMul(a: alpha, b: modSub(a: beta4, b: x3, m: p), m: p), b: g8, m: p);
		return Array([x3, y3, z3]);
	}

	## Jacobian point addition P + Q: returns [X3, Y3, Z3].
	local Function of Array of Array of Int is pointAdd(Array of Array of Int is pt1, Array of Array of Int is pt2, Array of Int is p){
		local Array of Int is x1: pt1:get(index: 0);
		local Array of Int is y1: pt1:get(index: 1);
		local Array of Int is z1: pt1:get(index: 2);
		local Array of Int is x2: pt2:get(index: 0);
		local Array of Int is y2: pt2:get(index: 1);
		local Array of Int is z2: pt2:get(index: 2);
		if { isZero(a: z1) } then { return pt2; }
		if { isZero(a: z2) } then { return pt1; }

		local Array of Int is z1z1: modMul(a: z1, b: z1, m: p);
		local Array of Int is z2z2: modMul(a: z2, b: z2, m: p);
		local Array of Int is u1: modMul(a: x1, b: z2z2, m: p);
		local Array of Int is u2: modMul(a: x2, b: z1z1, m: p);
		local Array of Int is s1: modMul(a: y1, b: modMul(a: z2, b: z2z2, m: p), m: p);
		local Array of Int is s2: modMul(a: y2, b: modMul(a: z1, b: z1z1, m: p), m: p);

		local Array of Int is h: modSub(a: u2, b: u1, m: p);
		local Array of Int is r: modSub(a: s2, b: s1, m: p);
		if { isZero(a: h) } then {
			if { isZero(a: r) } then {
				return pointDouble(pt: pt1, p: p);
			}
			return Array([one256(), one256(), zero256()]);
		}

		local Array of Int is hh: modMul(a: h, b: h, m: p);
		local Array of Int is hhh: modMul(a: h, b: hh, m: p);
		local Array of Int is v: modMul(a: u1, b: hh, m: p);
		local Array of Int is x3: modSub(a: modSub(a: modMul(a: r, b: r, m: p), b: hhh, m: p), b: modDouble(a: v, m: p), m: p);
		local Array of Int is y3: modSub(a: modMul(a: r, b: modSub(a: v, b: x3, m: p), m: p), b: modMul(a: s1, b: hhh, m: p), m: p);
		local Array of Int is z3: modMul(a: modMul(a: z1, b: z2, m: p), b: h, m: p);
		return Array([x3, y3, z3]);
	}

	local Function of Array of Array of Int is scalarMult(Array of Int is scalar, Array of Array of Int is basePt, Array of Int is p){
		local Array of Array of Int is acc: Array([one256(), one256(), zero256()]);
		local Array of Array of Int is addend: basePt;
		local Int is limb: 0;
		while { limb < 16 } {
			local Int is w: scalar:get(index: limb, default: 0);
			local Int is bit: 0;
			while { bit < 16 } {
				if { ((w >> bit) & 1) != 0 } then {
					acc: pointAdd(pt1: acc, pt2: addend, p: p);
				}
				addend: pointDouble(pt: addend, p: p);
				bit: bit + 1;
			}
			limb: limb + 1;
		}
		return acc;
	}

	local Function of Array of Array of Int is toAffine(Array of Array of Int is pt, Array of Int is p){
		local Array of Int is z: pt:get(index: 2);
		if { isZero(a: z) } then {
			return Array([zero256(), zero256()]);
		}
		local Array of Int is zInv: modInv(a: z, m: p);
		local Array of Int is zInv2: modMul(a: zInv, b: zInv, m: p);
		local Array of Int is zInv3: modMul(a: zInv2, b: zInv, m: p);
		local Array of Int is x: modMul(a: pt:get(index: 0), b: zInv2, m: p);
		local Array of Int is y: modMul(a: pt:get(index: 1), b: zInv3, m: p);
		return Array([x, y]);
	}

	local Function of Array of Int is reduceMod(Array of Int is x, Array of Int is m){
		local Array of Int is r: x;
		while { cmp256(a: r, b: m) >= 0 } {
			local Array of Int is br: Array();
			r: subRaw(a: r, b: m, borrowOut: br);
		}
		return r;
	}

	## Derives the 65-byte uncompressed SEC1 public key (`0x04 || X || Y`) from a 32-byte [privKey].
	Function of Array of Int is publicKey(Array of Int is privKey){
		local Array of Int is p: curveP();
		local Array of Int is d: bytesToLimbs(be32: privKey);
		local Array of Array of Int is gen: Array([curveGx(), curveGy(), one256()]);
		local Array of Array of Int is q: toAffine(pt: scalarMult(scalar: d, basePt: gen, p: p), p: p);
		local Array of Int is xBytes: limbsToBytes(a: q:get(index: 0));
		local Array of Int is yBytes: limbsToBytes(a: q:get(index: 1));
		local Array of Int is out: Array([4]);
		local Int is i: 0;
		while { i < 32 } { out:add(item: xBytes:get(index: i, default: 0)); i: i + 1; }
		i: 0;
		while { i < 32 } { out:add(item: yBytes:get(index: i, default: 0)); i: i + 1; }
		return out;
	}

	## Signs [msg] with SHA-256 + ECDSA P-256 using 32-byte [privKey], returning 64-byte `r || s`.
	Function of Array of Int is signRaw(Array of Int is privKey, Array of Int is msg){
		local Array of Int is p: curveP();
		local Array of Int is n: curveN();
		local Array of Int is d: reduceMod(x: bytesToLimbs(be32: privKey), m: n);
		local Array of Int is hashBytes: Sha256:digest(data: msg);
		local Array of Int is z: reduceMod(x: bytesToLimbs(be32: hashBytes), m: n);
		local Array of Array of Int is gen: Array([curveGx(), curveGy(), one256()]);

		local Int is attempt: 0;
		while { attempt < 16 } {
			# Hedged nonce: HMAC-SHA256(privKey, hash || 32-byte CSPRNG)
			local Array of Int is seedIn: Array();
			local Int is si: 0;
			while { si < 32 } { seedIn:add(item: hashBytes:get(index: si, default: 0)); si: si + 1; }
			local Array of Int is rnd: CryptoRandom:bytes(count: 32);
			si: 0;
			while { si < 32 } { seedIn:add(item: rnd:get(index: si, default: 0)); si: si + 1; }
			local Array of Int is kBytes: Sha256:hmac(key: privKey, msg: seedIn);
			local Array of Int is k: reduceMod(x: bytesToLimbs(be32: kBytes), m: n);

			if { !isZero(a: k) } then {
				local Array of Array of Int is rPt: toAffine(pt: scalarMult(scalar: k, basePt: gen, p: p), p: p);
				local Array of Int is r: reduceMod(x: rPt:get(index: 0), m: n);
				if { !isZero(a: r) } then {
					local Array of Int is kInv: modInv(a: k, m: n);
					local Array of Int is rd: modMul(a: r, b: d, m: n);
					local Array of Int is s: modMul(a: kInv, b: modAdd(a: z, b: rd, m: n), m: n);
					if { !isZero(a: s) } then {
						local Array of Int is rOut: limbsToBytes(a: r);
						local Array of Int is sOut: limbsToBytes(a: s);
						local Array of Int is sig: Array();
						local Int is i: 0;
						while { i < 32 } { sig:add(item: rOut:get(index: i, default: 0)); i: i + 1; }
						i: 0;
						while { i < 32 } { sig:add(item: sOut:get(index: i, default: 0)); i: i + 1; }
						return sig;
					}
				}
			}
			attempt: attempt + 1;
		}
		return Array();
	}

	local Function of Array of Int is encodeDerInt(Array of Int is val32){
		local Int is start: 0;
		while { start < 31 && val32:get(index: start, default: 0) == 0 } {
			start: start + 1;
		}
		local Array of Int is body: Array();
		if { (val32:get(index: start, default: 0) & 128) != 0 } then {
			body:add(item: 0);
		}
		local Int is i: start;
		while { i < 32 } {
			body:add(item: val32:get(index: i, default: 0) & 255);
			i: i + 1;
		}
		local Array of Int is out: Array([2, body:length() & 255]);
		i: 0;
		while { i < body:length() } { out:add(item: body:get(index: i, default: 0)); i: i + 1; }
		return out;
	}

	## Encodes 32-byte [r32] and [s32] into an ASN.1 DER `SEQUENCE { INTEGER r, INTEGER s }`.
	Function of Array of Int is encodeDerSig(Array of Int is r32, Array of Int is s32){
		local Array of Int is rDer: encodeDerInt(val32: r32);
		local Array of Int is sDer: encodeDerInt(val32: s32);
		local Int is seqLen: rDer:length() + sDer:length();
		local Array of Int is out: Array([48, seqLen & 255]);
		local Int is i: 0;
		while { i < rDer:length() } { out:add(item: rDer:get(index: i, default: 0)); i: i + 1; }
		i: 0;
		while { i < sDer:length() } { out:add(item: sDer:get(index: i, default: 0)); i: i + 1; }
		return out;
	}

	## Signs [msg] with SHA-256 + ECDSA P-256 and returns an ASN.1 DER signature
	## suitable for TLS 1.3 `ecdsa_secp256r1_sha256` (0x0403).
	Function of Array of Int is signDer(Array of Int is privKey, Array of Int is msg){
		local Array of Int is raw: signRaw(privKey: privKey, msg: msg);
		if { raw:length() != 64 } then { return Array(); }
		local Array of Int is r32: Array();
		local Array of Int is s32: Array();
		local Int is i: 0;
		while { i < 32 } { r32:add(item: raw:get(index: i, default: 0)); i: i + 1; }
		while { i < 64 } { s32:add(item: raw:get(index: i, default: 0)); i: i + 1; }
		return encodeDerSig(r32: r32, s32: s32);
	}

	## Decodes an ASN.1 DER ECDSA signature into 64-byte `r || s`, or returns empty on invalid DER.
	Function of Array of Int is decodeDerSig(Array of Int is der){
		if { der:length() < 8 || der:get(index: 0, default: 0) != 48 } then { return Array(); }
		local Int is pos: 2;
		if { der:get(index: pos, default: 0) != 2 } then { return Array(); }
		local Int is rLen: der:get(index: pos + 1, default: 0);
		pos: pos + 2;
		if { pos + rLen + 2 > der:length() } then { return Array(); }
		local Array of Int is rPad: Array();
		local Int is rStart: pos;
		if { rLen == 33 && der:get(index: rStart, default: 0) == 0 } then {
			rStart: rStart + 1;
			rLen: 32;
		}
		if { rLen > 32 } then { return Array(); }
		local Int is z1: 0;
		while { z1 < (32 - rLen) } { rPad:add(item: 0); z1: z1 + 1; }
		local Int is i: 0;
		while { i < rLen } { rPad:add(item: der:get(index: rStart + i, default: 0) & 255); i: i + 1; }
		pos: rStart + rLen;

		if { der:get(index: pos, default: 0) != 2 } then { return Array(); }
		local Int is sLen: der:get(index: pos + 1, default: 0);
		pos: pos + 2;
		if { pos + sLen > der:length() } then { return Array(); }
		local Int is sStart: pos;
		if { sLen == 33 && der:get(index: sStart, default: 0) == 0 } then {
			sStart: sStart + 1;
			sLen: 32;
		}
		if { sLen > 32 } then { return Array(); }
		local Int is z2: 0;
		while { z2 < (32 - sLen) } { rPad:add(item: 0); z2: z2 + 1; }
		i: 0;
		while { i < sLen } { rPad:add(item: der:get(index: sStart + i, default: 0) & 255); i: i + 1; }
		return rPad;
	}

	## Verifies a 64-byte raw `r || s` ECDSA P-256 signature on [msg] against 65-byte uncompressed [pubKey].
	Function of Boolean is verifyRaw(Array of Int is pubKey, Array of Int is msg, Array of Int is sig64){
		if { pubKey:length() != 65 || pubKey:get(index: 0, default: 0) != 4 || sig64:length() != 64 } then {
			return false;
		}
		local Array of Int is p: curveP();
		local Array of Int is n: curveN();

		local Array of Int is rBytes: Array();
		local Array of Int is sBytes: Array();
		local Array of Int is qxBytes: Array();
		local Array of Int is qyBytes: Array();
		local Int is i: 0;
		while { i < 32 } {
			rBytes:add(item: sig64:get(index: i, default: 0));
			sBytes:add(item: sig64:get(index: 32 + i, default: 0));
			qxBytes:add(item: pubKey:get(index: 1 + i, default: 0));
			qyBytes:add(item: pubKey:get(index: 33 + i, default: 0));
			i: i + 1;
		}

		local Array of Int is r: bytesToLimbs(be32: rBytes);
		local Array of Int is s: bytesToLimbs(be32: sBytes);
		if { isZero(a: r) || isZero(a: s) || cmp256(a: r, b: n) >= 0 || cmp256(a: s, b: n) >= 0 } then {
			return false;
		}

		local Array of Int is z: reduceMod(x: bytesToLimbs(be32: Sha256:digest(data: msg)), m: n);
		local Array of Int is w: modInv(a: s, m: n);
		local Array of Int is u1: modMul(a: z, b: w, m: n);
		local Array of Int is u2: modMul(a: r, b: w, m: n);

		local Array of Array of Int is gen: Array([curveGx(), curveGy(), one256()]);
		local Array of Array of Int is qPt: Array([bytesToLimbs(be32: qxBytes), bytesToLimbs(be32: qyBytes), one256()]);
		local Array of Array of Int is p1: scalarMult(scalar: u1, basePt: gen, p: p);
		local Array of Array of Int is p2: scalarMult(scalar: u2, basePt: qPt, p: p);
		local Array of Array of Int is sum: pointAdd(pt1: p1, pt2: p2, p: p);
		if { isZero(a: sum:get(index: 2)) } then { return false; }

		local Array of Array of Int is aff: toAffine(pt: sum, p: p);
		local Array of Int is v: reduceMod(x: aff:get(index: 0), m: n);
		return cmp256(a: v, b: r) == 0;
	}

	## Verifies an ASN.1 DER ECDSA P-256 signature on [msg] against 65-byte uncompressed [pubKey].
	Function of Boolean is verifyDer(Array of Int is pubKey, Array of Int is msg, Array of Int is derSig){
		local Array of Int is raw: decodeDerSig(der: derSig);
		if { raw:length() != 64 } then { return false; }
		return verifyRaw(pubKey: pubKey, msg: msg, sig64: raw);
	}
}
