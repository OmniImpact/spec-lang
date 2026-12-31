#! Package base:mold:shader
#! RAII wrapper pairing compiled vertex and fragment SPIR-V modules for Vulkan pipelines.

## Owns compiled vertex and fragment [SpirvBuilder] buffers and disposes both cleanly together.
Class is ShaderProgram{
	replace [String] is namespace: ['base', 'mold', 'shader'];

	merge [[String]] is using: [
		['base', 'mold', SpirvBuilder]
	];

	local SpirvBuilder is vertSpv: ();
	local SpirvBuilder is fragSpv: ();

	## Wraps pre-built [vertSpv] and [fragSpv] SPIR-V modules.
	replace Function is init(SpirvBuilder is vertSpv: (), SpirvBuilder is fragSpv: ()){
		:vertSpv: vertSpv;
		:fragSpv: fragSpv;
	}

	## Returns the native memory address of the vertex shader SPIR-V bytecode.
	Function of Int is vertAddr(){ return vertSpv:wordsAddr(); }

	## Returns the byte length of the vertex shader SPIR-V bytecode.
	Function of Int is vertBytes(){ return vertSpv:byteLength(); }

	## Returns the native memory address of the fragment shader SPIR-V bytecode.
	Function of Int is fragAddr(){ return fragSpv:wordsAddr(); }

	## Returns the byte length of the fragment shader SPIR-V bytecode.
	Function of Int is fragBytes(){ return fragSpv:byteLength(); }

	## Returns `true` when both vertex and fragment modules have valid compiled bytecode.
	Function of Boolean is isValid(){
		return vertSpv:wordsAddr() != 0 && vertSpv:byteLength() > 0 &&
			fragSpv:wordsAddr() != 0 && fragSpv:byteLength() > 0;
	}

	## Releases both native SPIR-V buffers.
	Function is dispose(){
		vertSpv:dispose();
		fragSpv:dispose();
	}

	## Destroys native SPIR-V buffers owned by this shader program.
	Function is destroy(){
		dispose();
	}
}
