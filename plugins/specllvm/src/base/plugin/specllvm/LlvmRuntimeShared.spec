#! Package base:plugin:specllvm
#! Shared LLVM IR fragments for the pure-LLVM OS runtime emitters
#! (`LlvmLinuxRuntime`, `LlvmMacOsRuntime`, `LlvmWindowsRuntime`).

Class is LlvmRuntimeShared{
	replace [String] is namespace: ['base', 'plugin', 'specllvm'];

	## Emits `spec_rt_os_name` returning a pointer to [osGlobal] (e.g. `'@.str.linux'`).
	held Function of String is emitOsName(String is osGlobal){
		local String is tpl: '''
define i64 @spec_rt_os_name() nounwind {
  %p = ptrtoint ptr __OS_GLOBAL__ to i64
  ret i64 %p
}
''';
		return tpl:replaceAll(search: '__OS_GLOBAL__', replacement: osGlobal);
	}

	## Emits `spec_rt_slab_*` and `spec_rt_vm_*` using POSIX `mmap`/`munmap` with [mapFlags].
	held Function of String is emitPosixVmAndSlab(Int is mapFlags){
		local String is mf: "{{mapFlags}}";
		local String is tpl: '''
define i64 @spec_rt_slab_alloc() nounwind {
entry:
  %p = call ptr @mmap(ptr null, i64 131072, i32 3, i32 __MF__, i32 -1, i64 0)
  %raw = ptrtoint ptr %p to i64
  %fail = icmp eq i64 %raw, -1
  br i1 %fail, label %ret0, label %align
ret0:
  ret i64 0
align:
  %add = add i64 %raw, 65535
  %aligned = and i64 %add, -65536
  %has_pre = icmp ugt i64 %aligned, %raw
  br i1 %has_pre, label %unmap_pre, label %chk_post
unmap_pre:
  %pre_sz = sub i64 %aligned, %raw
  call i32 @munmap(ptr %p, i64 %pre_sz)
  br label %chk_post
chk_post:
  %end = add i64 %raw, 131072
  %aend = add i64 %aligned, 65536
  %has_post = icmp ugt i64 %end, %aend
  br i1 %has_post, label %unmap_post, label %done
unmap_post:
  %post_p = inttoptr i64 %aend to ptr
  %post_sz = sub i64 %end, %aend
  call i32 @munmap(ptr %post_p, i64 %post_sz)
  br label %done
done:
  ret i64 %aligned
}

define void @spec_rt_slab_free(i64 %addr) nounwind {
entry:
  %nz = icmp ne i64 %addr, 0
  br i1 %nz, label %do_unmap, label %done
do_unmap:
  %p = inttoptr i64 %addr to ptr
  call i32 @munmap(ptr %p, i64 65536)
  br label %done
done:
  ret void
}

define i64 @spec_rt_vm_alloc(i64 %bytes) nounwind {
entry:
  %le = icmp sle i64 %bytes, 0
  %add = add i64 %bytes, 4095
  %raw_sz = select i1 %le, i64 4096, i64 %add
  %sz = and i64 %raw_sz, -4096
  %p = call ptr @mmap(ptr null, i64 %sz, i32 3, i32 __MF__, i32 -1, i64 0)
  %pi = ptrtoint ptr %p to i64
  %fail = icmp eq i64 %pi, -1
  %res = select i1 %fail, i64 0, i64 %pi
  ret i64 %res
}

define void @spec_rt_vm_free(i64 %addr, i64 %bytes) nounwind {
entry:
  %nz = icmp ne i64 %addr, 0
  br i1 %nz, label %do_unmap, label %done
do_unmap:
  %le = icmp sle i64 %bytes, 0
  %add = add i64 %bytes, 4095
  %raw_sz = select i1 %le, i64 4096, i64 %add
  %sz = and i64 %raw_sz, -4096
  %p = inttoptr i64 %addr to ptr
  call i32 @munmap(ptr %p, i64 %sz)
  br label %done
done:
  ret void
}

define i64 @spec_rt_vm_realloc(i64 %addr, i64 %old_bytes, i64 %new_bytes) nounwind {
entry:
  %z = icmp eq i64 %addr, 0
  br i1 %z, label %fresh, label %chk_same
fresh:
  %fp = call i64 @spec_rt_vm_alloc(i64 %new_bytes)
  ret i64 %fp
chk_same:
  %ole = icmp sle i64 %old_bytes, 0
  %oadd = add i64 %old_bytes, 4095
  %oraw = select i1 %ole, i64 4096, i64 %oadd
  %osz = and i64 %oraw, -4096
  %nle = icmp sle i64 %new_bytes, 0
  %nadd = add i64 %new_bytes, 4095
  %nraw = select i1 %nle, i64 4096, i64 %nadd
  %nsz = and i64 %nraw, -4096
  %same = icmp eq i64 %osz, %nsz
  br i1 %same, label %keep, label %move
keep:
  ret i64 %addr
move:
  %np = call i64 @spec_rt_vm_alloc(i64 %new_bytes)
  %fail = icmp eq i64 %np, 0
  br i1 %fail, label %ret0, label %copy
ret0:
  ret i64 0
copy:
  %lt = icmp slt i64 %old_bytes, %new_bytes
  %cp = select i1 %lt, i64 %old_bytes, i64 %new_bytes
  %has_cp = icmp sgt i64 %cp, 0
  br i1 %has_cp, label %do_cp, label %free_old
do_cp:
  %dp = inttoptr i64 %np to ptr
  %sp = inttoptr i64 %addr to ptr
  call ptr @memcpy(ptr %dp, ptr %sp, i64 %cp)
  br label %free_old
free_old:
  call void @spec_rt_vm_free(i64 %addr, i64 %old_bytes)
  ret i64 %np
}
''';
		return tpl:replaceAll(search: '__MF__', replacement: mf);
	}

	## Emits POSIX `spec_os_set_errno` and `spec_rt_dynlib_*` using [errnoFn] and [dlopenFlags].
	held Function of String is emitPosixDynLibAndOsError(String is errnoFn, Int is dlopenFlags){
		local String is df: "{{dlopenFlags}}";
		local String is tpl: '''
define void @spec_os_set_errno() nounwind {
entry:
  %ep = call ptr @__ERRNO_FN__()
  %err = load i32, ptr %ep, align 4
  %err64 = sext i32 %err to i64
  %z = icmp eq i32 %err, 0
  br i1 %z, label %clear, label %fmt
clear:
  call void @spec_os_set_error(i64 0, ptr null)
  ret void
fmt:
  %s = call ptr @strerror(i32 %err)
  call void @spec_os_set_error(i64 %err64, ptr %s)
  ret void
}

define i64 @spec_rt_dynlib_open(i64 %path_cstr) nounwind {
entry:
  %z = icmp eq i64 %path_cstr, 0
  br i1 %z, label %ret0, label %chk_empty
chk_empty:
  %p = inttoptr i64 %path_cstr to ptr
  %c0 = load i8, ptr %p, align 1
  %e = icmp eq i8 %c0, 0
  br i1 %e, label %ret0, label %do_open
ret0:
  ret i64 0
do_open:
  %h = call ptr @dlopen(ptr %p, i32 __DF__)
  %ok = icmp ne ptr %h, null
  br i1 %ok, label %done, label %fail
fail:
  %err = call ptr @dlerror()
  %has_err = icmp ne ptr %err, null
  %msg = select i1 %has_err, ptr %err, ptr @.str.dlopen_fail
  call void @spec_os_set_error(i64 -1, ptr %msg)
  ret i64 0
done:
  %hi = ptrtoint ptr %h to i64
  ret i64 %hi
}

define i64 @spec_rt_dynlib_sym(i64 %handle, i64 %name_cstr) nounwind {
entry:
  %zh = icmp eq i64 %handle, 0
  %zn = icmp eq i64 %name_cstr, 0
  %bad = or i1 %zh, %zn
  br i1 %bad, label %ret0, label %chk_empty
chk_empty:
  %nm = inttoptr i64 %name_cstr to ptr
  %c0 = load i8, ptr %nm, align 1
  %e = icmp eq i8 %c0, 0
  br i1 %e, label %ret0, label %do_sym
ret0:
  ret i64 0
do_sym:
  %h = inttoptr i64 %handle to ptr
  %s = call ptr @dlsym(ptr %h, ptr %nm)
  %ok = icmp ne ptr %s, null
  br i1 %ok, label %done, label %fail
fail:
  %err = call ptr @dlerror()
  %has_err = icmp ne ptr %err, null
  %msg = select i1 %has_err, ptr %err, ptr @.str.dlsym_fail
  call void @spec_os_set_error(i64 -1, ptr %msg)
  ret i64 0
done:
  %si = ptrtoint ptr %s to i64
  ret i64 %si
}

define void @spec_rt_dynlib_close(i64 %handle) nounwind {
entry:
  %nz = icmp ne i64 %handle, 0
  br i1 %nz, label %do_close, label %done
do_close:
  %h = inttoptr i64 %handle to ptr
  call i32 @dlclose(ptr %h)
  br label %done
done:
  ret void
}
''';
		return tpl:replaceAll(search: '__ERRNO_FN__', replacement: errnoFn):replaceAll(search: '__DF__', replacement: df);
	}

	## Emits POSIX `spec_rt_line`, `spec_rt_error_line`, `spec_rt_argc`, and `spec_rt_argv`.
	held Function of String is emitPosixErrorLine(){
		return '''
@_spec_tls_i64 = external thread_local global [32 x i64]

define void @spec_rt_line(i64 %data_addr, i64 %len) nounwind {
entry:
  %nz = icmp ne i64 %data_addr, 0
  %pos = icmp sgt i64 %len, 0
  %wr_ok = and i1 %nz, %pos
  br i1 %wr_ok, label %do_wr, label %nl
do_wr:
  %p = inttoptr i64 %data_addr to ptr
  call i64 @write(i32 1, ptr %p, i64 %len)
  br label %nl
nl:
  call i64 @write(i32 1, ptr @.str.nl, i64 1)
  ret void
}

define void @spec_rt_error_line(i64 %data_addr, i64 %len) nounwind {
entry:
  %nz = icmp ne i64 %data_addr, 0
  %pos = icmp sgt i64 %len, 0
  %wr_ok = and i1 %nz, %pos
  br i1 %wr_ok, label %do_wr, label %nl
do_wr:
  %p = inttoptr i64 %data_addr to ptr
  call i64 @write(i32 2, ptr %p, i64 %len)
  br label %nl
nl:
  call i64 @write(i32 2, ptr @.str.nl, i64 1)
  ret void
}

define i64 @spec_rt_argc() nounwind {
entry:
  %p = getelementptr [32 x i64], ptr @_spec_tls_i64, i64 0, i64 12
  %c = load i64, ptr %p
  ret i64 %c
}

define i64 @spec_rt_argv(i64 %index) nounwind {
entry:
  %neg = icmp slt i64 %index, 0
  br i1 %neg, label %oob, label %chk
chk:
  %cp = getelementptr [32 x i64], ptr @_spec_tls_i64, i64 0, i64 12
  %c = load i64, ptr %cp
  %ge = icmp sge i64 %index, %c
  br i1 %ge, label %oob, label %ok
ok:
  %ap = getelementptr [32 x i64], ptr @_spec_tls_i64, i64 0, i64 13
  %argv = load i64, ptr %ap
  %az = icmp eq i64 %argv, 0
  br i1 %az, label %oob, label %load
load:
  %base = inttoptr i64 %argv to ptr
  %slot = getelementptr inbounds ptr, ptr %base, i64 %index
  %s = load ptr, ptr %slot
  %si = ptrtoint ptr %s to i64
  ret i64 %si
oob:
  ret i64 0
}
''';
	}

	## Emits POSIX pthread-backed `spec_async_task_started`, `spec_async_task_finished`, and `spec_drain_async_tasks`.
	held Function of String is emitPosixAsyncTasks(){
		return '''
define void @spec_async_task_started() nounwind {
  %old = atomicrmw add ptr @g_spec_active_threads, i32 1 release, align 4
  call i32 @pthread_mutex_lock(ptr @_spec_task_mutex)
  %c = load i32, ptr @_spec_in_flight_tasks, align 4
  %c1 = add i32 %c, 1
  store i32 %c1, ptr @_spec_in_flight_tasks, align 4
  call i32 @pthread_mutex_unlock(ptr @_spec_task_mutex)
  ret void
}

define void @spec_async_task_finished() nounwind {
entry:
  call i32 @pthread_mutex_lock(ptr @_spec_task_mutex)
  %c = load i32, ptr @_spec_in_flight_tasks, align 4
  %c1 = sub i32 %c, 1
  %le = icmp sle i32 %c1, 0
  br i1 %le, label %zero_bcast, label %store_only
zero_bcast:
  store i32 0, ptr @_spec_in_flight_tasks, align 4
  call i32 @pthread_cond_broadcast(ptr @_spec_task_cond)
  br label %unlock
store_only:
  store i32 %c1, ptr @_spec_in_flight_tasks, align 4
  br label %unlock
unlock:
  call i32 @pthread_mutex_unlock(ptr @_spec_task_mutex)
  %old = atomicrmw sub ptr @g_spec_active_threads, i32 1 release, align 4
  ret void
}

define void @spec_drain_async_tasks() nounwind {
entry:
  call i32 @pthread_mutex_lock(ptr @_spec_task_mutex)
  br label %loop
loop:
  %c = load i32, ptr @_spec_in_flight_tasks, align 4
  %gt = icmp sgt i32 %c, 0
  br i1 %gt, label %wait, label %done
wait:
  call i32 @pthread_cond_wait(ptr @_spec_task_cond, ptr @_spec_task_mutex)
  br label %loop
done:
  call i32 @pthread_mutex_unlock(ptr @_spec_task_mutex)
  ret void
}
''';
	}

	## Emits `spec_panic`, `spec_panic_bounds`, `spec_panic_cast`, and `spec_panic_byte_range` terminating with [exitFn].
	held Function of String is emitPanics(String is exitFn){
		local String is tpl: '''
define void @spec_panic(ptr %msg) noreturn nounwind {
  %buf = alloca [512 x i8], align 1
  %nn = icmp ne ptr %msg, null
  %m = select i1 %nn, ptr %msg, ptr @.str.p001_def
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 512, ptr @.str.p001, ptr %m)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @__EXIT_FN__(i32 1)
  unreachable
}

define void @spec_panic_bounds(ptr %coll, i64 %idx, i64 %len) noreturn nounwind {
  %buf = alloca [512 x i8], align 1
  %nn = icmp ne ptr %coll, null
  %c = select i1 %nn, ptr %coll, ptr @.str.p002_def
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 512, ptr @.str.p002, ptr %c, i64 %idx, i64 %len)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @__EXIT_FN__(i32 1)
  unreachable
}

define void @spec_panic_cast(ptr %actual, ptr %target) noreturn nounwind {
  %buf = alloca [512 x i8], align 1
  %na = icmp ne ptr %actual, null
  %a = select i1 %na, ptr %actual, ptr @.str.p003_def
  %nt = icmp ne ptr %target, null
  %t = select i1 %nt, ptr %target, ptr @.str.p003_def
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 512, ptr @.str.p003, ptr %a, ptr %t)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @__EXIT_FN__(i32 1)
  unreachable
}

define void @spec_panic_byte_range(i64 %v) noreturn nounwind {
  %buf = alloca [256 x i8], align 1
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 256, ptr @.str.p004, i64 %v)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @__EXIT_FN__(i32 1)
  unreachable
}
''';
		return tpl:replaceAll(search: '__EXIT_FN__', replacement: exitFn);
	}
}
