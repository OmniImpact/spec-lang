#! Package base:mold:shader
#! High-level preset shader factories over [SpirvBuilder] for 3D Vulkan rendering.

## Builds ready-to-use [ShaderProgram] pairs for common 3D and 2D Vulkan pipelines.
Class is ShaderPresets{
	replace [String] is namespace: ['base', 'mold', 'shader'];

	merge [[String]] is using: [
		['base', 'mold', SpirvBuilder],
		['base', 'mold', 'shader', [ShaderBuilder, ShaderProgram, SpvVal]]
	];

	local held Function of SpirvBuilder is buildColorVert(Boolean is rgba, Boolean is exportWorldPos){
		local ShaderBuilder is sb: (isFragment: false);
		local SpvVal is inPos: sb:inVec3(loc: 0);
		local SpvVal is inCol: if({ rgba }, { sb:inVec4(loc: 1) }, { sb:inVec3(loc: 1) });
		local SpvVal is outPos: sb:outPosition();
		local SpvVal is outCol: if({ rgba }, { sb:outVec4(loc: 0) }, { sb:outVec3(loc: 0) });
		local SpvVal is outWPos: if({ exportWorldPos }, { sb:outVec3(loc: 1) }, { SpvVal() });
		local Int is pc: sb:pushBlock(memberTypes: [sb:mod:tyMat4()], offsets: [0]);
		local SpvVal is mvp: sb:loadPush(blockId: pc, index: 0, elemTy: sb:mod:tyMat4());
		local SpvVal is pos3: sb:load(varVal: inPos);
		local SpvVal is pos4: sb:vec4From3(v3: pos3, w: sb:f32(val: 1.0));
		sb:store(varVal: outPos, value: sb:mat4Mul(m: mvp, v: pos4));
		sb:store(varVal: outCol, value: sb:load(varVal: inCol));
		if { exportWorldPos } then { sb:store(varVal: outWPos, value: pos3); }
		return sb:build();
	}

	## Builds the standard 3D per-vertex color (`xyz + rgb`, push-constant MVP) shader program.
	held Function of ShaderProgram is color(){
		local SpirvBuilder is vert: ShaderPresets:buildColorVert(rgba: false, exportWorldPos: false);
		local ShaderBuilder is fs: (isFragment: true);
		local SpvVal is inCol: fs:inVec3(loc: 0);
		local SpvVal is outCol: fs:outVec4(loc: 0);
		fs:store(varVal: outCol, value: fs:vec4From3(v3: fs:load(varVal: inCol), w: fs:f32(val: 1.0)));
		return ShaderProgram(vertSpv: vert, fragSpv: fs:build());
	}

	## Builds the 2D textured fullscreen overlay shader program.
	held Function of ShaderProgram is overlay(){
		local SpirvBuilder is vert: ();
		local SpirvBuilder is frag: ();
		vert:buildOverlayVertexShader();
		frag:buildOverlayFragmentShader();
		return ShaderProgram(vertSpv: vert, fragSpv: frag);
	}

	## Builds the 2D fullscreen GPU outer-edge selection outline shader program.
	held Function of ShaderProgram is edgeOutline(){
		local SpirvBuilder is vert: ();
		local SpirvBuilder is frag: ();
		vert:buildOverlayVertexShader();
		frag:buildEdgeOutlineFragmentShader();
		return ShaderProgram(vertSpv: vert, fragSpv: frag);
	}

	## Builds the 3D per-vertex color + push-constant alpha (`offset 64`) shader program for translucent overlay lines.
	held Function of ShaderProgram is colorAlpha(){
		local SpirvBuilder is vert: ShaderPresets:buildColorVert(rgba: false, exportWorldPos: false);
		local ShaderBuilder is fs: (isFragment: true);
		local SpvVal is inCol: fs:inVec3(loc: 0);
		local SpvVal is outCol: fs:outVec4(loc: 0);
		local Int is pc: fs:pushBlock(memberTypes: [fs:mod:tyFloat32()], offsets: [64]);
		local SpvVal is alpha: fs:loadPush(blockId: pc, index: 0, elemTy: fs:mod:tyFloat32());
		fs:store(varVal: outCol, value: fs:vec4From3(v3: fs:load(varVal: inCol), w: alpha));
		return ShaderProgram(vertSpv: vert, fragSpv: fs:build());
	}

	## Builds the 3D per-vertex RGBA (`xyz + rgba`, push-constant MVP) shader program for alpha-blended translucent geometry.
	held Function of ShaderProgram is colorRgba(){
		local SpirvBuilder is vert: ShaderPresets:buildColorVert(rgba: true, exportWorldPos: false);
		local ShaderBuilder is fs: (isFragment: true);
		local SpvVal is inCol: fs:inVec4(loc: 0);
		local SpvVal is outCol: fs:outVec4(loc: 0);
		fs:store(varVal: outCol, value: fs:load(varVal: inCol));
		return ShaderProgram(vertSpv: vert, fragSpv: fs:build());
	}

	## Builds the 3D falloff-grid (`xyz + rgb` + per-fragment camera-depth band & radial alpha falloff) shader program.
	held Function of ShaderProgram is gridFalloff(){
		local SpirvBuilder is vert: ShaderPresets:buildColorVert(rgba: false, exportWorldPos: true);
		local ShaderBuilder is fs: (isFragment: true);
		local SpvVal is inCol: fs:inVec3(loc: 0);
		local SpvVal is inWPos: fs:inVec3(loc: 1);
		local SpvVal is outCol: fs:outVec4(loc: 0);
		local Int is v4Ty: fs:mod:tyVec4();
		local Int is pc: fs:pushBlock(memberTypes: [v4Ty, v4Ty, v4Ty, v4Ty], offsets: [64, 80, 96, 112]);
		local SpvVal is p0: fs:loadPush(blockId: pc, index: 0, elemTy: v4Ty);
		local SpvVal is p1: fs:loadPush(blockId: pc, index: 1, elemTy: v4Ty);
		local SpvVal is p2: fs:loadPush(blockId: pc, index: 2, elemTy: v4Ty);
		local SpvVal is p3: fs:loadPush(blockId: pc, index: 3, elemTy: v4Ty);

		local SpvVal is wpos: fs:load(varVal: inWPos);
		local SpvVal is zero: fs:f32(val: 0.0);
		local SpvVal is one: fs:f32(val: 1.0);
		# Camera-depth band falloff
		local SpvVal is depth: fs:dot(a: fs:sub(a: wpos, b: fs:xyz(v4: p0)), b: fs:xyz(v4: p1));
		local SpvVal is delta: fs:sub(a: depth, b: fs:extract(v: p0, idx: 3));
		local SpvVal is isNear: fs:lt(a: delta, b: zero);
		local SpvVal is absDelta: fs:select(cond: isNear, tVal: fs:neg(a: delta), fVal: delta);
		local SpvVal is invSpan: fs:select(cond: isNear, tVal: fs:extract(v: p1, idx: 3), fVal: fs:extract(v: p2, idx: 3));
		local SpvVal is depthFade: fs:maxF32(x: fs:sub(a: one, b: fs:mul(a: absDelta, b: invSpan)), minVal: zero);
		# Smooth radial falloff around focus point
		local SpvVal is relFocus: fs:sub(a: wpos, b: fs:xyz(v4: p2));
		local SpvVal is distSq: fs:dot(a: relFocus, b: relFocus);
		local SpvVal is radFade: fs:maxF32(x: fs:sub(a: one, b: fs:mul(a: distSq, b: fs:extract(v: p3, idx: 1))), minVal: zero);
		# Smoothstep & combine
		local SpvVal is alpha: fs:mul(
			a: fs:mul(a: fs:extract(v: p3, idx: 0), b: fs:smoothstep01(t: depthFade)),
			b: fs:smoothstep01(t: radFade)
		);
		fs:store(varVal: outCol, value: fs:vec4From3(v3: fs:load(varVal: inCol), w: alpha));
		return ShaderProgram(vertSpv: vert, fragSpv: fs:build());
	}

	## Builds the 3D lit + sky-reflected (`xyz + normal + rgb`) shader program.
	held Function of ShaderProgram is litReflect(){
		local SpirvBuilder is vert: ();
		local SpirvBuilder is frag: ();
		vert:buildLitReflectVertexShader();
		frag:buildLitReflectFragmentShader();
		return ShaderProgram(vertSpv: vert, fragSpv: frag);
	}
}
