#! Package base:media
#! Timestamped S16LE PCM audio chunk stored inside [MediaEffectCoordinator]'s sliding A/V cache.

Class is MediaCachedAudio{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'struct', List]
	];

	List of Byte is pcm: (byteMode: true);
	Int is ptsMs: 0;
	Int is gen: 0;
}
