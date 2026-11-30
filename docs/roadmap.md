# Roadmap

Each step lands as stubs, then tests, then the implementation, and leaves everything working.
Update the status column as steps land.

| # | Step | Status |
|---|---|---|
| 0 | Scaffold | done |
| 1 | Measure and choose the store encoding | done |
| 2 | Installed layer in the builder | done |
| 3 | Store writer and reader | done |
| 4 | Freshness | done |
| 5 | `rebuild` and `check` | done |
| 6 | Queries | done |
| 7 | Roots and orphans | done |
| 8 | Consumers | done |
| 9 | Evaluated and candidate layers | done |
| 10 | Output and UX | done |
| 11 | Build monitor | done |
| 12 | Updates of `@world` | done |
| 13 | A living app | done |
| 14 | Plans | done |
| 15 | A system package | done |
| 16 | Daily use in place of emerge | done |
| 17 | `egraphd`, the service | done |
| 18 | Explaining and checking the configuration | done |
| 19 | What-if | done |
| 20 | Build knowledge | done |
| 21 | Upstream work | dropped |
| 22 | Portage's tools in egraph's space | mapped out |

## 0. Scaffold

- The meson project builds an `egraph` binary whose CLI11 subcommands are stubs that exit
  "not implemented".
- A Catch2 harness, and the `builder/egraph_build` package with a pytest harness. `meson test`
  runs both.
- Hardening flags, `-Werror=unsafe-buffer-usage` under clang, and a sanitizer build that passes.
- `.clang-tidy` is clean on the stubs.

## 1. Measure and choose the store encoding

- On the real vdb, split the builder's time into vdb reads, `use_reduce`/atoms, and indexing.
- Prototype encodings A and B from `store-format.md` at real size; time C++ loads with
  `perf stat`.
- Record both in `findings.md`, then settle `store-format.md`.

## 2. Installed layer in the builder

- Port `_InstalledGraph.py` semantics.
- Add exact USE-dep matching, choice nodes, unsatisfied edges and per-kind edges (`design.md`).
- Add a canonical JSON export for tests.
- Tests use `ResolverPlayground` vdbs, including `||`, USE deps with defaults, blockers, sonames
  and slot/sub-slot.
- Done when the strict-xfail comparisons against `egraph_build.oracle` in
  `builder/tests/test_compare.py` and `test_system.py` pass and their markers are removed.

## 3. Store writer and reader

- A Python writer and a C++ reader. A golden test checks that the C++ JSON export equals the
  builder's JSON for the same playground.
- Fuzz the reader with truncated and corrupted stores: it must reject them, never crash (run
  under ASan).

## 4. Freshness

- An input list in the store, and stat-on-load in C++.
- `egraph-build --incremental`, spawned from `src/os.cpp`, and `--no-refresh`.
- Tests: in-place vdb change, package added, package removed, profile edit. `EGRAPH_STRICT`
  checks every refresh against a full build. World edits are tested with roots in step 7, when
  the world file becomes an input.

## 5. `rebuild` and `check`

- `rebuild` forces a full build. `check` diffs the store against a fresh build and exits
  nonzero on drift.

## 6. Queries

- 6a: `deps`, `rdeps`, `soname`, `broken`, `export` (dot, json, neighborhoods) and `stats`, taking
  cpvs and cps. Each is tested through the binary against `egraph_build.oracle` on every
  scenario, and sampled on the live vdb.
- 6b: query arguments are full portage atoms: a C++ atom parser and matcher, run in shadow
  against `vardb.match` until they agree (`design.md`). Needs the profile's implicit IUSE in the
  store. `egraph match` lists what each atom matches.
- `why` needs roots and lands with step 7.

## 7. Roots and orphans

- 7a (done): the builder records @selected, @system and @profile through portage's set
  configuration, with the world, world_sets and set configuration files as inputs.
- 7b (done): `orphans` replays depclean's graph completion; it agrees with depclean on every
  scenario and on the live system, with and without `--with-bdeps`.
- 7c (done): `why`, a shortest chain from a root through what depclean follows, checked link by
  link against depclean's recorded parents and their shortest distance.

## 8. Consumers

- The portage fork's `depgraph._installed_graph()` reads the store. 8a (done): `egraph
  affected`, one call answering what `_complete_neighborhood` asks of the fork's
  `InstalledGraph`, held to the fork's own answers on every scenario and the live system. 8b
  (done): the fork asks it (`PORTAGE_DEPGRAPH_EGRAPH`), in shadow or strict mode against its
  own index, or instead of it.
- The graph viewer reads the store (done): one `egraph export --format json` in place of the
  fork's index, its edges USE-exact where the index's ignored USE dependencies. After a merge,
  portage's post_emerge hook refreshes the store (`egraph refresh`, installed under
  `/etc/portage`), so no resolution pays for it.

## 9. Evaluated and candidate layers

The repository side, as far as queries about installed packages need it. Measured on the dev box
(8 repos, 21,861 cps, 38,303 ebuilds, warm cache): every installed package is still in its repo,
and 1,648 of the 2,326 have dependencies there that differ from their vdb's, mostly RDEPEND.
Reading those ebuilds' metadata costs 2.2 s, the visible versions of all installed cps 1.9 s
(4,881 cpvs; `bestmatch-visible` 1.1 s), and effective USE 0.5 ms per package.

Decided with the user: options default to portage's own defaults unless there is a compelling
reason (so `--dynamic-deps` defaults to y, as emerge's does); every repository in repos.conf is
covered; `updates` starts with the installed packages, and the aim is for egraph to become a
complete suite, resolution included, eventually.

The builder evaluates everything through portage, as for the installed layer; C++ never
reimplements visibility or USE. The layer is its own store file (`evaluated.egraph`, specified
in `store-format.md`) with its own inputs, so that a sync does not touch the installed store and
a merge refreshes only what it changed.

- 9a (done): oracle first. `oracle.py` answers each new question the slow way: an installed package's
  dynamic dependencies (FakeVartree's rule: the ebuild's dependencies when the same version is
  in its repository and both EAPIs are supported, the built `:=` atoms kept; otherwise the vdb's
  with the repository's package moves applied), its effective USE, whether a cpv is visible and
  why not (keywords, masks, license), and the best visible version per slot. Comparison
  scaffolding with strict xfails, and scenarios with changed ebuilds, masks, keywords and moves.
- 9b (done): store format and builder pass. `installed.evaluated.egraph` beside the installed
  store, written by the same builder run: per installed cpv, its dynamic dependency trees in
  the installed layer's node format, matched against the installed packages, and how they were
  derived (ebuild, vdb, vdb with moves); per installed cp, its visible versions in every
  repository with slot, effective USE and IUSE, and the reason for each masked one that is
  installed. It uses the installed store's package ids and records that store's build start,
  so a rebuild of either makes it stale. Inputs: the configuration and profile files the
  installed layer tracks, the user's visibility and USE configuration, and per repository its
  masks, moves, license groups and the metadata cache directories of installed categories;
  outside the main repository also the installed cps' package directories and ebuilds.
  `egraph export --evaluated` prints it as the builder's `--evaluated-json` does.
- 9c (done): dynamic deps in queries. `--dynamic-deps y|n` (default y) on the queries that
  follow dependencies (deps, rdeps, why, orphans, broken, affected), held to the oracle, to
  depclean and to the fork's index with and without dynamic deps, on every scenario and the live
  system. The trees of the evaluated store replace the installed ones when the store is opened,
  so every query runs unchanged. depclean's `_minimize_children` is now emulated: the ebuild's
  `:=` atom beside the built one it appends selects the same package. The fork passes its own
  setting, so its `on` mode uses egraph under emerge's default too.
- 9d (done): `deps`/`rdeps --possible`: what the ebuilds' dependencies would add with USE flags
  toggled, each with the fewest toggles that add it (`use=a -minimal`), stored per installed
  package in the evaluated store. Only flags in the ebuild's IUSE that the profile neither
  masks (to turn on) nor forces (to turn off) count. Held to an oracle that tries every set of
  toggles on the scenarios and every single toggle on a live sample.
- 9e (done): `egraph updates [-N|-U]`: what `emerge -pu @installed` would replace (a newer
  visible version in the slot, or another one when the installed version has no visible
  ebuild), and with `--newuse` or `--changed-use` what it would rebuild for USE, with the flags.
  Held exactly to emerge on every scenario in all three modes; on the live system it lists
  everything emerge does, plus what dependents' bounds hold back (recorded in findings). The
  evaluated store's visibility and mask bits let `orphans` and `why` pass over masked installed
  packages as depclean does, in both `--dynamic-deps` modes.
- 9f (done): freshness and hooks. The evaluated store is rebuilt incrementally: a cp is
  evaluated again when its installed packages changed, when its category's metadata cache
  changed in any repository, or outside the main repository when its own directory or ebuilds
  did; the rest only have atoms naming a changed cp matched again, and anything global means a
  full build. `EGRAPH_STRICT` holds it to a full build. The `egraph refresh` hook is installed
  in `postsync.d` beside `post_emerge.d`; the post_emerge entry already refreshed both stores.
- 9g (done): the TUI reads both stores, with dynamic deps and masks as the queries do; it
  marks pending updates in the list, filters on them with `u`, and shows each on its package
  page, with the possible dependencies both ways marked with their toggles.

## 10. Output and UX

Taken ahead of 8 and 9 at the user's direction: output need not look like portage's.

- 10a (done): a human layout of every query on a terminal, tab-separated lines otherwise, with
  colour, kind shorthand and Nerd Font glyphs.
- 10b: a TUI to browse the dependency tree, `why`, `orphans`, `broken` and `check`. Step 1
  (done): `egraph tui` on Notcurses, an optional meson feature, showing the store and quitting.
  Step 2 (done): the package list with incremental search (`/`), and package pages listing what
  a package depends on and what needs it, with the kind matrix; Enter follows a link, Esc goes
  back. Step 3 (done): both lists unfold in place as trees, stopping at cycles. Step 4 (done):
  pages open with `why`'s chain, and the list marks roots and orphans and can show only
  orphans, with or without build-time deps. Step 5 (done): broken packages, marked and
  filtered in the list, and their unsatisfied dependencies on their pages. Step 6 (done):
  `check` from the list, the drift linked to package pages. Step 7 (done): `u` in the check
  view rebuilds the store as root, or previews the fresh build for anyone else. Step 8 (done):
  errors and notices in dialogs.
- `rdeps --possible` (dependencies behind disabled USE flags): done in 9d.
- 10c (done): glyphs default to ASCII outside a UTF-8 locale.
- 10d (done): the TUI's rebuild saves the check's fresh build instead of running a second one.
- 10e (done): a named option value outside its choices fails naming them, and the numbers
  behind the names are no longer accepted.

## 11. Build monitor

Watching an emerge that runs elsewhere, at the user's direction; egraph never starts or drives
one. Not scheduled ahead of 8 and 9.

- Source: portage's `FEATURES="observability"`, which publishes each running emerge as
  `/run/portage/emerge-<pid>.json` (schema 1, world-readable; the socket beside it is root's
  only), as `portageq jobs` reads it. A file whose pid is not its name's, or not alive, is
  stale. The remaining merge list is mtimedb's `resume.mergelist`. Both are JSON, which the C++
  side cannot read yet: nlohmann_json (header-only, value-typed, parses without exceptions) is
  the candidate.
- 11a (done): a build view in the TUI. Each running emerge with its progress (done of total, as a bar
  and a percentage), and its tasks as a hierarchy with glyphs: kind (build, binary, merge,
  waiting to merge), phase, a spinner while running, elapsed time, and the cgroup's CPU
  parallelism and peak memory when `FEATURES=cgroup` reports them. The screen needs a read with
  a timeout so the view refreshes about once a second.
- 11b (done): pressure. CPU, available memory and load from `/proc`, and PSI from `/proc/pressure`
  when the kernel has it on (`psi=1`; the dev box builds it disabled by default), as sparklines
  with steve's thresholds (load average, minimum available memory) marked.
- 11c (done): steve. Tokens in use of the total and its settings, through `stevie`'s getters; changed
  live through its setters when `/dev/steve` is writable (root, or the `jobserver` group), and
  read-only otherwise. Which process holds which tokens steve only prints to its log on
  SIGUSR1; showing that needs an interface upstream.
- 11d (done): the pending packages as a hierarchy under what they wait for, with the same
  glyphs and spinners, dropping out as they merge. Dependencies of versions not yet installed
  come from a builder pass over just the merge list (`egraph-build --pending`), not the
  evaluated layer.

## 12. Updates of `@world`

`egraph updates` answering what `emerge -uDN @world` would, as far as that needs no resolver.
emerge is the check, not the specification: where egraph's answer is better (naming what holds
an update back, rather than skipping it), it stays, recorded in `upstream-notes.md`.

- 12a (done): atoms match candidate ebuilds, with the USE each would be built with now, as depgraph
  matches an ebuild against a dependency (`egraph match --candidates`), in shadow against
  depgraph's own matching on every scenario. Atoms record slot operators.
- 12b (done): bounds. A target that an installed dependent's atom rejects is held back, and the
  update falls back to the best visible version in the slot every such atom accepts. A slot
  operator does not hold: emerge rebuilds the dependent instead. `updates --held` lists what is
  held and by whom. Compared with `emerge -puD @installed` on every scenario; on the dev box it
  leaves 5 of the 12 differences with `-uDN @world`: 2 for 12c, 3 for a resolver.
- 12c (done): `updates --world`: only the packages `emerge -uD @world` reaches (those depclean
  keeps) are updated, and only their dependents hold. emerge's arguments are then the root
  sets' atoms rather than every installed package, which shows in two ways: a `||` keeps an
  installed alternative no root atom names rather than switch to another (`bounds`), and a kept
  slot-operator dependent moves to the best visible newer slot when nothing else pins the old
  one, as `--rebuild-if-new-slot`, updating or pulling in that slot's package (`repository`).
  Equal to `emerge -puD @world` (plain, -N, -U) on every scenario and on the dev box, where the
  23 merges of `-N` are emerge's, the two gentoo-sources rebuilds outside @world gone.
- 12d (done): remedies for a held update, as a choice rather than emerge's silent skip. Removing a
  holder is offered only when it is a leaf: nothing installed depends on it, and only world (or
  nothing) keeps it; then the update goes through, and what else it frees is listed. A holder
  something else needs is named, not offered. Keeping a holder while updating is only possible
  through `--nodeps`, which later `-uD` runs undo, so it is shown with that warning. egraph prints
  the commands (`--deselect`, `-C`, the update); it does not run emerge.
  - 12d1 (done): `updates --held` (`remedy.cpp`): each holder with its dependents and root
    atoms, a rebuild's ebuild standing for its installed package; the removal checked by
    planning again without the holders (under `--world`, in the scope depclean keeps then),
    with the held updates it frees. Every removal is emerge's on the system without the
    holders, on every scenario. On the dev box, removing openrgb-plugin-skin (world only) lets
    openrgb 1.0 through and frees the two plugins it held; the other six of the 9 held
    updates have holders something else needs.
  - 12d2 (done): the TUI weighs updates with the plan (`-N`, @installed): the list marks what
    it holds back, and a held package's page lists its holders as links with what keeps each,
    then the remedies' commands.
- What the targets' own dependencies pull in (new packages and slots, and updates that need a
  held one) and slot-operator rebuilds moved to step 14.

## 13. A living app

Taken ahead of 12c and 12d at the user's direction: egraph interactive whenever the user is,
and run-and-done otherwise (`docs/vision.md`).

- 13a (done): a `Session` owns what every command now loads per run (both stores, the dynamic-deps
  store, the graph, depclean's results, the pending updates), computed on first use; each
  command computes from a session and renders. Every one-shot command's output unchanged.
- 13b (done): a line-mode shell (`egraph shell`) reading commands from standard input, for builds without Notcurses and
  for tests.
- 13c (done): bare `egraph` on a terminal opens the TUI (`egraph tui` stays), with a `:` command line
  taking the CLI's commands and options through the same parser, and their results as views
  linked to package pages. A failed command is a message, not an exit. Off a terminal, bare
  `egraph` is the shell. The interface still keeps its own copy of the stores beside the
  session's until 13d.
- 13d (done): the app stays current: inputs checked on each tick, the incremental builder run as a
  child process watched without blocking, the new stores swapped in keeping the user's place.
  Check and rebuild stop freezing the screen the same way.
  - 13d1 (done): check and rebuild run the builder as a child process (`os::start`) the
    interface polls, with a spinner while it waits; leaving the view, or quitting, stops it.
  - 13d2 (done): the stores' inputs looked at every 2 s while idle, a refresh made in the
    background as a session opens stores (a current system store, else an incremental build),
    and the new stores shared with the session (`Session::adopt`) and swapped in keeping the
    list, pages and cursors, a page following its package across an upgrade. The interface no
    longer keeps its own copy of the stores.

## 14. Plans

What `emerge -uD` would merge, and in what order, rather than only what it would replace. Taken
ahead of 12c, 12d and 13d at the user's direction. The resolution is greedy, as far as emerge's
is on the systems we compare: a dependency nothing planned satisfies takes the best visible
version that matches it, and a `||` group takes its first alternative that can be satisfied.
Blockers stay out of scope until a comparison needs them.

- 14a (done): the targets' own dependencies in the evaluated store (format 4): per visible
  candidate, its dependency node lists reduced under the USE it would be built with, matches
  naming installed packages, held to depgraph's own reduction on every scenario; and
  candidates for every cp outside the installed set that those lists (or the installed
  packages' dynamic ones) reach where nothing installed satisfies them, followed to closure and
  kept incrementally. On the dev box: 5,023 candidates, 36 more cps (`dev-cpp/mm-common` among
  them), a full build 12% more instructions.
- 14b (done): `updates` as a plan (`plan.cpp`): new packages each target (or a kept package's
  dependencies) pulls in, with what pulls them; a target whose dependency nothing the plan can
  hold satisfies is held by it in turn, and an installed package whose update a target's atom
  rejects falls back, to a fixed point. The closure follows every alternative of a `||` an
  update could break. Equal to `emerge -puD @installed` on every scenario; on the dev box, the
  25 merges are `emerge -puDN @world`'s 23 plus two USE rebuilds outside @world (12c), with
  `dev-cpp/mm-common` pulled in by `glibmm`. 5,079 candidates, 54 more cps, a full build 81.3G
  instructions.
- 14c (done): slot-operator rebuilds: a kept dependent bound (`:S/SS=`, through DEPEND,
  RDEPEND or PDEPEND) to a sub-slot a merge replaces is rebuilt from a visible ebuild of its
  version, whose own dependencies join the plan (and pull in what they lack); with none, the
  binding holds the merge back to a version in its sub-slot. The line names the merge it is for.
  Equal to emerge's rebuilds on every scenario (`slotops`, `bounds`).
- 14d1 (done): the plan in merge order, `updates -t`: each merge numbered, with the places of
  the merges it waits for (DEPEND, BDEPEND, RDEPEND, IDEPEND), cycles broken at a run-time wait
  first, libc first as emerge's implicit dependency. Every wait emerge's order keeps is kept, and
  the waits listed are `pending.py`'s, on every scenario.
- 14d2 (done): the plan as a tree, `updates --tree`: each merge under its root set, down `why`'s
  chain for a replaced or rebuilt package and the pulling chain for a new one, merges with their
  place and waits. Held to `why` on every scenario.
- 14e (done): the tree as a view in the living app (`p` from the list), its installed packages
  opening their pages, kept on its package across a refresh.

## 15. A system package

egraph installed as any Gentoo package is: from an ebuild (`app-portage/egraph`) in an overlay,
built from a release tarball, tested against the portage users run rather than our fork.

- 15a (done): packaging basics: the licence file, a version, `meson dist`, and defaults a packager can
  build with (the installed portage, no checkout's test keys); the development builds name the
  fork explicitly.
- 15b (done): shell completions (bash, zsh, fish) generated from the CLI's own definition, so
  they cannot drift from it, and installed where each shell looks. Options and commands, fixed
  choices, directories and files by the option's type name, and installed cps from the vdb under
  `${ROOT}`; each script is loaded by its own shell in the tests.
- 15c (done): man pages, `egraph(1)` and `egraph-build(1)`, held to the CLI by tests that
  every command and option is documented, each command's under its own subsection, and linted
  with mandoc.
- 15d (done): portage hooks a package can install: `/etc/portage/bin/post_emerge` is the user's own
  file, so the dispatcher is installed beside the hooks for the user to link, and postsync.d
  (which portage runs itself) takes egraph's hook directly. Step 17 replaces both.
- 15e (done): the ebuild, `app-portage/egraph` in the Bonbon overlay (SuperFes/Bonbon), from
  the GitHub release tarball (github.com/SuperFes/egraph, v0.1.1): python-single-r1 over
  portage's Python versions, `tui` as a USE flag, the whole suite in `src_test` (the playground
  tests skip without portage's test keys). Its test run found portage's exported
  PORTAGE_CONFIGROOT reaching the unit tests, which 0.1.1 fixes.
- 15f (done): continuous integration on a stock stage3 (`.github/ci.sh`, run by GitHub Actions
  on every push and weekly): the whole suite against the portage release the stage3 ships, with
  that release's test keys from its tag, as a user, dependencies from the official binhost, so a
  portage change that breaks the builder shows up before users see it. Without the terminal
  interface, whose Notcurses is ~amd64 only; `screen.cpp` compiles against ::gentoo's 3.0.8 too.
  First run: gcc 15.3, portage 3.0.82.2, 1,538 passed.

## 16. Daily use in place of emerge

egraph for what emerge is used for every day: it decides what to merge and in what order, and
emerge builds and merges it. Decided with the user (2026-09-29): actions need egraph run as root
(as a user it plans and shows, and refuses to act); a plain update is `emerge -u @world`; no
binary packages (every merge builds from source).

Trust comes in two phases. First egraph plans and asks, then runs emerge on exactly the plan's
cpvs (`--oneshot`, the requested packages selected), so emerge's own checks and order still apply
and any difference from egraph's plan stops the run and is recorded; with the targets fixed,
emerge skips its deep walk over @world. Then egraph schedules and runs the merges itself
(16k), each stage held to emerge's own runs.

- 16a (done): the plan for plain `emerge -u @world`: `updates` without `-D` updates only
  emerge's arguments, drops an update anything rejects rather than fall back or rebuild a
  slot-operator dependent, replaces an installed package only where a merge needs a newer
  version, and lets kept packages' dependencies only reject. `-D` is the deep plan as before.
  Beside it, two gaps of the deep plan: a root atom's best version in an empty slot is pulled in,
  and a merge may need a newer version of a package outside the scope. Equal to `emerge -pu` and
  `-puD` (@installed and @world, plain, -N, -U) on every scenario, `shallow` new among them, and
  on the dev box, where `--world` merges 5 against `-D`'s 23.
- 16b (done): plans for any request, not only updates: atoms, `=cpv`, slots and sets as targets,
  `--oneshot` and `--noreplace`; a cp outside the store evaluated by the builder on demand and
  kept; a new package's USE shown.
  - 16b1 (done): `plan TARGET...` with `-u`, `-D`, `-n`, `-N`, `-U`: the targets resolved
    against the stores, emerge's greedy slots, reinstalls and `--noreplace`, backtracking for
    what an argument must merge, and `-uD` recursing only from the arguments. Equal to `emerge -p`,
    `-pu`, `-puD` and `-pn` for 1660 requests over every scenario but four `-uD` atoms in
    `slotops` (cascading slot-operator rebuilds outside the reach, which emerge drops), settled
    in 16c. `--oneshot` only matters to the actions, so it moves to 16f.
  - 16b2 (done): a cp outside the stores evaluated by the builder on demand: the evaluated
    store lists every repository cp (format 5), so names resolve as emerge resolves them (the one
    category outside virtual and acct-* beside the others), and `plan` has `egraph-build
    --evaluate` read what only the repositories know, with what it pulls in. Kept through every
    later build until `egraph rebuild`, or until installed, since configuration edits make full
    builds too often to drop it at. Every scenario's requests are now compared with every cp
    evaluated, with no difference from emerge.
  - 16b3 (done): a new package's USE shown as `emerge -v` shows it: a group per USE_EXPAND
    variable not hidden, enabled flags then disabled ones in emerge's alnum order, and those the
    profile forces or masks in parentheses (the evaluated store keeps both, format 6). In
    `updates` and `plan` lines, on its own line in human output, and in the living app's plan.
    Equal to emerge's own `_display_use` for every new package of every compared plan.
- 16c (done): `--verify` on `updates` and `plan`: the same request through the real
  `emerge --pretend --verbose` (without EMERGE_DEFAULT_OPTS), its merge list read back and
  compared: what is merged from which repository, the kind of merge, and a new package's USE,
  equal versions counting as one. Differences follow the plan (on standard error in the lines
  layout), with exit status 5.
  `test_verify.py` holds it to the emerge binary on every scenario. That caught
  `--usepkg=n` turning off `--with-bdeps`' default, a portage bug (`upstream-notes.md`). It also
  settled the four `slotops` atoms pinned in 16b1 as egraph's error: under `-uD`, emerge
  rebuilds outside the reach only for a merge that breaks a binding within it, and drops the
  merge otherwise. On the dev box, `updates`, alone and with `-D`, `--world` and `-N`, agrees
  with emerge, up to 47 merges.
- 16d (done): blockers, weak and strong, as a query and weighed by the plan (formerly step 17).
  `blockers [PACKAGE...]` lists the installed packages' blockers with what each blocks, equal to
  portage's matching on every scenario. The plan weighs them as emerge's `_validate_blockers`
  does once its graph is complete: an uninstall where nothing in the completed graph needs the
  blocked package (or the installed holder), a block otherwise, and between two merges; strong
  blockers only resolved by a replacement on the running root. `-u`'s greedy slots leave out a
  slot the best version blocks. Uninstalls and blocks follow the merges in `updates` and `plan`,
  a block makes the exit status 6, and `--verify` compares both. Two scenarios, `blockers` and
  `blocked`, give 60 requests emerge resolves with uninstalls and 106 it refuses, all equal.
- 16e (done): what makes emerge refuse: REQUIRED_USE and invalid metadata on candidates; a
  needed USE change explained as autounmask would, the `package.use` line offered and written
  only on yes.
  The candidates' REQUIRED_USE tokens and conditional dependency trees are stored as portage
  splits and parses them and evaluated by egraph, shadow-tested against portage, rather than
  precomputed for the current USE.
  - 16e1 (done): dependencies nothing satisfies, as emerge's backtracking weighs them: a pulled
    candidate whose dependency no visible version matches is masked and what pulled it chooses
    again; what emerge must merge with no version left refuses the plan (exit status 6, now for
    blocks too), the dependencies at the chains' ends listed. Ebuilds with invalid metadata are
    masked as depgraph masks them. Every scenario's requests that emerge refuses for them are now
    compared, not skipped; a `refused` scenario holds the cases, and `--verify` reads emerge's
    refusal.
  - 16e2 (done): REQUIRED_USE, checked wherever emerge selects a version (evaluated store format
    7 stores the tokens and the EAPI's empty-group rule), the constraints left unmet listed as
    emerge words them, the plan refused; `--verify` reads emerge's unmet requirements. A
    `required` scenario holds the cases, and the check is shadowed against portage's over
    generated strings and the live repositories'.
  - 16e3 (done): USE changes as autounmask proposes them.
    - 16e3a (done): evaluated store format 8 keeps each candidate's dependency tokens, and
      `use_reduce` is ported to reduce them under other USE, shadowed against the builder's
      reduction.
    - 16e3b (done): the planner's autounmask: a USE dependency no version meets as it is built
      meets it with its flags changed, the plan made again with its dependencies reduced under
      the new USE; the plan shows the changed USE and the `package.use` lines with their
      "required by" chains, and is refused. The builder reaches what the changes could pull in.
      A `usechange` scenario holds the cases, and each plan is held to what emerge merges once
      package.use makes the changes.
  - 16e4 (done): `--verify` over the new refusals (REQUIRED_USE since 16e2, the USE changes as
    sets of flags); on a terminal the `package.use` lines are offered and, on yes, written, the
    stores refreshed and the plan made again. An argument whose USE dependencies only a change
    meets is planned, as emerge's autounmask does.
- 16f (done): actions: `update`, `install` (`--oneshot`, or the targets selected), `remove` (through
  `emerge --depclean` with atoms), `select`, `deselect`: the plan shown, a yes asked for, emerge
  run on the plan, the stores refreshed at once. emerge resolves the request again itself, so
  each plan is verified against `emerge --pretend` first and nothing runs when they differ.
  - 16f1 (done): `update` (`emerge -u --oneshot`) and `install`: stopped before emerge when the
    plan is refused or empty, or the vdb cannot be written (run as root); `--yes` where there is
    no terminal to ask on; EMERGE_DEFAULT_OPTS ignored but for its execution options (`--jobs`,
    `--keep-going`, ...), read through `egraph-build --emerge-options`. `test_actions.py` merges
    for real on a playground through the real emerge, the stores refreshed after.
  - 16f2 (done): `remove`: `emerge --depclean` with atoms, planned as depclean weighs
    arguments (the world file's atoms left out, every installed package not matched kept) and
    verified against its pretend output; what stays is listed with what keeps it. The store
    records the world_sets set an atom of @selected comes through (format 5), which depclean
    keeps; remedies no longer offer to deselect such an atom. Equal to `_calc_depclean` for
    every installed cp on every scenario.
  - 16f3 (done): `select` (`emerge --select --noreplace`, the plan for what is not installed
    verified) and `deselect` (`emerge --deselect`, the atoms as emerge's pretend names them),
    with the packages depclean would then remove. Which atom emerge records is its own
    (`create_world_atom` reads the repositories' slots), so after every action the atoms that
    joined or left @selected are read back from the refreshed stores.
- 16g (done): after a merge: the elog summary, pending `._cfg` files (`dispatch-conf` a key away),
  preserved libraries planned as their consumers' rebuilds, unread news.
  - 16g1 (done): `notices`: the configuration files waiting in `._cfg` updates, as emerge finds them,
    and the unread news, with their titles, read through `egraph-build --notices`; shown after
    every action that ran emerge, `dispatch-conf` offered on a terminal.
  - 16g2 (done): preserved libraries in `notices`, with the packages using them; the rebuild of their
    consumers planned as `emerge --oneshot @preserved-rebuild`, verified against its pretend
    output, and offered after an action.
  - 16g3 (done): the elog summary after a run, read from the log `save_summary` appends to while emerge
    runs, emerge's own echo of it left out then.
- 16h (done): `sync`: `emaint sync -a`, then what the sync brought: the updates, as `updates`
  shows them with the same options, and the notices, the news the sync marked unread among
  them; both after a failed sync too. `test_actions.py` syncs a playground by rsync from a
  mirror through the real emaint.
- 16i: a repository index from the builder (every cp, its description, versions per slot,
  keywords and masks), incremental on sync; search across the repositories, and pages for
  packages not installed. Shell completion answered from it by a hidden `egraph complete`, which
  loads the stores without a freshness check: every cp in the repositories (the vdb alone offers
  too little to be useful), names without their category, versions after `=`, slots after `:`,
  and sets.
  - 16i1 (done): `egraph complete`, hidden, for the scripts: the repositories' cps from the
    evaluated store, versions and slots of what the stores hold, repositories after `::`; the
    `ATOM` and `REPOSITORY` arguments apart from installed `PACKAGE`s.
  - 16i2: the repository index (`installed.repository.egraph`, `egraph-build --repository`):
    per version its slot, KEYWORDS, LICENSE, PROPERTIES, RESTRICT, EAPI, description and
    homepage, with the configuration that decides visibility as portage parsed it
    (ACCEPT_KEYWORDS and the package.accept_keywords layers, ACCEPT_LICENSE with its groups
    expanded and package.license, package.mask and package.unmask stacked, ACCEPT_PROPERTIES,
    ACCEPT_RESTRICT). Decided with the user (2026-10-06): visibility is evaluated in C++, not
    precomputed by the builder, so that what-if questions need no builder run.
    - 16i2a (done): the index written by the builder, read by egraph (freshness, refresh, `export
      --repository`), held to portage's own metadata on every scenario and to the builder's JSON.
    - 16i2b (done): visibility and its reasons evaluated in C++ (`versions`), shadowed against
      portdb's match-visible and getmaskingstatus on every version of every scenario and the
      live system, which agree on all 38,544.
    - 16i2c (done): incremental refreshes: only the visibility configuration (and the USE of the
      versions keeping one) after a configuration change, only the changed categories and cps
      after a sync, held to a full build under EGRAPH_STRICT.
    - 16i2d (done): completion offers every version, slot and repository from it; `refresh`,
      which the portage hooks run after every emerge and sync, keeps it current.
  - 16i3 (done): `search`, by name, or with `-S` by description, as `emerge --search` (its
    regex, category and fuzzy matching, its choice of version, and the description its
    IndexedPortdb searches), held to emerge's own search on every scenario and the live
    system; and depgraph's validity per version in the index (format 3), which search's
    visibility and `versions` follow.
  - 16i4 (done): search in the living app (`s`, as `egraph search`, the index loaded or built
    in the background the first time), listings of packages not installed (their ebuild and
    every version with why it is masked), and versions on installed packages' pages.
- 16j (done): the actions in the living app: updates picked, installs from search, orphans
  removed, a confirmation, the run in the emerge view, a failure's log tail. Each is egraph's
  own command (`exec`, `remove`), previewed in the session and run beside the interface once
  confirmed; exec's run state records each failure with its log.
- 16k: egraph's own execution: `egraph exec` (`egraph-exec`, a link to `egraph`), which holds the
  order, the parallelism (with steve), priorities, failures and the display, and drives long-lived
  Python workers that call portage's public phase and merge functions; the ebuild machinery stays
  portage's. Decided with the user (2026-10-01), replacing one `emerge --oneshot --nodeps` per
  merge: `--nodeps` turns off blocker handling, and parallel emerges overwrite each other's resume
  list. emerge-equivalent ordering stays the default until real use shows the narrower waits safe
  (undeclared dependencies are why emerge's merge-wait exists). Each stage is compared with
  portage on playgrounds.
  - 16k0 (done): egraph's plan written as emerge's resume list (`updates` and `plan`
    `--resume-list`), and emerge's resume of it holding every merge, adding none, and resolving
    the same uninstalls, for every update mode and every plan request on every scenario
    (`test_resume.py`, through `_resume_depgraph`), and run for real by `emerge --resume`.
    Resuming, emerge orders the merges again from its own graph (it keeps the list's order only
    under `--nodeps`) and carries no uninstalls, so whether egraph's order is one emerge allows
    is 16k1's.
  - 16k1a (done): when each build may start and merge: each merge's waits with their kinds
    (build, install, run, post, emerge's implicit libc wait, and through installed packages
    that stay, which emerge's scheduler also waits on), in `-t`; held to the scheduler graph
    emerge builds from egraph's resume list (`test_waits.py`, every update mode and plan request
    on every scenario, and the `waits` scenario for every kind): the same direct edges with the
    same kinds but for `||` alternatives emerge did not choose, a superset of what it reaches
    through installed packages, and egraph's order keeping every wait emerge's order keeps.
  - 16k1b (done): the uninstalls' places: each waits for every merge whose blocker needs it
    gone (egraph kept only the first), in `-t`. emerge never uninstalls first: a merge cannot go
    while an uninstall is in its way, and the uninstall is only ever scheduled by reversing that
    edge, the two installed at once until it runs, straight after them as emerge prefers an
    uninstall (a strong blocker on the running root never gets that far, and is a block).
    Held to the scheduler graph's uninstall nodes in emerge's merge list (`test_waits.py`), the
    `blockers` scenario now with one uninstall two merges need, one blocking it and one it
    blocks.
  - 16k2 (done): a worker builds and merges one package; its vdb entry and image compared with
    `emerge -1`'s. `egraph-build --worker`, JSON requests in and events out, through portage's
    public `doebuild` and `merge` as emerge's `EbuildBuild` drives them, the configuration as
    emerge's Package sets it up; the same image, world file and vdb entries (but for when they
    were written) as `emerge -1` from the same state (`test_worker.py`): a new package with a
    protected file waiting as `._cfg`, one replacing an installed version (what only the old
    one installed removed, `REPLACING_VERSIONS`), EAPI 7, and two merges by one worker, the
    second's `has_version` seeing the first. A failed phase names its log and merges nothing.
    Not yet: `FEATURES=buildpkg`'s binary package (the builddir lock held across the phases
    came with 16k4a, `blockers` with 16k3b).
  - 16k3 (done): a whole plan run one build at a time, blockers and uninstalls included; the
    final system and world file compared with emerge's run.
    - 16k3a (done): `egraph` run as `egraph-<command>`, a link to it, runs that command, which
      then takes the global options among its own (the user's choice, 2026-10-01, over a
      separate binary).
    - 16k3b (done): the worker uninstalls (`{"uninstall": cpv}`, as emerge's
      `PackageUninstall`), hands a merge its blockers (dblink's collision checks, and the files
      the merge takes over leaving the blocked package's CONTENTS, so its uninstall keeps them),
      and records world atoms; held to `emerge -1` replacing a blocked package that shares a
      file with it, to `emerge -C` with and without a world atom, and to plain `emerge`'s world
      file (`test_worker.py`). Without its blockers, protect-owned refuses the merge. Not yet:
      the world_sets entries emerge drops when it uninstalls a package an argument matches
      (`setconfig.active`).
    - 16k3c (done): the plan as the worker's requests (`exec.cpp`; `updates` and `plan
      --requests`), each merge's blockers and world atom and each uninstall's world cleaning
      worked out in C++ as emerge's scheduler, `BlockerDB.findInstalledBlockers` and
      `create_world_atom` do; held to those, replayed in egraph's order on the depgraph emerge's
      resume builds (`test_requests.py`, every update mode and plan request on every scenario:
      blockers on 80 requests, world atoms on 650, 98 of them slot atoms). Where resuming emerge
      takes another ebuild of an equal version (`dev-libs/v-1.0` for `-1.00`), there is nothing
      to hold the request to. Not yet: an old-style virtual's providers, which
      `create_world_atom` weighs for a system virtual (profiles no longer have them).
    - 16k3d (done): `egraph exec` (and the `egraph-exec` link, installed): `install`'s action
      up to the confirmation, then the plan's requests run in turn through one worker
      (`os::Talk`), stopping at the first not done, a line per event. The same image, vdb
      entries and world file as `egraph install` with the real emerge from the same state
      (`test_exec_run.py`): a package with the dependency it pulls in, the same under
      `--oneshot`, an update replacing a version, and a blocker uninstalling a package whose
      file the merge takes over; a failed build names its phase and log and stops the run. The
      comparison found the worker's own `PYTHONPATH` saved in each package's environment, which
      `test_worker.py` missed by running emerge with the same one; the worker now drops it, and
      emerge runs there as a user's would. Not yet: dispatch-conf and the preserved-libs rebuild
      offered after the run (emerge's action offers them), the display (16k6).
  - 16k4 (done): parallel builds; a trace holds the rules emerge depends on (never two merges at once,
    no build before what it builds against is merged, portage's locks taken as portage takes
    them, tested against a concurrent emerge); timing against `emerge --jobs` is 16k8's. Workers
    pooled, since each spends about a second loading portage's configuration.
    The number of jobs is `exec -j`, else EMERGE_DEFAULT_OPTS' `--jobs`; steve only queues
    them, a token taken before each build starts and given back when it ends, as emerge's
    FEATURES=jobserver-token does, never deciding how many (the user's call, 2026-10-02).
    - 16k4a (done): the worker builds and merges in two requests, `{"build": ...}` then
      `{"merge": cpv}`, holding the build directory's lock from the build to its merge, as
      emerge's `EbuildBuildDir` takes it (through `portage.locks`), and around an uninstall;
      still the same image and vdb entries as `emerge -1` (`test_worker.py`), the lock seen
      held between the two from another process, and let go after a failed build.
    - 16k4b (done): the schedule (`schedule.cpp`), as emerge's scheduler with FEATURES=merge-wait
      (portage's default): a build starts once it reaches no merge yet to finish through what
      each merge waits for (deeply, through merges done and installed packages that stay),
      but those queued after it (`_dependent_on_scheduled_merges`), the first anyway when
      nothing else runs; builds run up to the jobs; a built package merges once no build runs,
      merges one at a time in the order their builds finished, no build starting until they
      are merged (`_merge_wait_scheduled`); an uninstall goes first once its merges are done;
      after a failure nothing new builds and what built still merges.
      The jobs from EMERGE_DEFAULT_OPTS (`jobs_of`). Tested on its own, with no workers.
      Narrower than emerge for now: merge-wait always on (FEATURES=-merge-wait is 16k7's
      narrower barrier, since done), no `--load-average`, and emerge's hold on unrelated builds
      while a merged @system package's run-time dependencies are unmerged is left out (16k7a
      adds it).
    - 16k4c (done): `exec` runs it over a pool of workers (polled together), writing a trace;
      the trace holds the rules, the final system is `install`'s, a concurrent emerge waits on
      portage's locks, and the timing beside `emerge --jobs` goes in findings.md.
      - 16k4c1 (done): a worker keeps several built packages, merged in any order, as merge-wait
        holds them; each merge and uninstall reads the mtimedb afresh, so workers beside each
        other keep what the others recorded there.
      - 16k4c2 (done): `os::wait_for` polls several workers' output at once, with a jobserver's
        pipe when a token is wanted; `os::Jobserver` takes and gives back its tokens as emerge
        does (read and write, without blocking).
      - 16k4c3 (done): `run_schedule` runs the schedule over a pool (a template, tested with a
        fake one): a build on an idle worker once a token is had, its merge on the worker that
        built it, an uninstall on any idle one, workers added when none is idle; a merge's
        request is written as it starts, its blockers as emerge's scheduler finds them then
        (`InstalledBlockers` after the steps done, since merges go in the order builds finish).
      - 16k4c4 (done): `exec -j N` (else EMERGE_DEFAULT_OPTS' jobs) runs the plan over
        `WorkerPool`, its workers `--background` with more than one job, as emerge's background
        mode sends build output only to the logs; `--trace` writes each step's start and end.
        Under FEATURES=jobserver-token, `--emerge-options` names MAKEFLAGS' jobserver and each
        build takes a token, the first held already when MAKEFLAGS is in the environment, as
        emerge does. `test_exec_run.py`: the trace holds the rules with two jobs from the
        configuration and with `-j3`, the system left is `install`'s (but for each COUNTER,
        which the merge order sets), the jobserver caps the builds and gets its token back,
        and an emerge of the package exec is building waits on the build directory's lock
        (its pkg_pretend takes it) until exec's merge. The worker now runs each phase once, as
        emerge does: `doebuild("unpack")` used to clean an unmarked WORKDIR and run pretend
        and setup again.
        A build starts beside others only with the free space in PORTAGE_TMPDIR emerge's
        `_can_add_job` wants (`--jobs-tmpdir-require-free-gb`, 18 GiB and 1 GiB per running
        build), which also reaches `install`'s emerge now; the playground's /tmp has less, so
        the tests set it to 0, as emerge then runs one job at a time.
        Narrower than emerge: pkg_pretend runs with each build rather than for every package
        before the first, and PROPERTIES=interactive does not bring builds back to the
        terminal.
  - 16k5 (done): a failure skipping only what depends on it, compared with what `emerge
    --keep-going` drops. `exec --keep-going` (else EMERGE_DEFAULT_OPTS', `keep_going_of`): once
    what ran after a failure has finished and merged, as emerge's scheduler drains, the steps
    left that emerge's `_resume_depgraph` drops are skipped (`keep_going.cpp`) and the run goes
    on (`Schedule::resume`, through `run_schedule`'s resume hook). The merges left, and what is
    installed now where no merge left replaces it by slot or cpv, satisfy each merge's
    dependencies (all kinds) and the run-time ones of each installed package reached through
    them; what has one unsatisfied goes, with what reaches it through the atom that reached it,
    unless something installed matches that atom; again until nothing more goes. An uninstall
    goes once none of its merges is done or left. When a pass drops no merge (an installed
    package a merge reaches lacks a run-time dependency), the run stops, as emerge refuses to
    resume. Each skip is reported with the atoms it is left without and traced as `skipped`.
    `test_exec_run.py`: with one and two jobs, the steps skipped are exactly what emerge drops
    (a dependent of a failed package, its dependent in turn, one needing the failed version)
    while a dependent an installed version satisfies stays, and the system left is `install`'s;
    and an installed package with a dependency nothing satisfies stops both.
    Narrower than emerge: an atom selects the best version among what it matches rather than
    what emerge's graph holds already; an uninstall whose merge is done still runs after the
    resume, where emerge weighs the blockers again (not compared).
    Found: emerge merges a PDEPEND's package before its parent when nothing else orders them,
    where egraph's plan puts it after (`plan --verify` compares sets, not order); 16k5a.
  - 16k5a (done): PDEPEND in the order as emerge's: a merge waits for its PDEPEND's package as
    for any dependency, and a cycle drops that wait first (emerge's `_ignore_runtime_post` comes
    before `_ignore_runtime`); the displays list it with the others. `test_waits.py` now holds
    PDEPEND's waits to emerge's order too (`slotops` broke it), and the plan's unit tests a
    PDEPEND alone and in a cycle with an RDEPEND.
  - 16k5b (done): hard waits. A live `exec -uDN @world` built qtlanguageserver-6.12.1 against
    the installed qtbase-6.11: stuck early on a cycle, the order took the merge with the fewest
    build-time waits from all those left, a leaf waiting only for qtbase, and the scheduler
    passed over qtbase as queued after it. A cycle now breaks only inside itself (a strongly
    connected component no wait leaves), by emerge's `DepPrioritySatisfiedRange` levels; a
    DEPEND or BDEPEND outside a || that nothing installed satisfies is `WaitKinds::hard`, never
    dropped, and the scheduler waits for it wherever it is queued. Scenario `hard-waits`.
  - 16k5c: a cycle of hard waits (emerge's "circular dependencies") refuses the plan, as emerge
    does, rather than ordering through it.
  - 16k6 (done): the live view in the living app, through the status file the emerge view reads;
    egraph's own log, never `emerge.log` (16k6b3).
    - 16k6a (done): `emerge::snapshot_json` writes a snapshot as portage's `build_snapshot()`
      does (schema 1, keys sorted, `max` true for `--jobs` without a limit), read back the same
      by `parse_snapshot`, which now keeps each task's root, operation and start time.
    - 16k6b (done): `exec` publishes its snapshot under FEATURES=observability, as emerge's
      `ObservabilityMonitor` does (on each event, at most once a second, and every 2 s while
      nothing happens), compared with emerge's for the same build stopped in a phase.
      - 16k6b1 (done): the snapshot of a run (`Observer`, `observe.cpp`), from the schedule's
        stage of each step (`Schedule::stage`) and the phases and workers reported: a task from
        a build's start (an uninstall's from being let through) to its merge, a merge once
        built, waiting under merge-wait (its time frozen at the build's end) or let through
        (keeping its last phase); emerge's counts (merges done, failures, the merge queue with
        the merge running), the total the merges left after keep-going goes on.
      - 16k6b2 (done): `exec` publishes it (`StatusFile`) to `emerge-<pid>.json` under
        `${EPREFIX}/run/portage`, FEATURES read by `egraph-build --emerge-options`; the pool
        ticks every 2 s while no worker speaks (`os::wait_for` with a timeout) and tells each
        worker's pid, which the trace hook now carries. `test_exec_run.py`: with two jobs, one
        package held in its compile and one built and waiting to merge, exec's snapshot is
        emerge's but for times and pids (whether each is there compared), and neither leaves
        its file behind.
        Narrower than emerge: no cgroup resources, no socket streaming snapshots.
      - 16k6b3 (done): egraph writes none of emerge's files: the status file moves to its own
        `${EPREFIX}/run/egraph/exec-<pid>.json`, published on every run rather than under
        emerge's FEATURES=observability, and the emerge view reads it beside emerge's.
    - 16k6c (withdrawn): mtimedb's resume entry. egraph leaves emerge's files alone, and plans
      fast enough that resuming needs no saved graph (16k9). What stays: `emerge_myopts`, held
      to `parse_opts` through the shadow binary, for `--resume-list`, whose favorites now name
      the targets under `--oneshot` too, as emerge records them.
    - 16k6d (done): logging: to the journal when systemd runs (libsystemd, an optional feature;
      structured fields for the run, step, package and event), else
      `${EPREFIX}/var/log/egraph.log` as JSON lines; an option picks the journal, the file,
      both or neither. `exec` first: the run, each phase, each package built, merged or
      uninstalled with its times, failures with their logs, skips, and the end.
      - 16k6d1 (done): the sinks and the event format (`src/log.hpp`): `--log` and
        `--log-file`, the journal through `sd_journal_sendv` behind the `journal` feature, the
        file appended under portage's lock (`os::append_locked`); `meson test` logs to the
        playgrounds' files.
      - 16k6d2 (done): `exec` logs its runs (`RunEvents`), held to its `--trace` in the
        keep-going runs, and read back from the journal as from the file with `--log both`.
      - 16k6d3 (done): the commands that hand the system to emerge or emaint (`install`,
        `update`, `select`, `remove`, `deselect`, `sync`) log a run of two events (`HandOver`):
        its start with the command line, its end with the exit status and time; `egraph log`
        lists them beside `exec`'s runs.
  - 16k7 (done): portage updating itself mid-run, and a narrower merge-wait barrier offered as
    an option.
    - 16k7a (done): FEATURES=-merge-wait: a built package merges while builds run, merges
      still one at a time; only the merge-wait scope's packages (the fork's `--merge-wait-scope`: deep, the
      default, for @system and its run-time dependencies in the plan; system; toolchain, its
      fixed list; none) wait for no build to run and merge alone, and once one of them merges
      with run-time dependencies still to merge, no unrelated build starts until they have
      (`_system_merge_started`). FEATURES and the scope from `egraph-build --emerge-options`
      and `exec --merge-wait-scope`; the scope's packages from egraph's own plan
      (`merge_wait_steps`; deep follows installed @system members whether or not emerge's
      graph reached them, so it may hold more than emerge, never less), the schedule's rules
      unit-tested, and an `exec` run under FEATURES=-merge-wait held to them by its trace and
      to `install`'s system.
    - 16k7b (done): portage updating itself: when the plan merges `sys-apps/portage` into the
      running root of a system install, the workers run from a copy of the running portage
      taken before the run (`egraph-build --copy-portage`, then `--worker --portage-copy`), as
      emerge's `_prepare_self_update` copies its own (bin and lib, under
      `PORTAGE_TMPDIR/portage`), removed at the end. Tested under the installed portage (the
      sysportage build), where the PYTHONPATH saved with the package shows the copy ran.
      Left for when egraph has a package in the tree: the same copy of `egraph-build` itself
      when the plan merges egraph.
  - 16k8 (done): side-by-side runs against emerge on the dev box: the same world, `--verify`
    agreeing on `-uDN @world` (once 16q landed), `exec -u app-portage/egraph` merging egraph
    itself, and planning timed against `emerge -uDNp` (findings.md). Builds are not timed
    live: ccache gives whichever runs second warm compiles, so the scheduling comparison stays
    16k4c's playground one.
  - 16k9 (done): resuming and reading back runs. Estimates come from the build history (20).
    - 16k9a (done): `exec --resume`: the last run's arguments and what it merged, kept in
      `${EROOT}/var/lib/egraph/exec.json`, planned and verified again without the merges of
      what that run merged (a target would be merged again otherwise); `--jobs`, `--keep-going`
      and `--merge-wait-scope` given anew replace the run's.
    - 16k9b (done): `egraph log`, the logged runs read back from wherever `--log` writes (the
      journal through `journalctl -o json`, else the file): a line a run with how it ended, or
      one run's events; the journal's fields come back as text, which the summary reads as
      numbers.
- 16l (done): a gap in the deep plan's scope, which follows the installed versions' dependencies where
  `emerge -uD` follows those of the versions replacing them. An installed package only a merge's
  new dependencies reach (an orphan until then) keeps its version where emerge updates it, and
  one only the replaced version depended on (now an unchosen `||` alternative) is updated where
  emerge leaves it; `plan -uD` also goes into every `||` alternative, emerge only into the one
  it chooses. Found with the `waits` scenario before its installed packages depended on exactly
  what top-2 goes deep into (`updates -D`, `--world` and `plan -uD`). The reach now walks as
  emerge's `_create_graph` does, each package through the version it ends up with and each `||`
  deferred until the plain dependencies are in, then through one alternative; `--world` takes
  it as `plan @world` does. The `deep-scope` scenario holds each form.
- 16m (done): a new package in a new slot, beside installed ones, reported as emerge's `NS`:
  the kind `new-slot` in `updates` and `plan` with the installed versions in its other slots
  (`other_slots`), in the human layout, the tree and the living app; `--verify` compares it
  with emerge's `NS`. Held to vardb for every update mode and plan request on every scenario
  (`blocked`, `blockers`, `pulls` and `shallow` have one), and to the emerge binary.
- 16n (done): a set's atom naming no slot goes only to its best version, where egraph took every
  installed slot it matched, as emerge does for an atom named alone (`_greedy_slots`, for
  `AtomArg`s only). Found with `updates -DN --world --verify` on the dev box: an old
  gentoo-sources slot with a USE change was rebuilt where emerge leaves it. The `world-slots`
  scenario holds an old slot with a USE change, one with a newer version in it, and one a
  dependency reaches.
- 16o (done): replacing an old slot, per package and opt-in (the user's preference for wine-vanilla):
  when a set's atom naming no slot moves to a new slot, the run uninstalls the installed slots
  it leaves once the new one merges, if nothing else needs them. A list of atoms in an egraph
  configuration file, empty by default, so the default stays emerge's (an old kernel's sources
  are kept while it runs); never the running kernel's sources. `updates` and `plan` show the
  replacement, `exec` uninstalls natively, `update`/`install` depclean after emerge. The first
  of egraph's configurable defaults. Mapped out with the user (2026-10-05): the list is
  `${PORTAGE_CONFIGROOT}/etc/egraph/replace-slots`, one atom per line; only world atoms; the old
  slot goes in the same run, after the new one merges.
  - 16o1 (done): the list read (blank lines and `#` comments skipped, a bad atom an error
    naming its line; `--replace-slots FILE` or `EGRAPH_REPLACE_SLOTS` for another, which the
    tests point at `/dev/null`), and a pass at the end of the plan (`replace_slots`) adding an
    uninstall for each installed slot a world atom naming no slot leaves, after the merge of its
    new slot, unless a root atom or a dependency of any kind of what stays needs it (satisfied
    with it, not without). An uninstall's reason is then a blocker or none: `updates`, `plan`
    and the human layout show the merge replacing it; `--verify` leaves replacements out, as
    emerge only drops them at its depclean; `exec` leaves the world file alone. The living app
    shows no uninstalls yet; it reads the list with 16j.
  - 16o2 (done): the running kernel: on the running root, once a plan replaces slots,
    `egraph-build --kernel-sources` names the `/usr/src/linux-*` directories each of those
    packages owns (CONTENTS as `getcontents` reads it, parents included), and the plan is made
    again keeping (`Targets::kept_slots`) any owning the one the running kernel's
    `/lib/modules/<release>/build` (else `source`) link points to; every one when egraph-build
    fails. Asked on demand rather than stored: every package's CONTENTS is 124 MB on the dev box,
    0.47 s of each full build even from the page cache.
  - 16o3 (done): `exec` uninstalls a replaced slot as a step after its new slot's merge, the
    world file left alone; `update`/`install` hand `emerge --depclean =cpv...` the replaced
    versions once emerge succeeds, in the same run (its own logged hand-over), so emerge's
    depclean has the last word on what still needs them. Held to each other on a playground.
- 16p (done): emerge's "The following installed packages are masked" warning (requested 2026-10-05,
  for TeX Live's package.mask): each installed package the plan keeps whose installed metadata
  is masked, when emerge's graph reaches it or LICENSE masks it (`depgraph.py`'s
  `_masked_installed`), with its reasons and, for package.mask, the file and comment
  (`getmaskingreason(..., return_location=True)`), a comment shown once. The evaluated store
  records the reasons, file and comment for each masked installed package (format bump);
  `updates` and `plan` show them in the human layout, and `--verify` holds the list to
  emerge's.
  - 16p1 (done): the evaluated store's mask reasons for each masked installed package (where `masked`
    or `vdb_masked` is computed), under both dynamic-deps views, as emerge's
    `get_masking_status` words them for an installed `Package` (portage's `_getmaskingstatus`,
    then its invalid metadata and an undefined SLOT), and the `package.mask` file and comment
    when that is among them; evaluated format 9. Held to `get_masking_status` and
    `getmaskingreason` on a scenario masking installed packages each way.
  - 16p2 (done): which ones emerge lists (`_masked_installed`): kept by the plan (no merge
    replaces them; emerge's tracker drops a replaced one), not visible as installed
    (`_eval_visibility`: package.mask, LICENSE, invalid, an unsupported EAPI; the evaluated
    store's `hidden`, format 10), and in the completed graph the blocker pass builds or masked
    by LICENSE; a `masked` row in `updates` and `plan` with the reasons, file and comment lines,
    emerge's block in the human layout (also with nothing to update), held to depgraph's list
    on every scenario and update mode, and `--verify` comparing the cpvs with emerge's warning.
- 16q (done): a gap in the deep plan, found by `--verify` on the dev box (2026-10-06): `-uD` takes the
  best visible version of every dependency atom it walks, so an atom naming no slot (outside a
  slot operator, or the `||` choice installed versions satisfy, as virtual/wine's
  `app-emulation/wine-vanilla[wow64(-)]`) pulls a newer slot in beside the installed one (NS);
  egraph only does so for root atoms and slot-operator bindings. Plain `-u` keeps a satisfied
  dependency, as egraph does. Reproduced with a scenario of a slot-1 package with a slot 2
  available, under a plain atom and under `|| ( z[abi] z )`: test_verify fails in the `uDN`
  and `world` modes only. Planned as a dependency's pull, as `root_pulls_`, falling back to the
  installed version when rejected; the old slot stays (`replace-slots` remains world atoms').
  Landed as emerge's `_select_pkg_highest_available_imp` decides it: a graph node at least as
  high (an argument's installed package) keeps the dependency, as does a higher installed
  version whose ebuild is visible, while one without is passed over (y in the `dep-slots`
  scenario). With it, an argument whose new slot is backtracked falls back to the version an
  installed slot holds, which plain emerge reinstalls and `-u` keeps, where egraph refused.

- 16r (done): a USE dependency the installed version was built without (dev-db/redis[jemalloc]
  needing dev-libs/jemalloc[stats] once package.use enables it) was unsatisfied: a dependency
  only took the version an installed slot holds when newer or rebuilt for an autounmask change.
  emerge takes the best version that matches, a rebuild as configured (or an older version, its
  ebuild gone) when the installed one fails only the USE dependencies; a version range it fails
  still holds the merge back. The `use-rebuild` scenario holds it to emerge.
- 16s (done): the masked installed packages for a plan of atoms (found by `--verify` on the dev box,
  2026-10-06): emerge warns only of those in its graph, which it completes from the root sets
  only under `--complete-graph` (or a `--rebuild-if-*` option) or once a merge changes an
  installed package's version, slot or sub-slot, IUSE or enabled USE, or adds a new slot
  (`_complete_graph`'s complete_if_new_use, _ver and _slot, on by default); otherwise its graph
  is the arguments, the merges and what they pull in. egraph always completed it, so
  `plan dev-db/redis` (a rebuild, nothing changing) warned of biber and biblatex where emerge
  does not. The masked list now reads emerge's graph: completed under those conditions or once
  the plan uninstalls something (emerge completes it then too), else the arguments, the merges
  and what they pull in, an installed package's dependencies followed only with -D; blockers
  still weigh the completed graph, as emerge's uninstalls do. An empty set is planned rather
  than refused up front, since emerge builds its graph for one too: nothing merged, a
  license-masked package warned of. `test_plans_are_emerges` holds it to emerge for every
  request.
- 16t (done): packages a depclean never removes (requested 2026-10-16: old kernels' sources,
  kept today with `emerge --depclean --exclude=sys-kernel/gentoo-sources`). emerge's
  `--exclude` on `remove` and `orphans`, its wildcard atoms (`WildcardPackageSet`), and an
  egraph list for every depclean, `${PORTAGE_CONFIGROOT}/etc/egraph/depclean-exclude`, one atom
  per line as `replace-slots` reads, empty by default. As `_calc_depclean` does, every installed
  package an atom matches becomes a root (an `__excluded__` set), so what it needs stays too;
  the check against `emerge --pretend --depclean` passes each atom as `--exclude`, held to
  depclean with `--exclude` on every scenario. Landed as 16t1 (the atoms, as emerge validates
  them), 16t2 (roots of their own, `@exclude` in `why`) and 16t3 (`--exclude`,
  `--depclean-exclude` and the list for `orphans`, `remove`, `why`, `deselect` and the
  interface; not for plans, whose scope ignores it as `emerge -uD` does).

## 17. `egraphd`, the service

The stores kept current by a service rather than by hooks, and what follows from always being
there when something changes. Decided with the user (2026-10-06): no query socket, since loading
and checking the stores costs 10–30 ms of a query (findings.md, 16k8) and a user already reads a
current system store; the store files stay the shared interface. Read-only: nothing it does
changes the system (the acting jobs, distfile prefetch and `egencache`, are vision items).

- 17a (done): `egraph watch`, which the `egraphd` services run (a command, not a link, as
  multi-call names are `egraph-<command>`): the directories holding the stores' recorded inputs
  watched with inotify (a directory input itself, the parent of any other: 6,219 on the dev
  box, from 14,164 inputs), so that what it watches is exactly what freshness checks, never
  the repositories' whole trees. Changes settle (3 s quiet, or a minute after the first) before
  the refresh `refresh` runs; a refresh that fails is logged and retried after a minute,
  doubling to an hour, or on the next change; one that leaves the stores stale (a change during
  it) counts as a change. SIGTERM, SIGINT and SIGHUP end it with status 0, through a pipe the
  handler writes (no signal mask, which the builder would inherit). The stores are let go
  between refreshes: 13 MB idle. The loop is a template over its watcher and clock, tested with
  fakes; the watcher (`os::Watcher`) on a real directory; the whole on a playground. The shell
  and the interface refuse it. The hooks stay, for systems without the service.
- 17b (done): the service: its own `egraph` user, in the `portage` group (the preserved-libs
  registry the notices read is root's and portage's), only `/var/cache/egraph` writable; a
  systemd unit and an OpenRC script (`services/`, installed by meson unless `-Dservices=false`;
  the unit's directory from systemd.pc, or `-Dsystemd_unit_dir`). The unit: `CacheDirectory=`,
  `ProtectSystem=strict`, `ProtectHome=read-only` (overlays may live in /home), no network,
  `@system-service` syscalls, nice 10 and idle I/O; `systemd-analyze security` 2.5. The OpenRC
  script: supervise-daemon, `checkpath` on the cache, logging through `logger`. Smoke-tested
  under the unit's sandbox as a user service (`PrivateUsers=yes`): a rebuild, and watch
  refreshing all three stores and stopping with 0. The acct-user/acct-group ebuilds (dynamic
  IDs, as an overlay sets them) are in the Bonbon overlay; the egraph ebuild picks them up with
  the next release.
- 17c: history, decided with the user (2026-10-06): recency is what matters (anything past a
  few months is broken by USE changes since), and unexecuted plans are not history. In
  `${EPREFIX}/var/lib/egraph` (state, not cache; the services' `StateDirectory=`), flat, as root
  and the service user both write there:
  - 17c1 (done): generations: when a refresh of the system store changes the installed packages or the
    root sets (`drift`, and the roots compared by value), the store it replaced is kept whole as
    `installed-<ended>.egraph`, named by the replacing store's build time: when the system left
    that state (its own build time is only the last refresh that found it unchanged), so the
    generation for a time is the oldest that ended after it (installed store only, 1.1 MB on the dev box: packages,
    USE, deps and the why of the time; the evaluated store and the repository index are today's
    view, not history). Thinned by age after each: all from the last day, then the newest of
    each day, none past `history_days` (`${PORTAGE_CONFIGROOT}/etc/egraph/egraph.conf`, the
    settings file 17d–17f share; 90 by default, 0 keeps none). Keeping history never fails a
    refresh: a warning, and none kept.
  - 17c2 (done): the event log, `history.log`, kept whole: a JSON line per merged, upgraded,
    downgraded (another version replaced in its slot), rebuilt (a new COUNTER, or other flags) and uninstalled
    package, oldest first. Merges are timed by their vdb entry's COUNTER file, which the merge
    writes (BUILD_TIME is when a binary package was built), uninstalls by the refresh that found
    them. The store records each package's COUNTER and merge time for it (format 6, the JSON
    export's format 4). Appended by writing it anew and renaming it over the old one under a
    lock on the directory, so root and the service user both can, whoever made the file.
  - 17c3 (done): `egraph diff [when]`: upgraded, downgraded, rebuilt (a new COUNTER, or other
    flags), new and uninstalled packages with the flags turned on and off, then the atoms each
    root set gained and lost; against the newest generation by default (what the last change
    did), the system as it was at an age (`12h`, `3d`, `2w`) or a date's local midnight, or a
    generation by name. Before the history's start (the oldest generation's newest merge), it
    says since when. Lines like `updates`', the human layout `updates`' columns, and `--json`.
    A generation from another store format cannot be read, and says so.
  - 17c4 (done): `egraph history [when] [package...]`: the event log, oldest first, in diff's
    columns after each event's time, from an age or date (as diff takes them); packages are
    matched by cp and version against each event's versions, before and after (the log holds no
    slots, repositories or USE, so an atom with them is refused). For each package the log saw
    arrive, its `why` chain in the first generation that ended after its merge and holds it (the
    system just after), else as kept now. As lines, the log's JSON objects as it holds them.
- 17d: the precomputed plan: after each refresh, `-uDN @world` planned once and a small status
  file written (updates, rebuilds, held, security, the last sync's age), which the living app
  opens on and a status bar reads without running anything. Decided with the user
  (2026-10-06): when is a setting, `plan = refresh | sync | never`, every refresh by default
  (1.3 s and 36 MB for the dev box's 152 updates).
  - 17d1 (done): `watch` writes `status.json` beside the store it refreshed: the output of
    `updates --world -D -N --held` as lines, the counts (upgrades, downgrades, rebuilds, new,
    held, uninstalls, masked, refused), each repository's snapshot time (`metadata/timestamp.chk`,
    as `emerge --info` shows it; none for a plain git checkout) and the build times of the three
    stores it was planned from, each with its path (a user's installed store may read the
    system's repository index), so a reader can tell it from a current one. Planned again when
    those differ from the file's (`sync`: only the repository index's, rebuilt by a sync or a
    configuration edit, not by a merge). Skipped where the user cannot write; never fails a
    refresh. Security waits for 17e's GLSA matching.
  - 17d2 (done): `egraph status`, reading it without planning: the non-zero counts, each
    repository's sync age and the plan's on a terminal, `key\tvalue` lines piped, `--json`;
    current while each recorded store still records its build time, read from the header and
    meta section alone (1 ms in all). Without `--store`, the system's file or the user's,
    whichever is current, else the newer. `--update` plans and writes it now, for systems
    without the service.
  - 17d3 (done): the interface, decided with the user (2026-10-07): the status file's @world
    plan counted in the list's corner by glyph (with the repository synced longest ago, and
    whether the stores changed since), and the list in pages, one per set planned:
    `@installed` (as before), `@world` and `@system`, turned with left and right (enter opens a
    package). The two sets plan as `exec -uDN` would, the set its arguments (an empty set
    plans nothing), each the first time it shows, in the background (`std::async`, the stores
    shared with the job; a plan made for stores since replaced is dropped), a spinner on its
    tab meanwhile; the updates filter, the plan view and `U` follow the page. Reading the
    stored lines instead was dropped: the views need the plan itself, and the corner needs only
    the counts.
- 17d4 (done): sets, the package page and REQUIRED_USE on toggles (the user's outlines, 2026-10-07).
  Decided with the user (2026-10-12): a set's atoms come from egraph-build on demand, through
  portage's own set configuration, rather than stored or ported (the set classes that read the
  repositories, the preserved libraries' registry or VCS remotes would each need porting); the
  outline's USE database is dropped, step 19f's own files having taken its place, and warning
  of a user's file that egraph's contradicts goes to the audit (`vision.md`).
  - 17d4a (done): every set portage's configuration defines as a target (99 here: portage's own, the
    user's, and the kde overlay's 78), not only those the store holds.
    - 17d4a1 (done): `egraph-build --sets [NAME...]`: every set's name, class, description and
      whether it may go in world_sets; with names, each one's atoms as emerge's arguments hold
      them (a nested set's under its own name), or why it cannot be loaded. A `sets` scenario:
      a repository `sets.conf` (a multiset directory, world candidates), a user set nesting
      another, `@live-rebuild` over INHERITED.
    - 17d4a2 (done): requests naming a set the store does not hold expand it through the
      builder, in one call (`@preserved-rebuild` folded in), its atoms' cps evaluated as typed
      atoms' are; held to emerge's plans with each of the scenario's sets. It found the planner
      keeping a set's atom that matches nothing under `-u` and `-n` (`@system`'s too), and a
      non-root set's installed-only atom under a plain merge; emerge refuses both.
    - 17d4a2b (done): `exec` without `--oneshot` records each world candidate set it was asked for in
      world_sets, as emerge's `save_nomerge_favorites` does before it merges, with nothing to
      merge too (its atoms never join the world file): shown after the plan, written by
      `egraph-build --favorites` under the world file's lock; held to `install` by
      `test_exec_run`. `install` lists them too, and runs emerge for them alone, which it
      skipped with nothing to merge. Left over, older than sets: emerge records there too the world atom of
      an argument it leaves installed (`-n`, or `-u` at the best version), which `exec` does
      not yet.
    - 17d4a3 (done): `egraph sets [NAME...]`: the list, or a set's atoms with what each matches
      installed; completion asks egraph-build for the set names after `@`.
  - 17d4b (done): sets in the living app. Decided with the user (2026-10-12): a `sets` tab after the
    notices lists every set; enter opens one as a page after `@system`, kept for the session
    only (esc closes it).
    - 17d4b1 (done): the list's pages as values rather than a closed enum, the three as before.
    - 17d4b2 (done): the `sets` tab (the list from egraph-build, in the background), enter opening a
      set's page: its atoms loaded and planned in the background, as `@world`'s are
      (`@smart-live-rebuild`, where installed, is one of them, slow for its VCS checks); `U`
      updates the set; esc closes the page.
    - 17d4b3 (done): `@preserved-rebuild`'s page opened by itself when a run the app started leaves
      preserved libraries.
  - 17d4c (done): a package's page showing every piece of metadata the stores hold, not only the
    ebuild's.
  - 17d4d (done): REQUIRED_USE (`^^`, `??`, `||`, conditionals) on the USE table's toggles: flags a
    toggle alone would break it with marked; a toggle that breaks it adds the fewest other
    flips that mend it, undone with it, else is refused with the constraint spelled out
    (`check_required_use`, no portage call).
- 17e: notifications, moved here from step 20: GLSAs matched against the store, a stale sync,
  broken soname dependencies after a merge, unread news, masked installed packages; in the
  status file and the log, and on the desktop through a user-side `egraph notify` (the service
  cannot reach a user's session bus). Checked as their inputs change: GLSAs, news and masks
  when the repository index is rebuilt, sonames, preserved libraries and `._cfg` files after a
  merge, a stale sync on every refresh (`stale_after`, a week by default). Every notice can be
  dismissed (until it changes), put off (an hour, a day or a week) or worked on now (a GLSA's
  upgrade planned, news read, a sync, `@preserved-rebuild`, the masked package's page,
  dispatch-conf).
  - 17e1 (done): GLSAs in the repository index, as portage's `glsa` module parses them,
    matched against the installed store in C++ (shadowed against `Glsa.isVulnerable`), in
    `notices`.
  - 17e2 (done): `notices` gains repositories synced longer ago than `stale_days` (7 by
    default), masked installed packages, and required sonames nothing installed provides.
  - 17e3 (done): every kind as one notice with a stable key and a fingerprint, in
    `notices.json` beside the status file, written as watch refreshes, new ones logged;
    `status` counts them.
  - 17e4 (done): dismissed and put-off notices, per user under `XDG_STATE_HOME`
    (`notices --dismiss`, `--later`, `--for`, `--all`).
  - 17e5: the interface.
    - 17e5a (done): a contextual hint bar (the keys for what is selected, `?` for all).
    - 17e5b (done): a notices page beside the sets, its tab counting them, the selected one's
      detail below; `x` dismisses, `z` puts off with a small chooser.
    - 17e5c: working on a notice from its page with enter.
      - 17e5c1 (done): a GLSA's update, a rebuild for missing libraries, `@preserved-rebuild`
        and a sync, as actions; a masked package's page.
      - 17e5c2 (done): the news item shown, and marked read in portage's news files once closed, as
        `eselect news read` does (only set aside where they cannot be written).
      - 17e5c3 (done): dispatch-conf for configuration updates, the interface stepping aside for
        it.
  - 17e6: `egraph notify`: one summary notification (org.freedesktop.Notifications over the
    session bus) with Dismiss, Later (a day) and Open, which starts a terminal on the notice;
    started by an XDG autostart entry.
    - 17e6a (done): what to notify about, pure: the notices new since the last summary (by key and
      fingerprint, kept in the user's state) and those put off whose time has come; the
      summary's title and body; the terminal Open starts (xdg-terminal-exec, `$TERMINAL`, a
      short list, or the settings file's `terminal`) with `egraph tui` on the notices page.
    - 17e6b (done): the session bus through sd-bus, in `bus.cpp` alone (a `notify` feature, as
      Notcurses is `tui`): post or replace the summary, close it, and its actions and closing as
      events; tested against a fake notification server on a private bus.
    - 17e6c (done): the user daemon: notices.json watched (inotify) and put-offs timed, one summary
      at a time replaced in place; Dismiss and Later set aside what it shows, Open starts the
      terminal; installed as an XDG autostart entry.
- 17f: what a configuration edit did: on a change under `/etc/portage`, the plan before and
  after compared ("+4 rebuilds for USE=foo on media-libs/bar, 1 new, the plan now refuses: ..."),
  in the status file and as a notice. Linting proper stays step 18.
  - 17f1 (done): pure: the status keeps the configuration's inputs and a digest of the stores'
    others; two plans compared when the configuration alone changed (the files edited, the counts
    before, the lines gained and lost); the `plan` notice it makes, until the next plan.
  - 17f2 (done): watch records the change as it plans; the notice read beside the others (`notices`,
    `status`, the interface, where enter opens the updates, and `notify`).
- 17g (done): `watch` and `notify` restart themselves when their binary is replaced. Decided with the
  user (2026-10-08): the executable's directory is watched, and once the new file has gone a
  second unchanged, the process re-execs the same path and arguments between refreshes, keeping
  its PID (systemd, supervise-daemon and a terminal alike); a failed exec is logged and the old
  binary keeps running. notify gives up its bus name before the exec and takes its summary
  down, forgetting it, so the new image posts it again.

## 18. Explaining and checking the configuration

- Where a flag's state comes from: the profile stack, `make.conf`, `package.use`, with file and
  line.
- Configuration that does nothing: entries for packages not installed or flags outside IUSE,
  keywords already stable, masks matching nothing, entries that contradict each other.

Decided with the user (2026-10-07): the configuration's entries are stored, with their file and
line, and stacked in C++ (shadowed against the USE portage computes), so answers are instant and
serve the interface and step 19 alike; `egraph use <pkg> [flag]` and `egraph config check`; an
entry matching nothing in any repository is dead, one matching only packages not installed is
listed apart, more quietly; watch keeps one `config` notice counting the findings.

- 18a (done): the USE ledger in the evaluated store (format 11): every source of a flag's state as entries (layer,
  file, line, atom or none, tokens), read with portage's own loaders: each profile node's
  `make.defaults` (USE and its USE_EXPAND variables, expanded), `use.*` and `package.use.*` in
  the profiles and the repositories, `make.conf`, the user's `package.use`, the environment;
  per candidate its IUSE defaults; `USE_ORDER`, the incremental USE_EXPAND variables and ARCH.
  Held entry for entry to UseManager's and config's own lists, falling back to portage's values
  at line 0 where a source's lines say otherwise (none in the scenarios or on this machine: 1629
  entries, read in 0.1 s). `*/*` in the user's `package.use` and `package.env` goes to the conf
  layer, as portage folds it there. Candidates gain their stable bit, `pkginternal` and
  `features` layers, EAPI and IUSE_EFFECTIVE.
- 18b (done): extended atoms in the C++ matcher (`*/*`, `cat/*`, `*/pkg`, `::repo`, `=cpv*`), held to
  portage's matching in `test_match`, and `best_match_to_list`'s order of specificity.
- 18c (done): the stacking in C++: per candidate, each flag's final state and the entries that set
  it, shadowed against every candidate's USE and forced flags, on every scenario and the live
  system (`use_stack.cpp`; `egraph use` lists it as lines). It found the builder missing a
  repository's own `use.force` and `use.mask` (`docs/upstream-notes.md`), fixed first.
- 18d (done): `egraph use <pkg> [flag]`: each flag's state and its stack, `file:line` per step.
  Decided with the user (2026-10-07): a table per ebuild, USE_EXPAND flags grouped; what emerge
  would build (the best visible version of each installed slot and of the package) and the
  installed versions' own, `--all` for every one; a flag named, every step that set it in the
  order applied. Then: a package's versions share one table, a flag not all of them have alike
  footnoted with the versions (or whole slots) that do.
- 18e (done): `egraph config check`: entries matching nothing (dead) or nothing installed, flags outside
  the IUSE of all they match, keywords accepted without the entry, masks and unmasks that change
  nothing, entries contradicting each other; the other `package.*` files join the ledger.
  Decided with the user (2026-10-08): every configuration file portage reads for a package, not
  only `package.use`; visibility stacked in C++ and shadowed, as USE is, rather than the builder
  asking portage once per entry; findings by severity (dead, contradicted, then not installed,
  quieter), each file's in line order, linter style; exit 1 on a dead or contradicted entry.
  - 18e1 (done): the visibility ledger, in the repository index (format 5) beside the
    visibility the index already evaluates in C++: every source of a version's visibility with
    its file and line, the ACCEPT variables layer by layer (`profile.env`, `make.globals`, each
    profile's `make.defaults`, `make.conf` with the `*/*` lines of `package.license`,
    `package.properties` and `package.accept_restrict` folded in, the environment), the license
    groups, and the `package.mask`, `package.unmask`, `package.keywords`,
    `package.accept_keywords` and `package.license` files of the repositories, the profiles
    and the user, with `package.properties` and `package.accept_restrict`. Stacked as the
    managers stack them, held to their values on every scenario and the live system (no
    fallbacks there). The user's `license_groups` and a repository's `package.unmask` were not
    inputs of the index, so editing them went unnoticed; they are now.
  - 18e2 (done): visibility evaluated from the ledger's entries rather than portage's net lists, each
    mask reason naming the entry that decides it; shadowed as now, the net lists dropped.
    - 18e2a (done): the ledger stacked in C++ as the managers stack it (`stack_visibility`), every
      atom and token with its entry, held to the index's net lists by the shadow binary on every
      scenario and the live system.
    - 18e2b (done): `VersionMasks` reads the stack; the net lists dropped (format 6), but EAPIs
      and ARCH, and kept only in the tests (`builder/tests/managers.py`) as what the stack is held
      to. Output unchanged on the live system's 38,837 versions, at 6% more instructions.
    - 18e2c (done): each mask reason with the entries deciding it, `file:line` in parentheses
      after it (`versions`, the package page): package.mask the line getmaskingreason finds,
      ~arch keyword the ACCEPT_KEYWORDS line, a license, property or restriction the line that
      last refused it (the `-*` a list was pruned after, for one nothing names).
  - 18e3 (done): the check: an entry's effect found by stacking without it; dead, contradicted
    (overridden for everything it matches), redundant (changes nothing on its own), outside
    IUSE, not installed; `egraph config check`, its layout and exit status. Decided with the
    user (2026-10-08): only the user's files under `/etc/portage`; errors (dead, contradicted),
    warnings (changing nothing: outside IUSE, already accepted, masks and unmasks with no
    effect), notes (not installed).
    - 18e3a (done): `egraph config check` with its findings' order, records, linter layout
      (`file:line: severity: atom token: message`, then the counts) and exit status, over no
      checks yet.
    - 18e3b (done): dead and not-installed entries, in every `package.*` file of both
      ledgers and the user's profile: dead matching no ebuild and nothing installed (or not
      parsing), not installed matching no installed package's cp. Held to portage's
      `match_from_list` over every ebuild and installed package, line by line, on every
      scenario and the live system (13 dead and 10 not installed here, in 0.5 s).
    - 18e3c (done): USE: each flag of the user's `package.use` lines (their `*/*` lines and
      the user profile's files too) over the ebuilds of installed cps it matches, stacked
      without that one token (`UseStacker::stack`'s `Omitted`): outside the IUSE of them all,
      or changing nothing for any: contradicted where a later step (a line, the profiles'
      forces and masks) leaves it the other way for each, else already so (naming the step
      that set it) or set again later. Held to portage's USE with the token removed from the
      file on every scenario; 84 findings here in 0.8 s.
    - 18e3d (done): visibility: each token of the user's keyword, license, property and
      restriction lines, and each mask and unmask line as a whole, over the versions of
      installed cps it matches, evaluated without it (`stack_visibility`'s `LeftOut`):
      changing nothing for any (nothing matched needs it, already refused, already masked or
      unmasked, naming the line that did) or a mask a `package.unmask` line undoes for each
      (contradicted). Held to portage's visibility with the token or line removed from the
      file on every scenario; one finding here, the whole check still 0.8 s.
- 18f (done): the configuration check's notice, `check` (`config` was the `._cfg` updates' already):
  every finding counted, errors, warnings and notes by file, dismissed until any finding changes;
  enter in the interface runs `:config check`. Decided with the user (2026-10-08): notes count
  too.

## 19. What-if

Flags and `package.env` toggled in the app, per package or globally, the plan shown changing
(`docs/vision.md`).

Decided with the user (2026-10-08): all in C++ from the USE ledger and its stacking (18), with
the planner's USE changes, so no warm portage configuration in the service; the cps a change
newly reaches are evaluated on request, as a plan's targets are. Accepted changes go to egraph's
own files, `package.use/egraph` and `package.env/egraph` (a global flag as a `*/*` line), never
the user's lines or `make.conf`; a package's toggle names its cp. Installed packages an env
switch would build differently are offered for a rebuild apart, never planned unasked. In the
app, space toggles a flag on a package's USE table, and a what-if page lists the pending
changes (undo, save) and takes typed lines.

- 19a (done): what-if lines as ledger entries where egraph's file sorts among the user's
  (`atom flags`, `flags` as a `*/*` line, `atom envfiles`), each candidate they may change (an
  atom that could match it, a flag in its IUSE) restacked and its dependencies reduced under
  its new USE (`with_what_if`); the global `--use` and `--env` options, which queries and plans
  answer under and actions refuse; every file under `env/` in the ledger, named or not. Held
  to portage's USE with the lines saved, on every scenario. The stacker now looks only at
  entries of the candidate's cp: a global flag tried costs 0.2 to 0.5 s here, `use --all`
  3.2 s rather than 5.2.
- 19b (done): plans with lines tried: what they change rebuilt as with `-U` (unless `-N`), the
  installed packages' `--newuse` flags worked out anew against the changed candidates, the cps
  their new dependencies reach evaluated on request (warned of under `--no-refresh`);
  `--verify`, `--resume-list` and `--requests` refuse them. Held to `emerge -puDU` with the lines
  saved, on every scenario; 0.8 s here for a package's flag, against 0.6 s without. It found
  `-uDN` and `-uDU` never falling back to rebuilding a held-back package's own version, which
  emerge does; fixed first (evaluated store format 12).
- 19c (done): the plan with lines tried ends with what they change against the plan without
  them: `cpv tried added|dropped|changed kind target repo flags` per merge (`tried none` for
  nothing); for people the whole plan, added merges marked `+`, changed `~`, the dropped listed
  dimmed after, and a `Tried:` count. Decided with the user (2026-10-08): the whole plan marked
  rather than the difference alone; trailing rows rather than a field per merge. Held to the
  difference between emerge's plans before and after saving the lines, on every scenario.
- 19d (done): with `--env` lines tried, the installed packages whose own version's ebuild gets
  other env files are listed after the merges (`cpv env before after`), and `--rebuild-env`
  rebuilds them, as emerge `--reinstall-atoms` does (`Targets::reinstall`): emerge never
  rebuilds for an environment alone. Decided with the user (2026-10-08): an option rather than a
  printed command. Held to emerge with the atoms on the ledger and what-if scenarios.
- 19e (done): the interface. Decided with the user (2026-10-08): the what-if page is a top-level page
  after the notices, shown while lines are pending (the first toggle turns to it); space on a
  flag of a package's USE table toggles it for the cp, `*` for every package (`*/*`); the
  installed packages env lines build otherwise are listed there, `r` planning their rebuild.
  - 19e1 (done): a USE section on the package page: each flag of the installed version's IUSE, its
    state, and the ledger entry that last sets it; the env files its own version gets.
  - 19e2 (done): toggles: space and `*` add or drop what-if lines, the stores tried made in
    the background (the cps newly reached evaluated there too, `tui::Trier`) and shown in place
    of the untried, so the sets' plans follow them already; the USE section says what a flag
    was. 2 s here for mpv's flag, with its cps evaluated.
  - 19e3 (done): the set pages plan with the lines tried, marked as 19c's plan: the list's
    rows `+ tried`, `~ tried` or dropped, the plan view's merges `+` or `~`, the dropped after
    them, and a `tried:` count. Each set planned twice in the background, @installed too
    while lines are tried.
  - 19e4 (done): the what-if page: the lines pending, dropped with `x`, undone with `u`, typed
    with `a` (package.use) or `e` (package.env), as they are on a package's page, there naming
    it; the set's plan's `tried:` count; the env rebuilds, `r` planning them.
- 19f (done): saving to egraph's files. Decided with the user (2026-10-08): egraph's own files keep
  one line per atom, a flag's new token replacing its old one (and an env file's), a line left
  empty dropped; where `package.use` (`package.env`) is the user's single file, lines are only
  appended. `egraph --use LINE --env LINE save` writes them, as the what-if page's `s` does
  once its dialog (each file and the lines it gets) is confirmed; both need root, as actions do.
  - 19f1 (done): the files' new text (`saved_text`), and writing them (`write_saved`), each
    through a hidden file beside it, which portage passes over.
  - 19f2 (done): the `save` command; held to portage's USE, emerge's plans and its env
    rebuilds with the files it saves, on every scenario (the what-if tests save through it).
  - 19f3 (done): the what-if page's `s`, through `tui::SavePreviewer` and `tui::SaveWriter`.

## 20. Build knowledge

How long each build takes and what it costs, recorded as each step ends, never dependent on
emerge's files, and every plan given an estimate ("34 rebuilds, about 2 h, 6 GB peak").

Decided with the user (2026-10-08): the history is an append-only JSON-lines file of egraph's
own, `${EROOT}/var/lib/egraph/builds.jsonl`, one record per finished build, pruned to the last
builds of each cp (`build_keep` in `egraph.conf`, 20 by default); a binary format of our own if
that ever grows too slow. `exec` measures each build
in a cgroup of its own (root on cgroup2: the worker moved into a leaf for the build, its
counters read by C++ at each phase), else from the worker's `RUSAGE_CHILDREN` (CPU time, and the
largest single process for memory). Builds by emerge that the monitor or `egraphd` sees through
observability go in too, marked as emerge's, with what it reports. Core first (20a to 20c).

- 20a (done): the record and the file. `exec` records each build as it merges or fails:
  cpv, repository, slot, USE, the env files, the compiler variables (the worker's
  `environment` event), the toolchain's versions, each phase's seconds, the outcome and failing
  phase with its log's path, the run's jobs and the most builds beside it. Each append
  rewrites the file under its directory's lock, pruned to `build_keep` (rather than a
  compaction at the end of a run). `egraph builds [atom]` lists them, as JSON or CSV with
  `--format`. Held to the run's trace, log and vdb entries on a parallel run.
- 20b (done): resources, in four steps.
  - 20b1 (done): from /proc, without root: CPU seconds per phase and per build from the worker's
    waited-for children (`cutime`/`cstime`, which beat rusage: they hold the whole tree, and a
    reused worker's peak cannot be reset), storage IO from its `io`, the peak memory of the
    processes below it sampled each second, and the system's CPU busy share, mean load and PSI
    stall shares over the build.
  - 20b2 (done): a cgroup leaf per build where egraph runs as root on cgroup2, for an exact
    `memory.peak`, `cpu.stat`, `io.stat` and the build's own pressure, through portage's own
    FEATURES=cgroup pointed at egraph's hierarchy (its test needs root, and skips without it).
  - 20b3 (done): sizes: the build directory and image at the end of install, the installed
    size, distfile sizes, fetch time (a phase of its own), and steve's jobs and free tokens.
  - 20b4 (done): emerge's builds, as egraphd sees them in emerge's FEATURES=observability
    snapshots, marked as emerge's and settled by their vdb entries.
- 20c (done): estimates. A package's time from its own builds, scaled for the parallelism it
  gets; a plan's wall time from the schedule run ahead with those times and the jobs (the
  critical path, not the sum), and its peak memory: `updates`, `plan`, `exec` and a whole
  `@world` update say how long they will take, and the build view counts down by time.
  - 20c1 (done): a package's estimate from its latest merged builds (the version's, else the
    cp's): its seconds alone, fetching left out, a build starved beside others on a saturated
    system timed from its CPU seconds and the package's best parallelism; its parallelism, peak
    memory and merge seconds.
  - 20c2 (done): a plan's estimate: `Schedule` run ahead on a clock of its own, the builds
    sharing the cores by their parallelism, from the start or from a run under way; its wall
    time, peak memory and the steps never built here.
  - 20c3 (done): `updates`, `plan`, `install` and `exec` say it.
  - 20c4 (done): the build view counts down by it: exec's status file has the time left,
    and each running build its expected time.
- 20d (done): estimates for a package never built here, from similar ones (build system,
  eclasses, distfile size), and scaled for USE and version.
  - 20d1 (done): the repository index carries each version's eclasses and its distfiles:
    SRC_URI's groups by the conditionals over them, each with its files' bytes from the
    Manifest; egraph sums a version's distfiles under a USE, held to portage's fetch map.
  - 20d2 (done): a cp built here at another version or USE: the builds of the nearest USE
    first, scaled by the distfiles' size.
  - 20d3 (done): a package never built here, from the most similar ones that were (their
    eclasses in common, the rarer weighing more), scaled by the distfiles' size, and counted
    apart as guessed.
- 20e (done): queries and views: a package's last builds as a table and a sparkline ("gcc,
  the last 12 times"), the slowest packages, total build time by week or month, what rebuilds
  most often and why (subslot rebuilds, USE churn), packages that fail now and then, and a
  build that got slower (a toolchain or CFLAGS change, LTO), each a page in the living app.
  - 20e1 (done): why each build ran, in its record: new, an upgrade or downgrade of the version
    it replaced, or a rebuild for USE (with the flags), for a sub-slot (with the merge it was
    for), or a reinstall; from exec's plan, none for emerge's builds.
  - 20e2 (done): `egraph builds` views: the builds as a table, a package's under a sparkline of
    their times, the slowest packages (`--slowest`), and the time spent by week or month
    (`--by`).
  - 20e3 (done): what rebuilds most often and why (`--rebuilds`: reasons, inferred for records
    without one, the flags that flipped, what sub-slot rebuilds were for), packages that fail
    (`--failing`: phases, failures a later build of the version merged past), and builds that
    got slower (`--slower`, by CPU time) with what changed under them.
  - 20e4 (done): the views as pages in the living app: `B` opens the build history, a page per
    view, a line opening its package's builds and then its page.
- 20f (done): advice: a build whose directory will not fit a tmpfs `PORTAGE_TMPDIR` (offer a
  `notmpfs` env), one whose peak memory at these jobs nears what the system has (fewer jobs,
  or steve's memory floor), FEATURES=test's cost per package, a binary package offered when a
  build is long and a binhost has it, a finish time for a run started now.
  - 20f1 (done): a finish time for people, from the estimate and the local clock, and the
    tests' cost: each estimate foretells its test phase, and a plan whose tests take two minutes
    or more names their total and the three costliest (`advice` lines after the estimate's).
  - 20f2 (done): memory: a plan whose peak passes four fifths of the system's memory is told
    the jobs that keep it below, from the estimate run again at fewer, else the build too large
    alone, and steve's `--min-memory-avail` where steve runs with a lower floor.
  - 20f3 (done): tmpfs: each build records its `PORTAGE_TMPDIR`; a package whose build
    directory grew past the size of the tmpfs it builds on, with the env files it builds with
    now, is offered a `notmpfs` env.
  - 20f4 (done): binary packages: a long build a binary package could replace, from the
    local `PKGDIR` and the binhost indexes portage keeps cached (never fetched by egraph), the
    USE matched as portage's binpkg-respect-use matches it.
    - 20f4a (done): the repository index (format 8) lists the binaries those indexes hold,
      read with portage's `PackageIndex`, each with its USE and IUSE and what emerge would
      refuse it for apart from them (changed deps, user patches); a changed index reads its
      source's binaries again alone, and a cp read again its binaries.
    - 20f4b (done): the advice: a planned build of ten minutes or more, with a binary whose
      USE matches as binpkg-respect-use matches it and that nothing else refuses, held to what
      `emerge --pretend --getbinpkg` takes.
- 20g (done): scheduling: among the builds ready at once, the longest first or the critical
  path first, beside emerge's order; a divergence from emerge, so behind an option and
  recorded in `docs/upstream-notes.md`. `exec --order=longest|critical`, the estimate and
  countdown following it, and a plan in emerge's order told of one a tenth and five minutes
  sooner. emerge's stays the default until real histories (20h) show another finishes sooner;
  then it becomes the default.
- 20h (done): importing earlier build times from `emerge.log` (read only, marked as
  imported, coarser), never required. `egraph builds --import`: each compiled build's start,
  build and merge seconds and its session's jobs, origin `emerge.log`, merged into the history
  by start, those it holds already left out; estimates take them only where egraph has no build
  of its own.
- 20i (done): space: what removing a package frees with the orphans it leaves (the vdb's
  SIZE).
  - 20i1 (done): the installed store (format 7) records each package's vdb SIZE.
  - 20i2 (done): `orphans`, `remove` and `deselect` name each package's bytes and, for people,
    their sum; `remove` adds the packages a depclean would take after it (`orphan` lines), the
    world file's atoms that matched only what goes dropped as unmerging drops them, held to the
    orphans emerge's own depclean leaves.
- 20j (done): a GLSA filter in the list (the matching landed in 17e1): `v` shows the
  installed packages GLSAs affect, loading the repository index as the search does, and once
  it is loaded every affected package's line names its GLSAs.

## 21. Upstream work

Dropped (2026-10-13): portage stays portage's. Nothing of egraph or the fork goes upstream, as
speedups, embedding or patches; the portage bugs egraph works around stay recorded in
`docs/upstream-notes.md`, and the fork remains a private reference.

## 22. Portage's tools in egraph's space

`ebuild` (as `egraph-ebuild`, named options, manifests, bumps), the rest of `sys-apps/portage`'s
programs, syncing with its verification (signed Manifests and commits, keys, gpkg
signatures, the privilege drops and sandboxes), the overlapping gentoolkit and portage-utils
tools, and the library underneath, so
that a system runs without portage installed; then egraph moves into `sys-apps`. Sketched in
`docs/vision.md` ("Portage's tools in egraph's space"), mapped out below.
Everthting portage, ported to egraph in a way that doesn't suck.

Mapped out 2026-10-16. Where things stand: of
the sixteen programs `sys-apps/portage` puts on PATH, egraph covers part of `emerge` and
pieces of `glsa-check`, `portageq`, `emaint sync` and `dispatch-conf`; `update`, `install`,
`remove`, `select` and `deselect` still run emerge, `sync` runs emaint, and `exec` runs
portage's `doebuild` and `merge` through the worker. Every builder mode imports portage
(about 7400 lines of builder, much of it on private `config` internals: `_use_manager`,
`_locations_manager`, `_getMissing*`, `_getmaskingstatus`, `_plib_registry`, `_linkmap`).
The rule throughout: portage stays the oracle, each piece held to it in shadow tests, until
the last step drops it to a test dependency.

- 22a (todo): what the stores lack, which most of the tools below need.
  - 22a1: CONTENTS, kept apart from the installed store (124 MB of text on the dev box; an
    interned path tree, measured before it is chosen), refreshed per package as the vdb
    changes: owners, file lists, file counts, file checks, and later native unmerge.
  - 22a2: the repository index gains every version's IUSE and dependencies (today only the
    installed cps' candidates have them), `metadata.xml` (maintainers, upstream, local flag
    descriptions) and `use.desc`, `use.local.desc` and USE_EXPAND descriptions.
  - 22a3: the configuration values tools ask for (`envvar`: DISTDIR, PKGDIR, CONFIG_PROTECT
    and its mask, GENTOO_MIRRORS, the repositories' paths and masters, eclass and license
    paths), in the evaluated store.
- 22b (todo): the read-only tools, mostly over data egraph has; first, as the cheapest.
  - 22b1: `portageq` as an `egraph-portageq` link: its commands and exit codes, held command by
    command to `bin/portageq` on every scenario; the one eclasses and scripts call
    (`has_version`, `best_version`, `best_visible`, `envvar`, `get_repo_path`, `contents`,
    `owners`, `expand_virtual`, `eclass_path`) before the rest.
  - 22b2: equery's and q*'s queries egraph lacks: owners (`belongs`, `qfile`, with orphan
    files), file lists, file checks against CONTENTS' digests and mtimes (`check`,
    `qcheck`), sizes with file counts, flag descriptions in `use`, `metadata.xml` on the page
    and in `search`, the keyword matrix (`eshowkw`, `qkeyword`), dependents among ebuilds
    not installed (`depends -a`), a depth-N tree in the human layout, the ebuild a package
    builds from (`which`), vdb keys (`has`), `qatom`.
  - 22b3: `glsa-check`'s other modes: every GLSA, one in full, `--fix` from the command line,
    and `--inject` (portage's own file; a decision, see below).
  - 22b4: news and elog on the command line: news listed, read and purged as `eselect news`
    does, elog files browsed and deleted as `eread` does; sync history beside `qlop`'s.
- 22c (todo): maintenance, small writes over what egraph knows.
  - 22c1: `eclean`: distfiles and binary packages nothing installed or planned needs, from the
    fetch groups and the binaries section, with eclean's `--deep`-style choices; old kernels'
    sources and builds as `eclean-kernel` finds them, beside 16t's excludes.
  - 22c2: `emaint`: world and vdb checks and fixes, leftover merges, logs, the binhost index,
    package moves (`moveinst`, `movebin`, `fixpackages`, from `profiles/updates`, which
    dynamic deps read already), stale repository revisions.
  - 22c3: `regenworld` from egraph's history (`emerge.log` only when imported).
  - 22c4: `etc-update`, `dispatch-conf`, `archive-conf`: `._cfg` files merged in the living app
    and on the command line, the archive and conf memory kept as dispatch-conf keeps them.
  - 22c5: `env-update`: `profile.env`, `csh.env`, `ld.so.conf` and `ldconfig` (needed before
    exec merges without portage, 22g).
- 22d (todo): the rest of emerge, continuing step 16: `--exclude` (16t, 16y), `--unmerge`,
  `--prune`, `--info`, `--config`, `--fetchonly`, `--emptytree`, `--nodeps`/`--onlydeps`,
  `--changed-deps`, `--rebuild-if-*`, `--newrepo`, `--load-average` for exec, `--with-bdeps`
  on plans, autounmask beyond USE (keywords, masks, licenses), and the binary package options
  (`-k`, `-K`, `-g`, `-G`, `-b`, `-B`, their excludes); then each delegating action moved onto
  `exec`, so none runs emerge.
- 22e (todo): binary packages: reading and writing gpkg and xpak, `quickpkg`, `exec` building
  and taking binaries, `Packages` indexes written, binhosts fetched, `gpkg-sign` and
  signature checks (`BINPKG_GPG_VERIFY`).
- 22f (todo): syncing and its trust chain, native: rsync, git and webrsync per `repos.conf`
  (depth, user, auto-sync), `metadata/timestamp` against stale mirrors, the hooks, signed
  Manifests (gemato's job), git commit signatures, webrsync snapshots' signatures, keys from
  `sec-keys/openpgp-keys-gentoo-release` refreshed over WKD, `usersync`; `emerge-webrsync`
  with it; `emirrordist` last, if ever.
- 22g (todo, the large part): the library, in the order the builder's import loses its uses.
  Each lands in C++ held to portage, as `test_match` and `test_ledger` hold today's pieces
  (atom.cpp, version.cpp, use_reduce.cpp, required_use.cpp, use_stack.cpp,
  visibility_stack.cpp).
  - 22g1: atoms, dependency strings, versions and EAPI rules, everything the builder still
    asks of `portage.dep` (`use_reduce`'s modes, `paren_reduce`, `check_required_use`,
    `match_from_list`, soname deps, `_get_eapi_attrs`).
  - 22g2: the vdb read directly, and `vardb.match`'s semantics (implicit IUSE, USE-dep
    defaults) on it.
  - 22g3: the configuration: `make.conf` and `make.defaults` (bash-style expansion and
    `source`), the profile stack (parents, EAPI, profile formats, portage-1 directories),
    `repos.conf`, `package.*`, USE stacking, use.force and use.mask with their stable
    variants, IUSE_EFFECTIVE, keyword, license, properties and restrict acceptance, masks
    with their reasons, CHOST.
  - 22g4: repositories: md5-cache and layout.conf read directly; metadata generated for
    repositories without a cache, which needs ebuild.sh's sourcing (22h's bash side).
  - 22g5: sets (`sets.conf`, the world files, every set class portage ships), news items
    with their display conditions, GLSA XML, binrepos.conf and `Packages` indexes.
  - 22g6: preserved libraries' registry and the linkage map, with ELF read in C++ (bounds
    checked, as the store is read) in place of scanelf.
- 22h (todo): the executor without portage's Python: portage's bash side (ebuild.sh, the
  phase functions, the helpers, the QA checks) carried as our own copy; phases run with
  egraph answering the IPC (`has_version`, `best_version`); fetching (mirrors,
  `thirdpartymirrors`, FETCHCOMMAND, Manifest hashes); merge and unmerge into the vdb (CONTENTS
  written, config protection, collision protection, preserved libraries, 22c5); locks,
  userpriv, cgroups, and the sandbox (mount namespace and landlock in place of `LD_PRELOAD`).
  Held by building every package both ways and diffing image and vdb entry, as
  `test_worker` does.
- 22i (todo): `ebuild` as `egraph-ebuild`, on 22h: packages named rather than files, named
  options in place of ordered phases, manifests, bumps and keyword edits (`ekeyword`), a
  phase run again on a kept build directory, a shell at the phase that failed, the image
  diffed against what is installed, builds in a throwaway prefix; `egencache` for local
  repositories; pkgcheck where installed.
- 22j (todo): parity: portage a test dependency only; what replaces it as the oracle once it
  is gone (its own test suite run against egraph, PMS tests); eclasses and scripts that call
  `portageq` or `emerge` directly; the package's dependencies; egraph into `sys-apps`.

Decided with the user (2026-10-16):

- Order: egraph's to choose, by what each step unblocks (22a1 and 22b first, then 22c, 22d,
  22g, 22h; 22e and 22f once binaries or native sync are wanted).
- CONTENTS is stored; its size is no concern.
- OpenPGP through gpgme (GnuPG's own library), confined to one source file as os.cpp confines
  the C APIs: gemato, `gpkg-sign` and `git verify-commit` all run GnuPG, so verdicts match
  the oracle's, and signing reaches the keys and smartcards people keep in gpg-agent.
  Sequoia's C interface is abandoned and librnp cannot reach gpg-agent's keys.
- Front ends are `egraph-*` links only (`egraph-portageq`, `egraph-ebuild`), never portage's
  names on PATH. Inside a build, `portageq`, `has_version` and `best_version` are the build
  environment's own helpers (22h), as portage's are, so eclasses never need it on PATH.
- State shared with portage where both write it, so egraph and emerge can each run at any
  time, beside each other: the same files, in the same formats, under the same locks. The
  locks are the critical path: portage takes `fcntl.lockf` (POSIX record locks, which Linux
  keeps apart from `flock`, and drops when any descriptor of the file closes) on
  `.<name>.portage_lockfile` beside what it guards, so egraph's own locks (in os.cpp, before
  any native write) must be the same and outlive no descriptor. Held by tests running egraph
  and emerge at once, as `test_exec_run` runs a concurrent emerge today.
  - Shared: the vdb (its directory lock, per-slot locks, `-MERGING-` entries), the COUNTER in
    `var/cache/edb/counter` (monotonic, under the vdb lock), `preserved_libs_registry`, the
    conf memory (`var/lib/portage/config`), `world` and `world_sets`, news' read lists,
    `glsa_injected`, `/etc/config-archive`, `repo_revisions`, the build and category locks
    under PORTAGE_TMPDIR, the distfile fetch locks, PKGDIR's `Packages`, and env-update's
    outputs (`profile.env`, `csh.env`, `ld.so.conf`, `ld.so.cache`).
  - Avoided, egraph keeping its own: `emerge.log`, `/run/portage`, all of mtimedb (no lock,
    and emerge rewrites the whole file from memory as it exits, so anything else written
    there is lost; egraph keeps its own `ldpath` mtimes and applied `profiles/updates`, and
    package moves applied twice change nothing), and portage's caches
    (`var/cache/edb/dep`, `vdb_metadata.pickle`).
- 16u (done): a slot-operator binding whose USE dependency the new version has no flag for
  (net-libs/nodejs's `>=dev-cpp/simdutf-9.2.1:0/36=[atomic-base64]` once simdutf-9.3.2 dropped
  the flag and moved to 0/37, found on the dev box 2026-10-27) held the update back as a slot
  conflict, and nodejs's ebuild, changed in place to
  `>=dev-cpp/simdutf-9.2.1-r1:=[atomic-base64(+)]`, was then unsatisfied, so `-uDN @world` was
  refused. The binding's own failure no longer counts
  as a conflict beside it, and a merge failing only a binding's USE dependencies breaks it as a
  sub-slot change does, so emerge's rebuild follows (also for a reinstall in the same sub-slot).
  The `dropflag` scenario holds it to emerge.
- 16v (done): with dynamic deps, the dependent's ebuild asking for a newer revision than the one
  installed (nodejs's `-r1`), `-u` (and `-uD` outside the reach) of the bound package alone
  dropped the update for the binding it breaks. emerge's slot conflict between the installed
  version and the merge has no answer in the installed one, which fails that atom, so its
  `_slot_conflict_backtrack_abi` rebuilds the dependent instead; where the installed version
  satisfies every atom, `_solve_non_slot_operator_slot_conflicts` keeps it and the update is
  dropped. A merge whose installed version a kept dependent's run-time atom fails, and the merge
  satisfies, now rebuilds what it breaks the binding of. The `droprev` scenario holds it to emerge.
- 16w (done): a target the plan cannot merge, said plainly (found on the dev box 2026-10-29:
  `install -1 @preserved-rebuild` for kwin-x11-6.7.5-r1, whose ebuild was dropped, and whose
  only successor, -r2, pins `=kde-plasma/*-6.7.5*` against an installed Plasma 6.8.2; emerge
  stops on the slot conflicts, egraph printed "Nothing to merge" and "1 held").
  - A held update an argument names is listed without `--held`, and the run exits non-zero
    as emerge's does; today only those nothing can satisfy are (`held_lines`).
  - Each of the target's own failing atoms names the installed version it would replace and
    the packages whose atoms keep that version, as emerge's conflict output does; today only
    the target and its atoms are printed.
  - A remedy where the held package is an orphan (nothing keeps it): `remove <cpv>`. The
    preserved-libraries notice says the same of a consumer that cannot be rebuilt, rather than
    offering `install -1 @preserved-rebuild`.
  - Done: a set's member the request merges (not `-u`) is an unsatisfied argument, as one named by
    atom, when an installed package's hold keeps its update out (where nothing satisfies a
    dependency emerge keeps the installed version, so it stays held); an unsatisfied atom names the installed version
    it would replace and the packages whose atoms keep it (`conflicts`); an installed package
    nothing keeps, where its update is held or its merge unsatisfied, is offered `egraph remove`
    (`orphan` records), as is a preserved library's orphan consumer, whose notice then offers
    the rebuild only for the others.
- 16y (done): `--exclude` on `updates`, `plan`, `update`, `install` and `exec`, as emerge's: a
  package name or slot atom, wildcards allowed, that the plan neither merges nor replaces
  (`with_exclusions`: matching candidates masked as "exclude option", no pending update or
  rebuild for matching installed packages), passed on to emerge for `--verify`, `install` and
  the resume entry's options. emerge's slot-operator update probe passes over an excluded child,
  so a build-time binding to one rebuilds nothing. `test_verify.py` holds it to emerge on the
  update scenarios.
- 16x (done): the run's display off the TUI, for `exec` (`run_display.cpp`). On a terminal, the
  packages being worked on stay in a region at the bottom, a line each updated in place, cut to
  the width; a package that finishes (merged, uninstalled, failed, skipped) leaves it and its
  last line stays above; a totals line beneath holds done of total, failures, elapsed and the
  estimate left. Off a terminal, or with a script layout, the lines are those it always printed.
  `install` shows emerge's own output, which egraph does not redraw.
- 16z (done): a run in a snapshot (`exec --snapshot`), so a plan that fails or leaves the
  system half-upgraded never touches it (found on the dev box 2026-11-04: `llvm-23.1.5` merged
  while `ld.lld` stayed 23.1.4 against the new same-soname `libLLVM.so.23.1`, which crashed, and
  `clang-23.1.5-r1`'s build with it; emerge orders the same, through a test-dependency cycle
  between `clang` and `lld`).
  - The run's root is a snapshot of `/`, entered by the workers (a mount namespace and chroot,
    behind `src/os.cpp`): every merge of the plan really happens there, with its phases, vdb,
    `ld.so.cache` and `eselect` state, so a later build sees what emerge would give it. Outside
    it, bind-mounted writable: distfiles, `PORTAGE_TMPDIR`, ccache and `/run`; the repositories
    read-only. `egraph-build` runs from the snapshot's own copy.
  - Each package's built image and vdb entry are kept as it merges in the snapshot (portage's
    own merge API through the worker, not a new format; shares its storage with 22e).
  - When every step is done, the images merge into the real root in plan order: its phases run
    again, config protection and collisions apply, and what changed outside meanwhile is kept.
    No compiling then. The snapshot is deleted after a failure, a stop and a success alike.
  - After a failure, the saved images of what built are offered to the next run (`--resume`), so
    nothing is compiled twice; `--keep-going` skips as today and the replay merges the rest.
  - A snapshot backend is one interface; btrfs first (`btrfs subvolume snapshot`, read-write,
    nested subvolumes left out, as the filesystem does), others later. The dev box: `/` is the
    subvolume `Root`, with `/var/db`, `/var/cache` and `/var/tmp` inside it, so the repositories
    and distfiles come with the snapshot for free but what the run fetches must be written
    through the bind mounts; its nested `home/Fester`, `srv` and `var/lib/{portables,machines}`
    appear empty in it, and `Applications`, `Games` and `Development` are separate subvolumes.
    Space: the snapshot costs what the run replaces, plus the images; the plan's estimate
    says so, and the run refuses when the free space cannot hold it.
  - Tests: a playground on a btrfs loop image (skipped without btrfs and root) with a
    same-soname library upgrade, held to `egraph exec` without a snapshot for the resulting
    system, and to emerge's for a failed run leaving the root untouched.
  - Configured in `egraph.conf` as `snapshot = off | auto | on` (default off, as portage runs);
    `auto` snapshots where `/` is a snapshottable subvolume, the run is root and the space
    fits, else runs plainly and says so; `on` fails rather than fall back; `exec --snapshot`
    and `--no-snapshot` decide one run. Making `auto` the default is a later change of the
    setting's default, once it has run on the dev box.
  - Steps, decided with the user (2026-11-12): images are binary packages, portage's own
    format (FEATURES=buildpkg into the run's own PKGDIR, merged into the real root as `emerge
    -K` merges), shared with 22e; the root-only tests skip without root, btrfs and a loop
    device, run by hand before a release.
    - 16z1: `exec --snapshot` and `--no-snapshot`, and the decision (`snapshot::decide`): off,
      on (refused, saying why, where `/` is no subvolume, the run is not root, or the space
      does not fit) or auto (plain then, saying why); the space twice what the merges install.
    - 16z2: the workers confined: each starts through a hidden egraph mode (`os::enter`): a
      mount namespace of its own, the bind mounts, and a chroot into the snapshot.
    - 16z3: the worker keeps each build's binary package, and merges a kept one into the real
      root on request.
    - 16z4: exec in the snapshot: created, the plan run inside, replayed into the real root in
      plan order on success, deleted either way.
    - 16z5: `--resume` takes the kept binary packages.
    - 16z6: the btrfs loop-image test, the documentation.
  - Landed (2026-11-12) otherwise than planned in three ways. The snapshot is of EROOT, not
    only `/`: for `/` the workers chroot into it, for a prefix or another `--root` it is bound
    over the target in their namespace. Root or the subvolume's owner may take it: btrfs lets
    an owner snapshot a subvolume, the workers enter a user namespace of their own first when
    not root, and the subvolume check is the filesystem type and inode 256 rather than
    `btrfs subvolume show` (which needs root); a snapshot `btrfs subvolume delete` will not
    remove is removed as a tree. So the end-to-end tests (`test_snapshot_run.py`, a playground
    turned into a subvolume under `EGRAPH_BTRFS_TMPDIR`, else `/var/tmp`) run unprivileged
    wherever user namespaces and btrfs allow, and skip elsewhere, CI among them; no loop image
    is needed. Also bound: `PORTAGE_LOGDIR`, the elog summary's directory, the packages
    directory, and egraph-build's and portage's own directories when on another volume than
    `/` (a development tree). The log has each merge in the snapshot and then into the root,
    the run's end counting the root's. Open: a run on the live `/` as root is checked by hand.
