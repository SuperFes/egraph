"""Throwaway installed systems, as ResolverPlayground keyword arguments.

Every comparative test runs against every scenario, so a case added here is
checked against portage by every query at once.
"""

# Installed versions of dev-libs/v in the atoms scenario.
ATOM_VERSIONS = (
    "0.9",
    "1",
    "1.0",
    "1.0-r1",
    "1.0.0",
    "1.00",
    "1.01",
    "1.02",
    "1.1",
    "1.10",
    "1.0a",
    "1.0_alpha",
    "1.0_beta2",
    "1.0_pre",
    "1.0_rc1",
    "1.0_p1",
    "1.0_p1_alpha",
    "2.0-r2",
    "10",
    "20260101",
)

# The waits scenario's installed top-1 keeps every package top-2 goes deep into, and via the ||
# alternative top-2 chooses for being in the graph.
TOP_1 = "dev-libs/b dev-libs/d dev-libs/i dev-libs/r dev-libs/post app-misc/via"

# The ledger scenario's app-misc/a: a flag per source of a flag's state.
LEDGER_IUSE = " ".join(
    (
        "+idefault pdefault pminus pmask umask pforce pkgflag masked conf glob user slotflag",
        "exact more ranged stableflag stablemasked stableforced repoforced +repomasked",
        "video_cards_vesa video_cards_intel video_cards_radeon video_cards_nvidia",
        "linguas_en linguas_de",
    )
)

SCENARIOS = {
    # The fork's _InstalledGraph test system.
    "reference": {
        "installed": {
            "app-misc/root-1": {
                "EAPI": "8",
                "IUSE": "flag",
                "USE": "flag",
                "RDEPEND": "dev-libs/lib:1 || ( dev-libs/alt-a dev-libs/alt-b )",
                "DEPEND": "flag? ( dev-libs/cond ) !flag? ( dev-libs/nocond )",
                "REQUIRES": "x86_64: libz.so.1",
            },
            "app-misc/user-1": {"EAPI": "8", "RDEPEND": ">=app-misc/root-1"},
            "app-misc/old-1": {"EAPI": "8"},
            "app-misc/bad-1": {"EAPI": "8", "RDEPEND": "|| ( dev-libs/lib"},
            "dev-libs/lib-1": {
                "EAPI": "8",
                "SLOT": "1/1.2",
                "RDEPEND": "!app-misc/old",
            },
            "dev-libs/lib-2": {"EAPI": "8", "SLOT": "2"},
            "dev-libs/alt-a-1": {"EAPI": "8"},
            "dev-libs/cond-1": {"EAPI": "8"},
            "dev-libs/nocond-1": {"EAPI": "8"},
            "sys-libs/zlib-1": {"EAPI": "8", "PROVIDES": "x86_64: libz.so.1"},
        },
        "world": ["app-misc/root", "app-misc/user"],
    },
    # USE dependencies, including (+)/(-) defaults for flags missing from IUSE.
    "use-deps": {
        "world": ["app-misc/a"],
        "installed": {
            "dev-libs/lib-1": {"EAPI": "8", "IUSE": "ssl +gtk", "USE": "ssl"},
            "app-misc/a-1": {
                "EAPI": "8",
                "IUSE": "ssl gtk",
                "USE": "ssl",
                "RDEPEND": " ".join(
                    (
                        "dev-libs/lib[ssl]",
                        "dev-libs/lib[gtk]",
                        "dev-libs/lib[-gtk]",
                        "dev-libs/lib[qt(+)]",
                        "dev-libs/lib[qt(-)]",
                        "dev-libs/lib[-qt(-)]",
                        "dev-libs/lib[ssl?]",
                        "dev-libs/lib[gtk?]",
                        "dev-libs/lib[ssl=]",
                        "dev-libs/lib[gtk=]",
                        "dev-libs/lib[!gtk?]",
                    )
                ),
            },
        },
    },
    # Slots, sub-slots and the slot operators as the vdb records them after a merge.
    "slots": {
        "world": ["app-misc/a"],
        "installed": {
            "dev-libs/lib-1.2": {"EAPI": "8", "SLOT": "1/1.2"},
            "dev-libs/lib-2.0": {"EAPI": "8", "SLOT": "2/2.0"},
            "app-misc/a-1": {
                "EAPI": "8",
                "RDEPEND": " ".join(
                    (
                        "dev-libs/lib:1",
                        "dev-libs/lib:2/2.0=",
                        "dev-libs/lib:1/1.1=",
                        "dev-libs/lib:*",
                        ">=dev-libs/lib-2",
                        "=dev-libs/lib-1*",
                        "~dev-libs/lib-2.0",
                        "dev-libs/lib:3",
                    )
                ),
            },
        },
    },
    # || groups: nested, with all-of alternatives, and with nothing satisfied.
    "any-of": {
        "world": ["app-misc/x", "app-misc/y", "app-misc/z"],
        "installed": {
            "dev-libs/a-1": {"EAPI": "8"},
            "dev-libs/b-1": {"EAPI": "8"},
            "dev-libs/c-1": {"EAPI": "8"},
            "app-misc/x-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( ( dev-libs/a dev-libs/missing ) dev-libs/b )",
                "DEPEND": "|| ( dev-libs/gone || ( dev-libs/c dev-libs/a ) )",
                "BDEPEND": "|| ( dev-libs/nothing-a dev-libs/nothing-b )",
                "PDEPEND": "dev-libs/absent !!dev-libs/c",
            },
            # A || group emptied by USE: never satisfied from EAPI 7, dropped before.
            "app-misc/y-1": {
                "EAPI": "8",
                "IUSE": "u",
                "DEPEND": "|| ( u? ( dev-libs/a ) )",
            },
            "app-misc/z-1": {
                "EAPI": "6",
                "IUSE": "u",
                "DEPEND": "|| ( u? ( dev-libs/a ) )",
            },
        },
    },
    # Atom matching: every version shape portage orders, sub-slots, and USE dependencies with
    # defaults against both kinds of implicit IUSE (EAPI 4 patterns, EAPI 8 IUSE_EFFECTIVE).
    # No world file, which depclean refuses to work without.
    "atoms": {
        "user_config": {
            "make.conf": [
                'IUSE_IMPLICIT="prefix"',
                'USE_EXPAND="ELIBC KERNEL"',
                'USE_EXPAND_HIDDEN="ELIBC KERNEL"',
                'USE_EXPAND_IMPLICIT="ARCH ELIBC"',
                'USE_EXPAND_UNPREFIXED="ARCH"',
                'USE_EXPAND_VALUES_ARCH="x86 amd64"',
                'USE_EXPAND_VALUES_ELIBC="glibc musl"',
            ],
            "package.use": ["app-misc/u8 a"],
        },
        # The installed versions' own ebuilds, for matching ebuilds with the USE they would get.
        "ebuilds": {
            **{
                f"dev-libs/v-{version}": {"EAPI": "8", "SLOT": str(slot)}
                for slot, version in enumerate(ATOM_VERSIONS)
            },
            "app-misc/s-1": {"EAPI": "8", "SLOT": "1/1.5"},
            "app-misc/s-2": {"EAPI": "8", "SLOT": "2/2.0"},
            "app-misc/u4-1": {"EAPI": "4", "IUSE": "a +b"},
            "app-misc/u8-1": {"EAPI": "8", "IUSE": "a +b"},
        },
        "installed": {
            **{
                f"dev-libs/v-{version}": {"EAPI": "8", "SLOT": str(slot)}
                for slot, version in enumerate(ATOM_VERSIONS)
            },
            "app-misc/s-1": {"EAPI": "8", "SLOT": "1/1.5"},
            "app-misc/s-2": {"EAPI": "8", "SLOT": "2/2.0"},
            "app-misc/u4-1": {"EAPI": "4", "IUSE": "a +b", "USE": "a elibc_glibc x86"},
            "app-misc/u8-1": {
                "EAPI": "8",
                "IUSE": "a +b",
                "USE": "a elibc_glibc x86 amd64 stray",
            },
        },
    },
    # Root sets and what depclean keeps: world with a nested user set, @system and @profile
    # from the profile, several slots under one atom, || choices, and a cycle nothing needs.
    "roots": {
        "repo_configs": {
            "test_repo": {"layout.conf": ["profile-formats = profile-set"]}
        },
        "profile": {"packages": ["*sys-apps/base", "app-misc/prof"]},
        "sets": {"myset": ["app-misc/set-member"]},
        "world": ["app-misc/world", "sys-kernel/sources"],
        "world_sets": ["@myset"],
        "installed": {
            "app-misc/world-1": {
                "EAPI": "8",
                "RDEPEND": "dev-libs/a virtual/v dev-libs/impl-b",
                "DEPEND": "dev-libs/build-only",
                "BDEPEND": "dev-util/tool",
            },
            "dev-libs/a-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/alt-x dev-libs/alt-y )",
            },
            "dev-libs/alt-x-1": {"EAPI": "8"},
            "dev-libs/alt-y-1": {"EAPI": "8"},
            "virtual/v-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/impl-a dev-libs/impl-b )",
            },
            "dev-libs/impl-a-1": {"EAPI": "8"},
            "dev-libs/impl-b-1": {"EAPI": "8"},
            "dev-libs/build-only-1": {"EAPI": "8"},
            "dev-util/tool-1": {"EAPI": "8"},
            "sys-apps/base-1": {"EAPI": "8", "RDEPEND": "sys-libs/core"},
            "sys-libs/core-1": {"EAPI": "8"},
            "app-misc/prof-1": {"EAPI": "8"},
            "app-misc/set-member-1": {"EAPI": "8"},
            "sys-kernel/sources-1": {"EAPI": "8", "SLOT": "1"},
            "sys-kernel/sources-2": {"EAPI": "8", "SLOT": "2"},
            "app-misc/orphan-1": {"EAPI": "8", "RDEPEND": "dev-libs/orphan-dep"},
            "dev-libs/orphan-dep-1": {"EAPI": "8"},
            "dev-libs/cycle-a-1": {"EAPI": "8", "RDEPEND": "dev-libs/cycle-b"},
            "dev-libs/cycle-b-1": {"EAPI": "8", "RDEPEND": "dev-libs/cycle-a"},
        },
    },
    # An installed package whose ebuild has since dropped a dependency. depclean re-reads it from
    # the ebuild (--dynamic-deps, on by default); egraph keeps what the vdb recorded.
    "dynamic-deps": {
        "world": ["app-misc/dyn"],
        "ebuilds": {"app-misc/dyn-1": {"EAPI": "8", "KEYWORDS": "x86"}},
        "installed": {
            "app-misc/dyn-1": {"EAPI": "8", "RDEPEND": "dev-libs/dep"},
            "dev-libs/dep-1": {"EAPI": "8"},
        },
    },
    # Sonames across multilib categories.
    "sonames": {
        "world": ["app-misc/tool", "app-misc/nocategory"],
        "installed": {
            "sys-libs/zlib-1": {
                "EAPI": "8",
                "PROVIDES": "x86_32: libz.so.1 x86_64: libz.so.1",
            },
            "dev-libs/openssl-3": {
                "EAPI": "8",
                "PROVIDES": "x86_64: libssl.so.3 libcrypto.so.3",
                "REQUIRES": "x86_64: libz.so.1",
            },
            "app-misc/tool-1": {
                "EAPI": "8",
                "REQUIRES": "x86_32: libz.so.1 x86_64: libssl.so.3 libgone.so.1",
            },
            "app-misc/nocategory-1": {"EAPI": "8", "REQUIRES": "libz.so.1"},
        },
    },
    # The repository side: ebuilds that changed under installed packages, versions masked by
    # keyword, package.mask and license, a package that moved, and a USE default that changed.
    "repository": {
        "world": ["app-misc/dyn", "app-misc/slotop", "app-misc/gone", "app-misc/flags"],
        "ebuilds": {
            # The dependency changed without a revision bump.
            "app-misc/dyn-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "RDEPEND": "dev-libs/new",
            },
            "dev-libs/new-1": {"EAPI": "8", "KEYWORDS": "x86"},
            # Built against lib:1; the ebuild's := keeps what it was built with.
            "app-misc/slotop-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "RDEPEND": "dev-libs/lib:=",
            },
            "dev-libs/lib-1": {"EAPI": "8", "KEYWORDS": "x86", "SLOT": "1/1"},
            "dev-libs/lib-2": {"EAPI": "8", "KEYWORDS": "x86", "SLOT": "2/2"},
            "dev-libs/lib-2.1": {"EAPI": "8", "KEYWORDS": "x86", "SLOT": "2/2.1"},
            # A newer version, but only on the testing keyword.
            "app-misc/testing-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/testing-2": {"EAPI": "8", "KEYWORDS": "~x86"},
            # The installed version is now in package.mask.
            "app-misc/masked-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/masked-2": {"EAPI": "8", "KEYWORDS": "x86"},
            # The only version, in package.mask: kept, and warned of.
            "app-misc/pinned-1": {"EAPI": "8", "KEYWORDS": "x86"},
            # A license nobody accepted.
            "app-misc/eula-1": {"EAPI": "8", "KEYWORDS": "x86", "LICENSE": "EULA"},
            "app-misc/newname-1": {"EAPI": "8", "KEYWORDS": "x86"},
            # new is on by default now; old was on when it was built.
            "app-misc/flags-1": {"EAPI": "8", "KEYWORDS": "x86", "IUSE": "+new old"},
            # A second repository: one package only there, and one version in both.
            "app-misc/over-1::overlay": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/over-2::overlay": {"EAPI": "8", "KEYWORDS": "x86"},
            "dev-libs/new-1::overlay": {"EAPI": "8", "KEYWORDS": "x86"},
            # A category nothing installed is in.
            "www-apps/unused-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "RDEPEND": "www-apps/helper",
            },
            "www-apps/helper-1": {"EAPI": "8", "KEYWORDS": "x86"},
        },
        "installed": {
            "app-misc/dyn-1": {"EAPI": "8", "RDEPEND": "dev-libs/old"},
            "dev-libs/old-1": {"EAPI": "8"},
            "dev-libs/new-1": {"EAPI": "8"},
            "app-misc/slotop-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib:1/1="},
            "dev-libs/lib-1": {"EAPI": "8", "SLOT": "1/1"},
            "dev-libs/lib-2": {"EAPI": "8", "SLOT": "2/2"},
            "app-misc/testing-1": {"EAPI": "8"},
            "app-misc/masked-2": {"EAPI": "8"},
            "app-misc/eula-1": {"EAPI": "8", "LICENSE": "EULA"},
            "app-misc/pinned-1": {"EAPI": "8"},
            # Gone from the repository, and depending on a package that moved since.
            "app-misc/gone-1": {"EAPI": "8", "RDEPEND": "app-misc/oldname"},
            "app-misc/newname-1": {"EAPI": "8"},
            "app-misc/flags-1": {"EAPI": "8", "IUSE": "+new old", "USE": "old"},
            "app-misc/over-1::overlay": {"EAPI": "8"},
        },
        "user_config": {
            "package.mask": (
                "# A Developer <dev@example.org> (2026-10-02)",
                "# Masked for testing.",
                "=app-misc/masked-2",
                "=app-misc/pinned-1",
            ),
            "make.conf": ('ACCEPT_LICENSE="* -EULA"',),
        },
        # Written to the repository's profiles/updates by the fixtures.
        "updates": {"1Q-2026": ("move app-misc/oldname app-misc/newname",)},
    },
    # An update a dependent holds back, while its own version's ebuild now builds with another
    # USE: -uDN and -uDU fall back to rebuilding that version.
    "held-rebuild": {
        "bounded": True,
        "world": ["app-misc/kept", "app-misc/keeper"],
        "ebuilds": {
            "app-misc/kept-1": {"EAPI": "8", "KEYWORDS": "x86", "IUSE": "+a"},
            "app-misc/kept-2": {"EAPI": "8", "KEYWORDS": "x86", "IUSE": "+a"},
            "app-misc/keeper-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "RDEPEND": "<app-misc/kept-2",
            },
        },
        "installed": {
            "app-misc/kept-1": {"EAPI": "8", "IUSE": "a"},
            "app-misc/keeper-1": {"EAPI": "8", "RDEPEND": "<app-misc/kept-2"},
        },
    },
    # A flag that, tried, pulls in cps no store evaluated: the what-if evaluates them on request.
    "what-if": {
        "world": ["app-misc/site"],
        "ebuilds": {
            "app-misc/site-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "web",
                "RDEPEND": "web? ( www-apps/server )",
            },
            "www-apps/server-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "RDEPEND": "www-apps/lib",
            },
            "www-apps/lib-1": {"EAPI": "8", "KEYWORDS": "x86"},
        },
        "installed": {"app-misc/site-1": {"EAPI": "8", "IUSE": "web"}},
    },
    # Installed dependents whose atoms reject an update's target: a version bound with a lower
    # version to fall back to, one without, a glob, a sub-slot pinned and one under a slot
    # operator, a USE dependency against a --newuse rebuild, a bound inside ||, a bound only the
    # installed build had, a bound held by a package nothing in world needs, and a bound in the
    # ebuild a slot-operator rebuild would use, which also holds another dependent's update.
    "bounds": {
        # Installed dependents hold updates back, which the builder's targets leave to queries.
        "bounded": True,
        "world": [
            "app-misc/pylint",
            "app-misc/qemu",
            "app-misc/mesa",
            "app-misc/comp",
            "app-misc/kwin",
            "app-misc/keyring",
            "app-misc/either",
            "app-misc/dynamic",
            "app-misc/skin",
            "app-misc/effects",
            "app-misc/sdk",
            "app-misc/tls",
        ],
        "ebuilds": {
            "app-misc/pylint-1": {"EAPI": "8", "RDEPEND": "<dev-libs/astroid-4.1"},
            "dev-libs/astroid-4.0.4": {"EAPI": "8"},
            "dev-libs/astroid-4.0.5": {"EAPI": "8"},
            "dev-libs/astroid-4.3.2": {"EAPI": "8"},
            "app-misc/qemu-1": {"EAPI": "8", "RDEPEND": "~dev-libs/edk2-202408"},
            "dev-libs/edk2-202408": {"EAPI": "8"},
            "dev-libs/edk2-202608": {"EAPI": "8"},
            "app-misc/mesa-1": {"EAPI": "8", "RDEPEND": "=dev-libs/libclc-22*"},
            "dev-libs/libclc-22.1.8": {"EAPI": "8"},
            "dev-libs/libclc-22.1.9": {"EAPI": "8"},
            "dev-libs/libclc-23.1.2": {"EAPI": "8"},
            "app-misc/comp-1": {"EAPI": "8", "RDEPEND": "dev-libs/pinned:0/3"},
            "dev-libs/pinned-0.3": {"EAPI": "8", "SLOT": "0/3"},
            "dev-libs/pinned-0.4": {"EAPI": "8", "SLOT": "0/4"},
            "app-misc/kwin-1": {"EAPI": "8", "RDEPEND": "dev-libs/bound:="},
            "dev-libs/bound-0.3": {"EAPI": "8", "SLOT": "0/3"},
            "dev-libs/bound-0.4": {"EAPI": "8", "SLOT": "0/4"},
            "app-misc/keyring-1": {"EAPI": "8", "RDEPEND": "dev-libs/gcr[gtk]"},
            "dev-libs/gcr-1": {"EAPI": "8", "IUSE": "gtk"},
            "app-misc/either-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( <dev-libs/alt-2 dev-libs/other )",
            },
            "dev-libs/alt-1": {"EAPI": "8"},
            "dev-libs/alt-2": {"EAPI": "8"},
            "dev-libs/other-1": {"EAPI": "8"},
            "app-misc/dynamic-1": {"EAPI": "8", "RDEPEND": "dev-libs/dyn"},
            "dev-libs/dyn-1": {"EAPI": "8"},
            "dev-libs/dyn-2": {"EAPI": "8"},
            "app-misc/stray-1": {"EAPI": "8", "RDEPEND": "<dev-libs/lone-2"},
            "dev-libs/lone-1": {"EAPI": "8"},
            "dev-libs/lone-2": {"EAPI": "8"},
            "app-misc/skin-1": {
                "EAPI": "8",
                "RDEPEND": "<app-misc/rgb-1 app-misc/rgb:=",
            },
            "app-misc/effects-1": {"EAPI": "8", "RDEPEND": "app-misc/rgb:="},
            "app-misc/effects-2": {"EAPI": "8", "RDEPEND": ">=app-misc/rgb-1:="},
            "app-misc/rgb-1_rc3": {"EAPI": "8", "SLOT": "0/rc3"},
            "app-misc/rgb-1": {"EAPI": "8", "SLOT": "0/1"},
            "app-misc/sdk-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/ssl-compat:3 dev-libs/ssl:0/3 )",
            },
            "app-misc/tls-1": {"EAPI": "8", "RDEPEND": "dev-libs/ssl:="},
            "app-misc/tls-2": {"EAPI": "8", "RDEPEND": "dev-libs/ssl:="},
            "dev-libs/ssl-3": {"EAPI": "8", "SLOT": "0/3"},
            "dev-libs/ssl-4": {"EAPI": "8", "SLOT": "0/4"},
            "dev-libs/ssl-compat-3": {"EAPI": "8", "SLOT": "3"},
        },
        "installed": {
            "app-misc/pylint-1": {"EAPI": "8", "RDEPEND": "<dev-libs/astroid-4.1"},
            "dev-libs/astroid-4.0.4": {"EAPI": "8"},
            "app-misc/qemu-1": {"EAPI": "8", "RDEPEND": "~dev-libs/edk2-202408"},
            "dev-libs/edk2-202408": {"EAPI": "8"},
            "app-misc/mesa-1": {"EAPI": "8", "RDEPEND": "=dev-libs/libclc-22*"},
            "dev-libs/libclc-22.1.8": {"EAPI": "8"},
            "app-misc/comp-1": {"EAPI": "8", "RDEPEND": "dev-libs/pinned:0/3"},
            "dev-libs/pinned-0.3": {"EAPI": "8", "SLOT": "0/3"},
            "app-misc/kwin-1": {"EAPI": "8", "RDEPEND": "dev-libs/bound:0/3="},
            "dev-libs/bound-0.3": {"EAPI": "8", "SLOT": "0/3"},
            "app-misc/keyring-1": {"EAPI": "8", "RDEPEND": "dev-libs/gcr[gtk]"},
            "dev-libs/gcr-1": {"EAPI": "8", "IUSE": "gtk", "USE": "gtk"},
            "app-misc/either-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( <dev-libs/alt-2 dev-libs/other )",
            },
            "dev-libs/alt-1": {"EAPI": "8"},
            "app-misc/dynamic-1": {"EAPI": "8", "RDEPEND": "<dev-libs/dyn-2"},
            "dev-libs/dyn-1": {"EAPI": "8"},
            "app-misc/stray-1": {"EAPI": "8", "RDEPEND": "<dev-libs/lone-2"},
            "dev-libs/lone-1": {"EAPI": "8"},
            "app-misc/skin-1": {
                "EAPI": "8",
                "RDEPEND": "<app-misc/rgb-1 app-misc/rgb:0/rc3=",
            },
            "app-misc/effects-1": {"EAPI": "8", "RDEPEND": "app-misc/rgb:0/rc3="},
            "app-misc/rgb-1_rc3": {"EAPI": "8", "SLOT": "0/rc3"},
            "app-misc/sdk-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/ssl-compat:3 dev-libs/ssl:0/3 )",
            },
            "app-misc/tls-1": {"EAPI": "8", "RDEPEND": "dev-libs/ssl:0/3="},
            "dev-libs/ssl-3": {"EAPI": "8", "SLOT": "0/3"},
        },
    },
    # Dependencies behind flags the installed build left off: nested, negated, inside and around
    # ||, on a use-masked and a use-forced flag, on an arch flag, behind a contradiction, already
    # depended on, not installed, and one whose USE dependency follows the flag. x86 is implicit,
    # as the arch is in a real profile: the ebuild would be invalid otherwise.
    "possible": {
        "world": ["app-misc/host"],
        "user_config": {
            "make.conf": [
                'USE_EXPAND_IMPLICIT="ARCH"',
                'USE_EXPAND_UNPREFIXED="ARCH"',
                'USE_EXPAND_VALUES_ARCH="x86 amd64"',
            ],
        },
        "ebuilds": {
            "app-misc/host-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "a b c doc minimal masked forced",
                "RDEPEND": " ".join(
                    (
                        "dev-libs/always",
                        "a? ( dev-libs/x dev-libs/always )",
                        "a? ( b? ( dev-libs/y ) )",
                        "a? ( b? ( c? ( dev-libs/deep ) ) )",
                        "!minimal? ( dev-libs/z )",
                        "|| ( dev-libs/w a? ( dev-libs/v ) )",
                        "a? ( || ( dev-libs/w2 dev-libs/v2 ) )",
                        "masked? ( dev-libs/m )",
                        "!forced? ( dev-libs/f )",
                        "!x86? ( dev-libs/arch )",
                        "a? ( !a? ( dev-libs/never ) )",
                        "b? ( dev-libs/absent )",
                        "doc? ( dev-libs/lib[doc?] )",
                        "a? ( !dev-libs/blocked )",
                    )
                ),
                "DEPEND": "doc? ( dev-libs/x )",
            },
        },
        "installed": {
            "app-misc/host-1": {
                "EAPI": "8",
                "IUSE": "a b c doc minimal masked forced",
                "USE": "forced minimal x86",
                "RDEPEND": "dev-libs/always dev-libs/w",
            },
            **{
                f"dev-libs/{name}-1": {"EAPI": "8"}
                for name in (
                    "always",
                    "x",
                    "y",
                    "deep",
                    "z",
                    "w",
                    "v",
                    "w2",
                    "v2",
                    "m",
                    "f",
                    "arch",
                    "never",
                    "blocked",
                )
            },
            "dev-libs/lib-1": {"EAPI": "8", "IUSE": "doc", "USE": "doc"},
        },
        "profile": {
            "package.use.mask": ("app-misc/host masked",),
            "package.use.force": ("app-misc/host forced",),
        },
    },
    # Installed packages masked by their own metadata (a keyword no longer accepted): depclean
    # takes one as unavailable unless an ebuild of its version is visible, so a || group passes
    # over it, and among several installed matches an atom selects an unmasked one.
    "masked-installed": {
        "world": ["app-misc/top"],
        "ebuilds": {"dev-libs/stale-1": {"EAPI": "8", "KEYWORDS": "x86"}},
        "installed": {
            "app-misc/top-1": {
                "EAPI": "8",
                "RDEPEND": " ".join(
                    (
                        "|| ( dev-libs/gone dev-libs/kept )",
                        "|| ( dev-libs/stale dev-libs/spare )",
                        "dev-libs/multi",
                    )
                ),
            },
            "dev-libs/gone-1": {"EAPI": "8", "KEYWORDS": "~x86"},
            "dev-libs/kept-1": {"EAPI": "8"},
            "dev-libs/stale-1": {"EAPI": "8", "KEYWORDS": "~x86"},
            "dev-libs/spare-1": {"EAPI": "8"},
            "dev-libs/multi-1": {"EAPI": "8", "SLOT": "1"},
            "dev-libs/multi-2": {"EAPI": "8", "SLOT": "2", "KEYWORDS": "~x86"},
        },
    },
    # What emerge -u @installed would change, with and without --newuse or --changed-use: an
    # upgrade, a revision, newer slots beside installed ones, a testing version, masked installed
    # versions with a newer and with only an older visible one, a newer installed version whose
    # ebuild is gone, an ebuild left in another repository, one version in two repositories,
    # an upgrade that also changes USE, and every way a flag can differ from its installed build.
    "updates": {
        "world": [
            "app-misc/up",
            "app-misc/rev",
            "dev-libs/slotted:1",
            "dev-libs/slotted:2",
            "app-misc/testing",
            "app-misc/past",
            "app-misc/down",
            "app-misc/gone",
            "app-misc/moved",
            "app-misc/twin",
            "app-misc/both",
            "app-misc/use",
            "app-misc/iuse",
        ],
        "ebuilds": {
            "app-misc/up-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/up-2": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/rev-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/rev-1-r1": {"EAPI": "8", "KEYWORDS": "x86"},
            "dev-libs/slotted-1": {"EAPI": "8", "KEYWORDS": "x86", "SLOT": "1"},
            "dev-libs/slotted-1.1": {"EAPI": "8", "KEYWORDS": "x86", "SLOT": "1"},
            "dev-libs/slotted-2": {"EAPI": "8", "KEYWORDS": "x86", "SLOT": "2"},
            "dev-libs/slotted-3": {"EAPI": "8", "KEYWORDS": "x86", "SLOT": "3"},
            "app-misc/testing-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/testing-2": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/past-2": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/past-3": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/down-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/down-2": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/gone-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/moved-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/twin-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/both-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/both-2": {"EAPI": "8", "KEYWORDS": "x86", "IUSE": "+extra"},
            "app-misc/use-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "+new_on new_off new_masked +turned_on turned_off +same",
            },
            "app-misc/iuse-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "new_off new_masked",
            },
            "app-misc/only-1::overlay": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/twin-1::overlay": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "+extra",
            },
        },
        "installed": {
            "app-misc/up-1": {"EAPI": "8"},
            "app-misc/rev-1": {"EAPI": "8"},
            "dev-libs/slotted-1": {"EAPI": "8", "SLOT": "1"},
            "dev-libs/slotted-2": {"EAPI": "8", "SLOT": "2"},
            "app-misc/testing-1": {"EAPI": "8"},
            "app-misc/past-2": {"EAPI": "8"},
            "app-misc/down-2": {"EAPI": "8"},
            "app-misc/gone-2": {"EAPI": "8"},
            "app-misc/moved-1::overlay": {"EAPI": "8"},
            "app-misc/twin-1": {"EAPI": "8"},
            "app-misc/both-1": {"EAPI": "8"},
            "app-misc/use-1": {
                "EAPI": "8",
                "IUSE": "gone_on gone_off turned_on turned_off same",
                "USE": "gone_on turned_off same",
            },
            "app-misc/iuse-1": {"EAPI": "8", "IUSE": "gone_off"},
        },
        "user_config": {
            "package.mask": ("=app-misc/past-2", "=app-misc/down-2"),
        },
        "profile": {
            "package.use.mask": (
                "app-misc/use new_masked",
                "app-misc/iuse new_masked",
            ),
        },
    },
    # Update targets whose own dependencies reach what nothing installed provides: a new package
    # and one it needs in turn, a || group with nothing installed, one already satisfied, a new
    # slot, a flag-conditional dependency, a kept package's dynamic dependency, and a target
    # needing an update a dependent holds back.
    "pulls": {
        "pulls": True,
        "world": [
            "app-misc/glibmm",
            "app-misc/choose",
            "app-misc/either",
            "app-misc/slotty",
            "app-misc/grown",
            "app-misc/holder",
            "app-misc/plugin",
            "app-misc/flagged",
        ],
        "ebuilds": {
            "app-misc/glibmm-1": {"EAPI": "8"},
            "app-misc/glibmm-2": {"EAPI": "8", "BDEPEND": "dev-cpp/mm-common"},
            "dev-cpp/mm-common-1": {"EAPI": "8", "RDEPEND": "dev-libs/chain"},
            "dev-cpp/mm-common-1.1": {"EAPI": "8", "RDEPEND": "dev-libs/chain"},
            "dev-libs/chain-1": {"EAPI": "8"},
            "dev-libs/chain-2": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/choose-1": {"EAPI": "8"},
            "app-misc/choose-2": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/first dev-libs/second )",
            },
            "dev-libs/first-1": {"EAPI": "8"},
            "dev-libs/second-1": {"EAPI": "8"},
            "app-misc/either-1": {"EAPI": "8"},
            "app-misc/either-2": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/absent dev-libs/present )",
            },
            "dev-libs/absent-1": {"EAPI": "8"},
            "dev-libs/present-1": {"EAPI": "8"},
            "app-misc/slotty-1": {"EAPI": "8", "RDEPEND": "dev-lang/py:3.13"},
            "app-misc/slotty-2": {"EAPI": "8", "RDEPEND": "dev-lang/py:3.14"},
            # The new slot's USE is marked against the installed one's: tk and old dropped,
            # gdbm new, jit turned off.
            "dev-lang/py-3.13.1": {
                "EAPI": "8",
                "SLOT": "3.13",
                "IUSE": "+jit tk +old",
            },
            "dev-lang/py-3.14.1": {"EAPI": "8", "SLOT": "3.14", "IUSE": "jit +gdbm"},
            "app-misc/grown-1": {"EAPI": "8", "RDEPEND": "dev-libs/fresh"},
            "dev-libs/fresh-1": {
                "EAPI": "8",
                "IUSE": " ".join(
                    (
                        "+on off +a10 +a9 +fixed stuck",
                        "python_targets_py3_13 python_targets_py3_12",
                        "python_targets_py3_11 video_cards_intel",
                    )
                ),
            },
            "app-misc/host-1": {"EAPI": "8"},
            "app-misc/host-2": {"EAPI": "8"},
            "app-misc/holder-1": {"EAPI": "8", "RDEPEND": "<app-misc/host-2"},
            "app-misc/plugin-1": {"EAPI": "8", "RDEPEND": "app-misc/host"},
            "app-misc/plugin-2": {"EAPI": "8", "RDEPEND": ">=app-misc/host-2"},
            "app-misc/flagged-1": {"EAPI": "8", "IUSE": "+extra"},
            "app-misc/flagged-2": {
                "EAPI": "8",
                "IUSE": "+extra",
                "RDEPEND": "extra? ( dev-libs/extra ) !extra? ( dev-libs/never )",
            },
            "dev-libs/extra-1": {"EAPI": "8"},
            "dev-libs/never-1": {"EAPI": "8"},
        },
        "installed": {
            "app-misc/glibmm-1": {"EAPI": "8"},
            "app-misc/choose-1": {"EAPI": "8"},
            "app-misc/either-1": {"EAPI": "8"},
            "dev-libs/present-1": {"EAPI": "8"},
            "app-misc/slotty-1": {"EAPI": "8", "RDEPEND": "dev-lang/py:3.13"},
            "dev-lang/py-3.13.1": {
                "EAPI": "8",
                "SLOT": "3.13",
                "IUSE": "+jit tk +old",
                "USE": "jit old",
            },
            "app-misc/grown-1": {"EAPI": "8"},
            "app-misc/host-1": {"EAPI": "8"},
            "app-misc/holder-1": {"EAPI": "8", "RDEPEND": "<app-misc/host-2"},
            "app-misc/plugin-1": {"EAPI": "8", "RDEPEND": "app-misc/host"},
            "app-misc/flagged-1": {"EAPI": "8", "IUSE": "+extra", "USE": "extra"},
        },
        # A new package's USE as emerge shows it: a group per USE_EXPAND variable but the
        # hidden ones, flags the profile forces or masks in parentheses.
        "user_config": {
            "make.conf": [
                'USE_EXPAND="PYTHON_TARGETS VIDEO_CARDS"',
                'USE_EXPAND_HIDDEN="VIDEO_CARDS"',
                'PYTHON_TARGETS="py3_13"',
                'VIDEO_CARDS="intel"',
            ],
        },
        "profile": {
            "package.use.force": (
                "dev-libs/fresh fixed",
                "dev-libs/fresh python_targets_py3_12",
            ),
            "package.use.mask": ("dev-libs/fresh stuck",),
        },
    },
    # Slot-operator rebuilds: dependents bound to a sub-slot an update replaces, through RDEPEND,
    # DEPEND and PDEPEND, one updated itself, one with no visible ebuild to rebuild from, one
    # whose ebuild gained a dependency, and one with :* that never rebuilds. Four bound to a
    # sub-slot no longer installed: one whose ebuild for it is not visible, one whose is, one
    # bound at build time alone, and one with no ebuild to rebuild from. Asked for by name, emerge
    # satisfies that last one's binding by downgrading what it is bound to, which egraph does
    # not model: it refuses instead, so that request is left out.
    # Beside them, two updates in a cycle, one's run-time dependency against the other's
    # build-time one.
    "slotops": {
        "bounded": True,
        "unrequested": ["app-misc/stale-gone"],
        "world": [
            "app-misc/rdep",
            "app-misc/ddep",
            "app-misc/pdep",
            "app-misc/moving",
            "app-misc/gone",
            "app-misc/grown",
            "app-misc/star",
            "app-misc/ring",
            "app-misc/loop",
            "app-misc/stale",
            "app-misc/stale-visible",
            "app-misc/stale-build",
            "app-misc/stale-gone",
        ],
        "ebuilds": {
            "dev-libs/lib-1": {"EAPI": "8", "SLOT": "0/1"},
            "dev-libs/lib-2": {"EAPI": "8", "SLOT": "0/2"},
            "dev-libs/lone-1": {"EAPI": "8", "SLOT": "0/1"},
            "dev-libs/lone-1.5": {"EAPI": "8", "SLOT": "0/1"},
            "dev-libs/lone-2": {"EAPI": "8", "SLOT": "0/2"},
            "dev-libs/fresh-1": {"EAPI": "8"},
            "app-misc/rdep-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib:="},
            "app-misc/ddep-1": {"EAPI": "8", "DEPEND": "dev-libs/lib:="},
            "app-misc/pdep-1": {"EAPI": "8", "PDEPEND": "dev-libs/lib:="},
            "app-misc/moving-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib:="},
            "app-misc/moving-2": {"EAPI": "8", "RDEPEND": "dev-libs/lib:="},
            "app-misc/gone-1": {
                "EAPI": "8",
                "KEYWORDS": "~x86",
                "RDEPEND": "dev-libs/lone:=",
            },
            "app-misc/grown-1": {
                "EAPI": "8",
                "RDEPEND": "dev-libs/lib:= dev-libs/fresh",
            },
            "app-misc/star-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib:*"},
            "app-misc/ring-1": {"EAPI": "8"},
            "app-misc/ring-2": {"EAPI": "8", "RDEPEND": "app-misc/loop"},
            "app-misc/loop-1": {"EAPI": "8"},
            "app-misc/loop-2": {"EAPI": "8", "BDEPEND": "app-misc/ring"},
            "dev-libs/utf-1": {"EAPI": "8", "KEYWORDS": "~x86", "SLOT": "0/1"},
            "dev-libs/utf-2": {"EAPI": "8", "SLOT": "0/2"},
            "app-misc/stale-1": {
                "EAPI": "8",
                "DEPEND": ">=dev-libs/utf-1:=",
                "RDEPEND": ">=dev-libs/utf-1:=",
            },
            "dev-libs/old-1": {"EAPI": "8", "SLOT": "0/1"},
            "dev-libs/old-2": {"EAPI": "8", "SLOT": "0/2"},
            "app-misc/stale-visible-1": {"EAPI": "8", "RDEPEND": "dev-libs/old:="},
            "app-misc/stale-build-1": {"EAPI": "8", "DEPEND": "dev-libs/old:="},
        },
        "installed": {
            "dev-libs/lib-1": {"EAPI": "8", "SLOT": "0/1"},
            "dev-libs/lone-1": {"EAPI": "8", "SLOT": "0/1"},
            "app-misc/rdep-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib:0/1="},
            "app-misc/ddep-1": {"EAPI": "8", "DEPEND": "dev-libs/lib:0/1="},
            "app-misc/pdep-1": {"EAPI": "8", "PDEPEND": "dev-libs/lib:0/1="},
            "app-misc/moving-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib:0/1="},
            "app-misc/gone-1": {"EAPI": "8", "RDEPEND": "dev-libs/lone:0/1="},
            "app-misc/grown-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib:0/1="},
            "app-misc/star-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib:*"},
            "app-misc/ring-1": {"EAPI": "8"},
            "app-misc/loop-1": {"EAPI": "8"},
            "dev-libs/utf-2": {"EAPI": "8", "SLOT": "0/2"},
            "app-misc/stale-1": {
                "EAPI": "8",
                "DEPEND": ">=dev-libs/utf-1:0/1=",
                "RDEPEND": ">=dev-libs/utf-1:0/1=",
            },
            "dev-libs/old-2": {"EAPI": "8", "SLOT": "0/2"},
            "app-misc/stale-visible-1": {"EAPI": "8", "RDEPEND": "dev-libs/old:0/1="},
            "app-misc/stale-build-1": {"EAPI": "8", "DEPEND": "dev-libs/old:0/1="},
            "app-misc/stale-gone-1": {"EAPI": "8", "RDEPEND": "dev-libs/old:0/1="},
        },
    },
    # A slot-operator binding whose USE dependency the new sub-slot has no flag for, as
    # net-libs/nodejs's on dev-cpp/simdutf[atomic-base64]: the dependent's ebuild, changed in
    # place, takes the flag's absence with a (+) default.
    "dropflag": {
        "bounded": True,
        "world": ["app-misc/flagged"],
        "ebuilds": {
            "dev-libs/flags-1": {"EAPI": "8", "SLOT": "0/1"},
            "dev-libs/flags-2": {"EAPI": "8", "SLOT": "0/2"},
            "app-misc/flagged-1": {
                "EAPI": "8",
                "RDEPEND": ">=dev-libs/flags-1:=[atomic(+)]",
            },
        },
        "installed": {
            "dev-libs/flags-1": {
                "EAPI": "8",
                "SLOT": "0/1",
                "IUSE": "atomic",
                "USE": "atomic",
            },
            "app-misc/flagged-1": {
                "EAPI": "8",
                "RDEPEND": ">=dev-libs/flags-1:0/1=[atomic]",
            },
        },
    },
    # As dropflag, the dependent's ebuild also asking for a revision the installed version is
    # not, as nodejs's >=dev-cpp/simdutf-9.2.1-r1: under dynamic deps, keeping it fails that.
    "droprev": {
        "bounded": True,
        "world": ["app-misc/flagged"],
        "ebuilds": {
            "dev-libs/flags-1": {"EAPI": "8", "SLOT": "0/1"},
            "dev-libs/flags-2": {"EAPI": "8", "SLOT": "0/2"},
            "app-misc/flagged-1": {
                "EAPI": "8",
                "RDEPEND": ">=dev-libs/flags-1-r1:=[atomic(+)]",
            },
        },
        "installed": {
            "dev-libs/flags-1": {
                "EAPI": "8",
                "SLOT": "0/1",
                "IUSE": "atomic",
                "USE": "atomic",
            },
            "app-misc/flagged-1": {
                "EAPI": "8",
                "RDEPEND": ">=dev-libs/flags-1:0/1=[atomic]",
            },
        },
    },
    # What plain -u leaves to -D: a target needing a newer version of a dependency, a kept one
    # with an update of its own, a target whose sub-slot change needs a dependent outside
    # the root sets rebuilt, one bound by such a dependent, a target needing an update another
    # root holds back, and a new slot of an unslotted root atom.
    "shallow": {
        "bounded": True,
        "world": [
            "app-misc/needs",
            "app-misc/user",
            "dev-libs/solib",
            "app-misc/top",
            "dev-libs/capped",
            "app-misc/wants",
            "app-misc/caps",
            "dev-lang/lang",
            "app-misc/plain",
        ],
        "ebuilds": {
            "app-misc/needs-1": {"EAPI": "8"},
            "app-misc/needs-2": {"EAPI": "8", "RDEPEND": ">=dev-libs/base-2"},
            "dev-libs/base-1": {"EAPI": "8"},
            "dev-libs/base-2": {"EAPI": "8"},
            "dev-libs/base-3": {"EAPI": "8"},
            "app-misc/user-1": {"EAPI": "8", "RDEPEND": "dev-libs/idle"},
            "dev-libs/idle-1": {"EAPI": "8"},
            "dev-libs/idle-2": {"EAPI": "8"},
            "dev-libs/solib-1": {"EAPI": "8", "SLOT": "0/1"},
            "dev-libs/solib-2": {"EAPI": "8", "SLOT": "0/2"},
            "app-misc/consumer-1": {"EAPI": "8", "RDEPEND": "dev-libs/solib:="},
            "app-misc/top-1": {
                "EAPI": "8",
                "RDEPEND": "app-misc/consumer app-misc/limiter",
            },
            "dev-libs/capped-1": {"EAPI": "8"},
            "dev-libs/capped-2": {"EAPI": "8"},
            "app-misc/limiter-1": {"EAPI": "8", "RDEPEND": "<dev-libs/capped-2"},
            "app-misc/wants-1": {"EAPI": "8"},
            "app-misc/wants-2": {"EAPI": "8", "RDEPEND": ">=dev-libs/mid-2"},
            "dev-libs/mid-1": {"EAPI": "8"},
            "dev-libs/mid-2": {"EAPI": "8"},
            "app-misc/caps-1": {"EAPI": "8", "RDEPEND": "<dev-libs/mid-2"},
            "dev-lang/lang-1": {"EAPI": "8", "SLOT": "1"},
            "dev-lang/lang-2": {"EAPI": "8", "SLOT": "2"},
            "app-misc/plain-1": {"EAPI": "8"},
            "app-misc/plain-2": {"EAPI": "8", "RDEPEND": "dev-libs/idle"},
        },
        "installed": {
            "app-misc/needs-1": {"EAPI": "8"},
            "dev-libs/base-1": {"EAPI": "8"},
            "app-misc/user-1": {"EAPI": "8", "RDEPEND": "dev-libs/idle"},
            "dev-libs/idle-1": {"EAPI": "8"},
            "dev-libs/solib-1": {"EAPI": "8", "SLOT": "0/1"},
            "app-misc/consumer-1": {"EAPI": "8", "RDEPEND": "dev-libs/solib:0/1="},
            "app-misc/top-1": {
                "EAPI": "8",
                "RDEPEND": "app-misc/consumer app-misc/limiter",
            },
            "dev-libs/capped-1": {"EAPI": "8"},
            "app-misc/limiter-1": {"EAPI": "8", "RDEPEND": "<dev-libs/capped-2"},
            "app-misc/wants-1": {"EAPI": "8"},
            "dev-libs/mid-1": {"EAPI": "8"},
            "app-misc/caps-1": {"EAPI": "8", "RDEPEND": "<dev-libs/mid-2"},
            "dev-lang/lang-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/plain-1": {"EAPI": "8"},
        },
    },
    # Blockers emerge resolves: a merge's weak blocker on an installed package nothing needs any
    # more (a renamed package, an orphaned holder of a blocker against a merge, an older slot, a
    # tool only a build blocks, a || alternative another satisfies) uninstalls it; one on a
    # version a merge replaces, or in the merge's own slot, needs nothing; the orphaned holder
    # also blocked by the merge pulling in what it blocks. Beside them, blockers between
    # installed packages that no merge touches, a build-time one among them.
    "blockers": {
        "world": [
            "app-misc/user",
            "app-misc/top",
            "dev-libs/s",
            "app-misc/p",
            "app-misc/tb",
            "app-misc/anyuser",
            "app-misc/pair-x",
            "app-misc/pair-y",
            "app-misc/flagged",
        ],
        "ebuilds": {
            "app-misc/old-1": {"EAPI": "8"},
            "app-misc/new-1": {"EAPI": "8", "RDEPEND": "!app-misc/old"},
            "app-misc/user-1": {"EAPI": "8", "RDEPEND": "app-misc/old"},
            "app-misc/user-2": {"EAPI": "8", "RDEPEND": "app-misc/new"},
            "app-misc/holder-1": {"EAPI": "8", "RDEPEND": "!app-misc/fresh"},
            "app-misc/fresh-1": {"EAPI": "8"},
            "app-misc/top-1": {"EAPI": "8"},
            "app-misc/top-2": {
                "EAPI": "8",
                "RDEPEND": "app-misc/fresh !app-misc/flagged[foo] !app-misc/holder",
            },
            "dev-libs/s-1": {"EAPI": "8", "SLOT": "1"},
            "dev-libs/s-1.1": {"EAPI": "8", "SLOT": "1"},
            "dev-libs/s-2": {"EAPI": "8", "SLOT": "2", "RDEPEND": "!dev-libs/s:1"},
            "app-misc/p-1": {"EAPI": "8"},
            "app-misc/p-2": {"EAPI": "8", "RDEPEND": "!<app-misc/p-2"},
            "app-misc/tool-1": {"EAPI": "8"},
            "app-misc/tb-1": {"EAPI": "8", "DEPEND": "!app-misc/tool"},
            "app-misc/tb-2": {"EAPI": "8", "DEPEND": "!app-misc/tool"},
            "app-misc/anyuser-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( app-misc/alt-y app-misc/alt-x )",
            },
            "app-misc/anyuser-2": {
                "EAPI": "8",
                "RDEPEND": "|| ( app-misc/alt-y app-misc/alt-x ) !app-misc/alt-x",
            },
            "app-misc/alt-x-1": {"EAPI": "8"},
            "app-misc/alt-y-1": {"EAPI": "8"},
            "app-misc/pair-x-1": {
                "EAPI": "8",
                "RDEPEND": "!app-misc/pair-y !!dev-libs/gone",
            },
            "app-misc/pair-y-1": {"EAPI": "8"},
            "app-misc/flagged-1": {"EAPI": "8", "IUSE": "foo"},
        },
        "installed": {
            "app-misc/old-1": {"EAPI": "8"},
            "app-misc/user-1": {"EAPI": "8", "RDEPEND": "app-misc/old"},
            "app-misc/holder-1": {"EAPI": "8", "RDEPEND": "!app-misc/fresh"},
            "app-misc/top-1": {"EAPI": "8"},
            "dev-libs/s-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/p-1": {"EAPI": "8"},
            "app-misc/tool-1": {"EAPI": "8"},
            "app-misc/tb-1": {"EAPI": "8", "DEPEND": "!app-misc/tool"},
            "app-misc/anyuser-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( app-misc/alt-y app-misc/alt-x )",
            },
            "app-misc/alt-x-1": {"EAPI": "8"},
            "app-misc/alt-y-1": {"EAPI": "8"},
            "app-misc/pair-x-1": {
                "EAPI": "8",
                "RDEPEND": "!app-misc/pair-y !!dev-libs/gone",
            },
            "app-misc/pair-y-1": {"EAPI": "8"},
            "app-misc/flagged-1": {"EAPI": "8", "IUSE": "foo", "USE": ""},
        },
    },
    # Holders only the versions a plan replaces lead to: meta-2 drops x11 and login, ws-2 blocks
    # login, and x11 (with no newer version) pins lib-1 and pulls in sensors, which pins base-1
    # and base-2 blocks. emerge's graph leaves x11 behind and uninstalls login and sensors.
    "dropped": {
        "bounded": True,
        "world": ["kde-plasma/meta"],
        "ebuilds": {
            "kde-plasma/meta-1": {
                "EAPI": "8",
                "RDEPEND": "kde-plasma/x11 kde-plasma/login kde-plasma/ws",
            },
            "kde-plasma/meta-2": {"EAPI": "8", "RDEPEND": ">=kde-plasma/ws-2"},
            "kde-plasma/x11-1": {
                "EAPI": "8",
                "RDEPEND": "=kde-plasma/lib-1* dev-qt/sensors",
            },
            "kde-plasma/login-1": {"EAPI": "8", "RDEPEND": "kde-plasma/x11"},
            "kde-plasma/ws-1": {"EAPI": "8", "RDEPEND": "=kde-plasma/lib-1*"},
            "kde-plasma/ws-2": {
                "EAPI": "8",
                "RDEPEND": "=kde-plasma/lib-2* !kde-plasma/login",
            },
            "kde-plasma/lib-1": {"EAPI": "8"},
            "kde-plasma/lib-2": {"EAPI": "8", "RDEPEND": ">=dev-qt/base-2"},
            "dev-qt/base-1": {"EAPI": "8"},
            "dev-qt/base-2": {"EAPI": "8", "RDEPEND": "!<dev-qt/sensors-2"},
            "dev-qt/sensors-1": {"EAPI": "8", "RDEPEND": "~dev-qt/base-1"},
            "dev-qt/sensors-2": {"EAPI": "8", "RDEPEND": "~dev-qt/base-2"},
        },
        "installed": {
            "kde-plasma/meta-1": {
                "EAPI": "8",
                "RDEPEND": "kde-plasma/x11 kde-plasma/login kde-plasma/ws",
            },
            "kde-plasma/x11-1": {
                "EAPI": "8",
                "RDEPEND": "=kde-plasma/lib-1* dev-qt/sensors",
            },
            "kde-plasma/login-1": {"EAPI": "8", "RDEPEND": "kde-plasma/x11"},
            "kde-plasma/ws-1": {"EAPI": "8", "RDEPEND": "=kde-plasma/lib-1*"},
            "kde-plasma/lib-1": {"EAPI": "8"},
            "dev-qt/base-1": {"EAPI": "8"},
            "dev-qt/sensors-1": {"EAPI": "8", "RDEPEND": "~dev-qt/base-1"},
        },
    },
    # Blockers emerge cannot resolve: a weak one on a package @world selects, or a merge needs, or
    # a || takes first; any strong one on a package staying installed, or on the version its own
    # merge replaces; one between two merges; an installed package's against a merge, its holder
    # in @world; and a blocker on a version plain -u keeps, which -uD replaces.
    "blocked": {
        "world": [
            "app-misc/user",
            "app-misc/old",
            "app-misc/suser",
            "app-misc/sholder",
            "app-misc/p",
            "dev-libs/q",
            "app-misc/app",
            "app-misc/pair-x",
            "app-misc/pair-y",
            "app-misc/anyuser",
            "app-misc/needy",
        ],
        "ebuilds": {
            "app-misc/old-1": {"EAPI": "8"},
            "app-misc/new-1": {"EAPI": "8", "RDEPEND": "!app-misc/old"},
            "app-misc/user-1": {"EAPI": "8", "RDEPEND": "app-misc/old"},
            "app-misc/user-2": {"EAPI": "8", "RDEPEND": "app-misc/new"},
            "app-misc/sold-1": {"EAPI": "8"},
            "app-misc/snew-1": {"EAPI": "8", "RDEPEND": "!!app-misc/sold"},
            "app-misc/suser-1": {"EAPI": "8", "RDEPEND": "app-misc/sold"},
            "app-misc/suser-2": {"EAPI": "8", "RDEPEND": "app-misc/snew"},
            "app-misc/sholder-1": {"EAPI": "8", "RDEPEND": "!app-misc/sfresh"},
            "app-misc/sfresh-1": {"EAPI": "8"},
            "app-misc/p-1": {"EAPI": "8"},
            "app-misc/p-2": {"EAPI": "8", "RDEPEND": "!!<app-misc/p-2"},
            "dev-libs/q-1": {"EAPI": "8", "SLOT": "1"},
            "dev-libs/q-2": {"EAPI": "8", "SLOT": "2", "RDEPEND": "!!dev-libs/q:1"},
            "app-misc/a-1": {"EAPI": "8", "RDEPEND": "!app-misc/b"},
            "app-misc/b-1": {"EAPI": "8"},
            "dev-libs/lib-1": {"EAPI": "8"},
            "dev-libs/lib-2": {"EAPI": "8"},
            "app-misc/app-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib"},
            "app-misc/app-2": {"EAPI": "8", "RDEPEND": "!<dev-libs/lib-2 dev-libs/lib"},
            "app-misc/pair-x-1": {"EAPI": "8", "RDEPEND": "!app-misc/pair-y"},
            "app-misc/pair-y-1": {"EAPI": "8"},
            "app-misc/pair-y-2": {"EAPI": "8"},
            "app-misc/anyuser-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( app-misc/alt-x app-misc/alt-y )",
            },
            "app-misc/alt-x-1": {"EAPI": "8"},
            "app-misc/alt-y-1": {"EAPI": "8"},
            "app-misc/anyblock-1": {"EAPI": "8", "RDEPEND": "!app-misc/alt-x"},
            "app-misc/needy-1": {"EAPI": "8"},
            "app-misc/needy-2": {"EAPI": "8", "RDEPEND": "app-misc/anyblock"},
            "app-misc/orph-1": {"EAPI": "8", "RDEPEND": "app-misc/lone"},
            "app-misc/lone-1": {"EAPI": "8"},
            "app-misc/loneblock-1": {"EAPI": "8", "RDEPEND": "!app-misc/lone"},
        },
        "installed": {
            "app-misc/old-1": {"EAPI": "8"},
            "app-misc/user-1": {"EAPI": "8", "RDEPEND": "app-misc/old"},
            "app-misc/sold-1": {"EAPI": "8"},
            "app-misc/suser-1": {"EAPI": "8", "RDEPEND": "app-misc/sold"},
            "app-misc/sholder-1": {"EAPI": "8", "RDEPEND": "!app-misc/sfresh"},
            "app-misc/p-1": {"EAPI": "8"},
            "dev-libs/q-1": {"EAPI": "8", "SLOT": "1"},
            "dev-libs/lib-1": {"EAPI": "8"},
            "app-misc/app-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib"},
            "app-misc/pair-x-1": {"EAPI": "8", "RDEPEND": "!app-misc/pair-y"},
            "app-misc/pair-y-1": {"EAPI": "8"},
            "app-misc/anyuser-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( app-misc/alt-x app-misc/alt-y )",
            },
            "app-misc/alt-x-1": {"EAPI": "8"},
            "app-misc/alt-y-1": {"EAPI": "8"},
            "app-misc/needy-1": {"EAPI": "8"},
            "app-misc/orph-1": {"EAPI": "8", "RDEPEND": "app-misc/lone"},
            "app-misc/lone-1": {"EAPI": "8"},
        },
    },
    # What emerge refuses: a dependency no ebuild satisfies, of an argument, of what it pulls in
    # (another version of which does), two levels down, of an update and of the one version
    # left, of an installed package, as a build-time or post dependency, where only a masked
    # ebuild matches, and behind a || another alternative satisfies; ebuilds with invalid
    # metadata (a conditional on a flag outside IUSE), alone, beside a valid version, and as an
    # update.
    "refused": {
        # Dependencies nothing satisfies hold updates back, which the targets leave to plans.
        "held": True,
        "world": [
            "app-misc/upd",
            "app-misc/lastupd",
            "app-misc/broken",
            "app-misc/brokendep",
            "app-misc/holder",
            "app-misc/invupd",
            "app-misc/deepupd",
        ],
        "ebuilds": {
            "app-misc/argfb-1": {"EAPI": "8"},
            "app-misc/argfb-2": {"EAPI": "8", "RDEPEND": "dev-libs/missing"},
            "app-misc/puller-1": {"EAPI": "8", "RDEPEND": "dev-libs/pulled"},
            "dev-libs/pulled-1": {"EAPI": "8"},
            "dev-libs/pulled-2": {"EAPI": "8", "RDEPEND": "dev-libs/missing"},
            "app-misc/chain-1": {"EAPI": "8", "RDEPEND": "dev-libs/link"},
            "dev-libs/link-1": {"EAPI": "8", "RDEPEND": "dev-libs/end"},
            "dev-libs/end-1": {"EAPI": "8", "RDEPEND": "dev-libs/missing"},
            "app-misc/deepupd-1": {"EAPI": "8"},
            "app-misc/deepupd-2": {"EAPI": "8", "RDEPEND": "dev-libs/link"},
            "app-misc/upd-1": {"EAPI": "8"},
            "app-misc/upd-2": {"EAPI": "8", "RDEPEND": "dev-libs/missing"},
            "app-misc/lastupd-2": {"EAPI": "8", "RDEPEND": "dev-libs/missing"},
            "app-misc/broken-1": {"EAPI": "8", "RDEPEND": "dev-libs/missing"},
            "app-misc/brokendep-1": {"EAPI": "8", "RDEPEND": "dev-libs/gone"},
            "app-misc/wantsmasked-1": {"EAPI": "8", "RDEPEND": "dev-libs/testing"},
            "dev-libs/testing-1": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/choice-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/missing dev-libs/there )",
            },
            "dev-libs/there-1": {"EAPI": "8"},
            "app-misc/builddep-1": {"EAPI": "8", "BDEPEND": "dev-libs/missing"},
            "app-misc/postdep-1": {"EAPI": "8", "PDEPEND": "dev-libs/missing"},
            "app-misc/holder-1": {"EAPI": "8", "RDEPEND": "dev-libs/held"},
            "dev-libs/held-1": {"EAPI": "8"},
            "dev-libs/held-2": {"EAPI": "8", "RDEPEND": "dev-libs/missing"},
            "app-misc/inv-1": {"EAPI": "8", "RDEPEND": "foo? ( dev-libs/there )"},
            "app-misc/invfb-1": {"EAPI": "8"},
            "app-misc/invfb-2": {"EAPI": "8", "RDEPEND": "foo? ( dev-libs/there )"},
            "app-misc/invupd-1": {"EAPI": "8"},
            "app-misc/invupd-2": {"EAPI": "8", "LICENSE": "foo? ( MIT )"},
        },
        "installed": {
            "app-misc/upd-1": {"EAPI": "8"},
            "app-misc/lastupd-1": {"EAPI": "8"},
            "app-misc/broken-1": {"EAPI": "8", "RDEPEND": "dev-libs/missing"},
            "app-misc/brokendep-1": {"EAPI": "8", "RDEPEND": "dev-libs/gone"},
            "app-misc/holder-1": {"EAPI": "8", "RDEPEND": "dev-libs/held"},
            "dev-libs/held-1": {"EAPI": "8"},
            "app-misc/invupd-1": {"EAPI": "8"},
            "app-misc/deepupd-1": {"EAPI": "8"},
        },
    },
    "required": {
        # REQUIRED_USE its USE leaves unsatisfied refuses an update, which the targets leave to
        # plans.
        "held": True,
        "world": ["app-misc/requpd", "app-misc/holder", "dev-libs/held"],
        "ebuilds": {
            "app-misc/req-1": {
                "EAPI": "8",
                "IUSE": "a b",
                "REQUIRED_USE": "^^ ( a b )",
            },
            "app-misc/reqok-1": {
                "EAPI": "8",
                "IUSE": "+a b",
                "REQUIRED_USE": "^^ ( a b )",
            },
            "app-misc/requpd-1": {"EAPI": "8", "IUSE": "a"},
            "app-misc/requpd-2": {"EAPI": "8", "IUSE": "a", "REQUIRED_USE": "a"},
            "app-misc/reqdep-1": {"EAPI": "8", "RDEPEND": "app-misc/req"},
            "app-misc/reqchoice-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( app-misc/req app-misc/reqok )",
            },
            "app-misc/reqcond-1": {
                "EAPI": "8",
                "IUSE": "+x a b c",
                "REQUIRED_USE": "x? ( || ( a b ) ) c? ( a ) !x? ( b )",
            },
            "app-misc/reqold-1": {"EAPI": "6", "IUSE": "a", "REQUIRED_USE": "|| ( )"},
            "dev-libs/held-1": {"EAPI": "8", "IUSE": "a"},
            "dev-libs/held-2": {"EAPI": "8", "IUSE": "a", "REQUIRED_USE": "a"},
            "app-misc/holder-1": {"EAPI": "8", "RDEPEND": "<dev-libs/held-2"},
            "app-misc/fb-1": {"EAPI": "8"},
            "app-misc/fb-2": {
                "EAPI": "8",
                "IUSE": "a",
                "REQUIRED_USE": "a",
                "RDEPEND": "dev-libs/missing",
            },
            "dev-libs/badreq-1": {"EAPI": "8", "IUSE": "a", "REQUIRED_USE": "a"},
            "app-misc/rev-1": {"EAPI": "8"},
            "app-misc/rev-2": {
                "EAPI": "8",
                "RDEPEND": "dev-libs/badreq dev-libs/missing",
            },
            "app-misc/kinds-1": {"EAPI": "8"},
            "app-misc/kinds-2": {
                "EAPI": "8",
                "RDEPEND": "dev-libs/missing",
                "DEPEND": "dev-libs/badreq",
            },
            "app-misc/kinds2-1": {"EAPI": "8"},
            "app-misc/kinds2-2": {
                "EAPI": "8",
                "RDEPEND": "dev-libs/badreq",
                "DEPEND": "dev-libs/missing",
            },
            "app-misc/pd-1": {"EAPI": "8"},
            "app-misc/pd-2": {
                "EAPI": "8",
                "RDEPEND": "dev-libs/missing",
                "PDEPEND": "dev-libs/badreq",
            },
        },
        "installed": {
            "app-misc/requpd-1": {"EAPI": "8", "IUSE": "a"},
            "dev-libs/held-1": {"EAPI": "8", "IUSE": "a"},
            "app-misc/holder-1": {"EAPI": "8", "RDEPEND": "<dev-libs/held-2"},
        },
    },
    "usechange": {
        # USE changes autounmask asks for refuse an update, which the targets leave to plans.
        "held": True,
        "world": ["app-misc/user"],
        "ebuilds": {
            "dev-libs/lib-1": {"EAPI": "8", "IUSE": "gtk qt"},
            "dev-libs/lib-2": {
                "EAPI": "8",
                "IUSE": "gtk qt",
                "RDEPEND": "gtk? ( dev-libs/gtkdep )",
            },
            "dev-libs/gtkdep-1": {"EAPI": "8"},
            "dev-libs/other-1": {"EAPI": "8"},
            "dev-libs/pinned-1": {"EAPI": "8", "IUSE": "x"},
            "dev-libs/pinned-2": {"EAPI": "8", "IUSE": "x"},
            "app-misc/wantgtk-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib[gtk]"},
            "app-misc/wantnoqt-1": {"EAPI": "8", "RDEPEND": "dev-libs/lib[gtk,-qt]"},
            "app-misc/anyof-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/lib[gtk] dev-libs/other )",
            },
            "app-misc/anyof2-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/lib[gtk] dev-libs/nothere )",
            },
            "app-misc/wantx-1": {"EAPI": "8", "RDEPEND": "dev-libs/pinned[x]"},
            "app-misc/user-1": {"EAPI": "8"},
            "app-misc/user-2": {"EAPI": "8", "RDEPEND": "app-misc/wantgtk"},
            "app-misc/wantold-1": {"EAPI": "8", "RDEPEND": "<dev-libs/lib-2[gtk]"},
        },
        "installed": {
            "dev-libs/lib-1": {"EAPI": "8", "IUSE": "gtk qt"},
            "app-misc/user-1": {"EAPI": "8"},
        },
        "profile": {"package.use.mask": ("=dev-libs/pinned-2 x",)},
    },
    # Every dependency kind between merges: build-time, install-time, run-time through a ||,
    # post-merge; a merge reached only through an installed package that stays; and a libc
    # update every later merge waits for.
    "waits": {
        "world": ["app-misc/top", "app-misc/via"],
        "ebuilds": {
            "app-misc/top-1": {"EAPI": "8", "RDEPEND": TOP_1},
            "app-misc/top-2": {
                "EAPI": "8",
                "BDEPEND": "dev-libs/b",
                "DEPEND": "dev-libs/d dev-libs/r",
                "IDEPEND": "dev-libs/i",
                "RDEPEND": "dev-libs/r || ( dev-libs/alt-x dev-libs/alt-y ) app-misc/via",
                "PDEPEND": "dev-libs/post",
            },
            "app-misc/via-1": {"EAPI": "8", "RDEPEND": "dev-libs/deep dev-libs/alt-y"},
            "dev-libs/b-1": {"EAPI": "8"},
            "dev-libs/b-2": {"EAPI": "8"},
            "dev-libs/d-1": {"EAPI": "8"},
            "dev-libs/d-2": {"EAPI": "8"},
            "dev-libs/i-1": {"EAPI": "8"},
            "dev-libs/i-2": {"EAPI": "8"},
            "dev-libs/r-1": {"EAPI": "8"},
            "dev-libs/r-2": {"EAPI": "8"},
            "dev-libs/post-1": {"EAPI": "8"},
            "dev-libs/post-2": {"EAPI": "8"},
            "dev-libs/alt-x-1": {"EAPI": "8"},
            "dev-libs/alt-x-2": {"EAPI": "8"},
            "dev-libs/alt-y-1": {"EAPI": "8"},
            "dev-libs/alt-y-2": {"EAPI": "8"},
            "dev-libs/deep-1": {"EAPI": "8"},
            "dev-libs/deep-2": {"EAPI": "8"},
            "sys-libs/glibc-1": {"EAPI": "8"},
            "sys-libs/glibc-2": {"EAPI": "8"},
            "virtual/libc-1": {"EAPI": "8", "RDEPEND": "sys-libs/glibc"},
        },
        "installed": {
            "app-misc/top-1": {"EAPI": "8", "RDEPEND": TOP_1},
            "app-misc/via-1": {"EAPI": "8", "RDEPEND": "dev-libs/deep dev-libs/alt-y"},
            "dev-libs/b-1": {"EAPI": "8"},
            "dev-libs/d-1": {"EAPI": "8"},
            "dev-libs/i-1": {"EAPI": "8"},
            "dev-libs/r-1": {"EAPI": "8"},
            "dev-libs/post-1": {"EAPI": "8"},
            "dev-libs/alt-x-1": {"EAPI": "8"},
            "dev-libs/alt-y-1": {"EAPI": "8"},
            "dev-libs/deep-1": {"EAPI": "8"},
            "sys-libs/glibc-1": {"EAPI": "8"},
            "virtual/libc-1": {"EAPI": "8", "RDEPEND": "sys-libs/glibc"},
        },
    },
    # Qt's shape: lang needs base's exact version, which nothing installed satisfies, and base
    # blocks the older lang; c and d need each other to build, base needs c, so the order is
    # stuck until their cycle breaks, and it must not break ahead of lang's wait.
    "hard-waits": {
        "world": ["app-misc/lang"],
        "ebuilds": {
            "app-misc/lang-1": {
                "EAPI": "8",
                "DEPEND": "~dev-qt/base-1",
                "RDEPEND": "~dev-qt/base-1",
            },
            "app-misc/lang-2": {
                "EAPI": "8",
                "DEPEND": "~dev-qt/base-2",
                "RDEPEND": "~dev-qt/base-2",
            },
            "dev-qt/base-1": {"EAPI": "8", "DEPEND": "dev-libs/c"},
            "dev-qt/base-2": {
                "EAPI": "8",
                "DEPEND": "dev-libs/c",
                "RDEPEND": "!<app-misc/lang-2",
            },
            "dev-libs/c-1": {"EAPI": "8", "DEPEND": "dev-libs/d"},
            "dev-libs/c-2": {"EAPI": "8", "DEPEND": "dev-libs/d"},
            "dev-libs/d-1": {"EAPI": "8", "DEPEND": "dev-libs/c"},
            "dev-libs/d-2": {"EAPI": "8", "DEPEND": "dev-libs/c"},
        },
        "installed": {
            "app-misc/lang-1": {
                "EAPI": "8",
                "DEPEND": "~dev-qt/base-1",
                "RDEPEND": "~dev-qt/base-1",
            },
            "dev-qt/base-1": {"EAPI": "8", "DEPEND": "dev-libs/c"},
            "dev-libs/c-1": {"EAPI": "8", "DEPEND": "dev-libs/d"},
            "dev-libs/d-1": {"EAPI": "8", "DEPEND": "dev-libs/c"},
        },
    },
    # -uD goes into what the versions replacing installed ones depend on: an orphan only a new
    # version depends on, not what only the replaced one did, and one alternative of a ||.
    "deep-scope": {
        "world": ["app-misc/gains", "app-misc/drops", "app-misc/either"],
        "ebuilds": {
            "app-misc/gains-1": {"EAPI": "8"},
            "app-misc/gains-2": {"EAPI": "8", "RDEPEND": "dev-libs/orphan"},
            "app-misc/drops-1": {"EAPI": "8", "RDEPEND": "dev-libs/old"},
            "app-misc/drops-2": {"EAPI": "8"},
            "app-misc/either-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/x dev-libs/y )",
            },
            "dev-libs/orphan-1": {"EAPI": "8"},
            "dev-libs/orphan-2": {"EAPI": "8"},
            "dev-libs/old-1": {"EAPI": "8"},
            "dev-libs/old-2": {"EAPI": "8"},
            "dev-libs/x-1": {"EAPI": "8"},
            "dev-libs/x-2": {"EAPI": "8"},
            "dev-libs/y-1": {"EAPI": "8"},
            "dev-libs/y-2": {"EAPI": "8"},
        },
        "installed": {
            "app-misc/gains-1": {"EAPI": "8"},
            "app-misc/drops-1": {"EAPI": "8", "RDEPEND": "dev-libs/old"},
            "app-misc/either-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-libs/x dev-libs/y )",
            },
            "dev-libs/orphan-1": {"EAPI": "8"},
            "dev-libs/old-1": {"EAPI": "8"},
            "dev-libs/x-1": {"EAPI": "8"},
            "dev-libs/y-1": {"EAPI": "8"},
        },
    },
    # World atoms naming no slot, each version in a slot of its own, as gentoo-sources and
    # wine-vanilla: a set's atom goes only to its best version, a new slot here, where an atom
    # named alone also takes every installed slot it matches (emerge's greedy slots). An old slot
    # with a USE change (sources) or a newer version in it (wine) stays unless a dependency
    # reaches it (libv, through needs).
    "world-slots": {
        "world": [
            "sys-kernel/sources",
            "app-misc/wine",
            "dev-libs/libv",
            "app-misc/needs",
        ],
        "ebuilds": {
            "sys-kernel/sources-0": {"EAPI": "8", "SLOT": "0", "IUSE": "symlink"},
            "sys-kernel/sources-1": {"EAPI": "8", "SLOT": "1", "IUSE": "symlink"},
            "sys-kernel/sources-2": {"EAPI": "8", "SLOT": "2", "IUSE": "symlink"},
            "sys-kernel/sources-3": {"EAPI": "8", "SLOT": "3", "IUSE": "symlink"},
            "app-misc/wine-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/wine-1.1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/wine-2": {"EAPI": "8", "SLOT": "2"},
            "dev-libs/libv-1": {"EAPI": "8", "SLOT": "1"},
            "dev-libs/libv-1.1": {"EAPI": "8", "SLOT": "1"},
            "dev-libs/libv-2": {"EAPI": "8", "SLOT": "2"},
            "app-misc/needs-1": {"EAPI": "8", "RDEPEND": "dev-libs/libv:1"},
        },
        "installed": {
            "sys-kernel/sources-1": {"EAPI": "8", "SLOT": "1", "IUSE": "symlink"},
            "sys-kernel/sources-2": {
                "EAPI": "8",
                "SLOT": "2",
                "IUSE": "symlink",
                "USE": "symlink",
            },
            "app-misc/wine-1": {"EAPI": "8", "SLOT": "1"},
            "dev-libs/libv-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/needs-1": {"EAPI": "8", "RDEPEND": "dev-libs/libv:1"},
        },
        "user_config": {"package.use": ("sys-kernel/sources symlink",)},
    },
    # Dependencies naming no slot, each satisfied by an installed slot with a newer one
    # available, as virtual/wine's wine-vanilla: -uD goes to the newer slot (w, and z through a
    # ||), but not one nothing satisfies the dependency of (v), nor a lower one than an installed
    # version kept as an argument (y-3, which has no ebuild: emerge passes over it otherwise),
    # nor one the atom excludes (r). Nor where another atom of the same list names a slot that also
    # satisfies it, as dev-lang/swift-bin's dev-lang/python:3.14 beside dev-lang/python: emerge's
    # _minimize_children takes the one package for both, installed (twice) or pulled in (fresh).
    "dep-slots": {
        "world": [
            "app-misc/plain",
            "app-misc/either",
            "app-misc/stuck",
            "app-misc/older",
            "app-misc/ranged",
            "app-misc/twice",
        ],
        "ebuilds": {
            "app-misc/w-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/w-2": {"EAPI": "8", "SLOT": "2"},
            "app-misc/z-1": {"EAPI": "8", "SLOT": "1", "IUSE": "abi"},
            "app-misc/z-2": {"EAPI": "8", "SLOT": "2", "IUSE": "abi"},
            "app-misc/v-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/v-2": {"EAPI": "8", "SLOT": "2", "RDEPEND": "app-misc/missing"},
            "app-misc/y-2": {"EAPI": "8", "SLOT": "2"},
            "app-misc/r-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/r-2": {"EAPI": "8", "SLOT": "2"},
            "app-misc/plain-1": {"EAPI": "8", "RDEPEND": "app-misc/w"},
            "app-misc/either-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( app-misc/z[abi] app-misc/z )",
            },
            "app-misc/stuck-1": {"EAPI": "8", "RDEPEND": "app-misc/v"},
            "app-misc/older-1": {"EAPI": "8", "RDEPEND": "app-misc/y"},
            "app-misc/ranged-1": {"EAPI": "8", "RDEPEND": "<app-misc/r-2"},
            "app-misc/m-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/m-2": {"EAPI": "8", "SLOT": "2"},
            "app-misc/n-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/n-2": {"EAPI": "8", "SLOT": "2"},
            "app-misc/twice-1": {"EAPI": "8", "RDEPEND": "app-misc/m:1 app-misc/m"},
            "app-misc/fresh-1": {"EAPI": "8", "RDEPEND": "app-misc/n app-misc/n:1"},
        },
        "installed": {
            "app-misc/w-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/z-1": {"EAPI": "8", "SLOT": "1", "IUSE": "abi"},
            "app-misc/v-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/y-3": {"EAPI": "8", "SLOT": "1"},
            "app-misc/r-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/plain-1": {"EAPI": "8", "RDEPEND": "app-misc/w"},
            "app-misc/either-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( app-misc/z[abi] app-misc/z )",
            },
            "app-misc/stuck-1": {"EAPI": "8", "RDEPEND": "app-misc/v"},
            "app-misc/older-1": {"EAPI": "8", "RDEPEND": "app-misc/y"},
            "app-misc/ranged-1": {"EAPI": "8", "RDEPEND": "<app-misc/r-2"},
            "app-misc/m-1": {"EAPI": "8", "SLOT": "1"},
            "app-misc/twice-1": {"EAPI": "8", "RDEPEND": "app-misc/m:1 app-misc/m"},
        },
    },
    # An installed plugin's upper bound on its host, as app-misc/openrgb-plugin-skin's
    # <app-misc/openrgb-1.0, where nothing in the world sets needs the plugin: emerge's
    # complete graph (--complete-graph-if-new-ver) keeps the host below it, even where another
    # plugin's newer version needs the host's newer one (fx).
    "upper-bound": {
        "bounded": True,
        "world": ["app-misc/host", "app-misc/fx"],
        "ebuilds": {
            "app-misc/host-1": {"EAPI": "8", "SLOT": "0/4"},
            "app-misc/host-2": {"EAPI": "8", "SLOT": "0/5"},
            "app-misc/skin-1": {
                "EAPI": "8",
                "RDEPEND": ">=app-misc/host-1:= <app-misc/host-2",
            },
            "app-misc/fx-1": {
                "EAPI": "8",
                "RDEPEND": ">=app-misc/host-1:= <app-misc/host-2",
            },
            "app-misc/fx-2": {"EAPI": "8", "RDEPEND": ">=app-misc/host-2:="},
        },
        "installed": {
            "app-misc/host-1": {"EAPI": "8", "SLOT": "0/4"},
            "app-misc/skin-1": {
                "EAPI": "8",
                "RDEPEND": ">=app-misc/host-1:0/4= <app-misc/host-2",
            },
            "app-misc/fx-1": {
                "EAPI": "8",
                "RDEPEND": ">=app-misc/host-1:0/4= <app-misc/host-2",
            },
        },
    },
    # A USE dependency the installed version was built without, which package.use now enables,
    # as dev-db/redis[jemalloc] needs dev-libs/jemalloc[stats]: emerge rebuilds the installed
    # version as configured (lib), or takes an older one when the installed one's ebuild is gone
    # (old).
    "use-rebuild": {
        "ebuilds": {
            "dev-libs/lib-1": {"EAPI": "8", "IUSE": "stats"},
            "dev-libs/old-1": {"EAPI": "8", "IUSE": "stats"},
            "app-misc/app-1": {
                "EAPI": "8",
                "RDEPEND": "dev-libs/lib[stats] dev-libs/old[stats]",
            },
        },
        "installed": {
            "dev-libs/lib-1": {"EAPI": "8", "IUSE": "stats"},
            "dev-libs/old-2": {"EAPI": "8", "IUSE": "stats"},
        },
        "world": ["dev-libs/lib", "dev-libs/old"],
        "user_config": {"package.use": ("dev-libs/lib stats", "dev-libs/old stats")},
    },
    # Every rule visibility follows: keywords (testing, missing, another arch's, negated, and
    # accepted by atoms of each specificity, by a wildcard, per repository and in the profile),
    # licenses (refused, accepted per package, by a group, conditional, in ||), masks and their
    # unmasks (the user's, the profile's, the repository's), properties, restrictions, and an
    # EAPI portage does not support.
    "visibility": {
        "world": ["app-misc/stable"],
        "ebuilds": {
            "app-misc/stable-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "DESCRIPTION": "A steady toolkit",
                "HOMEPAGE": "https://example.org/stable",
            },
            "app-misc/testing-1": {
                "EAPI": "8",
                "KEYWORDS": "~x86",
                "DESCRIPTION": "A toolkit still in testing",
            },
            "app-misc/none-1": {"EAPI": "8", "KEYWORDS": ""},
            "app-misc/other-1": {"EAPI": "8", "KEYWORDS": "amd64 ~arm"},
            "app-misc/negated-1": {"EAPI": "8", "KEYWORDS": "-x86 amd64"},
            "app-misc/all-but-1": {"EAPI": "8", "KEYWORDS": "-* x86"},
            "app-misc/accepted-1": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/anything-1": {"EAPI": "8", "KEYWORDS": ""},
            "app-misc/slotted-1": {"EAPI": "8", "KEYWORDS": "~x86", "SLOT": "1"},
            "app-misc/slotted-2": {"EAPI": "8", "KEYWORDS": "~x86", "SLOT": "2"},
            "app-misc/ranged-1": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/ranged-2": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/ranged-3": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/wildcard-1": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/profiled-1": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/keyworded-1": {"EAPI": "8", "KEYWORDS": "amd64"},
            "app-misc/eula-1": {"EAPI": "8", "KEYWORDS": "x86", "LICENSE": "EULA"},
            "app-misc/eula-ok-1": {"EAPI": "8", "KEYWORDS": "x86", "LICENSE": "EULA"},
            "app-misc/grouped-1": {"EAPI": "8", "KEYWORDS": "x86", "LICENSE": "TEST"},
            "app-misc/conditional-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "+bin",
                "LICENSE": "GPL-2 bin? ( EULA )",
            },
            "app-misc/conditional-off-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "bin",
                "LICENSE": "GPL-2 bin? ( EULA )",
            },
            "app-misc/either-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "LICENSE": "|| ( EULA GPL-2 )",
            },
            "app-misc/masked-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/masked-2": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/unmasked-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/profile-masked-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/repo-masked-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/interactive-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "PROPERTIES": "interactive",
            },
            "app-misc/fetch-1": {"EAPI": "8", "KEYWORDS": "x86", "RESTRICT": "fetch"},
            "app-misc/future-1": {"EAPI": "99", "KEYWORDS": "x86"},
            "app-misc/over-1::overlay": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/stable-2::overlay": {"EAPI": "8", "KEYWORDS": "~x86"},
        },
        "installed": {"app-misc/stable-1": {"EAPI": "8"}},
        "profile": {
            "package.accept_keywords": ("app-misc/profiled ~x86",),
            "package.keywords": ("app-misc/keyworded x86",),
            "package.mask": ("app-misc/profile-masked",),
        },
        "repo_configs": {"test_repo": {"package.mask": ("app-misc/repo-masked",)}},
        "user_config": {
            "make.conf": (
                'ACCEPT_LICENSE="* -EULA -@EULA"',
                'ACCEPT_PROPERTIES="* -interactive"',
                'ACCEPT_RESTRICT="* -fetch"',
            ),
            "package.accept_keywords": (
                "app-misc/accepted",
                "app-misc/anything **",
                "app-misc/slotted:2 ~x86",
                "<app-misc/ranged-3 ~x86",
                ">=app-misc/ranged-2 -~x86",
                "=app-misc/ranged-2 ~x86",
                "app-misc/wild* ~x86",
                "*/*::overlay ~x86",
            ),
            "package.license": ("app-misc/eula-ok EULA",),
            "package.mask": (
                "app-misc/masked",
                "app-misc/unmasked",
            ),
            "package.unmask": ("app-misc/unmasked",),
        },
    },
    # Every source of a flag's state, for the USE ledger and its stacking: a profile of its own
    # (make.defaults with USE_EXPAND, stable files, specificity between package.use atoms), the
    # user's profile, make.conf replacing a USE_EXPAND variable, package.use in a directory with
    # `*/*`, `VAR: -* x` and ties, package.env (`*/*` too) with FEATURES=test, RESTRICT=test, an
    # env file nothing names yet, and the repository's own profile files.
    "ledger": {
        "profile": {
            "eapi": ("9",),
            "use.force": ("x86", "pforce"),
            "use.mask": ("pmask", "umask"),
            "use.stable": ("stableflag",),
            "package.use": (
                "app-misc/a pkgflag",
                ">=app-misc/a-2 -pkgflag",
            ),
            "package.use.mask": ("=app-misc/a-1 masked",),
            "package.use.stable.force": ("app-misc/a stableforced",),
        },
        "files": {
            "profile/make.defaults": (
                'ARCH="x86"',
                'ACCEPT_KEYWORDS="x86"',
                'USE_EXPAND="VIDEO_CARDS LINGUAS"',
                'USE="pdefault -pminus conf"',
                'VIDEO_CARDS="vesa intel"',
                'LINGUAS="en"',
            ),
            "profile/use.stable.mask": ("stablemasked",),
            "etc/portage/profile/use.mask": ("-umask",),
            "etc/portage/package.use/00-base": (
                "# everything",
                "*/* glob",
                "",
                "app-misc/a user -conf VIDEO_CARDS: -* nvidia",
                "app-misc/a:0 slotflag",
            ),
            "etc/portage/package.use/10-more": (
                "=app-misc/a-2 exact",
                "app-misc/a more",
                ">=app-misc/a-1 ranged -glob",
                "<app-misc/a-3 -ranged",
            ),
            "etc/portage/package.env": (
                "*/* everywhere.conf",
                "app-misc/b withenv.conf",
                "app-misc/c withtest.conf",
            ),
            "etc/portage/env/everywhere.conf": ('USE="globalenv"',),
            "etc/portage/env/withenv.conf": ('USE="fromenv"', 'FEATURES="test"'),
            "etc/portage/env/withtest.conf": ('FEATURES="test"',),
            # Named by no package.env line, for a what-if to try.
            "etc/portage/env/tried/video.conf": ('USE="tried"', 'VIDEO_CARDS="nvidia"'),
        },
        "repo_configs": {
            "test_repo": {
                "use.mask": ("repomasked",),
                "package.use.force": ("app-misc/a repoforced",),
            }
        },
        "user_config": {
            "make.conf": ('USE="${USE} -pdefault linguas_*"', 'VIDEO_CARDS="radeon"'),
            "package.accept_keywords": ("=app-misc/a-2 ~x86",),
        },
        "ebuilds": {
            "app-misc/a-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": LEDGER_IUSE,
            },
            "app-misc/a-2": {
                "EAPI": "8",
                "KEYWORDS": "~x86",
                "IUSE": LEDGER_IUSE,
            },
            "app-misc/b-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "fromenv globalenv glob test",
            },
            "app-misc/c-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "test +idefault",
                "RESTRICT": "test",
            },
        },
        "installed": {
            "app-misc/a-1": {"EAPI": "8", "IUSE": LEDGER_IUSE, "USE": "idefault"},
            "app-misc/b-1": {"EAPI": "8", "IUSE": "fromenv globalenv glob test"},
            "app-misc/c-1": {"EAPI": "8", "IUSE": "test +idefault", "RESTRICT": "test"},
        },
        "world": ("app-misc/a", "app-misc/b", "app-misc/c"),
    },
    # Every source of visibility, for the visibility ledger and the configuration check:
    # ACCEPT_* in the profile and make.conf, a user license group, package.keywords and
    # package.accept_keywords (in a directory, an empty one defaulting to ~x86), masks and
    # unmasks in the repositories, the profile, the user's profile and the user's files (a
    # removal among them), package.license, package.properties and package.accept_restrict with
    # their `*/*` lines; and entries that match nothing or change nothing: package.use flags
    # outside IUSE, already set, undone by a later line or by the profile's package.use.force.
    "config": {
        "profile": {
            "package.mask": ("app-misc/m", "app-misc/pm"),
            "package.keywords": ("app-misc/pk x86",),
            "package.accept_keywords": ("app-misc/pak ~x86",),
        },
        "files": {
            "profile/make.defaults": (
                'ARCH="x86"',
                'ACCEPT_KEYWORDS="x86"',
                'ACCEPT_LICENSE="-* @FREE"',
            ),
            "etc/portage/license_groups": ("MINE EULA",),
            "etc/portage/profile/package.mask": ("app-misc/up",),
            "etc/portage/profile/package.unmask": ("app-misc/pm",),
            "etc/portage/package.accept_keywords/00-base": (
                "# kept",
                "=app-misc/k-2",
                "app-misc/nothing ~x86",
                "",
            ),
            "etc/portage/package.accept_keywords/10-more": (
                "app-misc/k ~x86",
                "app-misc/k-stable ~x86",
            ),
            "etc/portage/package.keywords": ("=app-misc/k-3 **",),
            "profile/package.use.force": ("app-misc/u forced",),
            "etc/portage/package.use": (
                "app-misc/u nope on off",
                "app-misc/u -off",
                "app-misc/u -forced",
                "app-misc/u on",
            ),
            "etc/portage/package.properties": (
                "*/* -interactive",
                "app-misc/p interactive",
            ),
            "etc/portage/package.accept_restrict": (
                "*/* -bindist",
                "app-misc/r fetch",
            ),
        },
        "repo_configs": {
            "test_repo": {
                "package.mask": ("app-misc/rm", "=app-misc/k-1"),
                "package.unmask": ("app-misc/ru",),
            }
        },
        "user_config": {
            "make.conf": (
                'ACCEPT_LICENSE="${ACCEPT_LICENSE} @BINARY-REDISTRIBUTABLE"',
                'ACCEPT_PROPERTIES="*"',
                'ACCEPT_RESTRICT="* -fetch"',
            ),
            "package.license": (
                "*/* -@MINE",
                "app-misc/l @MINE",
                "app-misc/gone EULA",
                # Another line for an atom: grabdict_package adds its tokens to the first's.
                "app-misc/l FOO",
            ),
            "package.mask": (
                "=app-misc/m-2",
                "-app-misc/rm",
                "app-misc/nothing",
                "=app-misc/u-1",
            ),
            "package.unmask": (
                "=app-misc/m-1",
                "app-misc/ru",
                "app-misc/u",
                "app-misc/k-stable",
            ),
        },
        "ebuilds": {
            "app-misc/k-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/k-2": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/k-3": {"EAPI": "8", "KEYWORDS": ""},
            "app-misc/k-stable-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/m-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/m-2": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/pm-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/up-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/rm-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/ru-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/pk-1": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/pak-1": {"EAPI": "8", "KEYWORDS": "~x86"},
            "app-misc/l-1": {"EAPI": "8", "KEYWORDS": "x86", "LICENSE": "EULA"},
            "app-misc/p-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "PROPERTIES": "interactive",
            },
            "app-misc/r-1": {"EAPI": "8", "KEYWORDS": "x86", "RESTRICT": "fetch"},
            "app-misc/u-1": {"EAPI": "8", "KEYWORDS": "x86", "IUSE": "+on off forced"},
        },
        "installed": {
            "app-misc/k-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/k-stable-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/m-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/u-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "IUSE": "+on off forced",
                "USE": "on forced",
            },
        },
        "world": ("app-misc/k", "app-misc/m"),
    },
    # Sets beyond the root ones: a repository's (a multiset directory of world candidates, one
    # nesting another, one naming what nothing provides), the user's (one nesting the
    # repository's, one naming a set that does not exist), and portage's own that read the vdb
    # and the repositories.
    "sets": {
        # Asked for by name, beside the root sets, in every plan comparison.
        "requested_sets": (
            "desktop",
            "tools",
            "absent",
            "mine",
            "broken",
            "live-rebuild",
            "downgrade",
            "unavailable",
        ),
        "world": ["app-misc/viewer", "app-misc/live"],
        "world_sets": ["@mine"],
        "sets": {
            "mine": ["@tools", "app-misc/solo"],
            "broken": ["@nonexistent", "app-misc/solo"],
        },
        "files": {
            "var/repositories/test_repo/sets.conf": (
                "[test sets]",
                "class = portage.sets.files.StaticFileSet",
                "multiset = true",
                "directory = ${repository:test_repo}/sets/",
                "world-candidate = True",
            ),
            "var/repositories/test_repo/sets/desktop": (
                "app-misc/viewer",
                "app-misc/editor",
                "@tools",
            ),
            "var/repositories/test_repo/sets/tools": ("dev-util/tool",),
            "var/repositories/test_repo/sets/absent": ("app-misc/nowhere",),
        },
        "ebuilds": {
            "app-misc/viewer-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/viewer-2": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/editor-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "RDEPEND": "dev-libs/a",
            },
            "dev-libs/a-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "dev-util/tool-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/solo-1": {"EAPI": "8", "KEYWORDS": "x86"},
            "app-misc/live-9999": {"EAPI": "8", "KEYWORDS": "", "PROPERTIES": "live"},
            # Older than the installed version.
            "app-misc/old-1": {"EAPI": "8", "KEYWORDS": "x86"},
            # Its dependencies changed without a revision bump.
            "app-misc/changed-1": {
                "EAPI": "8",
                "KEYWORDS": "x86",
                "RDEPEND": "dev-util/tool",
            },
        },
        "installed": {
            "app-misc/viewer-1": {"EAPI": "8"},
            "dev-util/tool-1": {"EAPI": "8"},
            "app-misc/solo-1": {"EAPI": "8"},
            "app-misc/live-9999": {"EAPI": "8", "KEYWORDS": "", "PROPERTIES": "live"},
            "app-misc/old-2": {"EAPI": "8"},
            "app-misc/changed-1": {"EAPI": "8"},
            # No ebuild left.
            "app-misc/gone-1": {"EAPI": "8"},
        },
        "user_config": {
            "package.accept_keywords": ("=app-misc/live-9999 **",),
        },
    },
    # Installed slots beside the one a dependency's best version takes: an older slot with an
    # update of its own and two whose IUSE grew, beside a new slot, which -uDN leaves alone.
    "oldslots": {
        "world": ["app-misc/tool"],
        "ebuilds": {
            "app-misc/tool-1": {
                "EAPI": "8",
                "RDEPEND": ">=dev-lang/rs-1:* sys-devel/cc",
            },
            "dev-lang/rs-1": {"EAPI": "8", "SLOT": "1", "IUSE": "extra"},
            "dev-lang/rs-2": {"EAPI": "8", "SLOT": "2", "IUSE": "extra"},
            "dev-lang/rs-3": {"EAPI": "8", "SLOT": "3", "IUSE": "extra"},
            "sys-devel/cc-15.1": {"EAPI": "8", "SLOT": "15"},
            "sys-devel/cc-15.2": {"EAPI": "8", "SLOT": "15"},
            "sys-devel/cc-16.1": {"EAPI": "8", "SLOT": "16"},
        },
        "installed": {
            "app-misc/tool-1": {
                "EAPI": "8",
                "RDEPEND": ">=dev-lang/rs-1:* sys-devel/cc",
            },
            "dev-lang/rs-1": {"EAPI": "8", "SLOT": "1"},
            "dev-lang/rs-2": {"EAPI": "8", "SLOT": "2"},
            "sys-devel/cc-15.1": {"EAPI": "8", "SLOT": "15"},
            "sys-devel/cc-16.1": {"EAPI": "8", "SLOT": "16"},
        },
    },
    # || alternatives ahead of a satisfied one, as python-any-r1 writes them: a newer slot of an
    # installed package, which -uD pulls in for an update and for a kept package, an older one
    # and one of a package with nothing installed, which it passes over.
    "newslot": {
        "world": ["app-misc/cert", "app-misc/kept", "app-misc/older", "app-misc/other"],
        "ebuilds": {
            "app-misc/cert-1": {"EAPI": "8"},
            "app-misc/cert-2": {
                "EAPI": "8",
                "BDEPEND": "|| ( dev-lang/py:3.15 dev-lang/py:3.14 )",
            },
            "app-misc/kept-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-lang/py:3.15 dev-lang/py:3.14 )",
            },
            "app-misc/older-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-lang/py:3.13 dev-lang/py:3.14 )",
            },
            "app-misc/other-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-lang/jit dev-lang/py:3.14 )",
            },
            "dev-lang/py-3.13.1": {"EAPI": "8", "SLOT": "3.13"},
            "dev-lang/py-3.14.1": {"EAPI": "8", "SLOT": "3.14"},
            "dev-lang/py-3.14.2": {"EAPI": "8", "SLOT": "3.14"},
            "dev-lang/py-3.15.1": {"EAPI": "8", "SLOT": "3.15"},
            "dev-lang/jit-1": {"EAPI": "8"},
        },
        "installed": {
            "app-misc/cert-1": {"EAPI": "8"},
            "app-misc/kept-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-lang/py:3.15 dev-lang/py:3.14 )",
            },
            "app-misc/older-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-lang/py:3.13 dev-lang/py:3.14 )",
            },
            "app-misc/other-1": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-lang/jit dev-lang/py:3.14 )",
            },
            "dev-lang/py-3.14.1": {"EAPI": "8", "SLOT": "3.14"},
        },
    },
    # Unsatisfied || groups naming a package with another slot installed, as ghostty's
    # || ( zig-bin zig ) beside zig-utils.eclass's || ( zig[llvm(+)] zig-bin ): emerge takes the
    # installed package's alternative whatever its place, and the first of those with nothing
    # installed.
    "otherslot": {
        "world": ["x11-terms/fresh", "x11-terms/gt", "x11-terms/rev"],
        "ebuilds": {
            "x11-terms/gt-1": {"EAPI": "8"},
            "x11-terms/gt-2": {
                "EAPI": "8",
                "BDEPEND": "|| ( dev-lang/zbin:0.17 dev-lang/z:0.17 ) "
                "|| ( dev-lang/z:0.17 dev-lang/zbin:0.17 )",
            },
            "x11-terms/fresh-1": {"EAPI": "8"},
            "x11-terms/fresh-2": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-lang/y dev-lang/ybin )",
            },
            "x11-terms/rev-1": {"EAPI": "8"},
            "x11-terms/rev-2": {
                "EAPI": "8",
                "RDEPEND": "|| ( dev-lang/z:0.17 dev-lang/zbin:0.17 )",
            },
            "dev-lang/zbin-0.15.2": {"EAPI": "8", "SLOT": "0.15"},
            "dev-lang/zbin-0.17.1": {"EAPI": "8", "SLOT": "0.17"},
            "dev-lang/z-0.17.1": {"EAPI": "8", "SLOT": "0.17"},
            "dev-lang/y-1": {"EAPI": "8"},
            "dev-lang/ybin-1": {"EAPI": "8"},
        },
        "installed": {
            "x11-terms/fresh-1": {"EAPI": "8"},
            "x11-terms/gt-1": {"EAPI": "8"},
            "x11-terms/rev-1": {"EAPI": "8"},
            "dev-lang/zbin-0.15.2": {"EAPI": "8", "SLOT": "0.15"},
        },
    },
}
