#! Package base:tooling:install
#! macOS app bundle packaging, `.icns` generation, `.dmg`/`.zip` archiving,
#! install (`~/Applications` or `/Applications`), standalone extraction, and uninstall.

## macOS implementation of `base:tooling:install` (never calls `Process:exit`).
Class is MacOsInstaller{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'data', as Json()],
		['base', 'fabric', 'svg', [SvgBitmap, SvgRenderer]],
		['base', 'struct', [Array, List, Map]],
		['base', 'sys', [as Dir(), as File(), as Mem(), as Path(), as Process(), as Time(), as Uri()]],
		['base', 'tooling', 'install', [AppInspector, InstallAction, InstallManifest, InstallMetaUtil, InstallResult, InstallScope, InstallStep, StepStatus]]
	];

	local held Function is pushLeU16(List of Byte is buf, Int is val){
		buf:push(item: (val & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
	}

	local held Function is pushBeU32(List of Byte is buf, Int is val){
		buf:push(item: ((val >> 24) & 255) as Byte);
		buf:push(item: ((val >> 16) & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
		buf:push(item: (val & 255) as Byte);
	}

	local held Function of Boolean is writeTgaFromBitmap(SvgBitmap is bmp, String is tgaPath){
		if { bmp:argbAddr == 0 || bmp:width <= 0 || bmp:height <= 0 } then { return false; }
		local List of Byte is tga: List(byteMode: true);
		tga:push(item: 0 as Byte);
		tga:push(item: 0 as Byte);
		tga:push(item: 2 as Byte);
		times 9 { (Int is _zi) tga:push(item: 0 as Byte); }
		MacOsInstaller:pushLeU16(buf: tga, val: bmp:width);
		MacOsInstaller:pushLeU16(buf: tga, val: bmp:height);
		tga:push(item: 32 as Byte);
		tga:push(item: 40 as Byte);
		local Int is totalBytes: bmp:width * bmp:height * 4;
		times totalBytes { (Int is bi)
			tga:push(item: (Mem:loadByte(ptr: bmp:argbAddr, byteOffset: bi) & 255) as Byte);
		}
		return File:fileWrite(path: tgaPath, content: tga:toString());
	}

	local held Function is blendBitmapCentered(SvgBitmap is dst, SvgBitmap is src, Int is offX, Int is offY){
		if { dst:argbAddr == 0 || src:argbAddr == 0 } then { return; }
		local Int is sy: 0;
		while { sy < src:height } {
			local Int is dy: offY + sy;
			if { dy >= 0 && dy < dst:height } then {
				local Int is sx: 0;
				while { sx < src:width } {
					local Int is dx: offX + sx;
					if { dx >= 0 && dx < dst:width } then {
						local Int is sOff: (sy * src:width + sx) * 4;
						local Int is dOff: (dy * dst:width + dx) * 4;
						local Int is sb: Mem:loadByte(ptr: src:argbAddr, byteOffset: sOff) & 255;
						local Int is sg: Mem:loadByte(ptr: src:argbAddr, byteOffset: sOff + 1) & 255;
						local Int is sr: Mem:loadByte(ptr: src:argbAddr, byteOffset: sOff + 2) & 255;
						local Int is sa: Mem:loadByte(ptr: src:argbAddr, byteOffset: sOff + 3) & 255;
						if { sa > 0 } then {
							if { sa >= 250 } then {
								Mem:storeByte(ptr: dst:argbAddr, byteOffset: dOff, val: sb);
								Mem:storeByte(ptr: dst:argbAddr, byteOffset: dOff + 1, val: sg);
								Mem:storeByte(ptr: dst:argbAddr, byteOffset: dOff + 2, val: sr);
								Mem:storeByte(ptr: dst:argbAddr, byteOffset: dOff + 3, val: sa);
							} else {
								local Int is inv: 255 - sa;
								local Int is db: Mem:loadByte(ptr: dst:argbAddr, byteOffset: dOff) & 255;
								local Int is dg: Mem:loadByte(ptr: dst:argbAddr, byteOffset: dOff + 1) & 255;
								local Int is dr: Mem:loadByte(ptr: dst:argbAddr, byteOffset: dOff + 2) & 255;
								local Int is da: Mem:loadByte(ptr: dst:argbAddr, byteOffset: dOff + 3) & 255;
								Mem:storeByte(ptr: dst:argbAddr, byteOffset: dOff, val: (sb * sa + db * inv) / 255);
								Mem:storeByte(ptr: dst:argbAddr, byteOffset: dOff + 1, val: (sg * sa + dg * inv) / 255);
								Mem:storeByte(ptr: dst:argbAddr, byteOffset: dOff + 2, val: (sr * sa + dr * inv) / 255);
								local Int is oa: sa + (da * inv) / 255;
								Mem:storeByte(ptr: dst:argbAddr, byteOffset: dOff + 3, val: if({ oa > 255 }, { 255 }, { oa }));
							}
						}
					}
					sx: sx + 1;
				}
			}
			sy: sy + 1;
		}
	}

	local held Function of Boolean is writeCompositeTga(SvgBitmap is baseBmp, SvgBitmap is overlayBmp, String is tgaPath){
		if { baseBmp:argbAddr == 0 || baseBmp:width <= 0 || baseBmp:height <= 0 } then { return false; }
		local Int is bytes: baseBmp:width * baseBmp:height * 4;
		local Int is copyAddr: Mem:alloc(bytes: bytes);
		if { copyAddr == 0 } then { return false; }
		Mem:copy(dst: copyAddr, src: baseBmp:argbAddr, bytes: bytes);
		local SvgBitmap is tmp: (argbAddr: copyAddr, width: baseBmp:width, height: baseBmp:height);
		local Int is ox: (baseBmp:width - overlayBmp:width) / 2;
		local Int is oy: (baseBmp:height * 61) / 100 - overlayBmp:height / 2;
		MacOsInstaller:blendBitmapCentered(dst: tmp, src: overlayBmp, offX: ox, offY: oy);
		return MacOsInstaller:writeTgaFromBitmap(bmp: tmp, tgaPath: tgaPath);
	}

	## Builds a macOS `.icns` icon file at [destIcns] from [iconPath] (`.icns`, `.svg`, or `.png`).
	## When [baseBoxSvg] is non-empty, composites an SVG app icon onto the box (or renders the box alone).
	held Function of Boolean is buildMacosIcns(String is iconPath, String is destIcns, String is baseBoxSvg: ''){
		local Boolean is hasFile: iconPath != '' && File:fileExists(path: iconPath);
		if { !hasFile && baseBoxSvg == '' } then { return false; }
		local String is low: if({ hasFile }, { iconPath:toLower() }, { '' });
		if { baseBoxSvg == '' && low:endsWith(suffix: '.icns') } then {
			return Process:execute(command: 'cp', args: Array(['-f', iconPath, destIcns])) == 0;
		}
		if { baseBoxSvg == '' && !low:endsWith(suffix: '.svg') && !low:endsWith(suffix: '.png') } then { return false; }
		local String is tmpDir: Uri:systemTempDir();
		local String is pidStr: "{{Process:getPid()}}_{{Time:monotonicMs()}}";
		local Array of Int is sizes: Array([16, 32, 32, 64, 128, 256, 512]);
		local Array of String is tags: Array(['icp4', 'icp5', 'ic11', 'ic12', 'ic07', 'ic08', 'ic09']);
		local Array of String is chunkTags: Array();
		local Array of String is chunkData: Array();
		local String is svgText: '';
		if { hasFile && low:endsWith(suffix: '.svg') } then {
			svgText: File:fileRead(path: iconPath, default: '');
			if { svgText == '' && baseBoxSvg == '' } then { return false; }
		}
		times sizes:length() { (Int is si)
			local Int is sz: sizes:get(index: si, default: 0);
			local String is tag: tags:get(index: si, default: '');
			local String is szStr: sz as String;
			local String is pngPath: "{{tmpDir}}/spec_icon_{{pidStr}}_{{szStr}}.png";
			local Boolean is madePng: false;
			if { svgText != '' || baseBoxSvg != '' } then {
				local String is tgaPath: "{{tmpDir}}/spec_icon_{{pidStr}}_{{szStr}}.tga";
				local Boolean is wroteTga: false;
				if { baseBoxSvg != '' && svgText != '' } then {
					local Int is innerSz: (sz * 44) / 100;
					if { innerSz < 8 } then { innerSz: sz; }
					local SvgBitmap is baseBmp: SvgRenderer:shared:rasterize(svgSrc: baseBoxSvg, widthPx: sz, heightPx: sz);
					local SvgBitmap is appBmp: SvgRenderer:shared:rasterize(svgSrc: svgText, widthPx: innerSz, heightPx: innerSz);
					wroteTga: MacOsInstaller:writeCompositeTga(baseBmp: baseBmp, overlayBmp: appBmp, tgaPath: tgaPath);
				} else if { baseBoxSvg != '' } then {
					local SvgBitmap is boxBmp: SvgRenderer:shared:rasterize(svgSrc: baseBoxSvg, widthPx: sz, heightPx: sz);
					wroteTga: MacOsInstaller:writeTgaFromBitmap(bmp: boxBmp, tgaPath: tgaPath);
				} else {
					local SvgBitmap is bmp: SvgRenderer:shared:rasterize(svgSrc: svgText, widthPx: sz, heightPx: sz);
					wroteTga: MacOsInstaller:writeTgaFromBitmap(bmp: bmp, tgaPath: tgaPath);
				}
				if { wroteTga } then {
					local Int is sc: Process:execute(command: '/bin/sh', args: Array([
						'-c', 'sips -s format png "$1" --out "$2" >/dev/null 2>&1', '_', tgaPath, pngPath
					]));
					File:fileRemove(path: tgaPath);
					madePng: (sc == 0 && File:fileExists(path: pngPath));
				}
			} else {
				local Int is sc: Process:execute(command: '/bin/sh', args: Array([
					'-c', 'sips -z "$1" "$1" "$2" --out "$3" >/dev/null 2>&1', '_', szStr, iconPath, pngPath
				]));
				madePng: (sc == 0 && File:fileExists(path: pngPath));
			}
			if { madePng } then {
				local String is pngBytes: File:fileRead(path: pngPath, default: '');
				File:fileRemove(path: pngPath);
				if { pngBytes:byteLength() > 0 } then {
					chunkTags:add(item: tag);
					chunkData:add(item: pngBytes);
					if { sz == 256 } then {
						chunkTags:add(item: 'ic13');
						chunkData:add(item: pngBytes);
					}
					if { sz == 512 } then {
						chunkTags:add(item: 'ic14');
						chunkData:add(item: pngBytes);
					}
				}
			}
		}
		if { chunkTags:length() == 0 } then { return false; }
		local Int is totalLen: 8;
		times chunkData:length() { (Int is ci)
			totalLen: totalLen + 8 + chunkData:get(index: ci, default: ''):byteLength();
		}
		local List of Byte is icns: List(byteMode: true);
		icns:appendString(value: 'icns');
		MacOsInstaller:pushBeU32(buf: icns, val: totalLen);
		times chunkTags:length() { (Int is ci)
			local String is cTag: chunkTags:get(index: ci, default: '');
			local String is cDat: chunkData:get(index: ci, default: '');
			icns:appendString(value: cTag);
			MacOsInstaller:pushBeU32(buf: icns, val: 8 + cDat:byteLength());
			icns:appendString(value: cDat);
		}
		return File:fileWrite(path: destIcns, content: icns:toString());
	}

	## Builds the XML `Info.plist` contents for a macOS `.app` bundle.
	held Function of String is buildMacosInfoPlist(
		String is name,
		String is version,
		String is description,
		Boolean is hasIcon,
		Array is fileExtsCfg
	){
		local String is safeName: InstallMetaUtil:escapeXml(s: name);
		local String is safeVer: InstallMetaUtil:escapeXml(s: if({ version != '' }, { version }, { '0.1.0' }));
		local String is bundleId: "org.speclang.{{name:toLower():replaceAll(search: ' ', replacement: '-')}}";
		local String is plist: "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
			. "<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">\n"
			. "<plist version=\"1.0\">\n<dict>\n"
			. "  <key>CFBundleDevelopmentRegion</key>\n  <string>en</string>\n"
			. "  <key>CFBundleExecutable</key>\n  <string>{{safeName}}</string>\n"
			. "  <key>CFBundleIdentifier</key>\n  <string>{{InstallMetaUtil:escapeXml(s: bundleId)}}</string>\n"
			. "  <key>CFBundleInfoDictionaryVersion</key>\n  <string>6.0</string>\n"
			. "  <key>CFBundleName</key>\n  <string>{{safeName}}</string>\n"
			. "  <key>CFBundleDisplayName</key>\n  <string>{{safeName}}</string>\n"
			. "  <key>CFBundlePackageType</key>\n  <string>APPL</string>\n"
			. "  <key>CFBundleShortVersionString</key>\n  <string>{{safeVer}}</string>\n"
			. "  <key>CFBundleVersion</key>\n  <string>{{safeVer}}</string>\n"
			. "  <key>LSMinimumSystemVersion</key>\n  <string>11.0</string>\n"
			. "  <key>NSHighResolutionCapable</key>\n  <true/>\n"
			. "  <key>NSSupportsAutomaticGraphicsSwitching</key>\n  <true/>\n";
		if { hasIcon } then {
			plist: "{{plist}}  <key>CFBundleIconFile</key>\n  <string>{{safeName}}.icns</string>\n";
		}
		local Array of String is bareExts: Array();
		times fileExtsCfg:length() { (Int is ei)
			local String is rawExt: Json:getStringAt(arr: fileExtsCfg, index: ei, default: '');
			local String is ext: '';
			if { rawExt != '' } then {
				ext: InstallMetaUtil:normalizeExt(ext: rawExt);
			} else {
				local Map is obj: Json:getObjectAt(arr: fileExtsCfg, index: ei);
				ext: InstallMetaUtil:normalizeExt(ext: Json:getString(obj: obj, key: 'ext'));
			}
			if { ext:startsWith(prefix: '.') && ext:length() > 1 } then {
				InstallMetaUtil:appendUniqueStr(list: bareExts, val: ext:substring(start: 1, end: ext:length()));
			}
		}
		if { bareExts:length() > 0 } then {
			local String is roleName: if({ description != '' }, { InstallMetaUtil:escapeXml(s: description) }, { "{{safeName}} Document" });
			local Array of String is docParts: Array([
				plist,
				"  <key>CFBundleDocumentTypes</key>\n  <array>\n    <dict>\n",
				"      <key>CFBundleTypeName</key>\n      <string>{{roleName}}</string>\n",
				"      <key>CFBundleTypeRole</key>\n      <string>Editor</string>\n",
				"      <key>CFBundleTypeExtensions</key>\n      <array>\n"
			]);
			times bareExts:length() { (Int is bi)
				docParts:add(item: "        <string>{{InstallMetaUtil:escapeXml(s: bareExts:get(index: bi, default: ''))}}</string>\n");
			}
			docParts:add(item: "      </array>\n    </dict>\n  </array>\n");
			plist: docParts:join(separator: '');
		}
		return "{{plist}}</dict>\n</plist>\n";
	}

	## Packages a self-contained macOS `.app` bundle at [bundlePath], copying optional sidecar [libsDir].
	held Function of Boolean is packageMacosAppBundle(
		String is bundlePath,
		String is name,
		String is version,
		String is description,
		String is cleanExe,
		String is bundleBlob,
		String is iconPath,
		Array is fileExtsCfg,
		String is libsDir: '',
		String is baseBoxSvg: ''
	){
		local String is contentsDir: "{{bundlePath}}/Contents";
		local String is macosDir: "{{contentsDir}}/MacOS";
		local String is resDir: "{{contentsDir}}/Resources";
		Process:execute(command: 'rm', args: Array(['-rf', bundlePath]));
		if { Process:execute(command: 'mkdir', args: Array(['-p', macosDir, resDir])) != 0 } then { return false; }

		local String is destBin: "{{macosDir}}/{{name}}";
		if { Process:execute(command: 'cp', args: Array(['-f', cleanExe, destBin])) != 0 } then { return false; }
		Process:execute(command: 'chmod', args: Array(['755', destBin]));

		local String is sidecarLibs: if({ libsDir != '' }, { libsDir }, { "{{Path:dirname(path: cleanExe)}}/libs" });
		if { Dir:isDir(path: sidecarLibs) } then {
			if { Process:execute(command: 'cp', args: Array(['-R', sidecarLibs, "{{macosDir}}/libs"])) != 0 } then {
				return false;
			}
		}
		if { bundleBlob != '' } then {
			if { !File:fileWrite(path: "{{resDir}}/spec.bundle", content: bundleBlob) } then { return false; }
		}
		File:fileWrite(path: "{{contentsDir}}/PkgInfo", content: 'APPL????');
		local Boolean is hasIcon: false;
		if { baseBoxSvg != '' || (iconPath != '' && File:fileExists(path: iconPath)) } then {
			hasIcon: MacOsInstaller:buildMacosIcns(iconPath: iconPath, destIcns: "{{resDir}}/{{name}}.icns", baseBoxSvg: baseBoxSvg);
		}
		local String is plist: MacOsInstaller:buildMacosInfoPlist(
			name: name, version: version, description: description, hasIcon: hasIcon, fileExtsCfg: fileExtsCfg
		);
		if { !File:fileWrite(path: "{{contentsDir}}/Info.plist", content: plist) } then { return false; }
		if { Process:execute(command: 'codesign', args: Array(['--force', '--deep', '-s', '-', bundlePath])) != 0 } then {
			return false;
		}
		local String is regCmd: 'touch "$1"; '
			. '/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$1" >/dev/null 2>&1 || true';
		Process:execute(command: '/bin/sh', args: Array(['-c', regCmd, '_', bundlePath]));
		return true;
	}

	## Packages [builtAppBundle] into a `.dmg` or `.zip` archive next to [output].
	## Returns `''` on success or an error message string on failure.
	held Function of String is packageMacosArchive(
		String is bundleFmt,
		String is builtAppBundle,
		String is output,
		String is name
	){
		if { bundleFmt == 'zip' } then {
			local String is zipPath: "{{output}}.zip";
			local Int is zRc: Process:execute(command: '/bin/sh', args: Array([
				'-c', 'rm -f "$2" && ditto -c -k --sequesterRsrc --keepParent "$1" "$2"', '_', builtAppBundle, zipPath
			]));
			return if({ zRc == 0 }, { '' }, { "ZIP bundle failed -> {{zipPath}}" });
		}
		local String is dmgPath: "{{output}}.dmg";
		local String is stageDir: "{{Uri:systemTempDir()}}/specbuild_dmg_{{Process:getPid()}}";
		local String is icnsPath: "{{builtAppBundle}}/Contents/Resources/{{name}}.icns";
		local String is dmgCmd: 'rm -rf "$3" "$3.mnt" "$2" "$2.rw.dmg" && mkdir -p "$3" && cp -R "$1" "$3/" && ln -s /Applications "$3/Applications"; '
			. 'if [ -f "$5" ]; then '
			. 'cp -f "$5" "$3/.VolumeIcon.icns" && '
			. 'hdiutil create -volname "$4" -srcfolder "$3" -ov -format UDRW "$2.rw.dmg" >/dev/null && '
			. 'mkdir -p "$3.mnt" && '
			. 'hdiutil attach -nobrowse -noautoopen -mountpoint "$3.mnt" "$2.rw.dmg" >/dev/null && '
			. '(/usr/bin/SetFile -a C "$3.mnt" >/dev/null 2>&1 || true) && '
			. '(hdiutil detach "$3.mnt" >/dev/null 2>&1 || hdiutil detach -force "$3.mnt" >/dev/null 2>&1 || true) && '
			. 'hdiutil convert "$2.rw.dmg" -format UDZO -imagekey zlib-level=9 -o "$2" >/dev/null; '
			. 'rc=$?; '
			. 'else '
			. 'hdiutil create -volname "$4" -srcfolder "$3" -ov -format UDZO "$2" >/dev/null; '
			. 'rc=$?; '
			. 'fi; '
			. 'rm -rf "$3" "$3.mnt" "$2.rw.dmg"; exit $rc';
		local Int is dRc: Process:execute(command: '/bin/sh', args: Array([
			'-c', dmgCmd, '_', builtAppBundle, dmgPath, stageDir, name, icnsPath
		]));
		if { dRc == 0 && File:fileExists(path: icnsPath) } then {
			local String is jxa: 'function run(argv){ObjC.import("AppKit");'
				. 'var img=$.NSImage.alloc.initWithContentsOfFile(argv[0]);'
				. 'if(img){$.NSWorkspace.sharedWorkspace.setIconForFileOptions(img,argv[1],0);}}';
			Process:execute(command: '/usr/bin/osascript', args: Array(['-l', 'JavaScript', '-e', jxa, icnsPath, dmgPath]));
		}
		return if({ dRc == 0 }, { '' }, { "DMG bundle failed -> {{dmgPath}}" });
	}

	local held Function is emitStep(
		Array of InstallStep is steps,
		Function is onStep,
		String is id,
		String is label,
		StepStatus is status,
		String is detail: ''
	){
		local InstallStep is step: (id: id, label: label, status: status, detail: detail);
		local Int is foundIdx: -1;
		times steps:length() { (Int is i)
			if { steps:get(index: i):id == id } then { foundIdx: i; }
		}
		if { foundIdx >= 0 } then {
			steps:set(index: foundIdx, item: step);
		} else {
			steps:add(item: step);
		}
		onStep(step);
	}

	local held Function of InstallResult is writeBundleToDir(
		InstallManifest is manifest,
		InstallAction is action,
		InstallScope is scope,
		String is destDir,
		String is exePath,
		String is libsDir,
		String is bundleBlob,
		String is iconPath,
		Boolean is registerLaunchServices,
		Function is onStep
	){
		local Array of InstallStep is steps: Array();
		local String is bundlePath: "{{destDir}}/{{manifest:name}}.app";
		MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'prep', label: 'Prepare destination', status: StepStatus:RUNNING);
		if { Process:execute(command: 'mkdir', args: Array(['-p', destDir])) != 0 } then {
			local String is err: "Failed to create directory: {{destDir}}";
			MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'prep', label: 'Prepare destination', status: StepStatus:FAILED, detail: err);
			return InstallResult(ok: false, action: action, scope: scope, installPath: bundlePath, steps: steps, error: err);
		}
		MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'prep', label: 'Prepare destination', status: StepStatus:DONE, detail: destDir);

		MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'bundle', label: 'Copy application bundle', status: StepStatus:RUNNING);
		local String is contentsDir: "{{bundlePath}}/Contents";
		local String is macosDir: "{{contentsDir}}/MacOS";
		local String is resDir: "{{contentsDir}}/Resources";
		Process:execute(command: 'rm', args: Array(['-rf', bundlePath]));
		if { Process:execute(command: 'mkdir', args: Array(['-p', macosDir, resDir])) != 0 } then {
			local String is err2: "Failed to create app bundle layout: {{bundlePath}}";
			MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'bundle', label: 'Copy application bundle', status: StepStatus:FAILED, detail: err2);
			return InstallResult(ok: false, action: action, scope: scope, installPath: bundlePath, steps: steps, error: err2);
		}
		local String is destBin: "{{macosDir}}/{{manifest:name}}";
		if { Process:execute(command: 'cp', args: Array(['-f', exePath, destBin])) != 0 } then {
			local String is err3: "Failed to copy executable to {{destBin}}";
			MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'bundle', label: 'Copy application bundle', status: StepStatus:FAILED, detail: err3);
			return InstallResult(ok: false, action: action, scope: scope, installPath: bundlePath, steps: steps, error: err3);
		}
		Process:execute(command: 'chmod', args: Array(['755', destBin]));
		if { libsDir != '' && Dir:isDir(path: libsDir) } then {
			if { Process:execute(command: 'cp', args: Array(['-R', libsDir, "{{macosDir}}/libs"])) != 0 } then {
				local String is err4: 'Failed to copy sidecar libraries.';
				MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'bundle', label: 'Copy application bundle', status: StepStatus:FAILED, detail: err4);
				return InstallResult(ok: false, action: action, scope: scope, installPath: bundlePath, steps: steps, error: err4);
			}
		}
		MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'bundle', label: 'Copy application bundle', status: StepStatus:DONE, detail: bundlePath);

		MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'meta', label: 'Install icon & metadata', status: StepStatus:RUNNING);
		if { bundleBlob != '' && !File:fileWrite(path: "{{resDir}}/spec.bundle", content: bundleBlob) } then {
			local String is err5: 'Failed to write spec.bundle resource.';
			MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'meta', label: 'Install icon & metadata', status: StepStatus:FAILED, detail: err5);
			return InstallResult(ok: false, action: action, scope: scope, installPath: bundlePath, steps: steps, error: err5);
		}
		File:fileWrite(path: "{{contentsDir}}/PkgInfo", content: 'APPL????');
		local Boolean is hasIcon: false;
		if { iconPath != '' && File:fileExists(path: iconPath) } then {
			hasIcon: MacOsInstaller:buildMacosIcns(iconPath: iconPath, destIcns: "{{resDir}}/{{manifest:name}}.icns");
		}
		local String is plist: MacOsInstaller:buildMacosInfoPlist(
			name: manifest:name, version: manifest:version, description: manifest:description,
			hasIcon: hasIcon, fileExtsCfg: manifest:fileExtensions
		);
		if { !File:fileWrite(path: "{{contentsDir}}/Info.plist", content: plist) } then {
			local String is err6: 'Failed to write Info.plist.';
			MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'meta', label: 'Install icon & metadata', status: StepStatus:FAILED, detail: err6);
			return InstallResult(ok: false, action: action, scope: scope, installPath: bundlePath, steps: steps, error: err6);
		}
		MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'meta', label: 'Install icon & metadata', status: StepStatus:DONE);

		MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'sign', label: 'Sign & register app', status: StepStatus:RUNNING);
		if { Process:execute(command: 'codesign', args: Array(['--force', '--deep', '-s', '-', bundlePath])) != 0 } then {
			local String is signErr: "Failed to sign app bundle: {{bundlePath}}";
			MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'sign', label: 'Sign & register app', status: StepStatus:FAILED, detail: signErr);
			return InstallResult(ok: false, action: action, scope: scope, installPath: bundlePath, steps: steps, error: signErr);
		}
		local String is regCmd: if({ registerLaunchServices }, {
			'touch "$1"; '
				. '/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$1" >/dev/null 2>&1 || true'
		}, {
			'touch "$1"'
		});
		Process:execute(command: '/bin/sh', args: Array(['-c', regCmd, '_', bundlePath]));
		MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'sign', label: 'Sign & register app', status: StepStatus:DONE);
		return InstallResult(ok: true, action: action, scope: scope, installPath: bundlePath, steps: steps);
	}

	## Installs [manifest] as a `.app` bundle into `~/Applications` ([InstallScope:USER]) or `/Applications` ([InstallScope:SYSTEM]).
	held Function of InstallResult is install(
		InstallManifest is manifest,
		InstallScope is scope,
		String is exePath,
		String is libsDir,
		String is bundleBlob,
		String is iconPath,
		Function is onStep: local Function(InstallStep is _s){}
	){
		local String is appsDir: AppInspector:defaultInstallDir(name: manifest:name, scope: scope);
		return MacOsInstaller:writeBundleToDir(
			manifest: manifest, action: InstallAction:INSTALL, scope: scope, destDir: appsDir,
			exePath: exePath, libsDir: libsDir, bundleBlob: bundleBlob, iconPath: iconPath,
			registerLaunchServices: true, onStep: onStep
		);
	}

	## Extracts a standalone `.app` bundle into [destDir] without touching `/Applications` or LaunchServices.
	held Function of InstallResult is extractStandalone(
		InstallManifest is manifest,
		String is destDir,
		String is exePath,
		String is libsDir,
		String is bundleBlob,
		String is iconPath,
		Function is onStep: local Function(InstallStep is _s){}
	){
		return MacOsInstaller:writeBundleToDir(
			manifest: manifest, action: InstallAction:EXTRACT_STANDALONE, scope: InstallScope:USER, destDir: destDir,
			exePath: exePath, libsDir: libsDir, bundleBlob: bundleBlob, iconPath: iconPath,
			registerLaunchServices: false, onStep: onStep
		);
	}

	## Removes the installed `.app` bundle for [manifest] under [scope].
	held Function of InstallResult is uninstall(
		InstallManifest is manifest,
		InstallScope is scope,
		Function is onStep: local Function(InstallStep is _s){}
	){
		local Array of InstallStep is steps: Array();
		local String is bundlePath: AppInspector:installedPathFor(name: manifest:name, scope: scope);
		MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'remove', label: 'Remove application bundle', status: StepStatus:RUNNING);
		if { Dir:isDir(path: bundlePath) } then {
			if { Process:execute(command: 'rm', args: Array(['-rf', bundlePath])) != 0 } then {
				local String is err: "Failed to remove {{bundlePath}}";
				MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'remove', label: 'Remove application bundle', status: StepStatus:FAILED, detail: err);
				return InstallResult(ok: false, action: InstallAction:UNINSTALL, scope: scope, installPath: bundlePath, steps: steps, error: err);
			}
			MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'remove', label: 'Remove application bundle', status: StepStatus:DONE, detail: bundlePath);
		} else {
			MacOsInstaller:emitStep(steps: steps, onStep: onStep, id: 'remove', label: 'Remove application bundle', status: StepStatus:SKIPPED, detail: 'Not found');
		}
		return InstallResult(ok: true, action: InstallAction:UNINSTALL, scope: scope, installPath: bundlePath, steps: steps);
	}
}
