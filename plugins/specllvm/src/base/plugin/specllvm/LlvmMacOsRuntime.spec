#! Package base:plugin:specllvm
#! Pure-LLVM macOS runtime floor (`spec_runtime_macos.ll`): replaces `spec_runtime.c`
#! on macOS with direct `libSystem.B.dylib` declarations and zero C compilation.

Class is LlvmMacOsRuntime{
	replace [String] is namespace: ['base', 'plugin', 'specllvm'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'plugin', 'specllvm', LlvmRuntimeShared]
	];

	## Emits the complete standalone LLVM IR runtime module for macOS.
	held Function of String is emit(){
		local Array of String is parts: Array();
		parts:add(item: '; Spec Pure-LLVM macOS OS Floor (0-C)');
		parts:add(item: LlvmMacOsRuntime:emitDeclarations());
		parts:add(item: LlvmRuntimeShared:emitPosixVmAndSlab(mapFlags: 4098));
		parts:add(item: LlvmRuntimeShared:emitPosixDynLibAndOsError(errnoFn: '__error', dlopenFlags: 5));
		parts:add(item: LlvmRuntimeShared:emitOsName(osGlobal: '@.str.macos'));
		parts:add(item: LlvmMacOsRuntime:emitPlatformAndRng());
		parts:add(item: LlvmRuntimeShared:emitPosixErrorLine());
		parts:add(item: LlvmMacOsRuntime:emitSyscall());
		parts:add(item: LlvmRuntimeShared:emitPosixAsyncTasks());
		parts:add(item: LlvmMacOsRuntime:emitWaitWake());
		parts:add(item: LlvmMacOsRuntime:emitBacktrace());
		parts:add(item: LlvmRuntimeShared:emitPanics(exitFn: 'exit'));
		return parts:join(separator: "\n");
	}

	local held Function of String is emitSyscall(){
		return '''
define i64 @spec_rt_syscall5(i64 %nr, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5) nounwind {
entry:
  ret i64 -38
}
''';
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

	local held Function of String is emitPlatformAndRng(){
		return '''
define i64 @spec_rt_cpu_has_simd() nounwind {
  ret i64 1
}

define i64 @spec_rt_cpu_has_avx2() nounwind {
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

define i64 @spec_rt_random_bytes(i64 %dst_addr, i64 %len) nounwind {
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

''';
	}

	local held Function of String is emitWaitWake(){
		return '''
define void @spec_rt_wait_word(i64 %addr, i64 %expected, i64 %timeout_ms) nounwind {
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

define void @spec_rt_wake_word(i64 %addr) nounwind {
entry:
  call i32 @pthread_mutex_lock(ptr @_spec_park_mutex)
  call i32 @pthread_cond_broadcast(ptr @_spec_park_cond)
  call i32 @pthread_mutex_unlock(ptr @_spec_park_mutex)
  ret void
}
''';
	}

	local held Function of String is emitBacktrace(){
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

define i64 @spec_rt_capture_backtrace(i64 %out_buf_addr, i64 %out_cap, i64 %skip_frames) nounwind {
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
''';
	}
}
