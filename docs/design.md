# Design

## Goal

An always-available graph of the installed system that any tool can query in milliseconds, and
that later grows the config-evaluated and candidate layers needed for fast update resolution.

## Why a separate tool

Building inside portage means changing portage's hot paths and carrying the patches. As a separate
tool, egraph owns everything on the query path and treats portage as two things only:

1. **The evaluator** for building the store: USE, profile stacking and dep reduction, where
   reimplementation is years of work and the main correctness risk.
2. **The oracle**: any piece egraph later implements itself (for example reading vdb entries in C++)
   runs against portage in strict mode until they agree.

pkgcore was considered and rejected: its semantics can drift from what emerge does, and it offers
nothing on the query path.

## Layers

Each layer has its own inputs and invalidation, and is proven independently.

| Layer | Contents | Depends on | Status |
|---|---|---|---|
| Installed | installed packages, exact dependency edges, sonames, blockers, roots | `/var/db/pkg`, world file, profile (for @system) | first |
| Evaluated | installed packages' dependencies as emerge reads them by default, and what their ebuilds would add with flags toggled; how `emerge -u` and depclean weigh each (visibility, masks, the version it would move to, the flags `--newuse` rebuilds it for); the visible versions of installed cps, and of the cps their dependencies would pull in, with effective USE and their own dependencies, and why installed ones are masked | repo metadata, `/etc/portage`, profile, the installed store | stored (9b-9e, 14a) |
| Repository | every version in the repositories with the metadata visibility and search read (slot, KEYWORDS, LICENSE, PROPERTIES, RESTRICT, EAPI, description), and every source of the visibility configuration with its file and line, for egraph to evaluate | repo metadata, `/etc/portage`, profile | stored (16i2) |

The evaluated layer is its own file beside the installed store (`installed.evaluated.egraph`),
written by the same builder run and keyed to that installed store: it names packages by the
installed store's ids and records its build start, so rebuilding either makes it stale.
Dynamic dependencies follow emerge's FakeVartree rule (`builder/egraph_build/dynamic.py`): the
ebuild's dependencies with the built `:=` atoms appended when the same version is still in the
package's repository, else the vdb's with the repositories' package moves applied.

The repository index is a third file beside them (`installed.repository.egraph`), written by
its own builder run (`egraph-build --repository`) and refreshed on its own inputs, which change
with syncs and configuration edits rather than with merges. A refresh reads again only the
categories and cps whose metadata cache or package directories changed, and after a
configuration change only the configuration; an overlay's eclasses, the category list or the
repositories changing mean a full build. It also lists the binary packages emerge could use
instead of building, from `PKGDIR`'s index and the copies portage keeps of its binhosts' (egraph
never fetches one), each with what emerge would refuse it for apart from its USE, which
egraph matches itself; a changed index reads its source's binaries again alone. It holds no
visibility verdicts:
egraph evaluates keywords, licenses, masks, properties and restrictions from the files portage
parsed, stacking them as its managers do (`src/visibility_stack.cpp`, held to the managers' own
lists), and the shadow tests hold that to portdb's match-visible.
`src/visibility.cpp` ports `portdbapi._visible` and the managers it calls: EAPI support, an
empty SLOT, package.mask less package.unmask, keywords (KEYWORDS stacked with the profiles'
package.keywords, accepted by ACCEPT_KEYWORDS, the profiles' and the user's
package.accept_keywords ordered by atom specificity as `ordered_by_atom_specificity` orders them,
and the environment's ACCEPT_KEYWORDS), licenses (`|| ( )` and conditionals, under the USE the
index keeps for the few that need it), properties and restrictions; and `_getmaskingstatus`'s
reasons, whose keyword logic differs from the visibility check's and is ported as it is.
Wildcard atoms in the user's files match as `extended_cp_match` does, but for the
`=cat/pkg-*ver*` form, which matches nothing here. A LICENSE, PROPERTIES or RESTRICT that does
not parse masks the version as in portage, its reason worded by egraph.
Validity (depgraph's `Package.invalid`: dependency strings under the EAPI, conditionals against
IUSE) is the builder's, recorded per version, since checking it means parsing every dependency
string; a version holding any is masked as depgraph masks it. `egraph versions` lists every
version with its verdict, reasons as depgraph's `get_masking_status` words them.

`egraph search` (`src/search.cpp`) is `emerge --search` over the index and the installed store:
emerge's matching (a regular expression after `%` or when the key looks like one, the category
with a `/` or after `@`, difflib's similarity for fuzzy matches, ported exactly), its choice of
version (the best visible among the repositories' and the installed packages, as depgraph's
`Package.visible` sees them, else the best), and for `-S` the description emerge's
`IndexedPortdb` actually searches: the `pkg_desc_index` line of the lowest-priority repository
that has one and holds the package, else the lowest version's. Sets are not searched and no
download sizes are shown; a package only installed has no description to match or show, as the
installed store keeps none.

The installed layer needs no resolver decisions: installed packages have fixed USE, so every
conditional reduces to plain atoms. Only `||` groups remain, and on an installed system each group
records which alternatives are actually satisfied.

## Installed layer semantics

Starts from the fork's `_InstalledGraph.py` and extends it where a shared utility needs exact
answers rather than a superset:

- **Exact matching.** Atoms match with USE dependencies against the child's installed USE and IUSE,
  honoring `(+)`/`(-)` defaults. The portage index ignored USE deps because it only needed a
  superset.
- **Choice nodes.** A `||` group is a node with ordered alternatives (atoms or all-of groups), each
  marked satisfied or not. The group is satisfied if any alternative is.
- **Unsatisfied edges are kept.** An atom nothing installed satisfies is a first-class result, which
  is what `egraph broken` reports.
- **Kinds stay separate.** BDEPEND, DEPEND, RDEPEND, PDEPEND and IDEPEND edges are never merged.
  Each kind alone is 95-97% acyclic; merging them manufactures a 2,586-node cycle (findings).
- **Blockers are constraints, not edges.** They are stored with their strength and what they match,
  and are never traversed as dependencies.
- **Sonames.** `REQUIRES` to `PROVIDES` edges, per multilib category.
- **Roots.** The world file and `world_sets` are read directly. @system and @profile need profile
  stacking, so the builder evaluates them and records the profile files it consulted.

## Queries take portage atoms

Every query that names packages accepts a full portage atom (versions, slots and sub-slots, USE
dependencies with defaults, repository) and means by it exactly what `vardb.match` means.

- Atoms are matched in C++ (`src/atom.cpp`, `src/version.cpp`) against the stored package data,
  porting `match_from_list` and vardb's USE-dependency check rather than PMS prose: portage's
  `vercmp` (a missing component sorts below 0, so 1.0.0 > 1.0), `=...*` globs on version-part
  boundaries, `~` comparing version text without the revision.
- USE-dep defaults on installed packages depend on the profile's implicit IUSE, so the store
  carries it (`IUSE_EFFECTIVE` for EAPI 5+, whose built packages also count every flag in their
  USE; literal flags and `x_.*` prefixes for older EAPIs), and the profile files are inputs.
- Query arguments cannot be blockers or conditional USE dependencies (`[x?]`, `[x=]`): both
  only mean something next to a parent package. An exact cpv is also accepted as a convenience.
- The matcher runs in shadow against `vardb.match` over a generated corpus of 339 atoms, every
  atom in every scenario, and all 5,667 distinct atoms on the dev box, with no differences.
  Portage is right until a test says otherwise.
- `match --candidates` matches the candidates' ebuilds instead (the installed cps' and those they
  would pull in), as depgraph matches an ebuild against a dependency: its `Package` with the USE
  it would be built with now, and the profile's `IUSE_EFFECTIVE` for implicit flags (candidates
  do not record their EAPI, so an ebuild of EAPI 0 to 4 is matched as if it had it). It runs in shadow against `match_from_list` on such
  `Package`s over the same corpus, every scenario's atoms and every live atom. Atoms record slot
  operators (`:=`, `:slot/sub=`), which update holds treat as rebuilds rather than bounds.

## Sessions

Every command answers from a `Session` (`src/session.hpp`), which loads each piece on first use
and keeps it: the installed store alone (which needs no evaluated store), both stores, the
dependency store and graph per `--dynamic-deps`, and depclean's result per `--with-bdeps` and
`--dynamic-deps`. A one-shot command builds one and exits; the interactive app (roadmap 13)
keeps one for as long as it runs. Freshness is checked, and a stale store refreshed or warned
about, when a piece is first loaded. Depclean without dynamic deps reads the installed store
loaded with the evaluated one, so its packages line up with the evaluated store's masks.

Without a command, egraph is interactive: the TUI when standard input and output are both a
terminal, the shell otherwise (`printf 'updates\n' | egraph`). In the TUI, `:` opens a prompt
that takes the same command lines as the shell and answers them from the session the interface
was opened with, which shares its stores with the interface and takes each refresh it makes; the output is shown in the lines layout as columns, lined up across each run of
rows with the same number of fields, and a row whose field names an installed package opens its
page. Errors and warnings go to a dialog, and `:quit` (or `:q`) ends the interface.

`egraph shell` reads commands one per line from standard input and answers them all from one
session, prompting when standard input is a terminal. A line takes the command-line syntax,
global options included, except those that choose the stores (`--root`, `--store` and the
like), which belong to the session. A failing line is reported and the next one read; the
status is the last command's. `test_queries` holds every scenario's shell answers to the
one-shot commands'.

## Query output

Two layouts of the same records. On a terminal, queries are laid out for people:

- Grouped by the package asked about, aligned, with counts. `deps`/`rdeps` show each dependency
  once with the kinds it appears under as a letter matrix (`R··D·`: R runtime, I install, P post,
  D build, B build host), `why` is a chain from its root set, `broken` uses the same letters, and
  a legend follows any layout that uses them.
- Coloured part by part (category, name, version; operator, slot, repository, USE flags), in
  truecolor when `COLORTERM` says so and xterm-256 otherwise. `--color auto|always|never`, and
  `NO_COLOR` is honoured.
- Decorated with Nerd Font icons by default, ASCII when the locale is not UTF-8 (or names one
  that is not installed); `--glyphs unicode` or `ascii` (or `EGRAPH_GLYPHS`) for fonts without
  them.

Piped, or with `--layout lines` (also `EGRAPH_LAYOUT`), the output is one tab-separated record
per line, sorted and without duplicates, so it greps, diffs and compares against the oracle line
for line. The human layouts (`src/human.cpp`) are built from those records and nothing else, so
both carry the same information and the oracle tests cover both.

The records are:

- `deps` / `rdeps PKG...`: `parent kind atom child`, plus `any-of` for an alternative inside a
  `||` group. `PKG` is a portage atom (or an exact cpv).
- `soname NAME [--providers]`: `cpv multilib-category`.
- `broken`: `cpv kind dependency`, one per top-level dependency nothing installed satisfies, with
  `||` groups rendered as portage's `paren_enclose` does.
- `export [PKG...] [--depth N] [--direction reverse|forward|both]`: the packages within N
  dependency edges of PKG (all packages when none are given), as the canonical JSON or as DOT
  with every edge between them. Blockers are not followed.
- `orphans [--with-bdeps y|n]`: one `cpv bytes` line per package `emerge --depclean` would
  remove, the bytes its vdb SIZE records (empty without one). When
  depclean would refuse (runtime dependencies nothing installed satisfies), the orphans are still
  listed, the unresolved dependencies go to stderr as `cpv kind atom`, and the exit status is 1.
  An empty @world is refused outright, as depclean does.
- `why ATOM [--with-bdeps y|n]`: for each installed package the atom matches, a shortest chain
  of what depclean follows from a root: `@set atom cpv`, then one `deps`-style line per
  dependency, chains separated by a blank line. Ties prefer the earlier root, then runtime
  dependencies over build-time ones. A package depclean would remove gets a message on stderr and
  exit status 1.

## Shell completion

`egraph-completions` (built, not installed) prints each shell's script from the CLI11 definition
`configure()` builds, and the build installs them (`egraph.bash`, `_egraph`, `egraph.fish`).
What an option's value is comes from its type name: `DIR`, `FILE`, `COMMAND` and `PACKAGE`, which
`--help` shows too, and fixed choices from `one_of`'s `{a,b}` description. Package arguments
(`PACKAGE` installed, `ATOM` any, `REPOSITORY`) complete through the hidden `egraph complete`
(`src/complete.cpp`), which loads the newer of the system's and the user's stores as they are,
never refreshing them, so a key press never starts a build: categories with their `/` first, then
cps (every cp in the repositories for atoms; the vdb alone offers too little), names without
their category for atoms once a letter is typed, versions after an operator, slots after `:`,
repositories after `::`, and sets after `@`. Versions, slots and repositories come from the
repository index when there is one (loaded only for a word that asks for them: 46 ms a key press
against 26), else from what the stores hold. A store from another format offers nothing until a
query or the portage hooks rebuild it. In zsh a leading `=` must be typed `\=`, as zsh's EQUALS
option expands `=word` to a command's path (for emerge's atoms too); the script unquotes it. The variables choosing the store (`ROOT`, `EGRAPH_STORE`,
...) reach it from the environment; options on the command line being completed do not.

## Terminal interface

`egraph tui` (roadmap 10b) is built when Notcurses is found (`-Dtui=auto`, the default). The
Notcurses C API is confined to `src/screen.cpp` behind the value-typed `Screen` (keys, pens,
cells), as `src/os.cpp` confines the OS; the app in `src/tui.hpp` is a template over the screen,
so it is tested with a fake one and needs no terminal. It shares the human layout's palette and
glyphs (`--glyphs`). `App` holds the state and what keys do to it; drawing only reads it.

- The package list filters on every key after `/` (case-insensitive, anywhere in the cpv) and
  shows how many packages each depends on and is needed by. Each row is marked with the root set
  that keeps it directly, or as an orphan, and whether it is broken. `o` shows only orphans, as
  `egraph orphans` does, `!` only broken packages, as `egraph broken` does, and `v` only those
  GLSAs affect (`affected_advisories`, as `notices` matches them, glsa-check's applied ones left
  out), loading the repository index first and naming each package's GLSAs. `b` leaves out
  build-time dependencies (DEPEND, BDEPEND) for both, as `--with-bdeps n` does for orphans.
  depclean runs once at start and again on `b`.
- It opens both stores and reads dependencies as the queries do (`--dynamic-deps`, y by
  default), with depclean passing over masked packages as `orphans` does. Rows with a pending
  update show the version it moves to, or that it is rebuilt, and those it holds back say so,
  and the list opens on only those (`u` shows every package), as `egraph updates -N --held`
  weighs them (the plan, roadmap 12d2).
  A page says what the update is (the target and repository, the flags a USE rebuild is for, or
  the merge a slot-operator rebuild is for); a held one's page lists its holders as links, with
  the atoms that hold it and what keeps each, then the remedies' commands as `--held` prints
  them. After what the package depends on and is needed by, what
  its ebuild would depend on with flags toggled, and whose ebuilds would depend on it, each
  marked with the toggles (`deps` and `rdeps --possible`); what nothing installed satisfies is
  listed but cannot be opened.
- `p` shows the plan as `updates --tree` draws it: each merge under its root set, down the chain
  that keeps what it replaces (or what pulls a new package in), with its place in the merge order
  and the places it waits for. Installed packages open their pages; a new one says what pulls it
  in.
- `s` searches the repositories as `egraph search` does (`Catalogue` in `src/search.hpp`, over
  the repository index and the installed store), on `enter`; `tab` adds descriptions (`-S`).
  The index is loaded the first time, in the background with a spinner: a current one as it
  is, else the one at `--store`'s side after `egraph-build --repository` (or as it is, with
  `--no-refresh`); the session's commands then answer from the same one. Each result shows its
  best version, the latest installed and its description. An installed one opens its page; any
  other a listing of its ebuild (description, homepage, license) and every version with its
  slot, repository and why it is masked. Pages of installed packages list their versions too,
  once the index is loaded: last, so that the page still opens on what keeps the package and
  its dependencies, the cursor reaching them (`G`), another installed one opening its page. A
  refresh keeps the search and the listing, run again over the refreshed stores; the index
  itself is not looked at again while the interface is open.
- It changes the system through egraph's own commands, so that every action is the command
  line's: `space` picks packages in the list (by cpv, kept across refreshes while installed),
  `U` updates them as `exec --oneshot -u -N` on their slots (every update, with none picked, as
  `-D @installed`, the list's own plan), `r` removes them as `remove` (every orphan shown, with
  none picked, under the list's `--with-bdeps`), and `i` installs a search result as `exec`
  (the version under the cursor of a listing or page as `=cpv::repo`). The command first runs
  in the session as a preview (`Invocation::preview`: shown in the human layout, stopped where
  it would ask, `Exit::previewed`), drawn as a question; refusals, nothing to do, and missing
  privileges are said instead. Confirmed, it runs as `egraph <command> --yes` with the global
  options passed on, its output to `var/lib/egraph/interface.log`, and the emerge view opens on
  it (exec's own snapshot). One runs at a time. Unlike a build job, dropping the run's job
  detaches it, so quitting (which asks first) leaves it to finish. A failed run shows the end of
  each failed package's log, from the failures exec records in its run state, and of its output.
- The stores stay current while the interface is open. Every two seconds without a key
  (`stale_interval`), `run()` looks at their inputs as a query's freshness check does (a few
  milliseconds of `lstat`); once they changed, it opens current stores as a session would, in
  the background: a current system store as it is, else the store at `--store` or the user's
  after an incremental build. The title shows a spinner meanwhile, then each view is kept where
  it was: the list's query, filter and selected package, and every open page with its selected
  row, the plan view on its package, a package found again by cpv or else by name and slot (so a
  page follows an upgrade).
  Unfolded trees fold again. A failed refresh stays in the title and is tried again after a
  minute (`retry_interval`). None starts while the check view is open, whose build compares with
  the stores shown, and `--no-refresh` turns it off.
- Builds run as child processes (`os::start`) that `run()` polls as jobs (`src/job.hpp`) while
  the screen keeps answering keys; dropping a job stops its build (SIGTERM). The app itself never
  spawns anything.
- `c` runs `egraph check` from the list: a waiting view with a spinner is drawn while the fresh
  build runs, then lists the drift between the installed stores, each package's page a key away;
  `esc` stops the build. The builder's output goes to a log beside the scratch store rather than
  the terminal the interface owns; if the build fails, a dialog shows its last lines.
- `u` in the check view acts on drift. As root it saves the check's own build, kept in its
  scratch files until then: while nothing it was built from has changed, copies are renamed over
  the stores as the builder writes them (installed first, mode 0644, synced); otherwise it runs
  `egraph rebuild`. Either way it shows the result, and the session answers from it. Anyone else
  gets a preview: the check's own fresh build replaces the store in memory only, and the title
  bar says it is not saved. The user's cache store is left alone either way; it is refreshed on
  the next query.
- `e` watches the running emerges, from the snapshots portage publishes with
  `FEATURES="observability"` (`src/emerge.hpp`), and `egraph exec`'s runs, which publish the
  same snapshots in `run/egraph`: each one's jobs and progress as a bar, and
  its tasks under it with a spinner, kind, phase, elapsed time and, with `FEATURES=cgroup`, CPU
  parallelism and peak memory. The view reads them again every second (the screen's read takes a
  timeout, and a tick with no key is a key of its own), and not while a page covers it. A task
  opens the page of its package's installed version. Only the interface's own actions start
  runs; other emerges are only watched. Below the emerges, where the terminal has room, a panel graphs the system over the
  last four minutes (`src/pressure.hpp`): CPU use between readings of `/proc/stat`, memory in
  use against `MemAvailable`, the one-minute load, and PSI's stall percentages when the kernel
  keeps them. Readings past steve's limits (load average, minimum available memory) are drawn
  in the bad tone, since that is when steve holds jobs back.
- Under the emerge running most of it, the merge list (mtimedb's `resume.mergelist`, which
  emerge shrinks as packages merge) is a tree: each package under the one it waits for that
  merges last before it, what runs now on top with its spinner, the rest marked ready or with
  how many they wait for. What each waits for comes from `egraph-build --pending`
  (`builder/egraph_build/pending.py`), once per new list: its DEPEND, BDEPEND, RDEPEND and
  IDEPEND (not PDEPEND) reduced under the USE it is built with, matched against the rest of the
  list. Waits on packages later in merge order are left out, as emerge's order breaks those
  cycles; within an any-of group every pending member counts, since which one the resolver
  chose is not recorded. A failed pass is shown once and not retried for the same list.
- steve's line under the graphs shows how many of its jobs are handed out and its settings,
  read each second through `stevie`'s getters (`src/steve.hpp`). Where `/dev/steve` is not
  open to the user (root, or the `jobserver` group), they come from steve's command line in
  `/proc` instead, which is stale after any live change and says so. `s` steps through the
  settings: left and right pick one, up and down (or `+` and `-`) change it by a step through
  `stevie`'s setters, at once and without confirming, since steve forgets them when it
  restarts. A step stays within what steve accepts (a load average of at least 1, min-jobs no
  higher than jobs).
- Errors and notices are dialogs over the view, which the next key closes without acting on it:
  a failed check or rebuild (the drift stays listed underneath, and `u` can try again), a
  package only the fresh build has, and warnings from opening the store (`--no-refresh` on a
  stale one), which would otherwise be printed where the interface then draws.
- A package page starts with why it is kept (`why`'s chain from a root, or that depclean would
  remove it), then any dependencies nothing installed satisfies, each with what is installed
  under its name instead. A build-time dependency (DEPEND, BDEPEND) whose package is installed
  at another version or slot, typically an autotools slot pin after automake moved on, only
  records what the package was built with: it is listed apart as "since replaced" and does not
  make the package broken. Run-time ones still do, since the package may need what it asked
  for. `egraph broken`'s human layout makes the same split (`query::replaced`); its lines layout
  stays portage's plain unsatisfied set.
- A package page lists what it depends on, then what needs it, one row per package and atom
  with the kind matrix, as `deps` and `rdeps` do. Enter follows a row to that package's page, and
  the title bar keeps the trail; Esc or Backspace go back.
- Rows unfold in place (Space, Tab, or Right) into their own links in the same direction, so
  either tree can be walked without leaving the page. A package already on the path from the
  page down to a row is marked as a cycle and does not unfold. Left folds a row, climbs to its
  parent, and from the top level goes back.

## Orphans: emulating depclean

`orphans` is depclean's graph completion replayed over the store (`src/depclean.cpp`), not plain
reachability, because depclean is choosier than reachability in ways users rely on:

- Roots are @selected, @system and @profile. Every atom, whether a root or a dependency, keeps
  only the highest installed package it matches: an unslotted world atom does not keep old
  kernel slots.
- All five dependency kinds are followed (`--with-bdeps=n` drops DEPEND and BDEPEND); sonames
  and blockers are not, as with depclean's default `--ignore-soname-deps=y`.
- `||` groups and `virtual/*` atoms are resolved after the plain dependencies of every queued
  package, in emerge's stack order, with `dep_zapdeps`'s preferences: an alternative whose atoms
  are all installed, promoted ahead of earlier ones when it is already kept or selects a higher
  version of the same cp; then one with unmet USE dependencies; then one with some atoms
  installed. So `|| ( a b )` keeps `a` when neither is kept yet, and only `b` when `b` already
  is.
- Unresolved runtime dependencies (RDEPEND, PDEPEND, IDEPEND) make depclean refuse; unresolved
  build-time ones do not.
- The atoms of one dependency list (one kind of one package, or the `||` groups and virtuals
  deferred from it) select together, as `_minimize_children` does: each selects its highest
  installed match, and where they select several packages of one cp, the lowest go first while
  every atom matching them matches another. Under dynamic deps this is common: the ebuild's
  `lib:=` beside the `lib:1/1=` it was built with keeps slot 1 only.

`why` walks the same traversal. It answers with the dependency that keeps a package, not with
every root atom that happens to match it: an unslotted world atom matching two slots keeps only
the higher one, and the other is explained by whatever depends on it.

Dependencies are the ones emerge reads by default (`--dynamic-deps=y`): an installed package's
from its ebuild when the same version is still in its repository, from the evaluated store.
`--dynamic-deps n` reads the ones the vdb recorded at merge time instead. Every query that
follows dependencies (deps, rdeps, why, orphans, broken, affected) takes the option; the store
is opened with the evaluated trees swapped in (`with_dynamic_deps`), so the queries themselves
do not know which they read.

`deps` and `rdeps --possible` also list what the ebuilds would add with USE flags toggled,
marked with the toggles (`use=a -minimal`). The vdb keeps only reduced strings, so these come
from the ebuild's, and need dynamic deps. The builder finds each chain of USE conditionals
with portage's `paren_reduce` (deprecated, wrapped in one place) and lets `use_reduce(subset=)`,
the call depgraph uses for test dependencies, decide what the chain selects. Only toggles a
user can make count: flags in the ebuild's IUSE that the profile does not mask (to turn on) or
force (to turn off); arch, elibc and other implicit flags never do.

`updates` lists what `emerge --update @installed` would replace: @installed holds a slot atom per
installed package, so each is weighed against the best visible version in its slot (of one
version, the repository of highest priority). It is replaced when that version is newer, or
when its own version has no visible ebuild (depgraph's `_equiv_ebuild_visible`: the one in its
repository, else any), which can mean a downgrade. `-N` (`--newuse`) and `-U` (`--changed-use`)
add rebuilds of the same version for changed USE, with depgraph's `_reinstall_for_flags` and
the flags in emerge's notation (`flag*` changed, `flag%` new in IUSE, `(-flag%)` gone from it).
The builder decides all of it; the C++ side plans the merge as `emerge -uD` would (`plan.cpp`,
roadmap 14b). Each installed package in scope takes its target, or falls back to the best
visible version in its slot that no member of the plan rejects, or stays put. A member's
dependency (a kept package's own, read with or without `--dynamic-deps`, or a merged
candidate's, reduced under the USE it would be built with) must be satisfied by the plan: by a
package it keeps or merges, a slot operator's sub-slot aside (see below), or else by pulling in the best visible version that matches into a slot nothing
occupies (a new package, with the dependency that pulled it). A `||` takes its first
alternative that can be satisfied so, those first (as `dep_zapdeps` bins them) whose packages
each have some slot installed or are in the plan already. One decided by order alone, with
another alternative that could be pulled in, is recorded on the merge it pulled in, for the
front ends to show and `exec` to ask about. Under `-uD`, as `dep_zapdeps` with `want_update`, an earlier
alternative whose packages each have some slot installed takes over when it moves a package the
satisfied one shares to a higher version and none to a lower: `|| ( python:3.15 python:3.14 )`
pulls in a new 3.15 beside an installed 3.14. The reach `-uD` updates within follows a
dependency only into the slot of its best visible version, so older installed slots beside it
stay put. When nothing can satisfy a dependency, the installed
package it would take away is rejected, or else the target that (through what it pulls in)
needs it, and the choice moves down a version; the plan repeats until nothing moves. A held
rebuild for USE stays put. `--held` adds each held update once, with the members and atoms that
hold it; the human layout lists them under a "Held back" heading and new packages under "New".
Without it, a held update some dependency of which nothing satisfies (`HeldBack::unsatisfiable`)
is listed anyway, in `updates` and in the plans `exec`, `install` and `plan` make: that is a
repository's error, such as an ebuild needing a package the repository forgot, which emerge too
passes over in silence by falling back. Dependents' holds can run to dozens on a system
mid-transition, so the summary only counts them, pointing to `--held`.
Each held update also gets its remedies (`remedy.cpp`, roadmap 12d). Its holders are the
installed packages among what rejects it, a rebuild's ebuild standing for the installed package
it rebuilds; each is listed with the installed packages depending on it and the root atoms
selecting it. When every holder is a leaf (nothing else installed depends on it, and no root set
but @selected keeps it), the plan is made again without them, in the scope depclean would keep
then (under `--world`), with the held package in scope so its own dependencies still weigh.
If that plan lets the update through, removing them is offered (`--deselect`, `-C`, then the
update with `-1`), with the other held updates it frees. When only holders reject it, `emerge -1
--nodeps` is offered too, with the warning that a later `-uD` undoes it. egraph prints the
commands; it never runs emerge. `test_removals_let_updates_through` asks emerge on each scenario
without the holders.
A kept dependent whose slot-operator binding (`:0/3=`) a merge in another slot or sub-slot
breaks is rebuilt from a visible ebuild of its version (roadmap 14c), and that ebuild's
dependencies join the plan like a merge's; with no such ebuild the binding holds the merge back
like a bound, so it falls back to a version in the bound sub-slot. The line names the merge the
rebuild is for.
Blockers are weighed once the plan settles, as emerge's `_validate_blockers` weighs them after
its graph is complete (`blockers.cpp`, roadmap 16d): emerge does not backtrack over a blocker,
it uninstalls a package or refuses the plan. An installed package's run-time blockers and a
merge's of every kind count. A merge's blocker on a package staying installed uninstalls that
package, and an installed package's blocker on a merge uninstalls the holder, unless the
package is in emerge's completed graph (reached from the root sets, the arguments or a merge, an
atom taking the best version left, a `||` its first alternative left satisfied) or, on the
running root, the blocker is strong. A blocker on a version a merge replaces needs nothing, and
one in a merge's own slot is ignored unless strong. What is left, and a blocker between two
merges, is a block, and the plan's exit status says emerge would refuse it. The one place
emerge looks ahead is `-u`'s greedy slots: an installed slot whose best version and the atom's
best block each other is left out, so it is uninstalled rather than updated.
What emerge refuses for dependencies nothing satisfies (roadmap 16e1) follows its backtracking
over them: a candidate the plan pulled in whose dependency no visible version matches is masked,
and what pulled it chooses again, down to its next version or, with none, to its own rejection;
an update's own merge failing holds the update back, its reason followed through the masked
candidates to the dependency at the chain's end. Only what emerge must merge refuses the plan: an
argument no version of which is left (plain emerge's with no visible version at all, even
installed), and under `-uD` a kept package the arguments reach with a run-time dependency nothing
matches; for the world sets' packages, whose missed updates emerge skips, only one that something
would match without its USE dependencies. The builder masks an ebuild with invalid metadata as
depgraph does (`masks.invalid_ebuild`), though the repository's `match-visible` counts it
visible.
REQUIRED_USE (roadmap 16e2) is checked where depgraph checks it: as it selects an ebuild, before
that ebuild's dependencies, and a failure refuses the plan with no backtracking and no say in `||`
choices. So every version a pass merges or pulls in counts, even one later given up, with two
limits that follow emerge's walk. An update is selected only through an atom that matches it (an
argument's, or a dependency's of a candidate or of a kept package within `-D`'s reach), not when
the atom reaching its package rejects it. And a pull counts only when emerge gets to it before a
dependency nothing satisfies stops it: depgraph walks RDEPEND, IDEPEND, PDEPEND, DEPEND, BDEPEND
in turn, an unsatisfied atom first within each (`_minimize_children`), and `||` groups after the
rest. Across packages egraph does not follow emerge's order, so it may refuse for a version emerge
never gets to. The check is portage's `check_required_use` ported (`src/required_use.cpp`,
portage's tree and its re-parenting in an arena), on the tokens the builder stores and the USE
the candidate has, and `test_required_use.py` holds it to portage's over generated strings and
every string in the live repositories.
A candidate's dependencies under USE other than its own (roadmap 16e3) come from its stored
tokens, reduced by portage's `use_reduce` ported (`src/use_reduce.cpp`, with the atoms' USE
conditionals evaluated as `Atom.evaluate_conditionals` prints them) and laid out as the builder
lays out its node lists; `test_use_reduce.py` holds it to the builder's reduction over generated
strings, every scenario candidate under every USE of its IUSE, and the live repositories'
conditional strings, and checks that each candidate's own USE gives back its stored nodes.
A USE dependency that no visible version meets as it would be built is met as emerge's
autounmask meets it (`_pkg_use_enabled` with a target USE): on the best visible version whose
IUSE has every flag the dependency sets (or a default for it), none it must change fixed by the
profile, and no change already asked of it contradicted; inside a `||`, only when no alternative
does without, and then on the first that can. The planner records the change and plans again
on the evaluated store with it made (`with_use_changes`: the USE replaced, the dependencies
reduced from the tokens under it and matched against the installed packages), as emerge
restarts with its config changes, until no more are asked; an installed version is rebuilt with
the changed flags. The plan keeps the changed store for its output, and is refused with the
`package.use` lines, written as emerge writes them (`>=cpv` unless something newer is visible
or installed, `>=cpv:slot` unless in its slot, else `=cpv`). The builder reaches what such a
change could pull in: a candidate's tokens reduced with the flags the reached atoms' USE
dependencies ask of its cp.
`--verify` compares the changes emerge asks for (package and flags, as sets: emerge prints a
set's order) and nothing else then, since emerge's merge list may predate some of them. Run from
a terminal, `plan` and `updates` offer to write the lines (`package_use_text`, the "# required
by" comments included) to `package.use`, or `package.use/zz-autounmask` when it is a directory,
and on yes reload the session, so the stores refresh for the changed configuration, and plan
again. Shell and interface lines never ask: their standard input is the shell's.

`updates --world` plans `emerge -uD @world` instead (roadmap 12c): the packages depclean keeps
are in scope, and one outside keeps its version while its dependencies weigh nothing. emerge's
arguments are the root sets' atoms here, not a slot atom per installed package, and only an
argument is updated regardless of what depends on it. So a `||` whose installed alternative an
update would take away rejects that update when no root atom names the package, rather than
switch alternatives, unless another merge's dependency outside any `||` matches the update:
emerge pulls it in for that merge, and the `||` then takes another alternative. That is
`alternatives = keep`; the default, `upgrade`, takes another alternative as `@installed` does,
holding the update only when none can be pulled in (`upstream-notes.md`). And a kept dependent bound by a slot operator to an older slot is rebuilt
against the best visible version in a newer one, as `--rebuild-if-new-slot` (depgraph's
`_slot_operator_update_probe`): when its ebuild's atoms naming the cp name no slot, the version
is higher than the bound one, and every other kept dependent's atom (a slot operator's whatever
its slot) and root atom of the bound package accepts it. That slot's installed package is
updated to it even when nothing kept it; with none installed, it is pulled in. Under
@installed every package's slot atom is an argument, so neither applies. A root atom whose best
visible match lies in a slot where nothing is installed pulls that version in (a new slot of an
unslotted atom, `sys-devel/gcc` in @system), named by the root atom. And a merge's dependency
that only a newer version of an installed package satisfies, where that package has no update of
its own (it is out of scope), replaces it with the best visible version that matches, rejected
in turn with the merge that needed it; never a downgrade.

Without `-D` (`--deep`), `updates` plans plain `emerge -u` instead (roadmap 16a), the update
most people run. Only emerge's arguments take their pending update (every installed package
under @installed, the root atoms' matches under @world), and only its target: an update
anything rejects is dropped rather than fall back, and a slot-operator binding it breaks holds
it rather than rebuild the dependent (emerge only rebuilds installed packages it goes deep
into). The rule for a merge's dependency that only a newer installed version satisfies covers
every package outside the arguments here; only the merge is listed as held when it fails. Kept packages' dependencies weigh only as emerge's completed graph weighs
them: one a merge would break rejects the merge, and one already missing stays missing,
pulling nothing in. No dependent is moved to a newer slot.

`plan` takes any request (roadmap 16b): atoms, `=cpv`, slot atoms and the sets the store holds
(`request.cpp` expands them, and fills in the category of a bare name from the cps the stores
know). The atoms become the planner's arguments in place of the root atoms, and emerge's three
ways to pick an argument's package apply: `-u` updates each installed slot an atom matches
(greedy slots) to the best version the atom accepts, keeping an installed version that is at
least as good, and adds the best version's slot; plain `emerge` merges the best version even
when it is installed; `-n` does so only when nothing emerge can keep (unmasked; a missing
ebuild does not matter) matches. What an argument must merge, as plain `emerge` does and `-u`
does for an atom the installed version fails, backtracks to the other versions the atom
matches, down to reinstalling the installed one, and rebuilds what binds to it; an atom named
alone under `-uD` keeps its installed version instead, neither falling back nor rebuilding. The
scope is @world's, as emerge completes its graph with it, plus what the arguments reach through
their dependencies (and those of the visible versions they match and would move to); with `-D`
only that reach is updated, and outside it kept packages only weigh, a slot-operator rebuild
taking the best version in its slot and leaving build-time bindings alone.
`test_plans_are_emerges` holds every scenario's cps, `=cpv`s, slot atoms and root sets to
`emerge -p`, `-pu`, `-puD` and `-pn`; four `-uD` atoms in `slotops`, whose reach needs
slot-operator rebuilds outside it that emerge's backtracking drops whole, still differ.
A name without a category is looked up among every repository cp and the installed ones, as
emerge's `_dep_expand` does, taking the one outside virtual, acct-group and acct-user when the
others share it. An argument whose cp only the repositories know (no candidates yet) is
evaluated first by `egraph-build --evaluate` into the store this user may write, then planned;
the comparison runs with every cp evaluated so.

`updates -t` lists the plan in merge order (`order_merges` in `plan.cpp`, roadmap 14d), each
merge numbered and followed by the places of the earlier merges it waits for: those its DEPEND,
BDEPEND, RDEPEND or IDEPEND match (every member of a `||`, as `pending.py` counts them; PDEPEND
never). A merge goes once all it waits for has gone, earlier plan order first; where a cycle
leaves none ready, a run-time wait is dropped before a build-time one, as emerge breaks cycles.
libc (virtual/libc's provider) and what it waits for go first, since emerge has every merge
wait for it; that wait is not listed. New packages take their place in the order instead of a
section of their own. `test_update_order_is_valid` holds it to emerge: every wait emerge's own
order keeps, egraph's keeps too.

`updates --tree` hangs each merge under the root set it comes from (`update_tree_lines`): the
chain `why` finds down to the installed package it replaces or rebuilds, and for a new package
the chain of the member that pulled it in, then the package. Chains fold into one tree per set,
children in the order the merges first reach them; merges show their versions, place and waits
as in `-t`, the packages between them plainly. Merges nothing keeps (depclean would remove the
package) come under their own heading. `test_update_tree_follows_why` holds each chain to `why`.

In removal mode `dep_zapdeps` asks which packages are *available*: an installed package whose
own metadata is masked (keywords, `package.mask`, license, invalid strings; under dynamic deps
with the ebuild's EAPI, KEYWORDS and dependencies, as FakeVartree reads them) is available only
when an ebuild of its version is visible. Such a package loses a `||` choice to an available
alternative, and among several installed matches an atom selects an unmasked one, then a
visible one (`_select_pkg_from_installed`). The evaluated store holds both bits per package; the
masks only where depclean weighs them (a package that is not visible, or one of several
installed versions of a cp), since the license check alone would add a fifth to the build. The
first of `_select_pkg_from_installed`'s filters (`package.mask` and licenses, but not keywords,
with packages already in the graph let through) is left out: it differs from the second only
when both kinds of mask meet among one atom's matches.

## Actions

egraph plans and emerge executes (roadmap 16f). `update` and `install` show the plan `updates`
and `plan` show, then stop before emerge if the plan is refused, empty, or the vdb under the
store's EROOT cannot be written; then without `--yes` or a terminal to ask on. emerge cannot
be handed a plan, only the request again, so the request goes to `emerge --pretend` first (as
`--verify`); where the merge lists differ, the differences are shown and the question asks for
the plan anyway, since emerge then merges its own list (`exec`, which carries out egraph's own
plan, merges that), and the run's log marks it; `--yes` answers that question as any other.
On yes the same request runs as
`emerge --ignore-default-opts --ask=n`, `update` with `--oneshot`. Ignoring EMERGE_DEFAULT_OPTS
keeps what runs equal to what was verified; its options that only change how emerge carries
out a plan (`--jobs`, `--keep-going` and the like: `execution_options`) are passed back, read
through `egraph-build --emerge-options` so the C++ side never parses `make.conf`. emerge shares
egraph's terminal; afterwards the session reloads, refreshing the stores whether or not it
succeeded. A plan needing USE changes offers to write them first and acts again on the new
plan. The interface refuses actions until it can show emerge's run itself (16j).

`remove` is `emerge --depclean` with atoms, planned as `_calc_depclean` weighs arguments
(`plan_removal`): every installed package they do not match is kept as a root, and the world
file's atoms are left out, since depclean deselects them, while a set world_sets names stays
(the store records which, `Root::via`). A matched package depclean still keeps is listed with
its kept dependents and root sets. Verification reads the cpvs of emerge's "All selected
packages:" line; `test_remove.py` holds the plan to `_calc_depclean` for every installed cp
(and each version of a slotted one) on every scenario. Each removed package carries its vdb SIZE, and the
plan adds what a plain depclean would remove once they are gone and not before
(`Removal::orphaned`): their packages taken as gone, and each world file atom that matched only
them dropped, as unmerging's `clean_world` drops it (`WorldSelectedPackagesSet.cleanPackage`).

`select` is `install --noreplace` that runs even with nothing to merge. Neither `--pretend`
says which atom emerge would record (`create_world_atom` weighs the repositories' slots and the
system set), so egraph does not guess: after any action it compares the world file's atoms
(`world_atoms`: @selected's roots without a world_sets set) in the stores before and after, and
lists what joined or left. `deselect` shows the atoms `emerge --pretend --deselect` names, which
its own matching (`Atom.intersects`, slot and repository rules) decides, and adds what depclean
would remove once they are gone (`deselect_lines`, the roots dropped as `KeepOptions::dropped`).

After emerge runs, an action lists what needs the user (16g, `notices`, also a command of its
own): the `._cfg` files waiting under CONFIG_PROTECT and the repositories' unread news, read
through `egraph-build --notices` with portage's own `find_updated_config_files` and the unread
lists emerge updates after a merge. Nothing is stored: the `._cfg` scan walks CONFIG_PROTECT,
whose files the store's freshness check could not afford to stat. Reading never updates the
unread lists, so egraph stays read-only outside its actions. On a terminal without `--yes`,
configuration updates offer `dispatch-conf`, given the roots through the environment.

The GLSAs that affect the system come with the notices too (17e1), but from the stores: the
repository index holds every GLSA as portage's `glsa` module parses it (its ranges made atoms,
revision ranges included), and egraph matches them against the installed store as
`Glsa.isVulnerable` does, leaving out those `glsa-check --inject` marked applied. Matching in
the builder would go stale with every merge, which changes no repository input; parsing in
egraph would mean reading XML portage already reads. `test_glsa.py` holds the matching to the
module's on a generated corpus over every scenario. A sync replaces the GLSAs' files, so their
directory alone is an input, and a change to it reads them again without anything else.

The stores answer three more kinds (17e2): repositories synced longer ago than `stale_days`, by
their `metadata/timestamp.chk` (a checkout without one has no known age and is never stale);
installed packages the evaluated store finds masked; and sonames an installed package requires
that no installed package provides (the installed store's `REQUIRES` entries without
providers). A soname a preserved library still provides is that library's notice, matched by
its file name, not a second one.

`watch` writes the notices to `notices.json` beside the status file (17e3) whenever a store
changed, whatever `plan` says: they are cheap next to a plan, and the reason the service exists
for a user who never plans. One notice per thing to act on, each with a key that lasts as long
as it does (a GLSA's id, a package's cpv) and a fingerprint of what it says, for the per-user
dismissals to come. `since` carries over by key; a key the last file lacked is logged once, as
a warning for what can break or expose the system and a syslog notice for the rest, outside any
run (`egraph log` passes over them). Staleness grows with no refresh to see it, so the file
keeps each repository's sync time and readers find the stale ones again; the other kinds change
only with a store, but for `._cfg` files and the unread lists, which `notices` reads anew.

Setting a notice aside is a user's own business (17e4), so it lives under `XDG_STATE_HOME`, not
beside the system's files: the key and the fingerprint it was set aside at, and for one put off,
until when. A changed fingerprint brings either back at once, so dismissing a GLSA does not
hide its next revision, nor dismissing a stale repository its next week without a sync. Readers
filter (`notices`, the follow-up after an action, `status`); the file only drops entries whose
notices are gone as it is written.

The interface's keys are one list per view (`view_keys`), each marked for the bar when it acts
on what is selected or undoes a mode (a filter's "all"); `?` shows the whole list over the view
(17e5a). The bar no longer outgrows a terminal as views gain keys, and the list the overlay
shows cannot drift from the bar's.

The notices page reads `notices.json` with the status file, on the same interval, rather than
running egraph-build's notices: the page then costs a file read, and shows what `status`
counts. Setting one aside goes through the same file `notices --dismiss` writes, pruned against
that file's notices, so the two never disagree; one set aside leaves the page at once rather
than at the next read (17e5b).

Enter works on a notice through the actions the list already has: a GLSA's packages are
updated as `U` updates them, a package missing libraries is rebuilt (`exec --oneshot` of its
version), `@preserved-rebuild` is run, a stale repository synced, each previewed and confirmed
as any action; a sync, which has no preview, is asked about straight away. A masked package
opens its page, whose versions show whether an update or a removal is the answer. Notices name
their packages as cpvs in `notices.json` (`packages`), so the interface never parses the
detail lines meant for reading (17e5c1).

A news item opens in a dialog and is marked read as it closes, the way `eselect news read`
does: moved from `news-<repo>.unread` to `news-<repo>.read`. egraph-build writes the lists
(`--news-read`), under the lock and with the permissions emerge's `NewsManager` uses, so an
emerge updating the lists at the same time is never lost; where they cannot be written, the
item is set aside for the user instead, and the dialog says eselect still counts it. Notices
name a news item's text file (`file`). Reading the notices file drops the news items no longer
in their repository's unread list, so an item read here or through eselect leaves the page and
`status` at once rather than at watch's next refresh (17e5c2).

The configuration notice hands the terminal to dispatch-conf: the screen stops Notcurses,
dispatch-conf runs as it would from a shell, and the screen starts again and redraws, the
notices read anew. Reading the notices file likewise keeps only the configuration files that
still have a `._cfg????_` update beside them, matched as portage's `find_updated_config_files`
matches them, so the files merged leave the notice, and the notice goes with the last of them
(17e5c3).

`egraph notify` posts one summary of the notices shown (those not set aside), and only when it
says something new: a notice the last summary did not carry with its fingerprint, or one put off
whose time came after the last summary carried it. What the last summary carried, each key with
its fingerprint and time, is the user's `notified.json` beside `set-aside.json`; a revised GLSA
or another update for the configuration notice changes the fingerprint, so it notifies again,
while a notice dismissed or put off stays quiet until it changes or comes due. A single notice
is shown as its title and detail; several as a count, the new ones first. Open starts `egraph
tui --notices` in a terminal: the settings file's `terminal`, else xdg-terminal-exec, else
`$TERMINAL`, else the first of a short list found in PATH, each given the command as it expects
(17e6a).

The session bus is sd-bus (libsystemd, or elogind's copy), confined to `src/bus.cpp` behind the
value-typed `bus::Session` as Notcurses is to `screen.cpp`, and built with the `notify` feature
(`-Dnotify=auto`). Only non-variadic calls are used: messages are built a field at a time. The
signal callbacks write into a heap `Inbox` the session owns, so a moved session never leaves
them a dangling pointer; they keep only the actions and closings of notifications this session
posted, which is all a server's broadcast signals are filtered by. The daemon waits on the bus
beside its inotify watch, as one more descriptor to `Watcher::wait`. `test_bus.py` drives the
layer through a small probe against a fake server (dbus-python) on a private bus with no
service directories, so no desktop's notification daemon is ever started (17e6b).

`egraph notify` is a user daemon, started by an XDG autostart entry (installed with the notify
feature) rather than a systemd user unit, so it runs on any desktop session, OpenRC's included.
Its loop, `keep_notified`, is a template over its world, as `keep_fresh` is, and tested with a
fake one: on each wake it reads the notices, what is set aside and what was notified, posts or
replaces the summary, and closes it once nothing is shown; it sleeps until a change, an action,
or the next put-off coming due. It watches the directories holding the notices files, the user's
state and portage's news (each, or its nearest existing parent), rebuilding the watch before
each read so nothing changed while reading goes unseen. An action applies to what the summary
carried, not to what has come since; a click on the summary opens. A well-known bus name keeps
it to one a session. The terminals Open starts are reaped as they end and left running when it
stops, and its summary is closed then, since its buttons would do nothing after (17e6c).

A configuration edit's effect is the plan before and after it, both already in the status file.
The status keeps the stores' inputs under the config root's `etc/portage` and a digest (FNV-1a,
stable across versions) of all their others, so the next plan can tell a configuration edit from
a merge or a sync: only when the configuration's inputs differ and the digest does not is the
change kept, as the files edited, the counts before and the plan's lines gained and lost (the
holder and nodeps lines, which only explain others, left out). The `plan` notice is made from
the status as it is read rather than written to `notices.json`, so the next plan, whatever made
it, replaces or clears it (17f1).

`write_status` takes the status it replaces, so watch and `status --update` both keep the
change. The interface, `status` and `notify` read the notice with the rest beside the status
file; `notices`, which finds the rest live, takes it from the status file all the same, as one
more section of its lines (17f2).

Preserved libraries come from portage's registry and linkage map (private: `notices.py` alone
touches them), with the atoms of `@preserved-rebuild` loaded through the set configuration, so
the set is emerge's own. `parse_request` takes sets the store does not hold from its caller
(`Sets`), so `plan` and `install` name `@preserved-rebuild` as emerge does, its atoms weighed
as set atoms; emerge gets the set name, both to verify and to run. After an action on a
terminal the rebuild is planned and offered once (`Invocation::rebuild_offered`), since a rebuild
that leaves libraries preserved would otherwise offer itself again.

The elog messages of a run are read from what `save_summary` (on in make.globals) appended to
its log while emerge ran: the size is taken before, the rest parsed after (`parse_elog_summary`;
a log rotated meanwhile is read whole). emerge's `echo` module would print the same messages
just above, so the run gets `PORTAGE_ELOG_SYSTEM` without it, but only when the summary holds
every class echo shows; `egraph-build --emerge-options` decides, as it knows the module classes.
Without `save_summary`, emerge's own output is left alone.

`sync` runs `emaint sync --auto`, which is what `emerge --sync` runs (package moves and the
news update included), with the roots in the environment as for `dispatch-conf`. It needs no
confirmation and no privilege check of egraph's: emaint judges whether it can write each
repository. The stores reload after it, failed or not, and the updates and notices follow as
`updates` and `notices` show them, so "what the sync brought" is the plan against the synced
repositories rather than a difference from the plan before, which would need fresh stores
before the sync too. A sync replaces the main repository's metadata cache entries along with
its ebuilds, which is what the evaluated store's freshness check watches there.

`--resume-list` writes a plan as mtimedb's `resume` entry (`resume_entry`): the merges as
`["ebuild", EROOT, cpv, "merge"]` in egraph's order, the request's options as emerge's option
parser leaves them (`--changed-use` as `--reinstall=changed-use`), and the targets as favorites
unless oneshot. It is the first piece of egraph-exec (16k): a list emerge can take over with
`--resume` after a failure, and the one the emerge view reads. emerge's resume selects exactly
the listed versions, never adds a merge, and drops one whose dependencies the list leaves
unsatisfied, so its resume is a completeness check independent of `--verify`'s; but it orders
the merges again and weighs the blockers again, which a list cannot carry. A cpv in two
repositories resumes from the one emerge prefers, as the list has no place for a repository
outside the favorites, and `=cpv` picks among equal versions spelled otherwise as emerge's
direct plan does.

Each merge's waits (`Merge::waits`) carry their kinds, as egraph-exec needs them: build
(DEPEND, BDEPEND: merged before it builds), install (IDEPEND: before it merges), run (RDEPEND),
post (PDEPEND: merged before it too, as emerge orders it, but the first wait a cycle drops),
libc (emerge's implicit build-time wait on a new libc for every later merge) and through (a merge an installed package it depends on leads to,
through others that stay). emerge's scheduler holds a build until every earlier merge its graph
reaches is merged, through installed packages too, so the waits are what emerge-equivalent
scheduling needs; `test_waits.py` holds them to the scheduler graph emerge builds from egraph's
own resume list. The order honours the waits by a dependency of the merge's own where a cycle
allows, then the waits through installed packages; the displays list only the earlier ones by a
dependency of its own. A cycle breaks only inside itself (a strongly connected component of the
waits that waits for nothing else left), at the merge whose waits emerge's
`DepPrioritySatisfiedRange` drops soonest, satisfied meaning an installed package matches the
atom. A build-time wait nothing installed satisfies (`~dev-qt/qtbase-${PV}` while the old
qtbase is installed) is hard: no cycle drops it, and the scheduler never passes over it as
queued after the build, as it does emerge's other later merges.

`egraph-build --worker` builds and merges, or uninstalls, what egraph-exec asks of it, one
package at a time: JSON requests on stdin, JSON events (each phase, then merged or uninstalled,
failed with the phase and its build log, or an error for a request it cannot try) on stdout,
which it keeps to itself by pointing fd 1 at stderr. A merge does what emerge's `EbuildBuild`
does for one package from source, through portage's public `doebuild` (a clean, the fetch as a
phase of its own, as emerge fetches before it builds, then setup to install, pkg_pretend coming
with setup) and `merge` (with env-update's library
mtimes from mtimedb), the configuration set up as emerge's Package sets it (the cpv's own
repository, its database on the cpv for the repositories' revisions, `EMERGE_FROM` and
`MERGE_TYPE`), and the ebuilds' `has_version` answered from its own trees as emerge answers
them. The request names its blockers, which the merge hands dblink as emerge's scheduler does:
the files it installs over theirs are no collision, and leave their CONTENTS, so their
uninstall after it keeps them. It may name a world atom, recorded once merged as emerge records
its argument's. A build and its merge may come as two requests, for builds to run beside each
other while merges wait their turn: the build directory stays locked from the build to its
merge, as emerge's `EbuildBuildDir` locks it (the category directory locked around taking the
build directory's lock, and removed once empty), through portage's public `portage.locks`, and
doebuild takes no lock of its own meanwhile (`PORTAGE_BUILDDIR_LOCKED`); an uninstall holds the
same lock, as emerge's `PackageUninstall` does. An uninstall is emerge's `PackageUninstall`: the installed package's own
configuration, then portage's `unmerge`, with the world file cleaned of what then matches
nothing when asked. Which blockers and which world atom are egraph-exec's to work out, as
emerge works them out before it starts. A worker is long-lived: it loads portage's
configuration once, and a merge clears its database's caches, so a request sees what the one
before did. `test_worker.py` holds its image, vdb entries and world file to emerge's on the
same playground state: `emerge -1` for merges, the uninstall emerge runs for a blocker, and
`emerge -C`. What emerge does around a run rather than in it is egraph-exec's: the news,
`emerge.log`.

A plan becomes the worker's requests in `exec.cpp` (`updates` and `plan --requests` write them):
its merges in the plan's order, each uninstall straight after the last merge it waits for. A
merge's blockers are those emerge's scheduler finds as it merges (`BlockerDB.findInstalledBlockers`
over the depgraph's view of the installed packages): run-time blockers either way between it and
an installed package, but for its own slot and cpv, where a package an earlier step uninstalled
or replaced (by cpv or slot) is gone and nothing the run merged counts yet, as the scheduler's
view is never told of merges. Its world atom is `create_world_atom`'s, worked out from the store
before the run as emerge works it out: only an atom argument records one (a set argument is no
atom, so `emerge @world` records nothing), its slot atom when the cp is slotted and the argument
names one slot, none when the world file's best atom for the package is that already or when an
unslotted package is in @system outside virtual/. Under `--oneshot`, as for `updates`, nothing
is recorded or cleaned. `test_requests.py` replays egraph's requests on the depgraph emerge's
resume of the same plan builds, through emerge's own `BlockerDB` and `create_world_atom`, for
every update mode and plan request on every scenario.

`egraph exec` (also run as `egraph-exec`, a link to `egraph`: run as `egraph-<command>`, egraph
runs that command, the global options among its own) carries a plan out without emerge. It is
`install`'s action up to the confirmation (the plan shown, refused as emerge would refuse it,
verified against `emerge --pretend`); then workers, each talked to over a socket and a pipe
(`os::Talk`, so that a worker gone away fails a write rather than raising SIGPIPE) and polled
together (`os::wait_for`, `WorkerPool`), build and merge the plan's steps as the schedule below
lets them. The elog summary, the
selection changes and the store refresh are those of an action through emerge. The worker drops
its own import directory from the `PYTHONPATH` the ebuilds inherit, as the user's emerge would
not have it (portage's `save-ebuild-env.sh` keeps a `PYTHONPATH` that does not start with its
own library). `test_exec_run.py` holds `exec` to `install`, with the real emerge, from the same
playground state.

Parallel runs follow emerge's scheduler under FEATURES=merge-wait, portage's default
(`schedule.cpp`): a build may start once it reaches, through what each merge waits for
(`Merge::waits`, deeply, through merges already done and installed packages that stay), no merge
yet to finish but those queued after it, as `_dependent_on_scheduled_merges` decides; builds run
up to the jobs (`exec -j`, else EMERGE_DEFAULT_OPTS' `--jobs`); a built package waits to merge
until no build runs, and merges go one at a time in the order their builds finished, no build
starting until they are merged, an uninstall ahead of them once its merges are done.
`run_schedule` carries it out over the pool: a build goes to an idle worker (one is started
when none is idle) once it has a token, and stays there, its build directory locked, until its
merge is sent to the same worker; uninstalls go to any idle worker. A merge's request is
written as it starts, its blockers as emerge's scheduler finds them at that moment
(`InstalledBlockers`, after the steps done so far), since merges follow the order builds
finish rather than the plan's. After a failure nothing new starts, what runs finishes and what
built still merges. Then, with `--keep-going` (else EMERGE_DEFAULT_OPTS'), `keep_going.cpp`
works out what emerge's resume depgraph would drop: the merges left and what is installed now
(where no merge left replaces it) satisfy each merge's dependencies and the run-time ones of
each installed package a merge reaches; whatever has one unsatisfied goes with what reaches it,
unless something installed matches the atom, until nothing more goes; the run then goes on
without them, or stops where emerge refuses to resume. With more than one job the workers run `--background`, what the builds
print going only to their logs, as in emerge's background mode, and a build starts beside
others only with the free space in PORTAGE_TMPDIR emerge's `_can_add_job` wants. Under FEATURES=jobserver-token
each build takes a byte from MAKEFLAGS' jobserver pipe (steve's `/dev/steve`, or make's) and
writes it back when the build ends; the jobserver never decides how many jobs run, only when
each may start. Without FEATURES=merge-wait a built package merges while builds run; the
merge-wait scope's packages (`merge_wait_steps`, the fork's `--merge-wait-scope`) still wait
for no build and merge alone, and one merged before what it needs at run time holds new builds
beside running ones until that has merged, as emerge's `_system_merge_started` does.
When the plan merges `sys-apps/portage` into the running root of a system install (as
`egraph-build --emerge-options` says), `egraph-build --copy-portage` copies the running
portage's bin directory and packages under `PORTAGE_TMPDIR/portage` before the run, and the
workers start with `--portage-copy`, importing portage and running the ebuilds from there, so
that none started after the merge runs half of each version; the copy goes at the end. emerge's
`_prepare_self_update` does the same for its own process, but removes its copy when the process
that made it exits, which is why the builder makes one of its own.
In a snapshot (`exec --snapshot`, `src/snapshot.cpp`), the same run happens in a btrfs snapshot
of EROOT: each worker starts as `egraph enter` (handled before the session, while the process
is single-threaded), which in `os::enter` unshares a mount namespace (first a user namespace
mapping the user to themselves, when not root), binds what the run shares with the real system
(the kernel's filesystems, `/run`, PORTAGE_TMPDIR, DISTDIR, CCACHE_DIR, the logs, the packages
directory; the repositories read-only) into the snapshot, then chroots into it for `/` or binds
it over a prefix; the worker never knows. Each build also runs portage's package phase into
`var/lib/egraph/packages`, and once every step is done a worker in the real root merges those
binary packages in plan order, as `emerge -K` does (`run_in_turn`), with the uninstalls among
them; the snapshot goes either way, and the packages stay after a failure for `--resume`, whose
builds take one built with the same USE flags.
`--trace` writes each step's start and end, which `test_exec_run.py` holds to
these rules. The run publishes itself in the schema of emerge's `ObservabilityMonitor`, to its
own `${EPREFIX}/run/egraph/exec-<pid>.json` (egraph writes none of emerge's files), so that the
emerge view shows it as it shows an emerge, named as egraph's and never taking emerge's merge
list from mtimedb: `Observer` reads each step's stage
from the schedule (a task from its build's start, or an uninstall's from being let through,
until it has merged; a merge once built), the phases and the worker's pid from the pool, and
`StatusFile` writes it on each event at most once a second, and every 2 s while no worker says
anything, removing it at the end. Resources (FEATURES=cgroup) and the socket emerge also
streams snapshots on are left out.

## Logging

Runs that change the system log what they do (`src/log.hpp`): to the systemd journal when
systemd runs and egraph was built with libsystemd (the optional `journal` feature), with
`SYSLOG_IDENTIFIER=egraph` and structured fields (`EGRAPH_RUN`, `EGRAPH_EVENT`, and each event's
own under `EGRAPH_`); otherwise to `${EPREFIX}/var/log/egraph.log`, one JSON object a line,
appended under the POSIX lock portage takes on its own logs so that runs beside each other never
interleave. `--log` picks the journal, the file, both or neither. egraph never writes emerge's
log: its runs are its own, and the build history (roadmap 20) is built on them. `exec` logs
through `RunEvents` (`src/run_log.hpp`), which turns what the schedule traces and the workers
report into events under one run id: `run` (targets, options, jobs), `phase`, `built` (its
seconds), `merged` (the merge's seconds, the build's, and how long merge-wait held it),
`uninstalled`, `failed` (phase, status, build log; an error), `skipped` (why; a warning) and
`end` (the counts, the wall time, and what stopped it). `egraph log` reads them back
(`src/log_read.hpp`) from where `--log` writes: the journal through `journalctl -o json
--identifier=egraph`, whose fields are all text, or the file, typed.

`exec` also keeps its own record of the last run on a root, `${EROOT}/var/lib/egraph/exec.json`
(`src/run_state.hpp`), never emerge's mtimedb: its arguments, the cpvs it has merged (rewritten,
synced and renamed into place as each merges, so a run cut short leaves it), and how it ended.
Planning takes seconds, so `exec --resume` keeps no merge list: it parses the recorded arguments
again, plans and verifies the request afresh, and leaves out the steps whose merges the record
names and that are installed still. Only a target merged again by a plain (not `-u`) request
needs that; an update has nothing left to do for what merged, and a dependency that merged
satisfies its atom. The schedule takes a merge with no step for done, so what waited for it runs.

## Build history

`exec` records each build as it ends in `${EROOT}/var/lib/egraph/builds.jsonl`
(`src/builds.hpp`), never in emerge's files: one JSON object a line, keys sorted, with a
`version` (1) that a reader skips lines of another version by. `BuildRecorder` turns the
schedule's trace and the workers' events into the records, as `RunEvents` turns them into log
events: a merge step's record once it merged (with the merge's seconds and merge-wait's hold) or
failed (the phase, its status and log, or the worker's error); an uninstall or a skip records
nothing. Each record has the cpv, repository and slot, the flags the candidate is built with,
the env files `package.env` applies to it (the USE ledger's stacker), the build environment's
compiler variables and `PORTAGE_TMPDIR` (the worker reports them from the build's configuration before its first
phase, an `environment` event), the toolchain cps' versions installed when the build started
(the installed store's, changed by the run's own merges of them), each build phase's seconds,
the run's jobs and the most builds that ran beside it, and why the plan merged it (`reason`): new
in its slot, an upgrade or downgrade of the version it replaced, or the same version again for
changed USE (with the flags emerge would show), for the slot or sub-slot of a merge it binds to
(that merge's cpv), or otherwise a reinstall. emerge's builds carry no reason; the views infer
one from the cp's previous build where they need it.

What a build used comes from /proc without root (`src/usage.hpp`), probed at its start, at each
phase and at its end: CPU seconds from the worker's `cutime` and `cstime`, which hold the time of
every process below it once waited for (portage waits for each phase's), so each phase's time is
whole when the next begins, and the worker's own Python is left out; bytes read from and written
to storage from its `io`, less writes cancelled before writeback; and the system's CPU busy share
and PSI totals, as shares of the build's time. Each second while a build runs, the resident
memory of the processes below its worker is summed (the worker's own left out) for its peak, and
the load is sampled for its mean. A sum of RSS counts shared pages once a process, and a peak
between samples is missed; the build's cgroup measures both exactly where egraph can make one.

As root on cgroup v2 (`src/cgroup.hpp`), `exec` makes `/sys/fs/cgroup/egraph/exec-<pid>` with the
cpu, io and memory controllers for its children, reaping those of runs no longer alive, and hands
it to the workers (`--cgroup`), which turn portage's own FEATURES=cgroup on with
`PORTAGE_CGROUP_ROOT` there, as emerge's Scheduler points it at its `emerge-<pid>`. Each phase
spawn then joins the leaf named for its cpv before it execs, so a reused worker races nothing and
its own Python stays out. The leaf is removed (its leftovers killed, as emerge does) at the
build's start, its end and its merge's end, so it counts from nothing: `cpu.stat`'s usage per
phase and in all, `memory.peak`, `io.stat` and the leaf's own PSI totals replace the /proc
measures where the kernel keeps them, and the record's `measured` says which. Without
`--cgroup` the worker turns FEATURES=cgroup off, since nothing would read or remove the leaves.

Sizes come from the worker once the install phase ends, before it reports the build done (a
`sizes` event): its build directory and image as the space their files take up (blocks, each
inode once; what a tmpfs `PORTAGE_TMPDIR` must hold), and its distfiles' sizes. The installed
size is the merged vdb entry's `SIZE`. The fetch is timed as its own phase. Where steve is the
jobserver (`/dev/steve`), stevie's jobs and free tokens are sampled with the memory, for how
starved of tokens the build was.

emerge's builds come from egraphd, which watches `${EPREFIX}/run/portage` aside (its changes wake
the wait without counting as a change to refresh for; `keep_fresh` runs a tick before each
wait, which asks for another in 2 s while an emerge publishes or a build is followed, or while
the directory exists but went unwatched for being made after the last refresh). `EmergeWatch`
(`src/emerge_builds.hpp`) follows each build task of each live snapshot, by emerge pid and cpv:
its phases as the snapshots show them change (at most a write a second, so a short phase can
be missed; a first phase seen within 2.5 s of the start starts with it, a later one when seen),
its end as emerge freezes `build_elapsed`, merge-wait and the merge, and its frozen cgroup
counters. Once a build is gone from the snapshots, its vdb entry settles it: merged when its
`BUILD_TIME` is since the build started (repository, slot, flags, compiler variables and SIZE
from there), else failed while emerge runs on, else interrupted and left out. The records are
`origin` "emerge", run `emerge-<pid>`; only builds into egraphd's own root are kept.

Earlier builds come from emerge.log, read only, through `egraph builds --import`
(`src/emerge_log.hpp`): a build is keyed by its "(n of m) cpv" in its lines, started by
`>>> emerge`, built until `=== (n of m) Merging`, merged until `::: completed emerge`, and kept
only when a `Compiling/` line said it built (not `Merging Binary`) into the EROOT emerge names;
its jobs are its session's `*** emerge` options', which emerge writes after folding in
`EMERGE_DEFAULT_OPTS`. Concurrent emerges interleave in the log; the count and cpv keep their
builds apart, and a build takes the latest session's jobs. The records are merged into the file
by start, skipping any within 60 s of one the file holds for the cpv, and pruned as an append
is. `BuildKnowledge` drops a cp's imported records when it has one of its own, and
`recorded_jobs` prefers the latest own record's jobs: an imported build's time includes its
fetch and clean, in whole seconds, with no CPU time to tell a starved build from a slow one.

Each append rewrites the file under its directory's lock (`os::rewrite_locked`, as the store
history's log is appended) and keeps the last `build_keep` records of each cp (`egraph.conf`,
20 by default; 0 records nothing), so the file stays a few MB at most and is read whole; lines it
cannot read are kept as they are. `egraph builds` lists the records, as lines, JSON or CSV.

Its views (`src/build_views.hpp`) are plain values over the records, each with the tab-separated
lines scripts read; the human layouts draw those lines (a table whose empty columns drop out,
sparklines placed between a series' least and most, bars against the largest). `--slowest` ranks
the cps by the median of their merged builds' seconds without fetching, as the estimates count
them; `--by week|month` sums building and merging per local week (from Monday) or month, the
empty periods between kept so the bars read as a timeline. The pruning to `build_keep` per cp
makes older periods undercount packages rebuilt often; the views say so rather than keep more.
`--rebuilds` counts each cp's builds by reason, inferring one for a record without it from the
build of its cp and slot before (vercmp for an upgrade or downgrade, the flags for USE, else a
reinstall; a sub-slot rebuild cannot be told from a reinstall after the fact), with the flags
that flipped between consecutive builds of a slot and the cps its sub-slot rebuilds were for.
`--failing` counts failures by phase and the ones a later build of the same version merged past,
which is what "fails now and then" means here. `--slower` weighs a cp's latest merged build
against the median of the 5 before it, in CPU seconds where all six measured them (contention
moves wall time, not CPU time), else in seconds building of builds that ran alone; a quarter more
and 30 s more counts, and `build_changes` lists what differs from the build just before: version,
toolchain versions, compiler variables, env files and flags, which is where a toolchain, CFLAGS
or LTO change shows.

The views share one model with the terminal interface: the human layouts build `StyledLine`s
(pieces of text each in a tone, with the cp the line is about), which `put_styled` prints and the
living app's build history view (`B`, `Built` in `src/tui.hpp`) draws as spans. That view reads
the history through a `Services` reader when it opens or on `r`, lays its page out again only
when the page, the package or the records change, and opens a line's cp: its builds alone first,
then its installed package's page.

Estimates (`src/estimate.hpp`) come from the history, and from the repository index's distfile
sizes where it is there (loaded or on disk; an estimate never builds it). A package's next build
is foretold by 5 of its merged builds (the version's, else the cp's), those whose USE differs
from the build's by the fewest flags first, then the latest: each one's seconds without its fetch,
except that one starved beside other builds on a saturated system (CPU busy at 90% or more, or
any emerge build beside others, of which the system's load is unknown) is timed as its CPU
seconds over the most cores the package kept busy in any of them; the median of those, the
median CPU seconds over it for its parallelism (no more than the cores), the most memory any
held and the median merge. Each build's seconds and CPU seconds scale by the bytes of the
distfiles the wanted build fetches (the index's fetch groups under its USE) against those it
fetched, the factor held between a half and two: a new version's sources rarely move more, and
a change of compression alone moves them some. A plan is then estimated by running its own `Schedule` ahead on a
clock of its own rather than summing: the builds it lets start, at the jobs given or else the
latest build's (as many as there are cores when there is no limit, as a jobserver's tokens
gate them), progress at their own pace while their parallelism together fits the cores and are
slowed alike when it does not (processor sharing; a build keeping no core busy keeps its pace),
and merges take their seconds one at a time, so merge-wait and the waits between merges give
the critical path. Its peak memory is the most the builds running at once held, of those whose
peaks are known. A package never built here is guessed (`BuildKnowledge::guess`) once the
knowledge has learned from the index each built cp's eclasses (its latest build's version's,
else its last version's) and each eclass's weight, ln(versions / versions inheriting it), so
that one every package inherits says nothing: the 5 built packages most like it by weighted
Jaccard over the eclasses (alike when neither inherits any; ties to the nearest distfile size)
give their own estimates, each one's seconds scaled by the distfiles' size ratio to a power
fitted as the slope of log seconds over log bytes across the packages' latest builds (held to
0..1, a half until 8 packages have sizes; the factor held within a tenth and ten times), joined
as a geometric mean weighted by likeness (parallelism and merge as arithmetic means, the peak
geometric). Guessed merges are counted apart from known ones; merges with nothing alike cost
nothing and are counted as unknown; uninstalls cost nothing. The same run starts from a schedule under way, its running steps
carried on from their elapsed seconds. The plan commands end with it as a line (`updates` at the latest
build's jobs, `exec` at its `-j`); egraphd's status keeps it among the plan's lines, `status`
shows it beside the counts, and a change in the estimate alone is no plan change. During a
run, `Countdown` estimates again from the live schedule whenever a step starts or ends and
counts down between, published as `egraph_remaining` in exec's status file; the interface's
emerge view shows it, and gives every running build, emerge's too, its package's expected
seconds from the history (read again when the file changes).

Advice (`src/advice.hpp`) follows the estimate as lines of its own, from the same step costs:
each package's estimate also foretells its test phase (the median of its builds' test-phase
seconds, scaled as the rest; a guess's the likeness-weighted mean), and once a plan's tests take
two minutes or more in all, their total and the three costliest are named. Once the builds
running at once would hold more than 80% of MemTotal, the plan is estimated again at one job
fewer at a time until its peak fits, which names the jobs, their time and peak (none when even
one at a time does not, the build holding the most alone named instead); only then is steve
looked for (its command line, through /proc), and where its `--min-memory-avail` is below a
fifth of the memory, that fifth is offered as its floor. A package's estimate also keeps its build directory: the
most bytes it grew to among those builds, and the `PORTAGE_TMPDIR` and env files of the latest
that said; each such tmpdir's filesystem is looked up once (`statfs`, through
`os::filesystem_space`, at `${PORTAGE_TMPDIR}/portage` or what of it exists), and a package
whose directory outgrew the tmpfs it would build on again is offered an env that builds it on
disk, unless its env files have changed since, as a new one may already move it. A build of ten
minutes or more is matched against the repository index's binaries of its cpv, PKGDIR's first:
the first that the builder found nothing to refuse (changed deps, user patches) and whose USE
matches as depgraph's `_reinstall_for_flags` decides under `--binpkg-respect-use`, the ebuild's
IUSE and the profile's masks and forces from the candidate, is named. Flags in a binary's IUSE
alone are compared without the profile's forces and masks, which the store keeps only for the
ebuild's IUSE: where one such flag is masked, egraph names no binary where emerge would take it.
`--usepkg-exclude`, `--binpkg-respect-use=n` and a binary's own visibility are not weighed.
A schedule tries builds in emerge's order unless `exec --order` prefers another
(`build_order`): the longest build first, or by the longest chain of builds and merges from each
to the plan's end, waits on later steps (which the order breaks) left out, ties in emerge's
order; the waits, merge-wait and the job limit still hold, and the estimate and the countdown
run the same schedule. A plan in emerge's order is estimated again in the other two, and the
sooner is named when it saves a tenth and five minutes. Under merge-wait a long build holds
every merge back, so an order helps only where what waits for the short builds can wait. A status keeps them
among the plan's lines, and they are no plan change either. The finish time is no line: it is
the estimate's seconds from now, which only the human layout says, in the local zone.

## Roots and exit codes

- Both tools take `--root`, `--config-root` and `--eprefix`, defaulting to `ROOT`,
  `PORTAGE_CONFIGROOT` and `PORTAGE_OVERRIDE_EPREFIX`, and `egraph` passes the ones given to
  `egraph-build`. The default store is `${ROOT}${EPREFIX}/var/cache/egraph/installed.egraph`.
  The store records its EROOT, and an incremental build for another EROOT is a full one.
- Both tools share exit codes (0 ok, 1 failure, 2 usage, 3 not implemented, 4 drift, 5
  differs, 6 refused); a test pins
  `builder/egraph_build/cli.py` to the `Exit` enum in `src/cli.hpp`.

## Freshness: validate on read

The store carries its own input list, like a make `.d` file: every path the builder read, with
its kind (file, directory, symlink, or missing), `st_mtime_ns` and size from `lstat`. That covers
the vdb directory (categories added or removed), each category directory (packages added or
removed), each package directory (in-place changes, which portage writes by rename), and the
configuration that decides how USE dependencies match: `make.globals`, `make.conf`, the
`make.profile` link and every profile directory with its entries, and what the root sets are read
from: the world and world_sets files and portage's set configuration (`sets.conf` files and the
user sets directory), and the builder's own modules. A path recorded as missing is stale once
it exists.

Timestamps are coarse, so an input modified within 1 s before the build started is never trusted
as unchanged (the racy-git rule). A refresh therefore waits, before building, until the newest of
its inputs is a second old (at most a second): the post_emerge hook runs within that second of the
merge's last writes, and its store would otherwise be stale on arrival, the next query refreshing
again.

On load `egraph` stats every input (2,575 `lstat` calls on the dev box, about 2.6 ms):

- Nothing changed: answer from the store.
- Something changed, or the store is missing or corrupt: run `egraph-build --incremental` (the
  command is `--builder` or `EGRAPH_BUILD`), then reload. `--no-refresh` answers from a stale
  store with a warning and fails without one.
- The store cannot be written (unprivileged user): see open questions.

`--incremental` re-reads only the packages that were added or whose directory changed, and in
the others re-matches only the atoms naming a cp that gained, lost or changed a package. Root sets
are read again on every build, so a world or set file edit costs no more than that. A changed
configuration input or builder module, another EROOT, or a store written by another egraph or
portage version means a full build; a portage upgrade changes the vdb, so the store goes stale.
`EGRAPH_STRICT=1` compares every incremental build against a full one and fails, leaving both
old stores, on any difference.

The evaluated store is rebuilt the same way, from the vdb changes the installed build found and
its own inputs. A cp is evaluated again (candidates, dependencies, possible dependencies, update
and masks) when it gained, lost or changed an installed package, when the metadata cache
directory of its category changed in any repository, when its category directory changed, or
outside the main repository when its package directory or an ebuild changed; the other packages
only have the atoms that name a changed cp matched again. Every build lists the repositories'
cps again (170 ms on the dev box, 21,869 of them), so a category directory of no cp in the
store only makes it stale. A repository's root and metadata cache directory only list
inputs of their own, and the main repository's cache records each ebuild's eclasses, so for
those only a change of kind counts. Every other input (configuration, profiles, the user's
visibility and USE files, a repository's masks, moves, layout, license groups and categories,
another repository's eclasses), a full installed build, or an evaluated store built against
another installed store means a full evaluated build. Decided with the user: a sync
evaluates whole categories again; with several repositories, tracking single cps would not buy
much. A cp evaluated on request (`egraph-build --evaluate`, roadmap 16b2) is evaluated with what
it reaches and kept by every later build, a full evaluated build included, until `--full` (`egraph
rebuild`) or until it is installed; automatic full builds are too frequent (any configuration
edit) to drop it at.

No merge-time hook is needed, and edits to the vdb made outside portage are caught too.

## Rebuild and check

- `egraph rebuild`: full rebuild via `egraph-build --full`.
- `egraph refresh`: what every query does first, alone: an incremental build if an input changed,
  and no output.
- After an emerge that merged or unmerged anything, portage runs `/etc/portage/bin/post_emerge`
  once (upstream since 2011, though no man page says so), as root with its roots in the
  environment. That file is the user's, so egraph installs a dispatcher for it as
  `${datadir}/egraph/post_emerge`, to link there: it runs every executable in
  `/etc/portage/post_emerge.d`, as `postsync.d` does for syncs, and egraph's own entry in that
  directory runs `egraph refresh`, so the next query does not pay for the refresh (`hooks/`;
  meson options `portage_hooks` and `portage_config`). The same entry goes in
  `/etc/portage/postsync.d`, which portage runs after syncing every repository, so a sync
  refreshes the evaluated store before the next query without any setup.
- `egraph check`: build a fresh store into a scratch file and diff its packages against the
  stored ones, without refreshing the store first. Prints `+cpv` (missing from the store),
  `-cpv` (no longer installed) or `~cpv` (different) per package and exits 4 on drift. This is
  the recovery tool and the standing proof that incremental refresh is exact.
- `EGRAPH_STRICT=1`: every incremental refresh also runs a full build and fails on any
  difference. Used by tests and while shaking out new layers.

## Store location

One file, no directory trees: `${EROOT}/var/cache/egraph/installed.egraph` by default, overridable
with `--store` or `EGRAPH_STORE`. Written as a temp file plus rename, so readers never see a
partial store.

Users who cannot write the system store still get current answers: a current system store is
read as is, and otherwise egraph keeps the user's own store,
`${XDG_CACHE_HOME:-~/.cache}/egraph/installed.egraph` (`installed-mnt-gentoo.egraph` for
`--root /mnt/gentoo`), which `rebuild` also writes. The vdb is world-readable, so the builder
needs no privileges.

egraph runs the `egraph-build` next to itself if there is one, else the one in `PATH`
(`--builder` and `EGRAPH_BUILD` override both). `meson install` puts both in `bindir` and the
package in site-packages, so the installed builder imports the installed portage. The build
directory gets a wrapper running the builder from the source tree under the `portage_lib` option
(the fork by default; empty for the installed portage), so `build/egraph` works in place.

## Consumers

Each consumer runs in shadow mode against the tool it replaces before anyone relies on it.

- CLI queries: `deps`, `rdeps`, `why`, `soname`, `broken`, `orphans`, `export`, `stats`.
- The portage fork's neighborhood completion (`depgraph._installed_graph()`), by querying `egraph`,
  which removes the 0.37 s index build from every emerge run. `egraph affected` takes one JSON
  request per root (the kinds and seeds of the reachable set, the cps being merged, the cpvs
  they replace, their blockers) and answers the reachable set, what the blockers match, and the
  affected packages, matching atoms by version and slot as the fork's `InstalledGraph` does
  (`src/affected.hpp`). The Python store reader decodes the
  live store in about 0.3 s and exists for tests only.
- The graph viewer (`~/.local/bin/portage-graph-view`) reading the store instead of building its own.
- The update fast path, once the candidate layer exists: `-uDN @world` becomes a set difference,
  and an empty difference means nothing to resolve.

## Open questions

