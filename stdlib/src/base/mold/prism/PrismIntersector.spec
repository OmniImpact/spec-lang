#! Package base:mold:prism
#! Ray-primitive and ray-scene intersection functions operating on [base:mold:topo] geometry.

## Stateless ray intersector supporting [Plane3], [Box3], [Wedge3], and full [SceneTopology] queries.
Class is PrismIntersector{
	replace [String] is namespace: ['base', 'mold', 'prism'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'mold', 'prism', [HitRecord, Ray3]],
		['base', 'mold', 'topo', [Box3, Plane3, SceneTopology, Vec3, Wedge3]],
		['base', 'sys', [as Mem(), as Simd()]]
	];

	## Intersects [ray] against [plane] within `[tMin, tMax]`.
	held Function of HitRecord is intersectPlane(Ray3 is ray, Plane3 is plane, Float is tMin: 0.001, Float is tMax: 10000.0){
		local Vec3 is n: plane:normal:normalize();
		if { n:lengthSq() < 0.0001 } then { return HitRecord(); }
		local Float is denom: ray:dir:dot(other: n);
		if { Math:abs(value: denom) <= 0.00001 } then { return HitRecord(); }
		local Float is t: plane:origin:sub(other: ray:origin):dot(other: n) / denom;
		if { t < tMin || t > tMax } then { return HitRecord(); }
		local Vec3 is pt: ray:at(t: t);
		if { !plane:infinite } then {
			local Vec3 is upRef: if({ Math:abs(value: n:y) < 0.9 }, { Vec3(x: 0.0, y: 1.0, z: 0.0) }, { Vec3(x: 0.0, y: 0.0, z: 1.0) });
			local Vec3 is uAxis: upRef:cross(other: n):normalize();
			local Vec3 is vAxis: n:cross(other: uAxis):normalize();
			local Vec3 is rel: pt:sub(other: plane:origin);
			if { Math:abs(value: rel:dot(other: uAxis)) > plane:halfExtent ||
				Math:abs(value: rel:dot(other: vAxis)) > plane:halfExtent } then {
				return HitRecord();
			}
		}
		local Vec3 is outN: if({ denom < 0.0 }, { n }, { n:scale(s: -1.0) });
		return HitRecord(
			hit: true, t: t, point: pt, normal: outN, color: plane:color,
			reflection: plane:reflection, refraction: plane:refraction,
			specularity: plane:specularity, density: plane:density
		);
	}

	## Intersects [ray] against axis-aligned [box] within `[tMin, tMax]` using the slab method.
	held Function of HitRecord is intersectBox(Ray3 is ray, Box3 is box, Float is tMin: 0.001, Float is tMax: 10000.0){
		local Float is tNear: -1000000000.0;
		local Float is tFar: 1000000000.0;
		local Int is hitAxis: -1;
		local Float is hitSign: 1.0;
		local Int is farAxis: -1;
		local Float is farSign: 1.0;

		# X slab
		if { Math:abs(value: ray:dir:x) < 0.0000001 } then {
			if { ray:origin:x < box:min:x || ray:origin:x > box:max:x } then { return HitRecord(); }
		} else {
			local Float is invX: 1.0 / ray:dir:x;
			local Float is tx0: (box:min:x - ray:origin:x) * invX;
			local Float is tx1: (box:max:x - ray:origin:x) * invX;
			local Float is sx: -1.0;
			if { tx0 > tx1 } then {
				local Float is tmp: tx0;
				tx0: tx1;
				tx1: tmp;
				sx: 1.0;
			}
			if { tx0 > tNear } then { tNear: tx0; hitAxis: 0; hitSign: sx; }
			if { tx1 < tFar } then { tFar: tx1; farAxis: 0; farSign: -sx; }
			if { tNear > tFar } then { return HitRecord(); }
		}

		# Y slab
		if { Math:abs(value: ray:dir:y) < 0.0000001 } then {
			if { ray:origin:y < box:min:y || ray:origin:y > box:max:y } then { return HitRecord(); }
		} else {
			local Float is invY: 1.0 / ray:dir:y;
			local Float is ty0: (box:min:y - ray:origin:y) * invY;
			local Float is ty1: (box:max:y - ray:origin:y) * invY;
			local Float is sy: -1.0;
			if { ty0 > ty1 } then {
				local Float is tmp: ty0;
				ty0: ty1;
				ty1: tmp;
				sy: 1.0;
			}
			if { ty0 > tNear } then { tNear: ty0; hitAxis: 1; hitSign: sy; }
			if { ty1 < tFar } then { tFar: ty1; farAxis: 1; farSign: -sy; }
			if { tNear > tFar } then { return HitRecord(); }
		}

		# Z slab
		if { Math:abs(value: ray:dir:z) < 0.0000001 } then {
			if { ray:origin:z < box:min:z || ray:origin:z > box:max:z } then { return HitRecord(); }
		} else {
			local Float is invZ: 1.0 / ray:dir:z;
			local Float is tz0: (box:min:z - ray:origin:z) * invZ;
			local Float is tz1: (box:max:z - ray:origin:z) * invZ;
			local Float is sz: -1.0;
			if { tz0 > tz1 } then {
				local Float is tmp: tz0;
				tz0: tz1;
				tz1: tmp;
				sz: 1.0;
			}
			if { tz0 > tNear } then { tNear: tz0; hitAxis: 2; hitSign: sz; }
			if { tz1 < tFar } then { tFar: tz1; farAxis: 2; farSign: -sz; }
			if { tNear > tFar } then { return HitRecord(); }
		}

		local Float is tHit: -1.0;
		local Int is useAxis: -1;
		local Float is useSign: 1.0;
		if { hitAxis >= 0 && tNear >= tMin && tNear <= tMax } then {
			local Int is nearBit: (hitAxis * 2) + if({ hitSign > 0.0 }, { 0 }, { 1 });
			if { (box:faceMask & (1 << nearBit)) != 0 } then {
				tHit: tNear;
				useAxis: hitAxis;
				useSign: hitSign;
			}
		}
		if { useAxis < 0 && farAxis >= 0 && tFar >= tMin && tFar <= tMax } then {
			local Int is farBit: (farAxis * 2) + if({ farSign > 0.0 }, { 0 }, { 1 });
			if { (box:faceMask & (1 << farBit)) != 0 } then {
				tHit: tFar;
				useAxis: farAxis;
				useSign: farSign;
			}
		}
		if { useAxis < 0 } then { return HitRecord(); }
		local Vec3 is norm: if({ useAxis == 0 }, { Vec3(x: useSign, y: 0.0, z: 0.0) }, {
			if({ useAxis == 1 }, { Vec3(x: 0.0, y: useSign, z: 0.0) }, { Vec3(x: 0.0, y: 0.0, z: useSign) })
		});
		return HitRecord(
			hit: true, t: tHit, point: ray:at(t: tHit), normal: norm, color: box:color,
			reflection: box:reflection, refraction: box:refraction,
			specularity: box:specularity, density: box:density
		);
	}

	## Intersects [ray] against slanted [wedge] within `[tMin, tMax]` via convex 5-plane clipping in unit space.
	held Function of HitRecord is intersectWedge(Ray3 is ray, Wedge3 is wedge, Float is tMin: 0.001, Float is tMax: 10000.0){
		local Float is sx: wedge:max:x - wedge:min:x;
		local Float is sy: wedge:max:y - wedge:min:y;
		local Float is sz: wedge:max:z - wedge:min:z;
		if { sx <= 0.00001 || sy <= 0.00001 || sz <= 0.00001 } then { return HitRecord(); }

		local Float is ox0: (ray:origin:x - wedge:min:x) / sx;
		local Float is oy0: (ray:origin:y - wedge:min:y) / sy;
		local Float is oz0: (ray:origin:z - wedge:min:z) / sz;
		local Float is dx0: ray:dir:x / sx;
		local Float is dy0: ray:dir:y / sy;
		local Float is dz0: ray:dir:z / sz;

		local Vec3 is oLocal: wedge:invRotateVec(v: Vec3(x: ox0 - 0.5, y: oy0 - 0.5, z: oz0 - 0.5));
		local Vec3 is dLocal: wedge:invRotateVec(v: Vec3(x: dx0, y: dy0, z: dz0));
		local Float is ou: oLocal:x + 0.5;
		local Float is ov: oLocal:y + 0.5;
		local Float is ow: oLocal:z + 0.5;
		local Float is du: dLocal:x;
		local Float is dv: dLocal:y;
		local Float is dw: dLocal:z;

		local Float is tNear: -1000000000.0;
		local Float is tFar: 1000000000.0;
		local Int is hitFace: -1;
		local Vec3 is hitNorm: (x: 0.0, y: 1.0, z: 0.0);
		local Int is farFace: -1;
		local Vec3 is farNorm: (x: 0.0, y: 1.0, z: 0.0);

		# 5 convex half-spaces: -u <= 0, u - 1 <= 0, -v <= 0, -w <= 0, v + w - 1 <= 0
		local Int is f: 0;
		while { f < 5 } {
			local Float is num: 0.0;
			local Float is den: 0.0;
			local Vec3 is fn: ();
			if { f == 0 } then { num: ou; den: -du; fn: Vec3(x: -1.0, y: 0.0, z: 0.0); }
			else if { f == 1 } then { num: 1.0 - ou; den: du; fn: Vec3(x: 1.0, y: 0.0, z: 0.0); }
			else if { f == 2 } then { num: ov; den: -dv; fn: Vec3(x: 0.0, y: -1.0, z: 0.0); }
			else if { f == 3 } then { num: ow; den: -dw; fn: Vec3(x: 0.0, y: 0.0, z: -1.0); }
			else { num: 1.0 - (ov + ow); den: dv + dw; fn: Vec3(x: 0.0, y: 0.7071, z: 0.7071); }

			if { Math:abs(value: den) < 0.0000001 } then {
				if { num < 0.0 } then { return HitRecord(); }
			} else {
				local Float is tPlane: num / den;
				if { den < 0.0 } then {
					local Boolean is strictlyFurther: tPlane > tNear + 0.000001;
					local Boolean is visibleTie: (Math:abs(value: tPlane - tNear) <= 0.000001)
						&& (hitFace >= 0)
						&& ((wedge:faceMask & (1 << hitFace)) == 0)
						&& ((wedge:faceMask & (1 << f)) != 0);
					if { strictlyFurther || visibleTie } then {
						tNear: tPlane; hitNorm: fn; hitFace: f;
					}
				} else {
					if { tPlane < tFar } then { tFar: tPlane; farNorm: fn; farFace: f; }
				}
				if { tNear > tFar } then { return HitRecord(); }
			}
			f: f + 1;
		}

		local Float is tHit: -1.0;
		local Int is useFace: -1;
		local Vec3 is useNorm: ();
		if { hitFace >= 0 && tNear >= tMin && tNear <= tMax && (wedge:faceMask & (1 << hitFace)) != 0 } then {
			tHit: tNear;
			useFace: hitFace;
			useNorm: hitNorm;
		} else if { farFace >= 0 && tFar >= tMin && tFar <= tMax && (wedge:faceMask & (1 << farFace)) != 0 } then {
			tHit: tFar;
			useFace: farFace;
			useNorm: farNorm;
		}
		if { useFace < 0 } then { return HitRecord(); }
		local Vec3 is wn: wedge:rotateVec(v: useNorm);
		local Vec3 is worldN: Vec3(x: wn:x / sx, y: wn:y / sy, z: wn:z / sz):normalize();
		return HitRecord(
			hit: true, t: tHit, point: ray:at(t: tHit), normal: worldN, color: wedge:color,
			reflection: wedge:reflection, refraction: wedge:refraction,
			specularity: wedge:specularity, density: wedge:density
		);
	}

	local held Function of Boolean is isBetterHit(HitRecord is best, HitRecord is cand, Vec3 is rayDir){
		if { !cand:hit } then { return false; }
		if { !best:hit } then { return true; }
		if { cand:t < best:t - 0.0002 } then { return true; }
		if { Math:abs(value: cand:t - best:t) <= 0.0002 } then {
			return best:normal:dot(other: rayDir) > 0.0 && cand:normal:dot(other: rayDir) <= 0.0;
		}
		return false;
	}

	local held Function of HitRecord is intersectBoxesSimd(
		Ray3 is ray, SceneTopology is scene, HitRecord is curBest, Float is tMin, Float is curClosest
	){
		local HitRecord is best: curBest;
		local Float is closest: curClosest;
		local Int is bCount: scene:boxes:length();
		local Int is soa: scene:boxSoaAddr;
		local Int is groups: scene:boxSoaGroups;
		local Int is sc: scene:simdScratchAddr;
		local Float is invX: 1.0 / ray:dir:x;
		local Float is invY: 1.0 / ray:dir:y;
		local Float is invZ: 1.0 / ray:dir:z;
		# Scratch layout (9 x 32 bytes = 288 bytes): 0=ox, 32=oy, 64=oz, 96=t0, 128=t1, 160=tNear, 192=tFar, 224=tmpA, 256=tmpB
		Simd:fill4(dst: sc + 0, val: ray:origin:x);
		Simd:fill4(dst: sc + 32, val: ray:origin:y);
		Simd:fill4(dst: sc + 64, val: ray:origin:z);
		times groups { (Int is g)
			local Int is gAddr: soa + g * 192;
			# X slab -> tNear (sc+160), tFar (sc+192)
			Simd:sub4(dst: sc + 96, a: gAddr + 0, b: sc + 0);
			Simd:scale4(dst: sc + 96, a: sc + 96, scalar: invX);
			Simd:sub4(dst: sc + 128, a: gAddr + 32, b: sc + 0);
			Simd:scale4(dst: sc + 128, a: sc + 128, scalar: invX);
			Simd:min4(dst: sc + 160, a: sc + 96, b: sc + 128);
			Simd:max4(dst: sc + 192, a: sc + 96, b: sc + 128);
			# Y slab
			Simd:sub4(dst: sc + 96, a: gAddr + 64, b: sc + 32);
			Simd:scale4(dst: sc + 96, a: sc + 96, scalar: invY);
			Simd:sub4(dst: sc + 128, a: gAddr + 96, b: sc + 32);
			Simd:scale4(dst: sc + 128, a: sc + 128, scalar: invY);
			Simd:min4(dst: sc + 224, a: sc + 96, b: sc + 128);
			Simd:max4(dst: sc + 256, a: sc + 96, b: sc + 128);
			Simd:max4(dst: sc + 160, a: sc + 160, b: sc + 224);
			Simd:min4(dst: sc + 192, a: sc + 192, b: sc + 256);
			# Z slab
			Simd:sub4(dst: sc + 96, a: gAddr + 128, b: sc + 64);
			Simd:scale4(dst: sc + 96, a: sc + 96, scalar: invZ);
			Simd:sub4(dst: sc + 128, a: gAddr + 160, b: sc + 64);
			Simd:scale4(dst: sc + 128, a: sc + 128, scalar: invZ);
			Simd:min4(dst: sc + 224, a: sc + 96, b: sc + 128);
			Simd:max4(dst: sc + 256, a: sc + 96, b: sc + 128);
			Simd:max4(dst: sc + 160, a: sc + 160, b: sc + 224);
			Simd:min4(dst: sc + 192, a: sc + 192, b: sc + 256);
			times 4 { (Int is k)
				local Int is bi: g * 4 + k;
				if { bi < bCount } then {
					local Float is tn: Mem:loadF64(ptr: sc + 160, byteOffset: k * 8);
					local Float is tf: Mem:loadF64(ptr: sc + 192, byteOffset: k * 8);
					if { tf >= tn && tf >= tMin && tn <= closest + 0.0002 } then {
						local HitRecord is h: PrismIntersector:intersectBox(
							ray: ray, box: scene:boxes:get(index: bi), tMin: tMin, tMax: closest + 0.0002
						);
						if { PrismIntersector:isBetterHit(best: best, cand: h, rayDir: ray:dir) } then {
							closest: h:t;
							best: h;
						}
					}
				}
			}
		}
		return best;
	}

	## Returns the closest hit of [ray] against all planes, boxes, and wedges in [scene].
	held Function of HitRecord is intersectScene(Ray3 is ray, SceneTopology is scene, Float is tMin: 0.001, Float is tMax: 10000.0){
		local HitRecord is best: ();
		local Float is closest: tMax;
		local Int is pCount: scene:planes:length();
		times pCount { (Int is i)
			local HitRecord is h: PrismIntersector:intersectPlane(
				ray: ray, plane: scene:planes:get(index: i), tMin: tMin, tMax: closest + 0.0002
			);
			if { PrismIntersector:isBetterHit(best: best, cand: h, rayDir: ray:dir) } then {
				closest: h:t;
				best: h;
			}
		}
		local Int is bCount: scene:boxes:length();
		local Boolean is canSimd: scene:boxSoaAddr != 0 && scene:boxSoaGroups > 0 && scene:simdScratchAddr != 0
			&& Math:abs(value: ray:dir:x) > 0.0000001
			&& Math:abs(value: ray:dir:y) > 0.0000001
			&& Math:abs(value: ray:dir:z) > 0.0000001;
		if { canSimd } then {
			best: PrismIntersector:intersectBoxesSimd(ray: ray, scene: scene, curBest: best, tMin: tMin, curClosest: closest);
			if { best:hit } then { closest: best:t; }
		} else {
			times bCount { (Int is i)
				local HitRecord is h: PrismIntersector:intersectBox(
					ray: ray, box: scene:boxes:get(index: i), tMin: tMin, tMax: closest + 0.0002
				);
				if { PrismIntersector:isBetterHit(best: best, cand: h, rayDir: ray:dir) } then {
					closest: h:t;
					best: h;
				}
			}
		}
		local Int is wCount: scene:wedges:length();
		times wCount { (Int is i)
			local HitRecord is h: PrismIntersector:intersectWedge(
				ray: ray, wedge: scene:wedges:get(index: i), tMin: tMin, tMax: closest + 0.0002
			);
			if { PrismIntersector:isBetterHit(best: best, cand: h, rayDir: ray:dir) } then {
				closest: h:t;
				best: h;
			}
		}
		return best;
	}
}
