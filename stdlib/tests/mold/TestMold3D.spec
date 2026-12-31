#! specunit: suite
#! Unit tests for base:mold:topo, base:mold:shader, and base:mold:prism.

Class of SpecUnitTest is TestMold3D{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'mold', Mat4],
		['base', 'mold', 'prism', [HitRecord, OrbitCamera, PrismIntersector, PrismTracer, Ray3]],
		['base', 'mold', 'shader', [EdgeOutlinePass, ShaderPresets, ShaderProgram]],
		['base', 'mold', 'topo', [Box3, Color3, MeshBuffer, Plane3, SceneTopology, Vec3, Wedge3]],
		['base', 'sys', [as Mem(), Vulkan]]
	];

	replace [Str] is testGroup: ['stdlib', 'mold'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testVec3AndColor3(){
		local Vec3 is a: (x: 1.0, y: 2.0, z: 3.0);
		local Vec3 is b: (x: 4.0, y: 5.0, z: 6.0);
		local Vec3 is sum: a:add(other: b);
		Assert:areEqualFloat(5.0, sum:x, 0.001);
		Assert:areEqualFloat(7.0, sum:y, 0.001);
		Assert:areEqualFloat(9.0, sum:z, 0.001);
		Assert:areEqualFloat(32.0, a:dot(other: b), 0.001);

		local Vec3 is cx: Vec3(x: 1.0, y: 0.0, z: 0.0):cross(other: Vec3(x: 0.0, y: 1.0, z: 0.0));
		Assert:areEqualFloat(0.0, cx:x, 0.001);
		Assert:areEqualFloat(0.0, cx:y, 0.001);
		Assert:areEqualFloat(1.0, cx:z, 0.001);

		local Color3 is c: Color3:fromArgb(argb: 0xFF3A7BD5);
		Assert:areEqualInt(0xFF3A7BD5, c:toArgb());
		local Color3 is semi: Color3:fromArgb(argb: 0x804682D4);
		Assert:areEqualFloat(0.502, semi:a, 0.01);
		Assert:areEqualInt(0x804682D4, semi:toArgb());
	}

	Function is testSceneTopologyAndMeshBuffer(){
		local SceneTopology is topo: ();
		topo:setSky(sky: Color3:fromArgb(argb: 0xFF3A7BD5), horizon: Color3:fromArgb(argb: 0xFFA7D8FD));
		topo:addPlane(plane: Plane3(origin: Vec3(x: 0.0, y: 0.0, z: 0.0), halfExtent: 100.0));
		topo:addBox(box: Box3(min: Vec3(x: -1.0, y: 0.0, z: -1.0), max: Vec3(x: 1.0, y: 2.0, z: 1.0)));
		topo:addGrid3D(extent: 10, step: 1.0, majorEvery: 10);
		Assert:isTrue(topo:lines:length() > 40);

		local MeshBuffer is buf: ();
		Assert:isTrue(buf:packAll(topo: topo, includeSkyDome: true, skyRadius: 420.0, skyStacks: 8, skySlices: 12));
		Assert:isTrue(buf:vertAddr != 0 && buf:vertBytes > 0);
		Assert:isTrue(buf:idxAddr != 0 && buf:idxCount == 8 * 12 * 6 + 12 + 36);
		Assert:isTrue(buf:lineVertAddr != 0 && buf:lineVertCount == topo:lines:length() * 2);
		buf:dispose();
		Assert:areEqualInt(0, buf:vertAddr);
		Assert:areEqualInt(0, buf:lineVertAddr);
	}

	Function is testShaderPresets(){
		local ShaderProgram is col: ShaderPresets:color();
		Assert:isTrue(col:isValid());
		Assert:isTrue(col:vertBytes() > 20 && col:fragBytes() > 20);
		col:dispose();

		local ShaderProgram is ov: ShaderPresets:overlay();
		Assert:isTrue(ov:isValid());
		ov:dispose();

		local ShaderProgram is edge: ShaderPresets:edgeOutline();
		Assert:isTrue(edge:isValid());
		Assert:isTrue(edge:fragBytes() > 100);
		edge:dispose();
	}

	Function is testVulkanOffscreenEdgeShaderAndOverlayLines(){
		local Vulkan is vk: ();
		local ShaderProgram is prog: ShaderPresets:color();
		local Boolean is ok: vk:createOffscreen(
			width: 64, height: 64,
			vertSpvAddr: prog:vertAddr(), vertSpvBytes: prog:vertBytes(),
			fragSpvAddr: prog:fragAddr(), fragSpvBytes: prog:fragBytes(),
			samples: 4
		);
		prog:dispose();
		if { !ok } then { return; }

		local ShaderProgram is alphaProg: ShaderPresets:colorAlpha();
		Assert:isTrue(vk:setOverlayLineShader(fragSpvAddr: alphaProg:fragAddr(), fragSpvBytes: alphaProg:fragBytes()));
		alphaProg:dispose();
		vk:setOverlayLineAlpha(alpha: 0.9);

		local ShaderProgram is edgeProg: ShaderPresets:edgeOutline();
		Assert:isTrue(vk:setEdgeOutlinePipeline(
			vertSpvAddr: edgeProg:vertAddr(), vertSpvBytes: edgeProg:vertBytes(),
			fragSpvAddr: edgeProg:fragAddr(), fragSpvBytes: edgeProg:fragBytes()
		));
		edgeProg:dispose();

		local SceneTopology is topo: ();
		topo:addBox(box: Box3(
			min: Vec3(x: -1.0, y: -1.0, z: -1.0),
			max: Vec3(x: 1.0, y: 1.0, z: 1.0),
			color: Color3(r: 0.4, g: 0.4, b: 0.4),
			selected: true
		));
		topo:addLinePts(
			a: Vec3(x: -4.0, y: 0.0, z: -5.0),
			b: Vec3(x: 4.0, y: 0.0, z: -5.0),
			color: Color3(r: 1.0, g: 0.0, b: 0.0)
		);
		local MeshBuffer is mb: ();
		Assert:isTrue(mb:packTriangles(topo: topo, includeSkyDome: false));
		Assert:isTrue(mb:packSelectedTriangles(topo: topo));
		Assert:isTrue(mb:packLines(topo: topo));
		Assert:isTrue(vk:setMesh(
			vertAddr: mb:vertAddr, vertBytes: mb:vertBytes,
			idxAddr: mb:idxAddr, idxBytes: mb:idxBytes, idxCount: mb:idxCount
		));
		Assert:isTrue(vk:setSelectionMesh(
			vertAddr: mb:selVertAddr, vertBytes: mb:selVertBytes,
			idxAddr: mb:selIdxAddr, idxBytes: mb:selIdxBytes, idxCount: mb:selIdxCount
		));
		Assert:isTrue(vk:setSelectionOutline(r: 0.0, g: 1.0, b: 0.0, a: 1.0, radiusPx: 2.0));
		Assert:isTrue(vk:setOverlayLines(
			vertAddr: mb:lineVertAddr, vertBytes: mb:lineVertBytes, vertCount: mb:lineVertCount
		));
		vk:setClearColor(r: 0.1, g: 0.1, b: 0.2, a: 1.0);

		local Int is mvpAddr: Mem:alloc(bytes: 128);
		local Int is pxBuf: Mem:alloc(bytes: 64 * 64 * 4);
		local Mat4 is proj: Mat4():perspective(fovRad: 1.0, aspect: 1.0, nearZ: 0.5, farZ: 100.0);
		local Mat4 is view: Mat4():translate(tx: 0.0, ty: 0.0, tz: -6.0);
		proj:mul(other: view):packF32(dstAddr: mvpAddr);
		Assert:isTrue(vk:renderToPixels(mvpF32Addr: mvpAddr, outPixelsAddr: pxBuf, width: 64, height: 64));

		# Center pixel (32, 32) is crossed by the red overlay line behind the box (z=-5 vs box z=-1..1)
		# proving overlay lines display OVER the box AND are NOT shaded green by the edge shader.
		local Int is greenEdgeCount: 0;
		local Int is redLineOverBoxCount: 0;
		local Int is y: 0;
		while { y < 64 } {
			local Int is x: 0;
			while { x < 64 } {
				local Int is px: Mem:loadI32(ptr: pxBuf, byteOffset: (y * 64 + x) * 4);
				local Int is r: (px >> 16) & 0xFF;
				local Int is g: (px >> 8) & 0xFF;
				local Int is b: px & 0xFF;
				if { g > 200 && g > r + 100 && g > b + 100 } then { greenEdgeCount: greenEdgeCount + 1; }
				if { x >= 24 && x <= 40 && y >= 30 && y <= 34 && r > 130 && r > g + 40 } then {
					redLineOverBoxCount: redLineOverBoxCount + 1;
				}
				x: x + 1;
			}
			y: y + 1;
		}
		Assert:isTrue(greenEdgeCount > 20);
		Assert:isTrue(redLineOverBoxCount > 5);

		Mem:free(ptr: pxBuf);
		Mem:free(ptr: mvpAddr);
		mb:dispose();
		vk:shutdown();
	}

	Function is testEdgeOutlinePassPreservesInterior(){
		local Int is w: 16;
		local Int is h: 16;
		local Int is pxAddr: Mem:alloc(bytes: w * h * 4);
		Assert:isTrue(pxAddr != 0);
		local Int is bg: 0xFF224466;
		local Int is obj: 0xFF889098;
		local Int is accent: 0xFF00FF88;
		# Fill background, then draw an 8x8 square at x=4..11, y=4..11
		local Int is y: 0;
		while { y < h } {
			local Int is x: 0;
			while { x < w } {
				local Int is col: if({ x >= 4 && x <= 11 && y >= 4 && y <= 11 }, { obj }, { bg });
				Mem:storeI32(ptr: pxAddr, byteOffset: (y * w + x) * 4, val: col);
				x: x + 1;
			}
			y: y + 1;
		}
		local EdgeOutlinePass is pass: ();
		pass:highlightColorMatch(pxAddr: pxAddr, w: w, h: h, primaryRgb: obj, secondaryRgb: obj, accentArgb: accent);
		# Boundary pixel (4, 4) and outer neighbor (3, 4) must be accent; interior pixel (7, 7) must remain obj!
		Assert:areEqualInt(accent, Mem:loadI32(ptr: pxAddr, byteOffset: (4 * w + 4) * 4));
		Assert:areEqualInt(accent, Mem:loadI32(ptr: pxAddr, byteOffset: (4 * w + 3) * 4));
		Assert:areEqualInt(obj, Mem:loadI32(ptr: pxAddr, byteOffset: (7 * w + 7) * 4));
		Assert:areEqualInt(bg, Mem:loadI32(ptr: pxAddr, byteOffset: (1 * w + 1) * 4));
		pass:dispose();
		Mem:free(ptr: pxAddr);
	}

	Function is testPrismIntersectorAndTracer(){
		local SceneTopology is scene: ();
		scene:setSky(sky: Color3:fromArgb(argb: 0xFF3A7BD5), horizon: Color3:fromArgb(argb: 0xFFA7D8FD));
		scene:addPlane(plane: Plane3(
			origin: Vec3(x: 0.0, y: 0.0, z: 0.0),
			normal: Vec3(x: 0.0, y: 1.0, z: 0.0),
			color: Color3:fromArgb(argb: 0xFF8C929C)
		));
		scene:addBox(box: Box3(
			min: Vec3(x: -2.0, y: 0.0, z: -2.0),
			max: Vec3(x: 2.0, y: 4.0, z: 2.0),
			color: Color3:fromArgb(argb: 0xFFCC4444)
		));

		# Downward ray hits box top (y=4) closer than plane (y=0)
		local Ray3 is downRay: (origin: Vec3(x: 0.0, y: 10.0, z: 0.0), dir: Vec3(x: 0.0, y: -1.0, z: 0.0));
		local HitRecord is hitBox: PrismIntersector:intersectScene(ray: downRay, scene: scene);
		Assert:isTrue(hitBox:hit);
		Assert:areEqualFloat(6.0, hitBox:t, 0.01);
		Assert:areEqualFloat(1.0, hitBox:normal:y, 0.01);

		# Offset downward ray misses box and hits plane at y=0
		local Ray3 is sideRay: (origin: Vec3(x: 10.0, y: 10.0, z: 0.0), dir: Vec3(x: 0.0, y: -1.0, z: 0.0));
		local HitRecord is hitPlane: PrismIntersector:intersectScene(ray: sideRay, scene: scene);
		Assert:isTrue(hitPlane:hit);
		Assert:areEqualFloat(10.0, hitPlane:t, 0.01);

		# Wedge intersection test (sloped ramp from y=1 at z=0 to y=0 at z=2)
		local Wedge3 is wg: (min: Vec3(x: 4.0, y: 0.0, z: 0.0), max: Vec3(x: 6.0, y: 2.0, z: 2.0), rotYDeg: 0);
		local Ray3 is wgRay: (origin: Vec3(x: 5.0, y: 10.0, z: 1.0), dir: Vec3(x: 0.0, y: -1.0, z: 0.0));
		local HitRecord is hitWg: PrismIntersector:intersectWedge(ray: wgRay, wedge: wg);
		Assert:isTrue(hitWg:hit);
		Assert:areEqualFloat(9.0, hitWg:t, 0.05);

		# Render a small scaled buffer and verify top pixel (sky) differs from bottom pixel (plane)
		local Int is tw: 16;
		local Int is th: 12;
		local Int is sc: 2;
		local Int is buf: Mem:alloc(bytes: (tw * sc) * (th * sc) * 4);
		Assert:isTrue(buf != 0);
		local OrbitCamera is cam: (yawRad: 0.0, pitchRad: 0.25, distance: 30.0, yOffset: 8.0);
		PrismTracer:renderToBuffer(dstAddr: buf, traceW: tw, traceH: th, scale: sc, camera: cam, scene: scene);
		local Int is topPx: Mem:loadI32(ptr: buf, byteOffset: 0);
		local Int is botPx: Mem:loadI32(ptr: buf, byteOffset: ((th * sc - 1) * (tw * sc) + (tw * sc / 2)) * 4);
		Assert:isTrue(topPx != 0 && botPx != 0);
		Assert:isTrue(topPx != botPx);
		Mem:free(ptr: buf);

		# Translucent blue plane (50% opacity) over solid red box should blend both red and blue channels
		local SceneTopology is transScene: ();
		transScene:addPlane(plane: Plane3(
			origin: Vec3(x: 0.0, y: 6.0, z: 0.0),
			normal: Vec3(x: 0.0, y: 1.0, z: 0.0),
			color: Color3(r: 0.0, g: 0.0, b: 1.0, a: 0.5)
		));
		transScene:addBox(box: Box3(
			min: Vec3(x: -5.0, y: 0.0, z: -5.0),
			max: Vec3(x: 5.0, y: 4.0, z: 5.0),
			color: Color3(r: 1.0, g: 0.0, b: 0.0, a: 1.0)
		));
		local Int is blended: PrismTracer:traceRay(ray: downRay, scene: transScene);
		local Int is br: (blended >> 16) & 0xFF;
		local Int is bb: blended & 0xFF;
		Assert:isTrue(br > 40 && bb > 40);

		# Progressive row-range tracing writes only requested rows and matches full frame
		local Int is rw: 16;
		local Int is rh: 12;
		local Int is rowBuf: Mem:alloc(bytes: rw * rh * 4);
		Assert:isTrue(rowBuf != 0);
		Mem:storeI32(ptr: rowBuf, byteOffset: 0, val: 0);
		Mem:storeI32(ptr: rowBuf, byteOffset: (10 * rw) * 4, val: 0);
		PrismTracer:renderRowRange(dstAddr: rowBuf, width: rw, height: rh, startY: 0, endY: 6, camera: cam, scene: scene);
		Assert:isTrue(Mem:loadI32(ptr: rowBuf, byteOffset: 0) != 0);
		Assert:areEqualInt(0, Mem:loadI32(ptr: rowBuf, byteOffset: (10 * rw) * 4));
		PrismTracer:renderRowRange(dstAddr: rowBuf, width: rw, height: rh, startY: 6, endY: rh, camera: cam, scene: scene);
		Assert:isTrue(Mem:loadI32(ptr: rowBuf, byteOffset: (10 * rw) * 4) != 0);
		Mem:free(ptr: rowBuf);

		# Box3 faceMask culling: culled +Y face is ignored by intersectBox
		local Box3 is culledTop: (min: Vec3(x: -1.0, y: 0.0, z: -1.0), max: Vec3(x: 1.0, y: 2.0, z: 1.0), faceMask: 63 - 4);
		local HitRecord is missTop: PrismIntersector:intersectBox(ray: downRay, box: culledTop);
		Assert:isFalse(missTop:hit);

		# Progressive 32x32 tile passes trace exact expected ray counts (1 + 3 + 12 + 48 + 192 + 768 = 1024) + 4x AA (4096)
		local Int is tBuf: Mem:alloc(bytes: 32 * 32 * 4);
		Assert:isTrue(tBuf != 0);
		local Int is r0: PrismTracer:renderTilePass(
			dstAddr: tBuf, width: 32, height: 32, tileX: 0, tileY: 0, tileSize: 32, step: 32, aa4x: false, camera: cam, scene: scene
		);
		local Int is r1: PrismTracer:renderTilePass(
			dstAddr: tBuf, width: 32, height: 32, tileX: 0, tileY: 0, tileSize: 32, step: 16, aa4x: false, camera: cam, scene: scene
		);
		local Int is r2: PrismTracer:renderTilePass(
			dstAddr: tBuf, width: 32, height: 32, tileX: 0, tileY: 0, tileSize: 32, step: 8, aa4x: false, camera: cam, scene: scene
		);
		local Int is r3: PrismTracer:renderTilePass(
			dstAddr: tBuf, width: 32, height: 32, tileX: 0, tileY: 0, tileSize: 32, step: 4, aa4x: false, camera: cam, scene: scene
		);
		local Int is r4: PrismTracer:renderTilePass(
			dstAddr: tBuf, width: 32, height: 32, tileX: 0, tileY: 0, tileSize: 32, step: 2, aa4x: false, camera: cam, scene: scene
		);
		local Int is r5: PrismTracer:renderTilePass(
			dstAddr: tBuf, width: 32, height: 32, tileX: 0, tileY: 0, tileSize: 32, step: 1, aa4x: false, camera: cam, scene: scene
		);
		local Int is rAa: PrismTracer:renderTilePass(
			dstAddr: tBuf, width: 32, height: 32, tileX: 0, tileY: 0, tileSize: 32, step: 1, aa4x: true, camera: cam, scene: scene
		);
		Assert:areEqualInt(1, r0);
		Assert:areEqualInt(3, r1);
		Assert:areEqualInt(12, r2);
		Assert:areEqualInt(48, r3);
		Assert:areEqualInt(192, r4);
		Assert:areEqualInt(768, r5);
		Assert:areEqualInt(4096, rAa);
		Mem:free(ptr: tBuf);
	}

	Function is testWedgeFaceMaskCulling(){
		local Ray3 is capRay: (origin: Vec3(x: -2.0, y: 0.25, z: 0.25), dir: Vec3(x: 1.0, y: 0.0, z: 0.0));
		local Wedge3 is fullWedge: (min: Vec3(x: 0.0, y: 0.0, z: 0.0), max: Vec3(x: 1.0, y: 1.0, z: 1.0), faceMask: 31);
		local Wedge3 is culledWedge: (min: Vec3(x: 0.0, y: 0.0, z: 0.0), max: Vec3(x: 1.0, y: 1.0, z: 1.0), faceMask: 30);
		Assert:isTrue(PrismIntersector:intersectWedge(ray: capRay, wedge: fullWedge):hit);
		Assert:isFalse(PrismIntersector:intersectWedge(ray: capRay, wedge: culledWedge):hit);
	}
}
