#! Package specthumb
#! Installs and uninstalls user-level Freedesktop MIME and thumbnailer entries for `SPECBNDL` Linux executables.

## Manages `~/.local/share/mime/packages/spec-bundle.xml` and `~/.local/share/thumbnailers/spec-bundle.thumbnailer`.
Class is DesktopInstaller{
	replace [String] is namespace: ['specthumb'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File(), as Process()]]
	];

	local held Function of String is xdgDataHome(){
		local String is xdg: Process:getEnv(key: 'XDG_DATA_HOME', default: '');
		if { xdg != '' } then { return xdg; }
		local String is home: Process:getEnv(key: 'HOME', default: '');
		if { home == '' } then { return ''; }
		return "{{home}}/.local/share";
	}

	## Builds the Freedesktop MIME package XML matching Linux ELF binaries stamped with `'SPEC'` at `e_ident[9..12]`.
	held Function of String is buildMimeXml(){
		return "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
			. "<mime-info xmlns=\"http://www.freedesktop.org/standards/shared-mime-info\">\n"
			. "  <mime-type type=\"application/x-spec-bundle\">\n"
			. "    <comment>Spec bundled executable</comment>\n"
			. "    <sub-class-of type=\"application/x-executable\"/>\n"
			. "    <magic priority=\"80\">\n"
			. "      <match type=\"string\" offset=\"0\" value=\"\\x7fELF\">\n"
			. "        <match type=\"string\" offset=\"9\" value=\"SPEC\"/>\n"
			. "      </match>\n"
			. "    </magic>\n"
			. "  </mime-type>\n"
			. "</mime-info>\n";
	}

	## Builds the Freedesktop `.thumbnailer` entry pointing to [thumbExecPath].
	held Function of String is buildThumbnailerEntry(String is thumbExecPath){
		return "[Thumbnailer Entry]\nTryExec={{thumbExecPath}}\nExec={{thumbExecPath}} %i %o %s\nMimeType=application/x-spec-bundle;\n";
	}

	## Installs user-level MIME and thumbnailer definitions pointing to [thumbExecPath]. Returns `true` on success.
	held Function of Boolean is install(String is thumbExecPath){
		local String is dataHome: DesktopInstaller:xdgDataHome();
		if { dataHome == '' || thumbExecPath == '' } then { return false; }
		local String is mimeDir: "{{dataHome}}/mime";
		local String is mimePkgDir: "{{mimeDir}}/packages";
		local String is thumbDir: "{{dataHome}}/thumbnailers";
		Dir:makeDir(path: dataHome);
		Dir:makeDir(path: mimeDir);
		Dir:makeDir(path: mimePkgDir);
		Dir:makeDir(path: thumbDir);

		local String is mimeXmlPath: "{{mimePkgDir}}/spec-bundle.xml";
		local String is thumbPath: "{{thumbDir}}/spec-bundle.thumbnailer";
		if { !File:fileWriteResult(path: mimeXmlPath, content: DesktopInstaller:buildMimeXml()):isOk() } then {
			return false;
		}
		if { !File:fileWriteResult(path: thumbPath, content: DesktopInstaller:buildThumbnailerEntry(thumbExecPath: thumbExecPath)):isOk() } then {
			return false;
		}
		Process:execute(command: 'update-mime-database', args: Array([mimeDir]));
		return true;
	}

	## Removes user-level MIME and thumbnailer definitions and refreshes the MIME database.
	held Function of Boolean is uninstall(){
		local String is dataHome: DesktopInstaller:xdgDataHome();
		if { dataHome == '' } then { return false; }
		local String is mimeDir: "{{dataHome}}/mime";
		local String is mimeXmlPath: "{{mimeDir}}/packages/spec-bundle.xml";
		local String is thumbPath: "{{dataHome}}/thumbnailers/spec-bundle.thumbnailer";
		if { File:fileExists(path: mimeXmlPath) } then { File:fileRemove(path: mimeXmlPath); }
		if { File:fileExists(path: thumbPath) } then { File:fileRemove(path: thumbPath); }
		Process:execute(command: 'update-mime-database', args: Array([mimeDir]));
		return true;
	}
}
