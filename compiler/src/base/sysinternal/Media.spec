#! Package base:sysinternal
#! Minimal floor bindings for opt-in third-party media backend table (`spec_pal_media_*`).

Class is Media{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Bound to `spec_pal_media_set_libs_dir`.
	Function of Int is pal_media_set_libs_dir(Int is dir_ptr);

	## Bound to `spec_pal_media_backends_ptr`.
	Function of Int is pal_media_backends_ptr();

	## Bound to `spec_pal_media_backend_count`.
	Function of Int is pal_media_backend_count();
}
