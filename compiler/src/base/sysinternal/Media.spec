#! Package base:sysinternal
#! Floor bindings for opt-in third-party media library discovery and decoding (`spec_pal_media_*`).
#! Only `base:media` (via `base:sys:MediaPal`) is permitted to call these declarations.

Class is Media{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Sets the extracted shared-library directory path for dynamic media backends.
	Function of Int is pal_media_set_libs_dir(Int is dir_ptr);

	## Writes newline-separated names of registered third-party media libraries into [out_buf].
	Function of Int is pal_media_loaded_libs(Int is out_buf, Int is out_cap);

	## Writes newline-separated codec names for [lib_ptr] and [kind_ptr] (`audio`, `video`, `image`) into [out_buf].
	Function of Int is pal_media_codecs(Int is lib_ptr, Int is kind_ptr, Int is out_buf, Int is out_cap);

	## Returns bitmask (`1`=image, `2`=audio, `4`=video) if [lib_ptr] can decode [path_ptr].
	Function of Int is pal_media_supports_file(Int is lib_ptr, Int is path_ptr);

	## Decodes an image at [path_ptr] via [lib_ptr], writing `[argb_ptr, width, height]` to [out_meta_i64_ptr].
	Function of Int is pal_media_decode_image(Int is lib_ptr, Int is path_ptr, Int is out_meta_i64_ptr);

	## Frees native memory allocated by [lib_ptr].
	Function of Int is pal_media_free(Int is lib_ptr, Int is ptr);

	## Opens a media stream at [path_ptr] via [lib_ptr], writing `[has_a, has_v, sr, ch, w, h, dur_ms]` to [out_meta_i64_ptr].
	Function of Int is pal_media_stream_open(Int is lib_ptr, Int is path_ptr, Int is out_meta_i64_ptr);

	## Seeks [handle] to [pos_ms].
	Function of Int is pal_media_stream_seek(Int is lib_ptr, Int is handle, Int is pos_ms);

	## Reads up to [max_bytes] of S16LE PCM into [out_pcm_ptr], writing PTS ms to [out_pts_ptr].
	Function of Int is pal_media_stream_read_audio(Int is lib_ptr, Int is handle, Int is out_pcm_ptr, Int is max_bytes, Int is out_pts_ptr);

	## Reads the next video frame as ARGB32 into [out_argb_ptr], writing PTS ms to [out_pts_ptr].
	Function of Int is pal_media_stream_read_video(Int is lib_ptr, Int is handle, Int is out_argb_ptr, Int is dst_w, Int is dst_h, Int is out_pts_ptr);

	## Closes [handle].
	Function of Int is pal_media_stream_close(Int is lib_ptr, Int is handle);
}
