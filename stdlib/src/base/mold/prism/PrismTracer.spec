#! Package base:mold:prism
#! Stateless CPU ray tracer rendering a [SceneTopology] from an [OrbitCamera] with basic alpha opacity support.

## CPU ray tracer supporting progressive 32x32 tile passes, 4x AA, sky/horizon gradients, planes, boxes, wedges, and opacity.
Class is PrismTracer{
	replace [String] is namespace: ['base', 'mold', 'prism'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'mold', 'prism', [HitRecord, OrbitCamera, PrismIntersector, Ray3]],
		['base', 'mold', 'topo', [Color3, Light3, SceneTopology, Vec3]],
		['base', 'sys', [as Mem(), as Simd()]]
	];

	## Evaluates the symmetric sky/horizon gradient [Color3] for unit direction [dir].
	held Function of Color3 is sampleSkyColor(Vec3 is dir, Color3 is sky, Color3 is horizon){
		local Float is inv: 1.0 - Math:abs(value: dir:y);
		local Float is band: inv * inv * inv;
		return sky:lerp(other: horizon, t: band);
	}

	## Evaluates the symmetric sky/horizon gradient ARGB color for unit direction [dir].
	held Function of Int is sampleSkyArgb(Vec3 is dir, Color3 is sky, Color3 is horizon){
		return PrismTracer:sampleSkyColor(dir: dir, sky: sky, horizon: horizon):toArgb(alpha: 255);
	}

	## Traces an iterative shadow ray from [origin] along unit [dir] up to [maxDist], returning RGB light transmittance.
	local held Function of Color3 is traceShadowTransmittance(Vec3 is origin, Vec3 is dir, Float is maxDist, SceneTopology is scene){
		local Float is tr: 1.0;
		local Float is tg: 1.0;
		local Float is tb: 1.0;
		local Vec3 is curOrig: origin;
		local Float is remDist: maxDist;
		local Int is step: 0;
		while { step < 6 && remDist > 0.002 && (tr > 0.01 || tg > 0.01 || tb > 0.01) } {
			local HitRecord is sh: PrismIntersector:intersectScene(
				ray: Ray3(origin: curOrig, dir: dir), scene: scene, tMin: 0.001, tMax: remDist
			);
			if { !sh:hit } then {
				return Color3(r: tr, g: tg, b: tb, a: 1.0);
			}
			local Boolean is exiting: dir:dot(other: sh:normal) > 0.0;
			if { exiting } then {
				local Float is dens: Math:clamp01(val: sh:density);
				local Float is keep: Math:exp(value: -(dens * sh:t * 0.6));
				local Float is absAmt: 1.0 - keep;
				tr: tr * (keep + absAmt * sh:color:r * 0.5);
				tg: tg * (keep + absAmt * sh:color:g * 0.5);
				tb: tb * (keep + absAmt * sh:color:b * 0.5);
			} else {
				local Float is op: Math:clamp01(val: sh:color:a);
				if { op >= 0.99 } then {
					return Color3(r: 0.0, g: 0.0, b: 0.0, a: 1.0);
				}
				local Float is pass: 1.0 - op;
				tr: tr * pass * (pass + op * sh:color:r);
				tg: tg * pass * (pass + op * sh:color:g);
				tb: tb * pass * (pass + op * sh:color:b);
			}
			remDist: remDist - sh:t - 0.002;
			curOrig: sh:point:add(other: dir:scale(s: 0.002));
			step: step + 1;
		}
		return Color3(r: tr, g: tg, b: tb, a: 1.0);
	}

	## Shades a surface [hit] with scene ambient lighting, shadowed diffuse + Blinn-Phong specular [Light3] sources, and horizon fog.
	held Function of Color3 is shadeHitColor(HitRecord is hit, SceneTopology is scene, Vec3 is viewDir: (x: 0.0, y: 0.0, z: -1.0)){
		local Float is lr: scene:ambientColor:r * scene:ambientIntensity;
		local Float is lg: scene:ambientColor:g * scene:ambientIntensity;
		local Float is lb: scene:ambientColor:b * scene:ambientIntensity;
		local Float is sr: 0.0;
		local Float is sg: 0.0;
		local Float is sb: 0.0;
		local Vec3 is vDir: viewDir:scale(s: -1.0):normalize();
		local Float is specK: Math:clamp01(val: hit:specularity);
		local Vec3 is shadowOrig: hit:point:add(other: hit:normal:scale(s: 0.005));
		local Int is lCount: scene:lights:length();
		times lCount { (Int is i)
			local Light3 is lt: scene:lights:get(index: i);
			local Vec3 is lDir: ();
			local Float is atten: 1.0;
			local Float is maxShadowDist: 4000.0;
			if { lt:directional } then {
				lDir: lt:position:normalize();
			} else {
				local Vec3 is diff: lt:position:sub(other: hit:point);
				local Float is distSq: diff:lengthSq();
				if { distSq > 0.0001 } then {
					local Float is dist: Math:sqrt(value: distSq);
					lDir: diff:scale(s: 1.0 / dist);
					atten: 1.0 / (1.0 + 0.0025 * distSq);
					maxShadowDist: dist - 0.01;
				}
			}
			local Float is ndotl: hit:normal:dot(other: lDir);
			if { ndotl > 0.0 && maxShadowDist > 0.002 } then {
				local Color3 is shVis: PrismTracer:traceShadowTransmittance(
					origin: shadowOrig, dir: lDir, maxDist: maxShadowDist, scene: scene
				);
				if { shVis:r > 0.005 || shVis:g > 0.005 || shVis:b > 0.005 } then {
					local Float is contrib: lt:intensity * ndotl * atten;
					lr: lr + lt:color:r * contrib * shVis:r;
					lg: lg + lt:color:g * contrib * shVis:g;
					lb: lb + lt:color:b * contrib * shVis:b;
					if { specK > 0.005 } then {
						local Vec3 is hVec: lDir:add(other: vDir):normalize();
						local Float is ndoth: hit:normal:dot(other: hVec);
						if { ndoth > 0.0 } then {
							local Float is p2: ndoth * ndoth;
							local Float is p4: p2 * p2;
							local Float is p8: p4 * p4;
							local Float is p32: p8 * p8 * p8 * p8;
							local Float is sVal: p32 * specK * lt:intensity * atten;
							sr: sr + lt:color:r * sVal * shVis:r;
							sg: sg + lt:color:g * sVal * shVis:g;
							sb: sb + lt:color:b * sVal * shVis:b;
						}
					}
				}
			}
		}
		local Color3 is lit: (
			r: Math:clamp01(val: hit:color:r * lr + sr),
			g: Math:clamp01(val: hit:color:g * lg + sg),
			b: Math:clamp01(val: hit:color:b * lb + sb),
			a: hit:color:a
		);
		local Float is fog: hit:t / (hit:t + 260.0);
		if { fog > 0.65 } then { fog: 0.65; }
		local Color3 is fogged: lit:lerp(other: scene:horizonColor, t: fog);
		return Color3(r: fogged:r, g: fogged:g, b: fogged:b, a: hit:color:a);
	}

	## Shades a surface [hit] into an opaque `0xFFRRGGBB` integer.
	held Function of Int is shadeHit(HitRecord is hit, SceneTopology is scene){
		return PrismTracer:shadeHitColor(hit: hit, scene: scene):toArgb(alpha: 255);
	}

	local held Function of Color3 is sampleReflection(HitRecord is hit, Vec3 is inDir, SceneTopology is scene){
		local Float is dn: inDir:dot(other: hit:normal);
		local Vec3 is reflDir: inDir:sub(other: hit:normal:scale(s: 2.0 * dn)):normalize();
		local Vec3 is rOrig: hit:point:add(other: hit:normal:scale(s: 0.02));
		local HitRecord is rHit: PrismIntersector:intersectScene(
			ray: Ray3(origin: rOrig, dir: reflDir), scene: scene, tMin: 0.005, tMax: 4000.0
		);
		if { rHit:hit } then {
			return PrismTracer:shadeHitColor(hit: rHit, scene: scene, viewDir: reflDir);
		}
		return PrismTracer:sampleSkyColor(dir: reflDir, sky: scene:skyColor, horizon: scene:horizonColor);
	}

	local held Function of Vec3 is refractDir(Vec3 is inDir, Vec3 is normal, Float is ior){
		if { ior <= 1.001 } then { return inDir; }
		local Float is cosI: -(inDir:dot(other: normal));
		local Vec3 is n: normal;
		local Float is eta: 1.0 / ior;
		if { cosI < 0.0 } then {
			cosI: -cosI;
			n: normal:scale(s: -1.0);
			eta: ior;
		}
		local Float is k: 1.0 - eta * eta * (1.0 - cosI * cosI);
		if { k <= 0.0 } then { return inDir; }
		return inDir:scale(s: eta):add(other: n:scale(s: eta * cosI - Math:sqrt(value: k))):normalize();
	}

	## Traces [ray] iteratively through up to [maxSteps] translucent/refractive layers with reflection and density attenuation.
	held Function of Int is traceRay(Ray3 is ray, SceneTopology is scene, Int is maxSteps: 6){
		local Float is accR: 0.0;
		local Float is accG: 0.0;
		local Float is accB: 0.0;
		local Float is trans: 1.0;
		local Vec3 is curOrigin: ray:origin;
		local Vec3 is curDir: ray:dir;
		local Float is curTMin: 0.5;
		local Int is step: 0;

		while { step < maxSteps && trans > 0.02 } {
			local HitRecord is hit: PrismIntersector:intersectScene(
				ray: Ray3(origin: curOrigin, dir: curDir), scene: scene, tMin: curTMin, tMax: 4000.0
			);
			if { !hit:hit } then {
				local Color3 is skyC: PrismTracer:sampleSkyColor(dir: curDir, sky: scene:skyColor, horizon: scene:horizonColor);
				accR: accR + trans * skyC:r;
				accG: accG + trans * skyC:g;
				accB: accB + trans * skyC:b;
				trans: 0.0;
			} else {
				local Float is op: Math:clamp01(val: hit:color:a);
				local Float is refl: Math:clamp01(val: hit:reflection);
				local Float is dens: Math:clamp01(val: hit:density);
				local Boolean is exiting: curDir:dot(other: hit:normal) > 0.0;
				if { exiting } then {
					local Float is absorb: Math:clamp01(val: 1.0 - Math:exp(value: -(dens * hit:t * 0.6)));
					if { absorb > 0.005 } then {
						local Float is aw: trans * absorb;
						accR: accR + aw * hit:color:r;
						accG: accG + aw * hit:color:g;
						accB: accB + aw * hit:color:b;
						trans: trans * (1.0 - absorb);
					}
					if { trans > 0.02 } then {
						if { hit:refraction > 1.001 } then {
							curDir: PrismTracer:refractDir(inDir: curDir, normal: hit:normal, ior: hit:refraction);
						}
						curOrigin: hit:point:add(other: curDir:scale(s: 0.002));
						curTMin: 0.001;
					}
				} else {
					if { refl > 0.005 } then {
						local Color3 is reflC: PrismTracer:sampleReflection(hit: hit, inDir: curDir, scene: scene);
						local Float is rw: trans * refl;
						accR: accR + rw * reflC:r;
						accG: accG + rw * reflC:g;
						accB: accB + rw * reflC:b;
						trans: trans * (1.0 - refl);
					}
					if { op > 0.005 && trans > 0.02 } then {
						local Color3 is surf: PrismTracer:shadeHitColor(hit: hit, scene: scene, viewDir: curDir);
						local Float is sw: trans * op;
						accR: accR + sw * surf:r;
						accG: accG + sw * surf:g;
						accB: accB + sw * surf:b;
						trans: trans * (1.0 - op);
					}
					if { trans > 0.02 } then {
						if { hit:refraction > 1.001 } then {
							curDir: PrismTracer:refractDir(inDir: curDir, normal: hit:normal, ior: hit:refraction);
						}
						curOrigin: hit:point:add(other: curDir:scale(s: 0.002));
						curTMin: 0.001;
					}
				}
			}
			step: step + 1;
		}
		if { trans > 0.02 } then {
			local Color3 is skyC: PrismTracer:sampleSkyColor(dir: curDir, sky: scene:skyColor, horizon: scene:horizonColor);
			accR: accR + trans * skyC:r;
			accG: accG + trans * skyC:g;
			accB: accB + trans * skyC:b;
		}
		return Color3(r: accR, g: accG, b: accB, a: 1.0):toArgb(alpha: 255);
	}

	## Traces a single primary ray at continuous pixel coordinates ([fx], [fy]) of a [width]x[height] image.
	local held Function of Int is tracePixelF(
		Float is fx, Float is fy, Int is width, Int is height,
		Float is aspect, Float is tanHalf,
		Float is cosP, Float is sinP, Float is cosY, Float is sinY,
		Vec3 is eye, Boolean is hasGeo, SceneTopology is scene
	){
		local Float is ndcX: (2.0 * (fx / (width as Float))) - 1.0;
		local Float is ndcY: 1.0 - (2.0 * (fy / (height as Float)));
		local Float is rxCam: ndcX * tanHalf * aspect;
		local Float is ryCam: ndcY * tanHalf;
		local Float is invLen: 1.0 / Math:sqrt(value: rxCam * rxCam + ryCam * ryCam + 1.0);
		local Float is cx: rxCam * invLen;
		local Float is cy: ryCam * invLen;
		local Float is cz: -invLen;
		local Float is dy1: cy * cosP - cz * sinP;
		local Float is dz1: cy * sinP + cz * cosP;
		local Vec3 is dir: (
			x: cx * cosY + dz1 * sinY,
			y: dy1,
			z: -cx * sinY + dz1 * cosY
		);
		return if({ hasGeo }, {
			PrismTracer:traceRay(ray: Ray3(origin: eye, dir: dir), scene: scene)
		}, {
			PrismTracer:sampleSkyArgb(dir: dir, sky: scene:skyColor, horizon: scene:horizonColor)
		});
	}

	local held Function of Int is tracePixelAa4x(
		Int is px, Int is py, Int is width, Int is height,
		Float is aspect, Float is tanHalf,
		Float is cosP, Float is sinP, Float is cosY, Float is sinY,
		Vec3 is eye, Boolean is hasGeo, SceneTopology is scene
	){
		local Float is fx0: (px as Float) + 0.25;
		local Float is fx1: (px as Float) + 0.75;
		local Float is fy0: (py as Float) + 0.25;
		local Float is fy1: (py as Float) + 0.75;
		local Int is c0: PrismTracer:tracePixelF(
			fx: fx0, fy: fy0, width: width, height: height, aspect: aspect, tanHalf: tanHalf,
			cosP: cosP, sinP: sinP, cosY: cosY, sinY: sinY, eye: eye, hasGeo: hasGeo, scene: scene
		);
		local Int is c1: PrismTracer:tracePixelF(
			fx: fx1, fy: fy0, width: width, height: height, aspect: aspect, tanHalf: tanHalf,
			cosP: cosP, sinP: sinP, cosY: cosY, sinY: sinY, eye: eye, hasGeo: hasGeo, scene: scene
		);
		local Int is c2: PrismTracer:tracePixelF(
			fx: fx0, fy: fy1, width: width, height: height, aspect: aspect, tanHalf: tanHalf,
			cosP: cosP, sinP: sinP, cosY: cosY, sinY: sinY, eye: eye, hasGeo: hasGeo, scene: scene
		);
		local Int is c3: PrismTracer:tracePixelF(
			fx: fx1, fy: fy1, width: width, height: height, aspect: aspect, tanHalf: tanHalf,
			cosP: cosP, sinP: sinP, cosY: cosY, sinY: sinY, eye: eye, hasGeo: hasGeo, scene: scene
		);
		local Int is rr: (((c0 >> 16) & 0xFF) + ((c1 >> 16) & 0xFF) + ((c2 >> 16) & 0xFF) + ((c3 >> 16) & 0xFF) + 2) / 4;
		local Int is gg: (((c0 >> 8) & 0xFF) + ((c1 >> 8) & 0xFF) + ((c2 >> 8) & 0xFF) + ((c3 >> 8) & 0xFF) + 2) / 4;
		local Int is bb: ((c0 & 0xFF) + (c1 & 0xFF) + (c2 & 0xFF) + (c3 & 0xFF) + 2) / 4;
		return (0xFF << 24) | (rr << 16) | (gg << 8) | bb;
	}

	## Renders one progressive pass (`step` = 32, 16, 8, 4, 2, 1) or a 4x AA pass (`aa4x: true`) for a single tile.
	## Returns the exact number of primary rays traced in this tile pass.
	held Function of Int is renderTilePass(
		Int is dstAddr,
		Int is width,
		Int is height,
		Int is tileX,
		Int is tileY,
		Int is tileSize,
		Int is step,
		Boolean is aa4x,
		OrbitCamera is camera,
		SceneTopology is scene
	){
		if { dstAddr == 0 || width <= 0 || height <= 0 || tileSize <= 0 } then { return 0; }
		local Int is xEnd: if({ tileX + tileSize > width }, { width }, { tileX + tileSize });
		local Int is yEnd: if({ tileY + tileSize > height }, { height }, { tileY + tileSize });
		if { tileX >= xEnd || tileY >= yEnd } then { return 0; }

		local Float is aspect: (width as Float) / (height as Float);
		local Float is tanHalf: Math:tan(value: camera:fovRad * 0.5);
		local Float is cosP: Math:cos(value: -camera:pitchRad);
		local Float is sinP: Math:sin(value: -camera:pitchRad);
		local Float is cosY: Math:cos(value: -camera:yawRad);
		local Float is sinY: Math:sin(value: -camera:yawRad);
		local Float is z1: cosP * camera:distance;
		local Vec3 is eye: (
			x: sinY * z1 + camera:targetX,
			y: -sinP * camera:distance + camera:yOffset,
			z: cosY * z1 + camera:targetZ
		);
		local Boolean is hasGeo: scene:planes:length() > 0 || scene:boxes:length() > 0 || scene:wedges:length() > 0;
		local Int is rays: 0;

		if { aa4x } then {
			local Int is py: tileY;
			while { py < yEnd } {
				local Int is rowByteOff: py * width * 4;
				local Int is px: tileX;
				while { px < xEnd } {
					local Int is argb: PrismTracer:tracePixelAa4x(
						px: px, py: py, width: width, height: height, aspect: aspect, tanHalf: tanHalf,
						cosP: cosP, sinP: sinP, cosY: cosY, sinY: sinY, eye: eye, hasGeo: hasGeo, scene: scene
					);
					Mem:storeI32(ptr: dstAddr, byteOffset: rowByteOff + px * 4, val: argb);
					rays: rays + 4;
					px: px + 1;
				}
				py: py + 1;
			}
			return rays;
		}

		local Int is s: if({ step < 1 }, { 1 }, { step });
		local Int is prevStep: s * 2;
		local Boolean is skipPrev: s < tileSize;
		local Int is ly: 0;
		while { tileY + ly < yEnd } {
			local Int is py: tileY + ly;
			local Int is fillYEnd: if({ py + s > yEnd }, { yEnd }, { py + s });
			local Int is lx: 0;
			while { tileX + lx < xEnd } {
				if { !skipPrev || ((lx % prevStep) != 0) || ((ly % prevStep) != 0) } then {
					local Int is px: tileX + lx;
					local Int is argb: PrismTracer:tracePixelF(
						fx: (px as Float) + 0.5, fy: (py as Float) + 0.5,
						width: width, height: height, aspect: aspect, tanHalf: tanHalf,
						cosP: cosP, sinP: sinP, cosY: cosY, sinY: sinY,
						eye: eye, hasGeo: hasGeo, scene: scene
					);
					rays: rays + 1;
					local Int is fillXEnd: if({ px + s > xEnd }, { xEnd }, { px + s });
					local Int is spanW: fillXEnd - px;
					local Int is fy: py;
					while { fy < fillYEnd } {
						Simd:fillSpanI32(dst: dstAddr + (fy * width + px) * 4, count: spanW, argb: argb);
						fy: fy + 1;
					}
				}
				lx: lx + s;
			}
			ly: ly + s;
		}
		return rays;
	}

	## Renders full-resolution rows `[startY, endY)` of [scene] from [camera] into ARGB8888 buffer [dstAddr].
	held Function is renderRowRange(
		Int is dstAddr,
		Int is width,
		Int is height,
		Int is startY,
		Int is endY,
		OrbitCamera is camera,
		SceneTopology is scene
	){
		if { dstAddr == 0 || width <= 0 || height <= 0 } then { return; }
		local Int is y0: if({ startY < 0 }, { 0 }, { startY });
		local Int is y1: if({ endY > height }, { height }, { endY });
		if { y0 >= y1 } then { return; }
		local Float is aspect: (width as Float) / (height as Float);
		local Float is tanHalf: Math:tan(value: camera:fovRad * 0.5);
		local Float is cosP: Math:cos(value: -camera:pitchRad);
		local Float is sinP: Math:sin(value: -camera:pitchRad);
		local Float is cosY: Math:cos(value: -camera:yawRad);
		local Float is sinY: Math:sin(value: -camera:yawRad);
		local Float is z1: cosP * camera:distance;
		local Vec3 is eye: (
			x: sinY * z1 + camera:targetX,
			y: -sinP * camera:distance + camera:yOffset,
			z: cosY * z1 + camera:targetZ
		);
		local Boolean is hasGeo: scene:planes:length() > 0 || scene:boxes:length() > 0 || scene:wedges:length() > 0;

		local Int is py: y0;
		while { py < y1 } {
			local Int is rowByteOff: py * width * 4;
			local Float is fy: (py as Float) + 0.5;
			local Int is px: 0;
			while { px < width } {
				local Int is argb: PrismTracer:tracePixelF(
					fx: (px as Float) + 0.5, fy: fy, width: width, height: height,
					aspect: aspect, tanHalf: tanHalf,
					cosP: cosP, sinP: sinP, cosY: cosY, sinY: sinY,
					eye: eye, hasGeo: hasGeo, scene: scene
				);
				Mem:storeI32(ptr: dstAddr, byteOffset: rowByteOff + px * 4, val: argb);
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Renders [scene] from [camera] into native ARGB8888 buffer [dstAddr] (`traceW*scale` by `traceH*scale`).
	held Function is renderToBuffer(
		Int is dstAddr,
		Int is traceW,
		Int is traceH,
		Int is scale,
		OrbitCamera is camera,
		SceneTopology is scene,
		Boolean is aa4x: false,
		Int is startY: 0,
		Int is endY: -1
	){
		if { dstAddr == 0 || traceW <= 0 || traceH <= 0 || scale <= 0 } then { return; }
		local Int is y0: if({ startY < 0 }, { 0 }, { startY });
		local Int is y1: if({ endY < 0 || endY > traceH }, { traceH }, { endY });
		if { y0 >= y1 } then { return; }
		local Int is outW: traceW * scale;
		local Float is aspect: (traceW as Float) / (traceH as Float);
		local Float is tanHalf: Math:tan(value: camera:fovRad * 0.5);
		local Float is cosP: Math:cos(value: -camera:pitchRad);
		local Float is sinP: Math:sin(value: -camera:pitchRad);
		local Float is cosY: Math:cos(value: -camera:yawRad);
		local Float is sinY: Math:sin(value: -camera:yawRad);
		local Float is z1: cosP * camera:distance;
		local Vec3 is eye: (
			x: sinY * z1 + camera:targetX,
			y: -sinP * camera:distance + camera:yOffset,
			z: cosY * z1 + camera:targetZ
		);
		local Boolean is hasGeo: scene:planes:length() > 0 || scene:boxes:length() > 0 || scene:wedges:length() > 0;

		local Int is py: y0;
		while { py < y1 } {
			local Float is fy: (py as Float) + 0.5;
			local Int is baseOutY: py * scale;
			local Int is px: 0;
			while { px < traceW } {
				local Int is argb: if({ aa4x }, {
					PrismTracer:tracePixelAa4x(
						px: px, py: py, width: traceW, height: traceH,
						aspect: aspect, tanHalf: tanHalf,
						cosP: cosP, sinP: sinP, cosY: cosY, sinY: sinY,
						eye: eye, hasGeo: hasGeo, scene: scene
					)
				}, {
					PrismTracer:tracePixelF(
						fx: (px as Float) + 0.5, fy: fy, width: traceW, height: traceH,
						aspect: aspect, tanHalf: tanHalf,
						cosP: cosP, sinP: sinP, cosY: cosY, sinY: sinY,
						eye: eye, hasGeo: hasGeo, scene: scene
					)
				});

				local Int is baseOutX: px * scale;
				local Int is sy: 0;
				while { sy < scale } {
					local Int is rowOff: ((baseOutY + sy) * outW + baseOutX) * 4;
					Simd:fillSpanI32(dst: dstAddr + rowOff, count: scale, argb: argb);
					sy: sy + 1;
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}
}
