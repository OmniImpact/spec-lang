#! Package base:sysinternal
#! OS file watcher floor: scalar/byte-pointer PAL declarations.

Class is FileWatcher{
	replace [String] is namespace: ['base', 'sysinternal'];

	Function of Int is pal_watch_open(Int is out_backend_addr);
	Function of Boolean is pal_watch_add_dir(Int is watch_handle, Int is dir_cstr);
	Function of Int is pal_watch_poll(Int is watch_handle, Int is timeout_ms, Int is out_kind_addr, Int is out_path_buf, Int is path_cap);
	Function is pal_watch_close(Int is watch_handle);
}
