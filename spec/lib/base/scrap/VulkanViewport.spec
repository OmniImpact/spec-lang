#! Package base:scrap
#! Embedded offscreen Vulkan 3D viewport widget ([Node]) with transparent background and optional sphere-in-cube scene.

Class of Node is VulkanViewport{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sys', Vulkan],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'mold', [SpirvBuilder, CubeMesh, SphereMesh, Mat4]]
	];

	Float is widthPt: 180.0;
	Float is heightPt: 180.0;
	Boolean is sphereInCube: false;
	Color is sphereColor: Color(r: 175, g: 178, b: 184);
	Float is specularity: 0.55;
	Float is reflectivity: 0.25;
	Float is speedMult: 1.0;

	local Vulkan is vk: Vulkan();
	local Boolean is vkTried: false;
	local Boolean is vkReady: false;
	local Int is mvpAddr: 0;
	local Int is outBufAddr: 0;
	local Int is outBufBytes: 0;
	local CubeMesh is cube: CubeMesh();
	local CubeMesh is roomCube: CubeMesh(inward: true);
	local Int is roomVert36Addr: 0;
	local SphereMesh is sphere: SphereMesh();
	local Float is rotY: 0.4;
	local Float is rotX: 0.35;
	local Int is lastTickMs: 0;

	## Initializes a new [VulkanViewport] instance with [widthPt], [heightPt], [sphereInCube], [sphereColor].
	replace Function is init(
		Float is widthPt: 180.0,
		Float is heightPt: 180.0,
		Boolean is sphereInCube: false,
		Color is sphereColor: Color(r: 175, g: 178, b: 184),
		Float is specularity: 0.55,
		Float is reflectivity: 0.25,
		Float is speedMult: 1.0,
		String is tooltip: ''
	){
		:widthPt: widthPt;
		:heightPt: heightPt;
		:sphereInCube: sphereInCube;
		:sphereColor: sphereColor;
		:specularity: specularity;
		:reflectivity: reflectivity;
		:speedMult: speedMult;
		:tooltip: tooltip;
		:mvpAddr: alloc(bytes: 128);
		:sphere: SphereMesh(
			radius: 0.28,
			r: (sphereColor:red() as Float) / 255.0,
			g: (sphereColor:green() as Float) / 255.0,
			b: (sphereColor:blue() as Float) / 255.0
		);
	}

	## Updates the sphere diffuse color for the sphere-in-cube scene.
	Function is setSphereColor(Color is next){
		:sphereColor: next;
		:sphere:setColor(
			r: (next:red() as Float) / 255.0,
			g: (next:green() as Float) / 255.0,
			b: (next:blue() as Float) / 255.0
		);
		if({ :vkReady && :sphereInCube }, {
			:vk:setMesh(
				vertAddr: :sphere:vertAddr,
				vertBytes: :sphere:vertBytes,
				idxAddr: :sphere:idxAddr,
				idxBytes: :sphere:idxBytes,
				idxCount: :sphere:idxCount
			);
		});
	}

	## Sets Blinn-Phong specularity in [0.0, 1.0].
	Function is setSpecularity(Float is next){
		local Float is v: next;
		if({ v < 0.0 }, { v: 0.0; });
		if({ v > 1.0 }, { v: 1.0; });
		:specularity: v;
	}

	## Sets room-cube reflectivity in [0.0, 1.0].
	Function is setReflectivity(Float is next){
		local Float is v: next;
		if({ v < 0.0 }, { v: 0.0; });
		if({ v > 1.0 }, { v: 1.0; });
		:reflectivity: v;
	}

	local Function is ensureVulkan(Int is w, Int is h){
		if({ :vkTried }, { return; });
		:vkTried: true;
		local SpirvBuilder is vertSpv: SpirvBuilder();
		local SpirvBuilder is fragSpv: SpirvBuilder();
		if({ :sphereInCube }, {
			vertSpv:buildLitReflectVertexShader();
			fragSpv:buildLitReflectFragmentShader();
		}, {
			vertSpv:buildColorVertexShader();
			fragSpv:buildColorFragmentShader();
		});
		local Boolean is ok: :vk:createOffscreen(
			width: w,
			height: h,
			vertSpvAddr: vertSpv:wordsAddr(),
			vertSpvBytes: vertSpv:byteLength(),
			fragSpvAddr: fragSpv:wordsAddr(),
			fragSpvBytes: fragSpv:byteLength()
		);
		vertSpv:dispose();
		fragSpv:dispose();
		if({ !ok }, { return; });
		:vk:setClearColor(r: 0.0, g: 0.0, b: 0.0, a: 0.0);
		if({ :sphereInCube }, {
			local Int is r36Bytes: 24 * 36;
			if({ :roomVert36Addr == 0 }, { :roomVert36Addr: alloc(bytes: r36Bytes); });
			local Int is vi: 0;
			while({ vi < 24 }, {
				local Int is srcOff: vi * 24;
				local Int is dstOff: vi * 36;
				local Int is k: 0;
				while({ k < 24 }, {
					storeI32(ptr: :roomVert36Addr, byteOffset: dstOff + k, val: loadI32(ptr: :roomCube:vertAddr, byteOffset: srcOff + k));
					k: k + 4;
				});
				:vk:packF32(dstAddr: :roomVert36Addr, byteOffset: dstOff + 24, val: 0.0);
				:vk:packF32(dstAddr: :roomVert36Addr, byteOffset: dstOff + 28, val: 0.0);
				:vk:packF32(dstAddr: :roomVert36Addr, byteOffset: dstOff + 32, val: 0.0);
				vi: vi + 1;
			});
			:vk:setMesh(
				vertAddr: :sphere:vertAddr,
				vertBytes: :sphere:vertBytes,
				idxAddr: :sphere:idxAddr,
				idxBytes: :sphere:idxBytes,
				idxCount: :sphere:idxCount
			);
			:vk:setBlendMesh(
				vertAddr: :roomVert36Addr,
				vertBytes: r36Bytes,
				idxAddr: :roomCube:idxAddr,
				idxBytes: :roomCube:idxBytes,
				idxCount: :roomCube:idxCount
			);
		}, {
			:vk:setMesh(
				vertAddr: :cube:vertAddr,
				vertBytes: :cube:vertBytes,
				idxAddr: :cube:idxAddr,
				idxBytes: :cube:idxBytes,
				idxCount: :cube:idxCount
			);
		});
		:vkReady: true;
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if({ !:visible || :sphereInCube }, { return false; });
		if({ :lastTickMs > 0 }, {
			local Int is dt: nowMs - :lastTickMs;
			if({ dt > 0 && dt < 200 }, {
				local Float is dtf: ((dt as Float) / 1000.0) * :speedMult;
				:rotY: :rotY + dtf * 1.1;
				:rotX: :rotX + dtf * 0.65;
			});
		});
		:lastTickMs: nowMs;
		return true;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is w: :px(pt: :widthPt * uiSf);
		local Int is h: :px(pt: :heightPt * uiSf);
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if({ :bounds:width <= 0 || :bounds:height <= 0 }, { return; });
		:ensureVulkan(w: :bounds:width, h: :bounds:height);
		if({ !:vkReady }, {
			local Int is fpx: :px(pt: :activeTheme:sizes:baseTextPt * :activeTheme:sizes:uiScaleFactor);
			local String is errMsg: :vk:lastError();
			local String is msg: if({ errMsg != '' }, { 'Vulkan unavailable: ' . errMsg }, { 'Vulkan unavailable' });
			local Int is muted: :activeTheme:foreground:background:fill:baseColorA():toArgb();
			ctx:drawText(x: :bounds:x + 8, y: :bounds:y + :bounds:height / 2, text: msg, color: muted, pixelHeight: fpx);
			return;
		});

		local Int is needBytes: :bounds:width * :bounds:height * 4;
		if({ :outBufAddr == 0 || needBytes > :outBufBytes }, {
			if({ :outBufAddr != 0 }, { free(ptr: :outBufAddr); });
			:outBufAddr: alloc(bytes: needBytes);
			:outBufBytes: needBytes;
		});

		local Float is aspect: (:bounds:width as Float) / (:bounds:height as Float);
		local Mat4 is proj: Mat4():perspective(fovRad: 0.785398, aspect: aspect, nearZ: 0.1, farZ: 20.0);
		local Float is camZ: if({ :sphereInCube }, { -1.85 }, { -2.45 });
		local Mat4 is view: Mat4():translate(tx: 0.0, ty: 0.0, tz: camZ);
		local Mat4 is model: if({ :sphereInCube }, {
			Mat4():identity()
		}, {
			Mat4():rotateY(rad: :rotY):mul(other: Mat4():rotateX(rad: :rotX))
		});
		local Mat4 is mvp: proj:mul(other: view):mul(other: model);
		mvp:packF32(dstAddr: :mvpAddr);
		:vk:packF32(dstAddr: :mvpAddr, byteOffset: 64, val: :specularity);
		:vk:packF32(dstAddr: :mvpAddr, byteOffset: 68, val: :reflectivity);
		:vk:packF32(dstAddr: :mvpAddr, byteOffset: 72, val: 0.0);
		:vk:packF32(dstAddr: :mvpAddr, byteOffset: 76, val: 0.0);
		:vk:packF32(dstAddr: :mvpAddr, byteOffset: 80, val: 1.85);
		:vk:packF32(dstAddr: :mvpAddr, byteOffset: 84, val: 0.35);
		:vk:packF32(dstAddr: :mvpAddr, byteOffset: 88, val: 0.40);
		:vk:packF32(dstAddr: :mvpAddr, byteOffset: 92, val: 0.45);

		if({ !:vk:renderToPixels(mvpF32Addr: :mvpAddr, outPixelsAddr: :outBufAddr, width: :bounds:width, height: :bounds:height) }, {
			return;
		});

		ctx:blitArgb(dstX: :bounds:x, dstY: :bounds:y, srcAddr: :outBufAddr, srcW: :bounds:width, srcH: :bounds:height);
	}

	## Releases native pixel/push-constant buffers, GPU meshes, and offscreen Vulkan state.
	replace Function is dispose(){
		if({ :vkReady }, {
			:vk:shutdown();
			:vkReady: false;
		});
		:cube:dispose();
		:roomCube:dispose();
		:sphere:dispose();
		if({ :mvpAddr != 0 }, {
			free(ptr: :mvpAddr);
			:mvpAddr: 0;
		});
		if({ :outBufAddr != 0 }, {
			free(ptr: :outBufAddr);
			:outBufAddr: 0;
			:outBufBytes: 0;
		});
		if({ :roomVert36Addr != 0 }, {
			free(ptr: :roomVert36Addr);
			:roomVert36Addr: 0;
		});
	}

	## Destroys native/backing storage owned by this instance.
	Function is destroy(){
		:dispose();
	}
}
