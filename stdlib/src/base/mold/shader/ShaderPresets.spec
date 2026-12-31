#! Package base:mold:shader
#! High-level preset shader factories over [SpirvBuilder] for 3D Vulkan rendering.

## Builds ready-to-use [ShaderProgram] pairs for common 3D and 2D Vulkan pipelines.
Class is ShaderPresets{
	replace [String] is namespace: ['base', 'mold', 'shader'];

	merge [[String]] is using: [
		['base', 'mold', SpirvBuilder],
		['base', 'mold', 'shader', ShaderProgram]
	];

	## Builds the standard 3D per-vertex color (`xyz + rgb`, push-constant MVP) shader program.
	held Function of ShaderProgram is color(){
		local SpirvBuilder is vert: ();
		local SpirvBuilder is frag: ();
		vert:buildColorVertexShader();
		frag:buildColorFragmentShader();
		return ShaderProgram(vertSpv: vert, fragSpv: frag);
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
		local SpirvBuilder is vert: ();
		local SpirvBuilder is frag: ();
		vert:buildColorVertexShader();
		frag:buildColorAlphaFragmentShader();
		return ShaderProgram(vertSpv: vert, fragSpv: frag);
	}

	## Builds the 3D per-vertex RGBA (`xyz + rgba`, push-constant MVP) shader program for alpha-blended translucent geometry.
	held Function of ShaderProgram is colorRgba(){
		local SpirvBuilder is vert: ();
		local SpirvBuilder is frag: ();
		vert:buildColorRgbaVertexShader();
		frag:buildColorRgbaFragmentShader();
		return ShaderProgram(vertSpv: vert, fragSpv: frag);
	}

	## Builds the 3D falloff-grid (`xyz + rgb` + per-fragment camera-depth band & radial alpha falloff) shader program.
	held Function of ShaderProgram is gridFalloff(){
		local SpirvBuilder is vert: ();
		local SpirvBuilder is frag: ();
		vert:buildGridFalloffVertexShader();
		frag:buildGridFalloffFragmentShader();
		return ShaderProgram(vertSpv: vert, fragSpv: frag);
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
