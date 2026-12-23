#! Package base:compiler:llvm
#! Pure-LLVM macOS runtime floor (`spec_runtime_macos.ll`): replaces `spec_runtime.c`
#! on macOS with direct `libSystem.B.dylib` declarations and zero C compilation.

Class is LlvmMacOsRuntime{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Emits the complete standalone LLVM IR runtime module for macOS.
	held Function of String is emit(){
		local Array of String is parts: Array();
		parts:add(item: '; Spec Pure-LLVM macOS OS Floor (0-C)');
		parts:add(item: LlvmMacOsRuntime:emitDeclarations());
		parts:add(item: LlvmMacOsRuntime:emitVmAndSlab());
		parts:add(item: LlvmMacOsRuntime:emitDynLibAndOsError());
		parts:add(item: LlvmMacOsRuntime:emitPlatformAndRng());
		parts:add(item: LlvmMacOsRuntime:emitAsyncTasks());
		parts:add(item: LlvmMacOsRuntime:emitPanicAndBacktrace());
		parts:add(item: LlvmMacOsRuntime:emitDeadPalStubs());
		return parts:join(separator: "\n");
	}

	local held Function of String is emitDeclarations(){
		return '''
@g_spec_active_threads = external dso_local global i32
@_spec_in_flight_tasks = internal global i32 0, align 4
@_spec_task_mutex = internal global { i64, [56 x i8] } { i64 850045863, [56 x i8] zeroinitializer }, align 8
@_spec_task_cond = internal global { i64, [40 x i8] } { i64 1018212795, [40 x i8] zeroinitializer }, align 8
@_spec_park_mutex = internal global { i64, [56 x i8] } { i64 850045863, [56 x i8] zeroinitializer }, align 8
@_spec_park_cond = internal global { i64, [40 x i8] } { i64 1018212795, [40 x i8] zeroinitializer }, align 8

@.str.macos = private unnamed_addr constant [6 x i8] c"macos\00"
@.str.avx2_key = private unnamed_addr constant [19 x i8] c"hw.optional.avx2_0\00"
@.str.dlopen_fail = private unnamed_addr constant [14 x i8] c"dlopen failed\00"
@.str.dlsym_fail = private unnamed_addr constant [13 x i8] c"dlsym failed\00"
@.str.no_bt = private unnamed_addr constant [18 x i8] c"SPEC_NO_BACKTRACE\00"
@.str.trace_hdr = private unnamed_addr constant [10 x i8] c"  Trace:\0A\00"
@.str.trace_note = private unnamed_addr constant [82 x i8] c"  Note: Compile with --debug or run via specdbg for source locations and locals.\0A\00"
@.str.bt_mid = private unnamed_addr constant [16 x i8] c"    \E2\95\A0 %d: %s\0A\00"
@.str.bt_end = private unnamed_addr constant [16 x i8] c"    \E2\95\9A %d: %s\0A\00"
@.str.cap_mid = private unnamed_addr constant [14 x i8] c"  \E2\95\A0 %d: %s\0A\00"
@.str.cap_end = private unnamed_addr constant [14 x i8] c"  \E2\95\9A %d: %s\0A\00"
@.str.p001 = private unnamed_addr constant [17 x i8] c"[Panic P001] %s\0A\00"
@.str.p001_def = private unnamed_addr constant [12 x i8] c"fatal error\00"
@.str.p002 = private unnamed_addr constant [64 x i8] c"[Panic P002] %s index out of bounds: index %lld for length %zu\0A\00"
@.str.p002_def = private unnamed_addr constant [11 x i8] c"Collection\00"
@.str.p003 = private unnamed_addr constant [72 x i8] c"[Panic P003] Invalid downcast: instance of '%s' cannot be cast to '%s'\0A\00"
@.str.p003_def = private unnamed_addr constant [8 x i8] c"Unknown\00"
@.str.p004 = private unnamed_addr constant [60 x i8] c"[Panic P004] Byte cast out of range: %lld (must be 0..255)\0A\00"
@.str.nl = private unnamed_addr constant [2 x i8] c"\0A\00"

declare ptr @mmap(ptr, i64, i32, i32, i32, i64) nounwind
declare i32 @munmap(ptr, i64) nounwind
declare ptr @dlopen(ptr, i32) nounwind
declare ptr @dlsym(ptr, ptr) nounwind
declare i32 @dlclose(ptr) nounwind
declare ptr @dlerror() nounwind
declare ptr @__error() nounwind
declare ptr @strerror(i32) nounwind
declare i32 @sysctlbyname(ptr, ptr, ptr, ptr, i64) nounwind
declare void @arc4random_buf(ptr, i64) nounwind
declare i32 @snprintf(ptr, i64, ptr, ...) nounwind
declare i64 @write(i32, ptr, i64) nounwind
declare void @exit(i32) noreturn nounwind
declare ptr @getenv(ptr) nounwind
declare i32 @backtrace(ptr, i32) nounwind
declare ptr @backtrace_symbols(ptr, i32) nounwind
declare i32 @pthread_mutex_lock(ptr) nounwind
declare i32 @pthread_mutex_unlock(ptr) nounwind
declare i32 @pthread_cond_wait(ptr, ptr) nounwind
declare i32 @pthread_cond_timedwait(ptr, ptr, ptr) nounwind
declare i32 @pthread_cond_broadcast(ptr) nounwind
declare i32 @clock_gettime(i32, ptr) nounwind
declare void @free(ptr) nounwind
declare ptr @memcpy(ptr, ptr, i64) nounwind
declare i64 @strlen(ptr) nounwind
declare void @llvm.trap() nounwind
declare void @spec_os_set_error(i64, ptr) nounwind
''';
	}

	local held Function of String is emitVmAndSlab(){
		return '''
define i64 @spec_pal_slab_alloc() nounwind {
entry:
  %p = call ptr @mmap(ptr null, i64 131072, i32 3, i32 4098, i32 -1, i64 0)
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

define void @spec_pal_slab_free(i64 %addr) nounwind {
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

define i64 @spec_pal_vm_alloc(i64 %bytes) nounwind {
entry:
  %le = icmp sle i64 %bytes, 0
  %add = add i64 %bytes, 4095
  %raw_sz = select i1 %le, i64 4096, i64 %add
  %sz = and i64 %raw_sz, -4096
  %p = call ptr @mmap(ptr null, i64 %sz, i32 3, i32 4098, i32 -1, i64 0)
  %pi = ptrtoint ptr %p to i64
  %fail = icmp eq i64 %pi, -1
  %res = select i1 %fail, i64 0, i64 %pi
  ret i64 %res
}

define void @spec_pal_vm_free(i64 %addr, i64 %bytes) nounwind {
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

define i64 @spec_pal_vm_realloc(i64 %addr, i64 %old_bytes, i64 %new_bytes) nounwind {
entry:
  %z = icmp eq i64 %addr, 0
  br i1 %z, label %fresh, label %chk_same
fresh:
  %fp = call i64 @spec_pal_vm_alloc(i64 %new_bytes)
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
  %np = call i64 @spec_pal_vm_alloc(i64 %new_bytes)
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
  call void @spec_pal_vm_free(i64 %addr, i64 %old_bytes)
  ret i64 %np
}
''';
	}

	local held Function of String is emitDynLibAndOsError(){
		return '''
define void @spec_os_set_errno() nounwind {
entry:
  %ep = call ptr @__error()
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

define i64 @spec_pal_dynlib_open(i64 %path_cstr) nounwind {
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
  %h = call ptr @dlopen(ptr %p, i32 5)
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

define i64 @spec_pal_dynlib_sym(i64 %handle, i64 %name_cstr) nounwind {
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

define void @spec_pal_dynlib_close(i64 %handle) nounwind {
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
	}

	local held Function of String is emitPlatformAndRng(){
		return '''
define i64 @spec_pal_os_name() nounwind {
  %p = ptrtoint ptr @.str.macos to i64
  ret i64 %p
}

define i64 @spec_pal_cpu_has_simd() nounwind {
  ret i64 1
}

define i64 @spec_pal_cpu_has_avx2() nounwind {
entry:
  %val = alloca i32, align 4
  %sz = alloca i64, align 8
  store i32 0, ptr %val, align 4
  store i64 4, ptr %sz, align 8
  %rc = call i32 @sysctlbyname(ptr @.str.avx2_key, ptr %val, ptr %sz, ptr null, i64 0)
  %ok = icmp eq i32 %rc, 0
  br i1 %ok, label %chk, label %ret0
chk:
  %v = load i32, ptr %val, align 4
  %nz = icmp ne i32 %v, 0
  %res = zext i1 %nz to i64
  ret i64 %res
ret0:
  ret i64 0
}

define i64 @spec_pal_random_bytes(i64 %dst_addr, i64 %len) nounwind {
entry:
  %zd = icmp eq i64 %dst_addr, 0
  %zl = icmp sle i64 %len, 0
  %bad = or i1 %zd, %zl
  br i1 %bad, label %fail, label %ok
fail:
  ret i64 -1
ok:
  %dst = inttoptr i64 %dst_addr to ptr
  call void @arc4random_buf(ptr %dst, i64 %len)
  ret i64 0
}

define void @spec_pal_error_line(i64 %data_addr, i64 %len) nounwind {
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
''';
	}

	local held Function of String is emitAsyncTasks(){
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

define void @spec_pal_wait_word(i64 %addr, i64 %expected, i64 %timeout_ms) nounwind {
entry:
  %nz = icmp ne i64 %addr, 0
  br i1 %nz, label %do_lock, label %ret_now
ret_now:
  ret void
do_lock:
  %p = inttoptr i64 %addr to ptr
  call i32 @pthread_mutex_lock(ptr @_spec_park_mutex)
  %cur = load atomic i64, ptr %p seq_cst, align 8
  %eq = icmp eq i64 %cur, %expected
  br i1 %eq, label %do_wait, label %unlock
do_wait:
  %ms_pos = icmp sgt i64 %timeout_ms, 0
  %ms = select i1 %ms_pos, i64 %timeout_ms, i64 1
  %ts = alloca [2 x i64], align 8
  call i32 @clock_gettime(i32 0, ptr %ts)
  %sec = load i64, ptr %ts, align 8
  %nsec_ptr = getelementptr i64, ptr %ts, i64 1
  %nsec = load i64, ptr %nsec_ptr, align 8
  %add_sec = sdiv i64 %ms, 1000
  %rem_ms = srem i64 %ms, 1000
  %add_ns = mul i64 %rem_ms, 1000000
  %raw_ns = add i64 %nsec, %add_ns
  %carry_s = sdiv i64 %raw_ns, 1000000000
  %final_ns = srem i64 %raw_ns, 1000000000
  %sec1 = add i64 %sec, %add_sec
  %final_sec = add i64 %sec1, %carry_s
  store i64 %final_sec, ptr %ts, align 8
  store i64 %final_ns, ptr %nsec_ptr, align 8
  call i32 @pthread_cond_timedwait(ptr @_spec_park_cond, ptr @_spec_park_mutex, ptr %ts)
  br label %unlock
unlock:
  call i32 @pthread_mutex_unlock(ptr @_spec_park_mutex)
  ret void
}

define void @spec_pal_wake_word(i64 %addr) nounwind {
entry:
  call i32 @pthread_mutex_lock(ptr @_spec_park_mutex)
  call i32 @pthread_cond_broadcast(ptr @_spec_park_cond)
  call i32 @pthread_mutex_unlock(ptr @_spec_park_mutex)
  ret void
}
''';
	}

	local held Function of String is emitPanicAndBacktrace(){
		return '''
define internal void @_spec_write_stderr_cstr(ptr %s) nounwind {
entry:
  %z = icmp eq ptr %s, null
  br i1 %z, label %done, label %wr
wr:
  %len = call i64 @strlen(ptr %s)
  %pos = icmp ugt i64 %len, 0
  br i1 %pos, label %do_wr, label %done
do_wr:
  call i64 @write(i32 2, ptr %s, i64 %len)
  br label %done
done:
  ret void
}

define internal void @_spec_print_backtrace() nounwind {
entry:
  %nobt = call ptr @getenv(ptr @.str.no_bt)
  %has_nobt = icmp ne ptr %nobt, null
  br i1 %has_nobt, label %chk_nobt, label %do_bt
chk_nobt:
  %c0 = load i8, ptr %nobt, align 1
  %nz = icmp ne i8 %c0, 0
  %n0 = icmp ne i8 %c0, 48
  %skip = and i1 %nz, %n0
  br i1 %skip, label %done, label %do_bt
do_bt:
  %frames = alloca [24 x ptr], align 8
  %line = alloca [384 x i8], align 1
  %n = call i32 @backtrace(ptr %frames, i32 24)
  %gt1 = icmp sgt i32 %n, 1
  br i1 %gt1, label %get_syms, label %done
get_syms:
  %syms = call ptr @backtrace_symbols(ptr %frames, i32 %n)
  %ok = icmp ne ptr %syms, null
  br i1 %ok, label %hdr, label %done
hdr:
  call void @_spec_write_stderr_cstr(ptr @.str.trace_hdr)
  br label %loop
loop:
  %i = phi i32 [ 1, %hdr ], [ %i1, %loop_body ]
  %more = icmp slt i32 %i, %n
  br i1 %more, label %loop_body, label %after_loop
loop_body:
  %i64 = sext i32 %i to i64
  %sp = getelementptr inbounds ptr, ptr %syms, i64 %i64
  %s = load ptr, ptr %sp, align 8
  %i1 = add i32 %i, 1
  %has_next = icmp slt i32 %i1, %n
  %fmt = select i1 %has_next, ptr @.str.bt_mid, ptr @.str.bt_end
  %idx = sub i32 %i, 1
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %line, i64 384, ptr %fmt, i32 %idx, ptr %s)
  call void @_spec_write_stderr_cstr(ptr %line)
  br label %loop
after_loop:
  call void @_spec_write_stderr_cstr(ptr @.str.trace_note)
  call void @free(ptr %syms)
  br label %done
done:
  ret void
}

define i64 @spec_pal_capture_backtrace(i64 %out_buf_addr, i64 %out_cap, i64 %skip_frames) nounwind {
entry:
  %z = icmp eq i64 %out_buf_addr, 0
  %small = icmp sle i64 %out_cap, 1
  %bad = or i1 %z, %small
  br i1 %bad, label %ret0, label %init
ret0:
  ret i64 0
init:
  %out = inttoptr i64 %out_buf_addr to ptr
  store i8 0, ptr %out, align 1
  %frames = alloca [28 x ptr], align 8
  %n = call i32 @backtrace(ptr %frames, i32 28)
  %has_sk = icmp sgt i64 %skip_frames, 0
  %sk32 = trunc i64 %skip_frames to i32
  %start = select i1 %has_sk, i32 %sk32, i32 1
  %empty = icmp sge i32 %start, %n
  br i1 %empty, label %ret0, label %get_syms
get_syms:
  %syms = call ptr @backtrace_symbols(ptr %frames, i32 %n)
  %ok = icmp ne ptr %syms, null
  br i1 %ok, label %prep, label %ret0
prep:
  %span = sub i32 %n, %start
  %too_many = icmp sgt i32 %span, 14
  %s14 = add i32 %start, 14
  %max_end = select i1 %too_many, i32 %s14, i32 %n
  br label %loop
loop:
  %i = phi i32 [ %start, %prep ], [ %i1, %loop_next ]
  %pos = phi i64 [ 0, %prep ], [ %pos1, %loop_next ]
  %more = icmp slt i32 %i, %max_end
  br i1 %more, label %body, label %finish
body:
  %i64 = sext i32 %i to i64
  %sp = getelementptr inbounds ptr, ptr %syms, i64 %i64
  %s = load ptr, ptr %sp, align 8
  %i1 = add i32 %i, 1
  %has_next = icmp slt i32 %i1, %max_end
  %fmt = select i1 %has_next, ptr @.str.cap_mid, ptr @.str.cap_end
  %idx = sub i32 %i, %start
  %dst = getelementptr inbounds i8, ptr %out, i64 %pos
  %rem = sub i64 %out_cap, %pos
  %w32 = call i32 (ptr, i64, ptr, ...) @snprintf(ptr %dst, i64 %rem, ptr %fmt, i32 %idx, ptr %s)
  %wneg = icmp slt i32 %w32, 0
  %w64 = sext i32 %w32 to i64
  %wov = icmp uge i64 %w64, %rem
  %stop = or i1 %wneg, %wov
  br i1 %stop, label %finish, label %loop_next
loop_next:
  %pos1 = add i64 %pos, %w64
  br label %loop
finish:
  %final_pos = phi i64 [ %pos, %loop ], [ %pos, %body ]
  call void @free(ptr %syms)
  ret i64 %final_pos
}

define void @spec_panic(ptr %msg) noreturn nounwind {
  %buf = alloca [512 x i8], align 1
  %nn = icmp ne ptr %msg, null
  %m = select i1 %nn, ptr %msg, ptr @.str.p001_def
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 512, ptr @.str.p001, ptr %m)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @exit(i32 1)
  unreachable
}

define void @spec_panic_bounds(ptr %coll, i64 %idx, i64 %len) noreturn nounwind {
  %buf = alloca [512 x i8], align 1
  %nn = icmp ne ptr %coll, null
  %c = select i1 %nn, ptr %coll, ptr @.str.p002_def
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 512, ptr @.str.p002, ptr %c, i64 %idx, i64 %len)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @exit(i32 1)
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
  call void @exit(i32 1)
  unreachable
}

define void @spec_panic_byte_range(i64 %v) noreturn nounwind {
  %buf = alloca [256 x i8], align 1
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 256, ptr @.str.p004, i64 %v)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @exit(i32 1)
  unreachable
}
''';
	}

	local held Function of String is emitDeadPalStubs(){
		# Linker stubs for non-macOS else-branches in stdlib (stripped by -Wl,-dead_strip
		# when unreferenced; trap immediately if ever reached on macOS).
		# Remove once Linux and Windows port off the C PAL.
		local [String] is syms: [
			'spec_cond_broadcast', 'spec_cond_create', 'spec_cond_destroy', 'spec_cond_signal', 'spec_cond_wait',
			'spec_console_binary_mode', 'spec_cpu_time_us', 'spec_mem_current_kb', 'spec_mem_peak_kb',
			'spec_mutex_create', 'spec_mutex_destroy', 'spec_mutex_lock', 'spec_mutex_unlock',
			'spec_pal_console_free', 'spec_pal_dir_close', 'spec_pal_dir_mkdir', 'spec_pal_dir_next',
			'spec_pal_dir_open_cstr', 'spec_pal_dir_rmdir', 'spec_pal_exe_dir', 'spec_pal_exe_path',
			'spec_pal_file_close', 'spec_pal_file_exists', 'spec_pal_file_flush', 'spec_pal_file_free',
			'spec_pal_file_open', 'spec_pal_file_read', 'spec_pal_file_read_chunk', 'spec_pal_file_remove',
			'spec_pal_file_rename', 'spec_pal_file_seek', 'spec_pal_file_size_cstr', 'spec_pal_file_stat_cstr',
			'spec_pal_file_tell', 'spec_pal_file_temp', 'spec_pal_file_write', 'spec_pal_file_write_chunk',
			'spec_pal_gid_name', 'spec_pal_last_error_cstr', 'spec_pal_poll_byte', 'spec_pal_print',
			'spec_pal_print_line', 'spec_pal_raw_mode', 'spec_pal_read_bytes', 'spec_pal_read_line',
			'spec_pal_socket_accept', 'spec_pal_socket_local_port', 'spec_pal_socket_recv', 'spec_pal_socket_send',
			'spec_pal_tcp_connect', 'spec_pal_tcp_listen', 'spec_pal_udp_bind', 'spec_pal_udp_recvfrom',
			'spec_pal_udp_sendto', 'spec_pal_uid_name', 'spec_pal_watch_add_dir', 'spec_pal_watch_close',
			'spec_pal_watch_open', 'spec_pal_watch_poll', 'spec_pal_window_center', 'spec_pal_window_click_x',
			'spec_pal_window_click_y', 'spec_pal_window_close', 'spec_pal_window_consume_close_request',
			'spec_pal_window_display_handle', 'spec_pal_window_dpi', 'spec_pal_window_get_clipboard',
			'spec_pal_window_height', 'spec_pal_window_maximize', 'spec_pal_window_menu_add_item',
			'spec_pal_window_menu_add_menu', 'spec_pal_window_menu_begin', 'spec_pal_window_menu_commit',
			'spec_pal_window_menu_update_item', 'spec_pal_window_mods', 'spec_pal_window_next_char',
			'spec_pal_window_next_key', 'spec_pal_window_open', 'spec_pal_window_open_ex',
			'spec_pal_window_pointer_down', 'spec_pal_window_pointer_x', 'spec_pal_window_pointer_y',
			'spec_pal_window_poll', 'spec_pal_window_poll_click', 'spec_pal_window_poll_event',
			'spec_pal_window_poll_menu_action', 'spec_pal_window_poll_right_click', 'spec_pal_window_poll_scroll_x',
			'spec_pal_window_poll_scroll_y', 'spec_pal_window_poll_timeout', 'spec_pal_window_pop_dropped_file',
			'spec_pal_window_present', 'spec_pal_window_right_click_x', 'spec_pal_window_right_click_y',
			'spec_pal_window_screen_height', 'spec_pal_window_screen_width', 'spec_pal_window_set_app_id',
			'spec_pal_window_set_clipboard', 'spec_pal_window_set_cursor', 'spec_pal_window_set_custom_cursor',
			'spec_pal_window_set_icon', 'spec_pal_window_set_intercept_close', 'spec_pal_window_set_min_size',
			'spec_pal_window_set_physical_dpi', 'spec_pal_window_set_size', 'spec_pal_window_set_title',
			'spec_pal_window_start_move', 'spec_pal_window_supports_os_menu_bar', 'spec_pal_window_surface_handle',
			'spec_pal_window_width', 'spec_process_exit', 'spec_process_get_pid', 'spec_socket_close',
			'spec_socket_poll', 'spec_socket_set_timeout', 'spec_term_enable_vt', 'spec_term_height',
			'spec_term_is_tty', 'spec_term_width', 'spec_thread_count', 'spec_thread_current_id',
			'spec_thread_join', 'spec_thread_set_priority', 'spec_thread_spawn', 'spec_thread_yield'
		];
		local Array of String is out: Array();
		local Int is i: 0;
		while { i < syms:length() } {
			local String is s: syms:get(index: i, default: '');
			out:add(item: "define void @{{s}}() noreturn nounwind { call void @llvm.trap() unreachable }");
			i: i + 1;
		}
		return out:join(separator: "\n");
	}
}
