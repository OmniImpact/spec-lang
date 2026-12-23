#! Package specbuild:coordinator
#! Platform packaging and installation coordinator for [SpecBuild]:
#! Windows icon resource generation, macOS .app/.icns/.dmg/.zip packaging,
#! and Linux desktop entry, icon, and MIME association installation.

Class is AppInstaller{
	replace [String] is namespace: ['specbuild', 'coordinator'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [Cleo, CleoColor, CleoSection]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'data', as Json()],
		['base', 'fabric', 'svg', [SvgBitmap, SvgRenderer]],
		['base', 'struct', [Array, List, Map]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'sys', as Uri()],
		['specbuild', 'util', [BuildPaths, IBuildReporter]]
	];

	BuildPaths is paths: ();
	String is errorMessage: '';

	Function of Boolean is packageMacosArchive(
		String is bundleFmt,
		String is builtAppBundle,
		String is output,
		String is name,
		IBuildReporter is reporter
	){
		errorMessage: '';
		if { bundleFmt == 'zip' } then {
			local String is zipPath: output . '.zip';
			local Int is zRc: Process:execute(command: '/bin/sh', args: Array([
				'-c',
				'rm -f "$2" && ditto -c -k --sequesterRsrc --keepParent "$1" "$2"',
				'_', builtAppBundle, zipPath
			]));
			if { zRc == 0 } then {
				reporter:substep(label: 'ZIP bundle -> ' . zipPath, detail: 'ZIP');
				return true;
			}
			errorMessage: 'ZIP bundle failed -> ' . zipPath;
			return false;
		}
		local String is dmgPath: output . '.dmg';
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
		if { dRc == 0 && fileExists(path: icnsPath) } then {
			Process:execute(command: '/usr/bin/osascript', args: Array([
				'-l', 'JavaScript', '-e',
				'function run(argv){ObjC.import("AppKit");var img=$.NSImage.alloc.initWithContentsOfFile(argv[0]);if(img){$.NSWorkspace.sharedWorkspace.setIconForFileOptions(img,argv[1],0);}}',
				icnsPath, dmgPath
			]));
		}
		if { dRc == 0 } then {
			reporter:substep(label: 'DMG bundle -> ' . dmgPath, detail: 'DMG');
			return true;
		}
		errorMessage: 'DMG bundle failed -> ' . dmgPath;
		return false;
	}

	local Function of String is normalizeExt(String is ext){
		local String is e: ext:trim():toLower();
		if { e == '' } then { return ''; }
		if { !e:startsWith(prefix: '.') } then { return '.' . e; }
		return e;
	}

	local Function of String is mimeTypeForExt(String is ext){
		local String is e: :normalizeExt(ext: ext);
		if { e == '.spec' } then { return 'text/x-spec'; }
		if { e == '.txt' } then { return 'text/plain'; }
		if { e == '.md' || e == '.markdown' } then { return 'text/markdown'; }
		if { e == '.json' } then { return 'application/json'; }
		if { e == '.c' } then { return 'text/x-csrc'; }
		if { e == '.h' } then { return 'text/x-chdr'; }
		if { e == '.cpp' || e == '.cc' || e == '.cxx' } then { return 'text/x-c++src'; }
		if { e == '.hpp' || e == '.hh' || e == '.hxx' } then { return 'text/x-c++hdr'; }
		if { e == '.py' } then { return 'text/x-python'; }
		if { e == '.java' } then { return 'text/x-java'; }
		if { e == '.rs' } then { return 'text/rust'; }
		if { e == '.rb' } then { return 'application/x-ruby'; }
		if { e == '.js' || e == '.mjs' || e == '.cjs' || e == '.jsx' } then { return 'text/javascript'; }
		if { e == '.kt' || e == '.kts' } then { return 'text/x-kotlin'; }
		if { e == '.css' } then { return 'text/css'; }
		if { e == '.cs' } then { return 'text/x-csharp'; }
		if { e == '.php' || e == '.phtml' } then { return 'application/x-php'; }
		if { e == '.sql' } then { return 'application/sql'; }
		if { e == '.html' || e == '.htm' || e == '.xhtml' } then { return 'text/html'; }
		if { e == '.xml' } then { return 'application/xml'; }
		if { e == '.svg' } then { return 'image/svg+xml'; }
		if { e:length() > 1 } then {
			return 'text/x-' . e:substring(start: 1, end: e:length());
		}
		return 'text/plain';
	}

	local Function of Boolean is needsCustomMimeDef(String is ext){
		local String is e: :normalizeExt(ext: ext);
		return e == '.spec' || e == '.kt' || e == '.kts';
	}

	local Function of String is normalizeCategory(String is cat){
		local String is c: cat:trim();
		if { c == '' } then { return 'Utility'; }
		local String is low: c:toLower();
		if { low == 'utility' || low == 'utilities' || low == 'accessories' } then { return 'Utility'; }
		if { low == 'development' || low == 'dev' || low == 'ide' } then { return 'Development'; }
		if { low == 'graphics' } then { return 'Graphics'; }
		if { low == 'office' } then { return 'Office'; }
		if { low == 'network' || low == 'internet' } then { return 'Network'; }
		if { low == 'system' } then { return 'System'; }
		if { low == 'settings' } then { return 'Settings'; }
		if { low == 'game' || low == 'games' } then { return 'Game'; }
		return c;
	}

	local Function is appendUniqueStr(Array of String is list, String is val){
		if { val == '' } then { return; }
		local Int is i: 0;
		while { i < list:length() } {
			if { list:get(index: i, default: '') == val } then { return; }
			i: i + 1;
		}
		list:add(item: val);
	}

	local Function of Boolean is arrayContainsStr(Array of String is list, String is val){
		local Int is i: 0;
		while { i < list:length() } {
			if { list:get(index: i, default: '') == val } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local Function is pushIcoU16(List of Byte is buf, Int is val){
		buf:push(item: (val & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
	}

	local Function is pushIcoU32(List of Byte is buf, Int is val){
		buf:push(item: (val & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
		buf:push(item: ((val >> 16) & 255) as Byte);
		buf:push(item: ((val >> 24) & 255) as Byte);
	}

	Function of String is buildWindowsIconResource(String is iconPath){
		if { Process:osName() != 'windows' || iconPath == '' || !fileExists(path: iconPath) } then {
			return '';
		}
		local String is low: iconPath:toLower();
		local String is tmpDir: Uri:systemTempDir();
		local String is pidStr: Process:getPid() as String;
		local String is icoPath: '';
		local Boolean is tempIco: false;

		if { low:endsWith(suffix: '.ico') } then {
			icoPath: iconPath;
		} else {
			if { !low:endsWith(suffix: '.svg') } then {
				return '';
			}
			local String is svgText: fileRead(path: iconPath, default: '');
			if { svgText == '' } then { return ''; }

			local Array of Int is sizes: Array([16, 32, 48, 256]);
			local Array of String is dibBlobs: Array();
			local Array of Int is validSizes: Array();
			local Int is si: 0;
			while { si < sizes:length() } {
				local Int is sz: sizes:get(index: si);
				local SvgBitmap is bmp: SvgRenderer:shared:rasterize(svgSrc: svgText, widthPx: sz, heightPx: sz);
				if { bmp:argbAddr != 0 && bmp:width == sz && bmp:height == sz } then {
					local Int is maskRow: ((sz + 31) / 32) * 4;
					local Int is imgBytes: sz * sz * 4 + maskRow * sz;
					local List of Byte is dib: List(byteMode: true);
					:pushIcoU32(buf: dib, val: 40);
					:pushIcoU32(buf: dib, val: sz);
					:pushIcoU32(buf: dib, val: sz * 2);
					:pushIcoU16(buf: dib, val: 1);
					:pushIcoU16(buf: dib, val: 32);
					:pushIcoU32(buf: dib, val: 0);
					:pushIcoU32(buf: dib, val: imgBytes);
					:pushIcoU32(buf: dib, val: 0);
					:pushIcoU32(buf: dib, val: 0);
					:pushIcoU32(buf: dib, val: 0);
					:pushIcoU32(buf: dib, val: 0);

					local Int is y: sz - 1;
					while { y >= 0 } {
						local Int is rowOff: y * sz * 4;
						local Int is x: 0;
						while { x < sz * 4 } {
							dib:push(item: (Mem:loadByte(ptr: bmp:argbAddr, byteOffset: rowOff + x) & 255) as Byte);
							x: x + 1;
						}
						y: y - 1;
					}
					local Int is mBytes: maskRow * sz;
					local Int is mi: 0;
					while { mi < mBytes } {
						dib:push(item: 0 as Byte);
						mi: mi + 1;
					}
					dibBlobs:add(item: dib:toString());
					validSizes:add(item: sz);
				}
				si: si + 1;
			}
			if { dibBlobs:length() == 0 } then { return ''; }

			local List of Byte is ico: List(byteMode: true);
			local Int is cnt: dibBlobs:length();
			:pushIcoU16(buf: ico, val: 0);
			:pushIcoU16(buf: ico, val: 1);
			:pushIcoU16(buf: ico, val: cnt);
			local Int is dataOff: 6 + cnt * 16;
			local Int is di: 0;
			while { di < cnt } {
				local Int is s: validSizes:get(index: di);
				local Int is dLen: dibBlobs:get(index: di):byteLength();
				local Int is dimVal: if({ s >= 256 }, { 0 }, { s });
				ico:push(item: (dimVal & 255) as Byte);
				ico:push(item: (dimVal & 255) as Byte);
				ico:push(item: 0 as Byte);
				ico:push(item: 0 as Byte);
				:pushIcoU16(buf: ico, val: 1);
				:pushIcoU16(buf: ico, val: 32);
				:pushIcoU32(buf: ico, val: dLen);
				:pushIcoU32(buf: ico, val: dataOff);
				dataOff: dataOff + dLen;
				di: di + 1;
			}
			di: 0;
			while { di < cnt } {
				ico:appendString(value: dibBlobs:get(index: di));
				di: di + 1;
			}
			icoPath: "{{tmpDir}}/spec_icon_{{pidStr}}.ico";
			if { !fileWrite(path: icoPath, content: ico:toString()) } then { return ''; }
			tempIco: true;
		}

		local String is rcPath: "{{tmpDir}}/spec_icon_{{pidStr}}.rc";
		local String is resPath: "{{tmpDir}}/spec_icon_{{pidStr}}.res.o";
		local String is icoEsc: icoPath:replaceAll(search: '\\', replacement: '/');
		if { !fileWrite(path: rcPath, content: '1 ICON "' . icoEsc . '"' . "\n") } then {
			if { tempIco } then { fileRemove(path: icoPath); }
			return '';
		}
		local Int is wrCode: Process:execute(command: 'windres', args: Array(['-i', rcPath, '-O', 'coff', '-o', resPath]));
		fileRemove(path: rcPath);
		if { tempIco } then { fileRemove(path: icoPath); }
		if { wrCode != 0 } then {
			fileRemove(path: resPath);
			return '';
		}
		return resPath;
	}

	local Function of String is escapeXml(String is s){
		return s:replaceAll(search: '&', replacement: '&amp;'):replaceAll(search: '<', replacement: '&lt;'):replaceAll(search: '>', replacement: '&gt;');
	}

	local Function of Boolean is writeTgaFromBitmap(SvgBitmap is bmp, String is tgaPath){
		if { bmp:argbAddr == 0 || bmp:width <= 0 || bmp:height <= 0 } then { return false; }
		local Int is w: bmp:width;
		local Int is h: bmp:height;
		local List of Byte is tga: List(byteMode: true);
		tga:push(item: 0 as Byte);
		tga:push(item: 0 as Byte);
		tga:push(item: 2 as Byte);
		local Int is zi: 0;
		while { zi < 9 } {
			tga:push(item: 0 as Byte);
			zi: zi + 1;
		}
		:pushIcoU16(buf: tga, val: w);
		:pushIcoU16(buf: tga, val: h);
		tga:push(item: 32 as Byte);
		tga:push(item: 40 as Byte);
		local Int is totalBytes: w * h * 4;
		local Int is bi: 0;
		while { bi < totalBytes } {
			tga:push(item: (Mem:loadByte(ptr: bmp:argbAddr, byteOffset: bi) & 255) as Byte);
			bi: bi + 1;
		}
		return fileWrite(path: tgaPath, content: tga:toString());
	}

	local Function is pushBeU32(List of Byte is buf, Int is val){
		buf:push(item: ((val >> 24) & 255) as Byte);
		buf:push(item: ((val >> 16) & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
		buf:push(item: (val & 255) as Byte);
	}

	local Function of Boolean is buildMacosIcns(String is iconPath, String is destIcns){
		if { iconPath == '' || !fileExists(path: iconPath) } then { return false; }
		local String is low: iconPath:toLower();
		if { low:endsWith(suffix: '.icns') } then {
			return Process:execute(command: 'cp', args: Array(['-f', iconPath, destIcns])) == 0;
		}
		if { !low:endsWith(suffix: '.svg') && !low:endsWith(suffix: '.png') } then {
			return false;
		}

		local String is tmpDir: Uri:systemTempDir();
		local String is pidStr: Process:getPid() as String;
		local Array of Int is sizes: Array([16, 32, 32, 64, 128, 256, 512]);
		local Array of String is tags: Array(['icp4', 'icp5', 'ic11', 'ic12', 'ic07', 'ic08', 'ic09']);
		local Array of String is chunkTags: Array();
		local Array of String is chunkData: Array();

		local String is svgText: '';
		if { low:endsWith(suffix: '.svg') } then {
			svgText: fileRead(path: iconPath, default: '');
			if { svgText == '' } then { return false; }
		}

		local Int is si: 0;
		while { si < sizes:length() } {
			local Int is sz: sizes:get(index: si, default: 0);
			local String is tag: tags:get(index: si, default: '');
			local String is szStr: sz as String;
			local String is pngPath: "{{tmpDir}}/spec_icon_{{pidStr}}_{{szStr}}.png";
			local Boolean is madePng: false;
			if { svgText != '' } then {
				local SvgBitmap is bmp: SvgRenderer:shared:rasterize(svgSrc: svgText, widthPx: sz, heightPx: sz);
				local String is tgaPath: "{{tmpDir}}/spec_icon_{{pidStr}}_{{szStr}}.tga";
				if { :writeTgaFromBitmap(bmp: bmp, tgaPath: tgaPath) } then {
					local Int is sc: Process:execute(command: '/bin/sh', args: Array(['-c', 'sips -s format png "$1" --out "$2" >/dev/null 2>&1', '_', tgaPath, pngPath]));
					fileRemove(path: tgaPath);
					madePng: (sc == 0 && fileExists(path: pngPath));
				}
				bmp:destroy();
			} else {
				local Int is sc: Process:execute(command: '/bin/sh', args: Array(['-c', 'sips -z "$1" "$1" "$2" --out "$3" >/dev/null 2>&1', '_', szStr, iconPath, pngPath]));
				madePng: (sc == 0 && fileExists(path: pngPath));
			}
			if { madePng } then {
				local String is pngBytes: fileRead(path: pngPath, default: '');
				fileRemove(path: pngPath);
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
			si: si + 1;
		}

		if { chunkTags:length() == 0 } then { return false; }
		local Int is totalLen: 8;
		local Int is ci: 0;
		while { ci < chunkData:length() } {
			totalLen: totalLen + 8 + chunkData:get(index: ci, default: ''):byteLength();
			ci: ci + 1;
		}

		local List of Byte is icns: List(byteMode: true);
		icns:appendString(value: 'icns');
		:pushBeU32(buf: icns, val: totalLen);
		ci: 0;
		while { ci < chunkTags:length() } {
			local String is cTag: chunkTags:get(index: ci, default: '');
			local String is cDat: chunkData:get(index: ci, default: '');
			icns:appendString(value: cTag);
			:pushBeU32(buf: icns, val: 8 + cDat:byteLength());
			icns:appendString(value: cDat);
			ci: ci + 1;
		}
		return fileWrite(path: destIcns, content: icns:toString());
	}

	Function of Boolean is packageMacosAppBundle(
		String is bundlePath,
		String is name,
		String is version,
		String is description,
		String is cleanExe,
		String is bundleBlob,
		String is iconPath,
		Array is fileExtsCfg
	){
		local String is contentsDir: bundlePath . '/Contents';
		local String is macosDir: contentsDir . '/MacOS';
		local String is resDir: contentsDir . '/Resources';
		Process:execute(command: 'rm', args: Array(['-rf', bundlePath]));
		if { Process:execute(command: 'mkdir', args: Array(['-p', macosDir, resDir])) != 0 } then {
			return false;
		}

		local String is destBin: macosDir . '/' . name;
		if { Process:execute(command: 'cp', args: Array(['-f', cleanExe, destBin])) != 0 } then {
			return false;
		}
		Process:execute(command: 'chmod', args: Array(['755', destBin]));

		local String is sidecarLibs: paths:dirOf(path: cleanExe) . '/libs';
		if { Dir:isDir(path: sidecarLibs) } then {
			if { Process:execute(command: 'cp', args: Array(['-R', sidecarLibs, macosDir . '/libs'])) != 0 } then {
				return false;
			}
		}

		if { bundleBlob != '' } then {
			if { !fileWrite(path: resDir . '/spec.bundle', content: bundleBlob) } then {
				return false;
			}
		}
		fileWrite(path: contentsDir . '/PkgInfo', content: 'APPL????');

		local Boolean is hasIcon: false;
		if { iconPath != '' && fileExists(path: iconPath) } then {
			local String is destIcns: "{{resDir}}/{{name}}.icns";
			hasIcon: :buildMacosIcns(iconPath: iconPath, destIcns: destIcns);
		}

		local String is plist: :buildMacosInfoPlist(
			name: name, version: version, description: description, hasIcon: hasIcon, fileExtsCfg: fileExtsCfg
		);
		local String is plistPath: contentsDir . '/Info.plist';
		if { !fileWrite(path: plistPath, content: plist) } then {
			return false;
		}
		Process:execute(command: '/bin/sh', args: Array(['-c', 'codesign --force --deep -s - "$1" >/dev/null 2>&1; touch "$1"; /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$1" >/dev/null 2>&1 || true', '_', bundlePath]));
		return true;
	}

	local Function of String is buildMacosInfoPlist(
		String is name,
		String is version,
		String is description,
		Boolean is hasIcon,
		Array is fileExtsCfg
	){
		local String is safeName: :escapeXml(s: name);
		local String is safeVer: :escapeXml(s: if({ version != '' }, { version }, { '0.1.0' }));
		local String is bundleId: 'org.speclang.' . name:toLower():replaceAll(search: ' ', replacement: '-');
		local String is plist: "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
			. "<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">\n"
			. "<plist version=\"1.0\">\n"
			. "<dict>\n"
			. "  <key>CFBundleDevelopmentRegion</key>\n"
			. "  <string>en</string>\n"
			. "  <key>CFBundleExecutable</key>\n"
			. "  <string>" . safeName . "</string>\n"
			. "  <key>CFBundleIdentifier</key>\n"
			. "  <string>" . :escapeXml(s: bundleId) . "</string>\n"
			. "  <key>CFBundleInfoDictionaryVersion</key>\n"
			. "  <string>6.0</string>\n"
			. "  <key>CFBundleName</key>\n"
			. "  <string>" . safeName . "</string>\n"
			. "  <key>CFBundleDisplayName</key>\n"
			. "  <string>" . safeName . "</string>\n"
			. "  <key>CFBundlePackageType</key>\n"
			. "  <string>APPL</string>\n"
			. "  <key>CFBundleShortVersionString</key>\n"
			. "  <string>" . safeVer . "</string>\n"
			. "  <key>CFBundleVersion</key>\n"
			. "  <string>" . safeVer . "</string>\n"
			. "  <key>LSMinimumSystemVersion</key>\n"
			. "  <string>11.0</string>\n"
			. "  <key>NSHighResolutionCapable</key>\n"
			. "  <true/>\n"
			. "  <key>NSSupportsAutomaticGraphicsSwitching</key>\n"
			. "  <true/>\n";
		if { hasIcon } then {
			plist: "{{plist}}  <key>CFBundleIconFile</key>\n  <string>{{safeName}}.icns</string>\n";
		}

		local Array of String is bareExts: Array();
		local Int is ei: 0;
		while { ei < fileExtsCfg:length() } {
			local String is rawExt: Json:getStringAt(arr: fileExtsCfg, index: ei, default: '');
			local String is ext: '';
			if { rawExt != '' } then {
				ext: :normalizeExt(ext: rawExt);
			} else {
				local Map is obj: Json:getObjectAt(arr: fileExtsCfg, index: ei);
				ext: :normalizeExt(ext: Json:getString(obj: obj, key: 'ext'));
			}
			if { ext:startsWith(prefix: '.') && ext:length() > 1 } then {
				:appendUniqueStr(list: bareExts, val: ext:substring(start: 1, end: ext:length()));
			}
			ei: ei + 1;
		}
		if { bareExts:length() > 0 } then {
			local String is roleName: if({ description != '' }, { :escapeXml(s: description) }, { safeName . ' Document' });
			local Array of String is docParts: Array([
				plist,
				"  <key>CFBundleDocumentTypes</key>\n",
				"  <array>\n",
				"    <dict>\n",
				"      <key>CFBundleTypeName</key>\n",
				"      <string>{{roleName}}</string>\n",
				"      <key>CFBundleTypeRole</key>\n",
				"      <string>Editor</string>\n",
				"      <key>CFBundleTypeExtensions</key>\n",
				"      <array>\n"
			]);
			local Int is bi: 0;
			while { bi < bareExts:length() } {
				docParts:add(item: "        <string>{{:escapeXml(s: bareExts:get(index: bi, default: ''))}}</string>\n");
				bi: bi + 1;
			}
			docParts:add(item: "      </array>\n    </dict>\n  </array>\n");
			plist: docParts:join(separator: '');
		}

		return plist . "</dict>\n</plist>\n";
	}

	Function is installApp(
		String is name,
		String is version,
		String is description,
		String is output,
		String is cleanMacExe,
		String is bundleBlob,
		String is iconPath,
		String is category,
		Array is fileExtsCfg,
		Array is defaultExtsCfg
	){
		local String is os: Process:osName();
		if { os == 'macos' } then {
			:installMacos(
				name: name,
				version: version,
				description: description,
				cleanExe: cleanMacExe,
				bundleBlob: bundleBlob,
				iconPath: iconPath,
				fileExtsCfg: fileExtsCfg
			);
			return;
		}
		if { os == 'windows' } then {
			:installWindows(
				name: name,
				description: description,
				output: output,
				fileExtsCfg: fileExtsCfg,
				defaultExtsCfg: defaultExtsCfg
			);
			return;
		}
		:installLinux(
			name: name,
			description: description,
			output: output,
			iconPath: iconPath,
			category: category,
			fileExtsCfg: fileExtsCfg,
			defaultExtsCfg: defaultExtsCfg
		);
	}

	local Function is installMacos(
		String is name,
		String is version,
		String is description,
		String is cleanExe,
		String is bundleBlob,
		String is iconPath,
		Array is fileExtsCfg
	){
		local String is home: Uri:homeDir();
		if { home == '' } then {
			Stderr:line('[specbuild] Error: Could not determine user home directory for macOS install.');
			Process:exit(status: 1);
		}
		local String is appsDir: home . '/Applications';
		Process:execute(command: 'mkdir', args: Array(['-p', appsDir]));
		local String is bundlePath: "{{appsDir}}/{{name}}.app";
		if { !:packageMacosAppBundle(
			bundlePath: bundlePath,
			name: name,
			version: version,
			description: description,
			cleanExe: cleanExe,
			bundleBlob: bundleBlob,
			iconPath: iconPath,
			fileExtsCfg: fileExtsCfg
		) } then {
			Stderr:line('[specbuild] Error: Failed to package macOS app bundle at ' . bundlePath);
			Process:exit(status: 1);
		}
		local Cleo is instUi: Cleo:toolUi(title: ' specbuild ');
		local CleoSection is iSec: instUi:addToolSection(title: " Install · {{name}} (macOS) ");
		iSec:addLine(text: 'App bundle -> ' . bundlePath, color: CleoColor:ansi(code: 250), rightText: '✔ APP');
		instUi:render();
	}

	local Function is installWindows(
		String is name,
		String is description,
		String is output,
		Array is fileExtsCfg,
		Array is defaultExtsCfg
	){
		local String is localApp: Process:getEnv(key: 'LOCALAPPDATA', default: '');
		if { localApp == '' } then {
			local String is home: Uri:homeDir();
			if { home == '' } then {
				Stderr:line('[specbuild] Error: Could not determine LOCALAPPDATA or home directory for Windows install.');
				Process:exit(status: 1);
			}
			localApp: home . '/AppData/Local';
		}
		local String is localAppUnix: localApp:replaceAll(search: '\\', replacement: '/');
		local String is installDir: localAppUnix . '/Programs/' . name;
		Process:execute(command: 'mkdir', args: Array(['-p', installDir]));

		local String is exeName: if({ name:toLower():endsWith(suffix: '.exe') }, { name }, { name . '.exe' });
		local String is destBin: installDir . '/' . exeName;
		local Int is cpBin: Process:execute(command: 'cp', args: Array(['-f', output, destBin]));
		if { cpBin != 0 } then {
			Stderr:line('[specbuild] Error: Failed to copy executable to ' . destBin);
			Process:exit(status: 1);
		}

		local String is destBinWin: destBin:replaceAll(search: '/', replacement: '\\');
		local String is installDirWin: installDir:replaceAll(search: '/', replacement: '\\');
		local String is descStr: if({ description != '' }, { description }, { name });

		## Create Start Menu shortcut
		local String is appData: Process:getEnv(key: 'APPDATA', default: '');
		if { appData != '' } then {
			local String is startMenuDir: appData:replaceAll(search: '\\', replacement: '/') . '/Microsoft/Windows/Start Menu/Programs';
			Process:execute(command: 'mkdir', args: Array(['-p', startMenuDir]));
			local String is rawLnk: "{{startMenuDir}}/{{name}}.lnk";
			local String is lnkPath: rawLnk:replaceAll(search: '/', replacement: '\\');
			local String is safeDesc: descStr:replaceAll(search: "'", replacement: "''");
			local String is psCmd: Array([
				'$ws = New-Object -ComObject WScript.Shell',
				"$s = $ws.CreateShortcut('{{lnkPath}}')",
				"$s.TargetPath = '{{destBinWin}}'",
				"$s.WorkingDirectory = '{{installDirWin}}'",
				"$s.Description = '{{safeDesc}}'",
				"$s.IconLocation = '{{destBinWin}},0'",
				'$s.Save()'
			]):join(separator: '; ');
			Process:execute(command: 'powershell', args: Array(['-NoProfile', '-NonInteractive', '-Command', psCmd]));
			Process:execute(command: 'ie4uinit.exe', args: Array(['-show']));
		}

		## Register ProgID and per-user file associations in HKCU\Software\Classes
		local String is progId: 'SpecBuild.' . name;
		local String is openCmd: '"' . destBinWin . '" "%1"';
		Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . progId, '/ve', '/d', descStr, '/f']));
		Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . progId . '\\DefaultIcon', '/ve', '/d', destBinWin . ',0', '/f']));
		Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . progId . '\\shell\\open\\command', '/ve', '/d', openCmd, '/f']));
		Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\Applications\\' . exeName . '\\shell\\open\\command', '/ve', '/d', openCmd, '/f']));

		local Array of String is defaultExts: Array();
		local Int is di: 0;
		while { di < defaultExtsCfg:length() } {
			local String is de: :normalizeExt(ext: Json:getStringAt(arr: defaultExtsCfg, index: di, default: ''));
			:appendUniqueStr(list: defaultExts, val: de);
			di: di + 1;
		}

		local Int is extCount: 0;
		local Int is ei: 0;
		while { ei < fileExtsCfg:length() } {
			local String is rawExt: Json:getStringAt(arr: fileExtsCfg, index: ei, default: '');
			local String is ext: '';
			local Boolean is isDefault: false;
			if { rawExt != '' } then {
				ext: :normalizeExt(ext: rawExt);
			} else {
				local Map is obj: Json:getObjectAt(arr: fileExtsCfg, index: ei);
				ext: :normalizeExt(ext: Json:getString(obj: obj, key: 'ext'));
				isDefault: Json:getBool(obj: obj, key: 'default', default: false);
			}
			if { ext != '' } then {
				extCount: extCount + 1;
				Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . ext . '\\OpenWithProgids', '/v', progId, '/t', 'REG_NONE', '/f']));
				if { isDefault || :arrayContainsStr(list: defaultExts, val: ext) } then {
					Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . ext, '/ve', '/d', progId, '/f']));
				}
			}
			ei: ei + 1;
		}

		Output:line('[specbuild] Installed binary:  ' . destBinWin);
		if { appData != '' } then {
			Output:line('[specbuild] Start Menu link:   ' . (appData:replaceAll(search: '/', replacement: '\\')) . '\\Microsoft\\Windows\\Start Menu\\Programs\\' . name . '.lnk');
		}
		if { extCount > 0 } then {
			Output:line('[specbuild] File associations: ' . (extCount as String) . ' extension(s) registered under HKCU\\Software\\Classes');
		}
	}

	local Function is installLinux(
		String is name,
		String is description,
		String is output,
		String is iconPath,
		String is category,
		Array is fileExtsCfg,
		Array is defaultExtsCfg
	){
		local String is home: Uri:homeDir();
		if { home == '' } then {
			Stderr:line('[specbuild] Error: Could not determine user home directory for install.');
			Process:exit(status: 1);
		}

		local String is binDir: home . '/.local/bin';
		local String is appDir: home . '/.local/share/applications';
		local String is mimePkgDir: home . '/.local/share/mime/packages';
		local String is mimeRootDir: home . '/.local/share/mime';
		local String is iconRootDir: home . '/.local/share/icons/hicolor';

		Process:execute(command: 'mkdir', args: Array(['-p', binDir, appDir, mimePkgDir]));

		## 1. Install executable into ~/.local/bin/<name>
		local String is destBin: binDir . '/' . name;
		local Int is cpBin: Process:execute(command: 'cp', args: Array(['-f', output, destBin]));
		if { cpBin != 0 } then {
			Stderr:line('[specbuild] Error: Failed to copy executable to ' . destBin);
			Process:exit(status: 1);
		}
		Process:execute(command: 'chmod', args: Array(['755', destBin]));

		## 2. Install icon into ~/.local/share/icons/hicolor/...
		local String is iconEntry: :installLinuxIcon(name: name, iconPath: iconPath, iconRootDir: iconRootDir);

		## 3. Collect file extensions, MIME types, and defaults
		local Array of String is defaultExts: Array();
		local Int is di: 0;
		while { di < defaultExtsCfg:length() } {
			local String is de: :normalizeExt(ext: Json:getStringAt(arr: defaultExtsCfg, index: di, default: ''));
			:appendUniqueStr(list: defaultExts, val: de);
			di: di + 1;
		}

		local Array of String is mimeTypes: Array();
		local Array of String is defaultMimes: Array();
		local Array of String is customMimes: Array();
		local Array of String is customExts: Array();

		local Int is ei: 0;
		while { ei < fileExtsCfg:length() } {
			local String is rawExt: Json:getStringAt(arr: fileExtsCfg, index: ei, default: '');
			local String is ext: '';
			local String is explicitMime: '';
			local Boolean is isDefault: false;
			if { rawExt != '' } then {
				ext: :normalizeExt(ext: rawExt);
			} else {
				local Map is obj: Json:getObjectAt(arr: fileExtsCfg, index: ei);
				ext: :normalizeExt(ext: Json:getString(obj: obj, key: 'ext'));
				explicitMime: Json:getString(obj: obj, key: 'mime');
				isDefault: Json:getBool(obj: obj, key: 'default', default: false);
			}
			if { ext != '' } then {
				local String is mime: if({ explicitMime != '' }, { explicitMime }, { :mimeTypeForExt(ext: ext) });
				:appendUniqueStr(list: mimeTypes, val: mime);
				if { isDefault || :arrayContainsStr(list: defaultExts, val: ext) } then {
					:appendUniqueStr(list: defaultMimes, val: mime);
				}
				if { explicitMime != '' || :needsCustomMimeDef(ext: ext) } then {
					customMimes:add(item: mime);
					customExts:add(item: ext);
				}
			}
			ei: ei + 1;
		}

		## 4. Write custom MIME XML if any custom extensions exist
		if { customMimes:length() > 0 } then {
			:writeLinuxCustomMimeXml(
				name: name, mimePkgDir: mimePkgDir, mimeRootDir: mimeRootDir,
				customMimes: customMimes, customExts: customExts
			);
		}

		## 5. Write ~/.local/share/applications/<name>.desktop
		local String is desktopFile: name . '.desktop';
		local String is desktopPath: :writeLinuxDesktopEntry(
			name: name, description: description, destBin: destBin, iconEntry: iconEntry,
			category: category, appDir: appDir, desktopFile: desktopFile, mimeTypes: mimeTypes
		);

		## 6. Register default MIME associations and refresh Linux desktop menu caches
		:refreshLinuxDesktopCaches(
			home: home, appDir: appDir, iconRootDir: iconRootDir,
			iconEntry: iconEntry, desktopFile: desktopFile, defaultMimes: defaultMimes
		);

		local Cleo is instUi: Cleo:toolUi(title: ' specbuild ');
		local CleoSection is iSec: instUi:addToolSection(title: " Install · {{name}} (Linux) ");
		iSec:addLine(text: 'Binary -> ' . destBin, color: CleoColor:ansi(code: 250), rightText: '✔ BIN');
		if { iconEntry != '' } then {
			iSec:addLine(text: 'Icon -> ' . iconEntry, color: CleoColor:ansi(code: 250), rightText: '✔ ICON');
		}
		iSec:addLine(text: 'Desktop -> ' . desktopPath, color: CleoColor:ansi(code: 250), rightText: '✔ DESKTOP');
		if { defaultMimes:length() > 0 } then {
			iSec:addLine(text: "Default MIME count: {{defaultMimes:length()}}", color: CleoColor:ansi(code: 250), rightText: '✔ XDG');
		}
		instUi:render();
	}

	local Function of String is installLinuxIcon(String is name, String is iconPath, String is iconRootDir){
		if { iconPath == '' || !fileExists(path: iconPath) } then {
			return '';
		}
		local String is lowIcon: iconPath:toLower();
		local Boolean is isSvg: lowIcon:endsWith(suffix: '.svg');
		local String is iconSubDir: if({ isSvg }, { iconRootDir . '/scalable/apps' }, { iconRootDir . '/256x256/apps' });
		local String is iconExt: if({ isSvg }, { '.svg' }, { '.png' });
		Process:execute(command: 'mkdir', args: Array(['-p', iconSubDir]));
		local String is destIcon: "{{iconSubDir}}/{{name}}{{iconExt}}";
		Process:execute(command: 'cp', args: Array(['-f', iconPath, destIcon]));
		return destIcon;
	}

	local Function is writeLinuxCustomMimeXml(
		String is name,
		String is mimePkgDir,
		String is mimeRootDir,
		Array of String is customMimes,
		Array of String is customExts
	){
		local Array of String is xmlParts: Array(["<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<mime-info xmlns=\"http://www.freedesktop.org/standards/shared-mime-info\">\n"]);
		local Int is ci: 0;
		while { ci < customMimes:length() } {
			local String is cm: customMimes:get(index: ci, default: '');
			local String is ce: customExts:get(index: ci, default: '');
			xmlParts:add(item: "  <mime-type type=\"" . cm . "\">\n"
				. "    <comment>" . name . " file (" . ce . ")</comment>\n"
				. "    <glob pattern=\"*" . ce . "\"/>\n"
				. "  </mime-type>\n");
			ci: ci + 1;
		}
		xmlParts:add(item: "</mime-info>\n");
		local String is mimeXmlPath: "{{mimePkgDir}}/{{name}}.xml";
		local Boolean is _mw: File:fileWriteResult(path: mimeXmlPath, content: xmlParts:join(separator: '')):isOk();
		Process:execute(command: 'update-mime-database', args: Array([mimeRootDir]));
	}

	local Function of String is writeLinuxDesktopEntry(
		String is name,
		String is description,
		String is destBin,
		String is iconEntry,
		String is category,
		String is appDir,
		String is desktopFile,
		Array of String is mimeTypes
	){
		local String is normCat: :normalizeCategory(cat: category);
		local Array of String is mimeParts: Array();
		local Int is mi: 0;
		while { mi < mimeTypes:length() } {
			mimeParts:add(item: "{{mimeTypes:get(index: mi, default: '')}};");
			mi: mi + 1;
		}
		local String is mimeLine: mimeParts:join(separator: '');

		local Array of String is desktopParts: Array([
			"[Desktop Entry]\n",
			"Type=Application\n",
			"Name={{name}}\n"
		]);
		if { description != '' } then {
			desktopParts:add(item: "Comment={{description}}\n");
		}
		desktopParts:add(item: "Exec={{destBin}} %F\n");
		if { iconEntry != '' } then {
			desktopParts:add(item: "Icon={{iconEntry}}\n");
		}
		desktopParts:add(item: "Terminal=false\nCategories={{normCat}};\n");
		if { mimeLine != '' } then {
			desktopParts:add(item: "MimeType={{mimeLine}}\n");
		}
		local String is desktop: desktopParts:join(separator: '');

		local String is desktopPath: appDir . '/' . desktopFile;
		File:fileWriteResult(path: desktopPath, content: desktop):isOk();
		return desktopPath;
	}

	local Function is refreshLinuxDesktopCaches(
		String is home,
		String is appDir,
		String is iconRootDir,
		String is iconEntry,
		String is desktopFile,
		Array of String is defaultMimes
	){
		local Int is dmi: 0;
		while { dmi < defaultMimes:length() } {
			local String is dm: defaultMimes:get(index: dmi, default: '');
			Process:execute(command: 'xdg-mime', args: Array(['default', desktopFile, dm]));
			dmi: dmi + 1;
		}
		Process:execute(command: 'update-desktop-database', args: Array([appDir]));
		if { iconEntry != '' } then {
			Process:execute(command: 'gtk-update-icon-cache', args: Array(['-f', '-t', iconRootDir]));
			local String is kdeIconCache: home . '/.cache/icon-cache.kcache';
			if { fileExists(path: kdeIconCache) } then {
				File:fileRemove(path: kdeIconCache);
			}
		}
		if { fileExists(path: '/usr/bin/kbuildsycoca6') } then {
			Process:execute(command: 'kbuildsycoca6', args: Array(['--noincremental']));
		} else {
			if { fileExists(path: '/usr/bin/kbuildsycoca5') } then {
				Process:execute(command: 'kbuildsycoca5', args: Array(['--noincremental']));
			}
		}
	}
}
