#! Package base:mold:prism
#! Ray-primitive and ray-scene intersection functions operating on [base:mold:topo] geometry.

## Stateless ray intersector supporting [Plane3], [Box3], [Wedge3], and full [SceneTopology] queries.
Class is PrismIntersector{
	replace [String] is namespace: ['base', 'mold', 'prism'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'mold', 'prism', [HitRecord, Ray3]],
		['base', 'mold', 'topo', [Box3, Plane3, SceneTopology, Vec3, Wedge3]]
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

		local Float is tHit: tNear;
		local Int is useAxis: hitAxis;
		local Float is useSign: hitSign;
		if { tHit < tMin } then {
			tHit: tFar;
			useAxis: farAxis;
			useSign: farSign;
		}
		if { useAxis < 0 || tHit < tMin || tHit > tMax } then { return HitRecord(); }
		local Int is faceBit: (useAxis * 2) + if({ useSign > 0.0 }, { 0 }, { 1 });
		if { (box:faceMask & (1 << faceBit)) == 0 } then { return HitRecord(); }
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

		local Float is ov: if({ wedge:flipY }, { 1.0 - oy0 }, { oy0 });
		local Float is dv: if({ wedge:flipY }, { -dy0 }, { dy0 });
		local Int is r: ((wedge:rotYDeg % 360) + 360) % 360;
		local Float is ou: ox0;
		local Float is ow: oz0;
		local Float is du: dx0;
		local Float is dw: dz0;
		if { r == 90 } then {
			ou: 1.0 - oz0; ow: ox0; du: -dz0; dw: dx0;
		} else if { r == 180 } then {
			ou: 1.0 - ox0; ow: 1.0 - oz0; du: -dx0; dw: -dz0;
		} else if { r == 270 } then {
			ou: oz0; ow: 1.0 - ox0; du: dz0; dw: -dx0;
		}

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

		local Float is tHit: tNear;
		local Int is useFace: hitFace;
		local Vec3 is useNorm: hitNorm;
		if { tHit < tMin } then {
			tHit: tFar;
			useFace: farFace;
			useNorm: farNorm;
		}
		if { useFace < 0 || tHit < tMin || tHit > tMax } then { return HitRecord(); }
		if { (wedge:faceMask & (1 << useFace)) == 0 } then { return HitRecord(); }
		local Float is nx: useNorm:x;
		local Float is ny: if({ wedge:flipY }, { -useNorm:y }, { useNorm:y });
		local Float is nz: useNorm:z;
		local Float is wx: nx;
		local Float is wz: nz;
		if { r == 90 } then { wx: nz; wz: -nx; }
		else if { r == 180 } then { wx: -nx; wz: -nz; }
		else if { r == 270 } then { wx: -nz; wz: nx; }
		local Vec3 is worldN: Vec3(x: wx / sx, y: ny / sy, z: wz / sz):normalize();
		return HitRecord(
			hit: true, t: tHit, point: ray:at(t: tHit), normal: worldN, color: wedge:color,
			reflection: wedge:reflection, refraction: wedge:refraction,
			specularity: wedge:specularity, density: wedge:density
		);
	}

	## Returns the closest hit of [ray] against all planes, boxes, and wedges in [scene].
	held Function of HitRecord is intersectScene(Ray3 is ray, SceneTopology is scene, Float is tMin: 0.001, Float is tMax: 10000.0){
		local HitRecord is best: ();
		local Float is closest: tMax;
		local Int is pCount: scene:planes:length();
		times pCount { (Int is i)
			local HitRecord is h: PrismIntersector:intersectPlane(
				ray: ray, plane: scene:planes:get(index: i), tMin: tMin, tMax: closest
			);
			if { h:hit } then {
				closest: h:t;
				best: h;
			}
		}
		local Int is bCount: scene:boxes:length();
		times bCount { (Int is i)
			local HitRecord is h: PrismIntersector:intersectBox(
				ray: ray, box: scene:boxes:get(index: i), tMin: tMin, tMax: closest
			);
			if { h:hit } then {
				closest: h:t;
				best: h;
			}
		}
		local Int is wCount: scene:wedges:length();
		times wCount { (Int is i)
			local HitRecord is h: PrismIntersector:intersectWedge(
				ray: ray, wedge: scene:wedges:get(index: i), tMin: tMin, tMax: closest
			);
			if { h:hit } then {
				closest: h:t;
				best: h;
			}
		}
		return best;
	}
}
