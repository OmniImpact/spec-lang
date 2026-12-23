#! Package base:sysabi:macos
#! Template-filled from macOS Darwin pthread/sched headers by `bin/specbind` (do not hand-edit offsets).

Class is MacOsThreadLayout{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	# --- Enum & macro constants ---
	held Int is RLIMIT_STACK: 3;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_PTHREAD_T: 8;
	held Int is SIZE_PTHREAD_ATTR_T: 64;
	held Int is SIZE_PTHREAD_MUTEX_T: 64;
	held Int is SIZE_PTHREAD_COND_T: 48;
	held Int is SIZE_RLIMIT: 16;
	held Int is SIZE_SCHED_PARAM: 8;
	held Int is OFF_RLIMIT_RLIM_CUR: 0;
	held Int is OFF_SCHED_PARAM_SCHED_PRIORITY: 0;

	# --- Dynamic symbol names ---
	held String is SYM_PTHREAD_CREATE: 'pthread_create';
	held String is SYM_PTHREAD_JOIN: 'pthread_join';
	held String is SYM_PTHREAD_SELF: 'pthread_self';
	held String is SYM_PTHREAD_ATTR_INIT: 'pthread_attr_init';
	held String is SYM_PTHREAD_ATTR_DESTROY: 'pthread_attr_destroy';
	held String is SYM_PTHREAD_ATTR_GETSTACKSIZE: 'pthread_attr_getstacksize';
	held String is SYM_PTHREAD_ATTR_SETSTACKSIZE: 'pthread_attr_setstacksize';
	held String is SYM_PTHREAD_GETSCHEDPARAM: 'pthread_getschedparam';
	held String is SYM_PTHREAD_SETSCHEDPARAM: 'pthread_setschedparam';
	held String is SYM_SCHED_GET_PRIORITY_MIN: 'sched_get_priority_min';
	held String is SYM_SCHED_GET_PRIORITY_MAX: 'sched_get_priority_max';
	held String is SYM_SCHED_YIELD: 'sched_yield';
	held String is SYM_PTHREAD_MUTEX_INIT: 'pthread_mutex_init';
	held String is SYM_PTHREAD_MUTEX_DESTROY: 'pthread_mutex_destroy';
	held String is SYM_PTHREAD_MUTEX_LOCK: 'pthread_mutex_lock';
	held String is SYM_PTHREAD_MUTEX_UNLOCK: 'pthread_mutex_unlock';
	held String is SYM_PTHREAD_COND_INIT: 'pthread_cond_init';
	held String is SYM_PTHREAD_COND_DESTROY: 'pthread_cond_destroy';
	held String is SYM_PTHREAD_COND_WAIT: 'pthread_cond_wait';
	held String is SYM_PTHREAD_COND_SIGNAL: 'pthread_cond_signal';
	held String is SYM_PTHREAD_COND_BROADCAST: 'pthread_cond_broadcast';
	held String is SYM_GETRLIMIT: 'getrlimit';
	held String is SYM_GETENV: 'getenv';
	held String is SYM_STRTOL: 'strtol';
}
