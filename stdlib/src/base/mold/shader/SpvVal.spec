#! Package base:mold:shader
#! Typed SPIR-V SSA value handle pairing an SSA result/variable ID with its SPIR-V type ID.

## Immutable typed SPIR-V SSA handle used by [SpirvModule] and [ShaderBuilder].
Form is SpvVal{
	replace [String] is namespace: ['base', 'mold', 'shader'];

	Int is id: 0;
	Int is typeId: 0;
}
