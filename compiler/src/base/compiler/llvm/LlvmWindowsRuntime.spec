#! Package base:compiler:llvm
#! Pure-LLVM Windows runtime floor (`spec_runtime_windows.ll`): replaces `spec_runtime.c`
#! on Windows with direct Win32 `kernel32.dll` / `ucrtbase` declarations and zero C compilation.

Class is LlvmWindowsRuntime{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Emits the complete standalone LLVM IR runtime module for Windows.
	held Function of String is emit(){
		local Array of String is parts: Array();
		parts:add(item: '; Spec Pure-LLVM Windows OS Floor (0-C)');
		parts:add(item: LlvmWindowsRuntime:emitDeclarations());
		parts:add(item: LlvmWindowsRuntime:emitVmAndSlab());
		parts:add(item: LlvmWindowsRuntime:emitDynLibAndOsError());
		parts:add(item: LlvmWindowsRuntime:emitPlatformAndRng());
		parts:add(item: LlvmWindowsRuntime:emitAsyncTasks());
		parts:add(item: LlvmWindowsRuntime:emitPanicAndBacktrace());
		parts:add(item: LlvmWindowsRuntime:emitDeadPalStubs());
		return parts:join(separator: "\n");
	}

	local held Function of String is emitDeclarations(){
		return '''
@g_spec_active_threads = external dso_local global i32
@_spec_in_flight_tasks = internal global i32 0, align 4
@_spec_task_lock = internal global ptr null, align 8
@_spec_task_cond = internal global ptr null, align 8
@_spec_park_lock = internal global ptr null, align 8
@_spec_park_cond = internal global ptr null, align 8
@_spec_bcrypt_fn = internal global ptr null, align 8
@_spec_bcrypt_init = internal global i32 0, align 4

@.str.windows = private unnamed_addr constant [8 x i8] c"windows\00"
@.str.bcrypt_dll = private unnamed_addr constant [11 x i8] c"bcrypt.dll\00"
@.str.bcrypt_sym = private unnamed_addr constant [16 x i8] c"BCryptGenRandom\00"
@.str.load_fail = private unnamed_addr constant [20 x i8] c"LoadLibraryA failed\00"
@.str.sym_fail = private unnamed_addr constant [22 x i8] c"GetProcAddress failed\00"
@.str.no_bt = private unnamed_addr constant [18 x i8] c"SPEC_NO_BACKTRACE\00"
@.str.trace_hdr = private unnamed_addr constant [10 x i8] c"  Trace:\0A\00"
@.str.trace_note = private unnamed_addr constant [82 x i8] c"  Note: Compile with --debug or run via specdbg for source locations and locals.\0A\00"
@.str.bt_mid = private unnamed_addr constant [20 x i8] c"    \E2\95\A0 %d: 0x%llx\0A\00"
@.str.bt_end = private unnamed_addr constant [20 x i8] c"    \E2\95\9A %d: 0x%llx\0A\00"
@.str.cap_mid = private unnamed_addr constant [18 x i8] c"  \E2\95\A0 %d: 0x%llx\0A\00"
@.str.cap_end = private unnamed_addr constant [18 x i8] c"  \E2\95\9A %d: 0x%llx\0A\00"
@.str.p001 = private unnamed_addr constant [17 x i8] c"[Panic P001] %s\0A\00"
@.str.p001_def = private unnamed_addr constant [12 x i8] c"fatal error\00"
@.str.p002 = private unnamed_addr constant [64 x i8] c"[Panic P002] %s index out of bounds: index %lld for length %zu\0A\00"
@.str.p002_def = private unnamed_addr constant [11 x i8] c"Collection\00"
@.str.p003 = private unnamed_addr constant [72 x i8] c"[Panic P003] Invalid downcast: instance of '%s' cannot be cast to '%s'\0A\00"
@.str.p003_def = private unnamed_addr constant [8 x i8] c"Unknown\00"
@.str.p004 = private unnamed_addr constant [60 x i8] c"[Panic P004] Byte cast out of range: %lld (must be 0..255)\0A\00"
@.str.nl = private unnamed_addr constant [2 x i8] c"\0A\00"

declare dllimport ptr @VirtualAlloc(ptr, i64, i32, i32) nounwind
declare dllimport i32 @VirtualFree(ptr, i64, i32) nounwind
declare dllimport ptr @LoadLibraryA(ptr) nounwind
declare dllimport ptr @LoadLibraryExA(ptr, ptr, i32) nounwind
declare dllimport ptr @GetProcAddress(ptr, ptr) nounwind
declare dllimport i32 @FreeLibrary(ptr) nounwind
declare dllimport i32 @GetLastError() nounwind
declare dllimport i32 @FormatMessageA(i32, ptr, i32, i32, ptr, i32, ptr) nounwind
declare dllimport i32 @IsProcessorFeaturePresent(i32) nounwind
declare dllimport ptr @GetStdHandle(i32) nounwind
declare dllimport i32 @WriteFile(ptr, ptr, i32, ptr, ptr) nounwind
declare dllimport i32 @GetEnvironmentVariableA(ptr, ptr, i32) nounwind
declare dllimport i16 @RtlCaptureStackBackTrace(i32, i32, ptr, ptr) nounwind
declare dllimport void @AcquireSRWLockExclusive(ptr) nounwind
declare dllimport void @ReleaseSRWLockExclusive(ptr) nounwind
declare dllimport i32 @SleepConditionVariableSRW(ptr, ptr, i32, i32) nounwind
declare dllimport void @WakeAllConditionVariable(ptr) nounwind
declare dllimport void @ExitProcess(i32) noreturn nounwind
declare i32 @snprintf(ptr, i64, ptr, ...) nounwind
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
  %p = call ptr @VirtualAlloc(ptr null, i64 65536, i32 12288, i32 4)
  %raw = ptrtoint ptr %p to i64
  ret i64 %raw
}

define void @spec_pal_slab_free(i64 %addr) nounwind {
entry:
  %nz = icmp ne i64 %addr, 0
  br i1 %nz, label %do_free, label %done
do_free:
  %p = inttoptr i64 %addr to ptr
  call i32 @VirtualFree(ptr %p, i64 0, i32 32768)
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
  %p = call ptr @VirtualAlloc(ptr null, i64 %sz, i32 12288, i32 4)
  %pi = ptrtoint ptr %p to i64
  ret i64 %pi
}

define void @spec_pal_vm_free(i64 %addr, i64 %bytes) nounwind {
entry:
  %nz = icmp ne i64 %addr, 0
  br i1 %nz, label %do_free, label %done
do_free:
  %p = inttoptr i64 %addr to ptr
  call i32 @VirtualFree(ptr %p, i64 0, i32 32768)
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
  %err = call i32 @GetLastError()
  %z = icmp eq i32 %err, 0
  br i1 %z, label %clear, label %fmt
clear:
  call void @spec_os_set_error(i64 0, ptr null)
  ret void
fmt:
  %buf = alloca [256 x i8], align 1
  %n = call i32 @FormatMessageA(i32 4608, ptr null, i32 %err, i32 0, ptr %buf, i32 256, ptr null)
  %ok = icmp ugt i32 %n, 0
  %msg = select i1 %ok, ptr %buf, ptr @.str.load_fail
  %err64 = zext i32 %err to i64
  call void @spec_os_set_error(i64 %err64, ptr %msg)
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
  br i1 %e, label %ret0, label %chk_abs
ret0:
  ret i64 0
chk_abs:
  %c1p = getelementptr inbounds i8, ptr %p, i64 1
  %c1 = load i8, ptr %c1p, align 1
  %is_colon = icmp eq i8 %c1, 58
  %is_slash = icmp eq i8 %c0, 47
  %is_bslash = icmp eq i8 %c0, 92
  %is_lead = or i1 %is_slash, %is_bslash
  %is_abs = or i1 %is_colon, %is_lead
  br i1 %is_abs, label %norm_loop_init, label %rel_open
norm_loop_init:
  %wbuf = alloca [4096 x i8], align 1
  br label %norm_loop
norm_loop:
  %idx = phi i64 [ 0, %norm_loop_init ], [ %idx1, %norm_step ]
  %room = icmp ult i64 %idx, 4095
  br i1 %room, label %norm_load, label %norm_end
norm_load:
  %sp = getelementptr inbounds i8, ptr %p, i64 %idx
  %ch = load i8, ptr %sp, align 1
  %nul = icmp eq i8 %ch, 0
  br i1 %nul, label %norm_end, label %norm_step
norm_step:
  %is_fwd = icmp eq i8 %ch, 47
  %och = select i1 %is_fwd, i8 92, i8 %ch
  %dp = getelementptr inbounds i8, ptr %wbuf, i64 %idx
  store i8 %och, ptr %dp, align 1
  %idx1 = add i64 %idx, 1
  br label %norm_loop
norm_end:
  %idx_fin = phi i64 [ %idx, %norm_loop ], [ %idx, %norm_load ]
  %nul_p = getelementptr inbounds i8, ptr %wbuf, i64 %idx_fin
  store i8 0, ptr %nul_p, align 1
  %ha = call ptr @LoadLibraryExA(ptr %wbuf, ptr null, i32 8)
  %oka = icmp ne ptr %ha, null
  br i1 %oka, label %done_abs, label %fail
done_abs:
  %hia = ptrtoint ptr %ha to i64
  ret i64 %hia
rel_open:
  %hr = call ptr @LoadLibraryA(ptr %p)
  %okr = icmp ne ptr %hr, null
  br i1 %okr, label %done_rel, label %fail
done_rel:
  %hir = ptrtoint ptr %hr to i64
  ret i64 %hir
fail:
  call void @spec_os_set_errno()
  ret i64 0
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
  %s = call ptr @GetProcAddress(ptr %h, ptr %nm)
  %ok = icmp ne ptr %s, null
  br i1 %ok, label %done, label %fail
fail:
  call void @spec_os_set_error(i64 -1, ptr @.str.sym_fail)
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
  call i32 @FreeLibrary(ptr %h)
  br label %done
done:
  ret void
}
''';
	}

	local held Function of String is emitPlatformAndRng(){
		return '''
define i64 @spec_pal_os_name() nounwind {
  %p = ptrtoint ptr @.str.windows to i64
  ret i64 %p
}

define i64 @spec_pal_cpu_has_simd() nounwind {
  ret i64 1
}

define i64 @spec_pal_cpu_has_avx2() nounwind {
entry:
  %r = call i32 @IsProcessorFeaturePresent(i32 40)
  %nz = icmp ne i32 %r, 0
  %res = zext i1 %nz to i64
  ret i64 %res
}

define i64 @spec_pal_random_bytes(i64 %dst_addr, i64 %len) nounwind {
entry:
  %zd = icmp eq i64 %dst_addr, 0
  %zl = icmp sle i64 %len, 0
  %bad = or i1 %zd, %zl
  br i1 %bad, label %fail, label %chk_init
fail:
  ret i64 -1
chk_init:
  %inited = load atomic i32, ptr @_spec_bcrypt_init monotonic, align 4
  %need = icmp eq i32 %inited, 0
  br i1 %need, label %do_init, label %call_fn
do_init:
  %mod = call ptr @LoadLibraryA(ptr @.str.bcrypt_dll)
  %has_mod = icmp ne ptr %mod, null
  br i1 %has_mod, label %load_sym, label %mark_done
load_sym:
  %sym = call ptr @GetProcAddress(ptr %mod, ptr @.str.bcrypt_sym)
  store atomic ptr %sym, ptr @_spec_bcrypt_fn release, align 8
  br label %mark_done
mark_done:
  store atomic i32 1, ptr @_spec_bcrypt_init release, align 4
  br label %call_fn
call_fn:
  %fn = load atomic ptr, ptr @_spec_bcrypt_fn acquire, align 8
  %ok = icmp ne ptr %fn, null
  br i1 %ok, label %do_rng, label %fail
do_rng:
  %dst = inttoptr i64 %dst_addr to ptr
  %len32 = trunc i64 %len to i32
  %st = call i32 %fn(ptr null, ptr %dst, i32 %len32, i32 2)
  %good = icmp eq i32 %st, 0
  %res = select i1 %good, i64 0, i64 -1
  ret i64 %res
}

define internal void @_spec_write_stderr_bytes(ptr %p, i64 %len) nounwind {
entry:
  %zp = icmp eq ptr %p, null
  %zl = icmp sle i64 %len, 0
  %bad = or i1 %zp, %zl
  br i1 %bad, label %done, label %do_wr
do_wr:
  %h = call ptr @GetStdHandle(i32 -12)
  %zh = icmp eq ptr %h, null
  %hi = ptrtoint ptr %h to i64
  %inv = icmp eq i64 %hi, -1
  %badh = or i1 %zh, %inv
  br i1 %badh, label %done, label %wr
wr:
  %wrote = alloca i32, align 4
  store i32 0, ptr %wrote, align 4
  %len32 = trunc i64 %len to i32
  call i32 @WriteFile(ptr %h, ptr %p, i32 %len32, ptr %wrote, ptr null)
  br label %done
done:
  ret void
}

define void @spec_pal_error_line(i64 %data_addr, i64 %len) nounwind {
entry:
  %p = inttoptr i64 %data_addr to ptr
  call void @_spec_write_stderr_bytes(ptr %p, i64 %len)
  call void @_spec_write_stderr_bytes(ptr @.str.nl, i64 1)
  ret void
}
''';
	}

	local held Function of String is emitAsyncTasks(){
		return '''
define void @spec_async_task_started() nounwind {
  %old = atomicrmw add ptr @g_spec_active_threads, i32 1 release, align 4
  call void @AcquireSRWLockExclusive(ptr @_spec_task_lock)
  %c = load i32, ptr @_spec_in_flight_tasks, align 4
  %c1 = add i32 %c, 1
  store i32 %c1, ptr @_spec_in_flight_tasks, align 4
  call void @ReleaseSRWLockExclusive(ptr @_spec_task_lock)
  ret void
}

define void @spec_async_task_finished() nounwind {
entry:
  call void @AcquireSRWLockExclusive(ptr @_spec_task_lock)
  %c = load i32, ptr @_spec_in_flight_tasks, align 4
  %c1 = sub i32 %c, 1
  %le = icmp sle i32 %c1, 0
  br i1 %le, label %zero_bcast, label %store_only
zero_bcast:
  store i32 0, ptr @_spec_in_flight_tasks, align 4
  call void @WakeAllConditionVariable(ptr @_spec_task_cond)
  br label %unlock
store_only:
  store i32 %c1, ptr @_spec_in_flight_tasks, align 4
  br label %unlock
unlock:
  call void @ReleaseSRWLockExclusive(ptr @_spec_task_lock)
  %old = atomicrmw sub ptr @g_spec_active_threads, i32 1 release, align 4
  ret void
}

define void @spec_drain_async_tasks() nounwind {
entry:
  call void @AcquireSRWLockExclusive(ptr @_spec_task_lock)
  br label %loop
loop:
  %c = load i32, ptr @_spec_in_flight_tasks, align 4
  %gt = icmp sgt i32 %c, 0
  br i1 %gt, label %wait, label %done
wait:
  call i32 @SleepConditionVariableSRW(ptr @_spec_task_cond, ptr @_spec_task_lock, i32 -1, i32 0)
  br label %loop
done:
  call void @ReleaseSRWLockExclusive(ptr @_spec_task_lock)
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
  call void @AcquireSRWLockExclusive(ptr @_spec_park_lock)
  %cur = load atomic i64, ptr %p seq_cst, align 8
  %eq = icmp eq i64 %cur, %expected
  br i1 %eq, label %do_wait, label %unlock
do_wait:
  %ms_pos = icmp sgt i64 %timeout_ms, 0
  %ms = select i1 %ms_pos, i64 %timeout_ms, i64 1
  %ms32 = trunc i64 %ms to i32
  call i32 @SleepConditionVariableSRW(ptr @_spec_park_cond, ptr @_spec_park_lock, i32 %ms32, i32 0)
  br label %unlock
unlock:
  call void @ReleaseSRWLockExclusive(ptr @_spec_park_lock)
  ret void
}

define void @spec_pal_wake_word(i64 %addr) nounwind {
entry:
  call void @AcquireSRWLockExclusive(ptr @_spec_park_lock)
  call void @WakeAllConditionVariable(ptr @_spec_park_cond)
  call void @ReleaseSRWLockExclusive(ptr @_spec_park_lock)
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
  call void @_spec_write_stderr_bytes(ptr %s, i64 %len)
  br label %done
done:
  ret void
}

define internal void @_spec_print_backtrace() nounwind {
entry:
  %ebuf = alloca [32 x i8], align 1
  %en = call i32 @GetEnvironmentVariableA(ptr @.str.no_bt, ptr %ebuf, i32 32)
  %has_e = icmp ugt i32 %en, 0
  br i1 %has_e, label %chk_e, label %do_bt
chk_e:
  %c0 = load i8, ptr %ebuf, align 1
  %nz = icmp ne i8 %c0, 0
  %n0 = icmp ne i8 %c0, 48
  %skip = and i1 %nz, %n0
  br i1 %skip, label %done, label %do_bt
do_bt:
  %frames = alloca [24 x ptr], align 8
  %line = alloca [128 x i8], align 1
  %n16 = call i16 @RtlCaptureStackBackTrace(i32 1, i32 24, ptr %frames, ptr null)
  %n = zext i16 %n16 to i32
  %gt0 = icmp sgt i32 %n, 0
  br i1 %gt0, label %hdr, label %done
hdr:
  call void @_spec_write_stderr_cstr(ptr @.str.trace_hdr)
  br label %loop
loop:
  %i = phi i32 [ 0, %hdr ], [ %i1, %loop_body ]
  %more = icmp slt i32 %i, %n
  br i1 %more, label %loop_body, label %after_loop
loop_body:
  %i64 = sext i32 %i to i64
  %fp = getelementptr inbounds ptr, ptr %frames, i64 %i64
  %addr = load ptr, ptr %fp, align 8
  %addr64 = ptrtoint ptr %addr to i64
  %i1 = add i32 %i, 1
  %has_next = icmp slt i32 %i1, %n
  %fmt = select i1 %has_next, ptr @.str.bt_mid, ptr @.str.bt_end
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %line, i64 128, ptr %fmt, i32 %i, i64 %addr64)
  call void @_spec_write_stderr_cstr(ptr %line)
  br label %loop
after_loop:
  call void @_spec_write_stderr_cstr(ptr @.str.trace_note)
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
  %has_sk = icmp sgt i64 %skip_frames, 0
  %sk32 = trunc i64 %skip_frames to i32
  %start = select i1 %has_sk, i32 %sk32, i32 1
  %n16 = call i16 @RtlCaptureStackBackTrace(i32 %start, i32 14, ptr %frames, ptr null)
  %n = zext i16 %n16 to i32
  br label %loop
loop:
  %i = phi i32 [ 0, %init ], [ %i1, %loop_next ]
  %pos = phi i64 [ 0, %init ], [ %pos1, %loop_next ]
  %more = icmp slt i32 %i, %n
  br i1 %more, label %body, label %finish
body:
  %i64 = sext i32 %i to i64
  %fp = getelementptr inbounds ptr, ptr %frames, i64 %i64
  %addr = load ptr, ptr %fp, align 8
  %addr64 = ptrtoint ptr %addr to i64
  %i1 = add i32 %i, 1
  %has_next = icmp slt i32 %i1, %n
  %fmt = select i1 %has_next, ptr @.str.cap_mid, ptr @.str.cap_end
  %dst = getelementptr inbounds i8, ptr %out, i64 %pos
  %rem = sub i64 %out_cap, %pos
  %w32 = call i32 (ptr, i64, ptr, ...) @snprintf(ptr %dst, i64 %rem, ptr %fmt, i32 %i, i64 %addr64)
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
  ret i64 %final_pos
}

define void @spec_panic(ptr %msg) noreturn nounwind {
  %buf = alloca [512 x i8], align 1
  %nn = icmp ne ptr %msg, null
  %m = select i1 %nn, ptr %msg, ptr @.str.p001_def
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 512, ptr @.str.p001, ptr %m)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @ExitProcess(i32 1)
  unreachable
}

define void @spec_panic_bounds(ptr %coll, i64 %idx, i64 %len) noreturn nounwind {
  %buf = alloca [512 x i8], align 1
  %nn = icmp ne ptr %coll, null
  %c = select i1 %nn, ptr %coll, ptr @.str.p002_def
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 512, ptr @.str.p002, ptr %c, i64 %idx, i64 %len)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @ExitProcess(i32 1)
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
  call void @ExitProcess(i32 1)
  unreachable
}

define void @spec_panic_byte_range(i64 %v) noreturn nounwind {
  %buf = alloca [256 x i8], align 1
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 256, ptr @.str.p004, i64 %v)
  call void @_spec_write_stderr_cstr(ptr %buf)
  call void @_spec_print_backtrace()
  call void @ExitProcess(i32 1)
  unreachable
}
''';
	}

	local held Function of String is emitDeadPalStubs(){
		# Linker stubs for non-Windows else-branches in stdlib (stripped when unreferenced;
		# trap immediately if ever reached on Windows).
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
