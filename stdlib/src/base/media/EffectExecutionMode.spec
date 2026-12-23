#! Package base:media
#! Execution mode for media pipeline effects.

Enum is EffectExecutionMode{
	replace [String] is namespace: ['base', 'media'];

	INLINE,
	DEDICATED_THREAD
}
