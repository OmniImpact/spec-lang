#! Package specifide:model
#! Pure domain state for `specifide` (active project, screen, and MRU recent projects).

## Pure domain model tracking the active Spec project and recent project list.
Class is IdeState{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Path()],
		['specifide', 'model', IdeScreen]
	];

	held Int is MAX_RECENT_PROJECTS: 12;

	IdeScreen is screen: IdeScreen:WELCOME;
	String is activeProjectDir: '';
	String is activeProjectName: '';
	Array of String is recentProjects: Array();

	## Normalizes [dirPath] by trimming whitespace and delegating to `base:sys:Path:normalize`.
	held Function of String is normalizeDirPath(String is dirPath){
		local String is p: dirPath:trim();
		if { p == '' } then { return ''; }
		return Path:normalize(path: p);
	}

	## Extracts the trailing directory name from [dirPath] via `base:sys:Path:basename`.
	held Function of String is dirDisplayName(String is dirPath){
		local String is p: IdeState:normalizeDirPath(dirPath: dirPath);
		if { p == '' } then { return ''; }
		local String is base: Path:basename(path: p);
		if { base == '' } then { return p; }
		return base;
	}

	## Opens [dirPath], promotes it to the top of [recentProjects], and switches [screen] to `WORKSPACE`.
	Function is openProject(String is dirPath){
		local String is clean: IdeState:normalizeDirPath(dirPath: dirPath);
		if { clean == '' } then { return; }
		activeProjectDir: clean;
		activeProjectName: IdeState:dirDisplayName(dirPath: clean);
		screen: IdeScreen:WORKSPACE;
		addRecent(dirPath: clean);
	}

	## Switches [screen] to `WIZARD` for initializing a new project.
	Function is enterWizard(){
		activeProjectDir: '';
		activeProjectName: '';
		screen: IdeScreen:WIZARD;
	}

	## Closes the active project and returns [screen] to `WELCOME`.
	Function is closeProject(){
		activeProjectDir: '';
		activeProjectName: '';
		screen: IdeScreen:WELCOME;
	}

	## Inserts [dirPath] at the front of [recentProjects], deduplicating and enforcing [MAX_RECENT_PROJECTS].
	Function is addRecent(String is dirPath){
		local String is clean: IdeState:normalizeDirPath(dirPath: dirPath);
		if { clean == '' } then { return; }
		local Array of String is next: Array([clean]);
		times recentProjects:length() { (Int is i)
			local String is item: recentProjects:get(index: i);
			if { item != clean && next:length() < IdeState:MAX_RECENT_PROJECTS } then {
				next:add(item: item);
			}
		}
		recentProjects: next;
	}

	## Removes [dirPath] from [recentProjects]; returns `true` if removed.
	Function of Boolean is removeRecent(String is dirPath){
		local String is clean: IdeState:normalizeDirPath(dirPath: dirPath);
		local Array of String is next: Array();
		local Boolean is removed: false;
		times recentProjects:length() { (Int is i)
			local String is item: recentProjects:get(index: i);
			if { item == clean } then {
				removed: true;
			} else {
				next:add(item: item);
			}
		}
		if { removed } then {
			recentProjects: next;
		}
		return removed;
	}

	## Replaces [recentProjects] from persisted storage (deduplicated and capped).
	Function is setRecent(Array of String is paths){
		recentProjects: Array();
		times paths:length() { (Int is i)
			local String is p: IdeState:normalizeDirPath(dirPath: paths:get(index: i));
			if { p != '' && recentProjects:length() < IdeState:MAX_RECENT_PROJECTS } then {
				local Boolean is seen: false;
				times recentProjects:length() { (Int is j)
					if { recentProjects:get(index: j) == p } then { seen: true; }
				}
				if { !seen } then {
					recentProjects:add(item: p);
				}
			}
		}
	}
}
