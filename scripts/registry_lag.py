#!/usr/bin/env python3
"""registry_lag.py — session 206. THE DISTANCE NOBODY WAS MEASURING.

205 §3 closed a fifty-version npm backlog in one publish. The failure it fixed was
NOT "we did not publish once" — it was:

    we did not publish for 42 sessions, and NOTHING MEASURED THE GAP,

while the blocker the whole time was one stale `_authToken` line in `~/.npmrc`
that nothing ever re-tested. Six patch releases went into building checks around
the CONSEQUENCES of not publishing (a staged addon that had fossilised at the
last publish) before anyone re-ran the publish itself.

🔴 WHY THIS IS A FILE IN `scripts/` AND NOT CHECK 7 OF THE RELEASE SCRIPT.
Checks 1-6 live in `host/_to_delete/release<N>.py`, which is GITIGNORED SCRATCH,
copied forward by hand each session. That is precisely 205 §23's meta-rule —
*a number carried in the handoff is a number no gate reads* — and a lag ceiling
that survives only by being copied is the same class of artefact as the "26 CI
jobs" that was carried for many sessions and meant something else. The ceiling
below is in the repository, diffable, and its refusal is proved by `--selftest`.

🔴 THE LIVE READING AND THE REFUSAL PROOF RUN IN DIFFERENT PLACES, ON PURPOSE.
The LIVE reading needs the registry and is only ACTIONABLE at a release cut —
between cuts it is a number nobody can do anything about, and a gate that reddens
where no one can fix it trains people to ignore it. The release script calls it;
CI does not, because making every push depend on registry reachability buys a
signal nobody would act on at the cost of real flake.

🔴 BUT `--selftest` IS PURE — NO NETWORK, NO REGISTRY — AND IT RUNS IN CI, as a
STEP in the existing `contract-check` job rather than a 27th job (44th session
running). That is the half that carries 204 §8.27: *a check that has never refused
has not been audited*. The table below has FOUR refusing rows and CI is what keeps
them refusing. Without it, `LAG_CEILING` is a literal nobody ever re-derives —
which is the exact class of artefact this file exists to replace.

🔴 A NETWORK FAILURE IS A REFUSAL, NOT A SILENCE, AND THAT IS THE WHOLE LESSON.
The 42-session blocker was a command that returned an error which got written down
as a standing decision instead of being re-run. If this check treated "cannot reach
the registry" as "nothing to report", it would fail in exactly the way the incident
it exists to prevent failed. Unreachable is RED. The only way past it is
`--offline-declared`, which is a claim a human makes on the record, in the release
commit, and which prints as a declaration rather than a pass.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = "breakpoint-mcp"

# 🔴 THE DECLARED CEILING, sized against the incident it exists to catch. Publishing
# stopped at `1.29.0`; the very next cut was already one tag behind, and by the time
# anyone looked it was fifty. A ceiling this low refuses within the first week while
# still admitting a same-session patch burst — `1.72.1` through `1.72.5` were cut
# inside a single session and stay legal.
#
# This is a CEILING and not a floor, so the collapse-to-zero failure mode every floor
# in this tree guards against does not apply: zero lag is the HEALTHY reading. What
# can still collapse is the tag population, so that carries its own floor below.
LAG_CEILING = 3

# The tag corpus this distance is counted in, which must not silently empty out.
# 206 §3 measured it at more than a hundred.
TAG_FLOOR = 100

# 🔴 269 — THE SECOND DISTANCE, AND `registry-lag-blind-past-tag` is the row it closes.
#
# `lag()` counts TAGS the registry has not got. It is therefore structurally unable to
# see a COMMIT that no tag names, and it printed 🟢 on both sides of the same defect
# within twenty minutes at 260 — before that publish, `distance one, within ceiling`,
# while four merges of user-reaching work sat past the newest tag, among them a pipe
# truncation that silently cut every piped `tools --json` at one buffer; after it,
# `distance zero, within ceiling`, over a registry artifact that differed from its own
# tag by nearly nine hundred inserted lines. Same blindness, opposite sign, green both
# times.
#
# The instrument answers *how many tags has npm not got yet* and is read as *how far is
# the registry behind the work*. Those are the same number only in a history where every
# commit is tagged, and this history is not one: 248's own block already recorded the
# other face of it — a merged-but-untagged release cut reads a lag of zero — and treated
# it as a curiosity of the counter rather than opening the row.
#
# 🔴 TWO CEILINGS AND NOT A SUM, WHICH IS WHAT THE ROW ASKED FOR IN WORDS. The two
# numbers go stale in OPPOSITE directions: publishing drives `lag` to zero and leaves
# this one untouched; tagging drives this one to zero and leaves `lag` where it was. One
# ceiling over their total would let either be hidden by the other going green, which is
# the same reader-collapse this file exists to stop.
#
# 🔴 MEASURED, NOT PICKED. Every interval between consecutive tags across this
# repository's last twenty-five releases has a median of two, and every one of them is
# seven or under except `v1.74.0 -> v1.74.1`, which is twenty-six — the window 248's own
# session measured as twenty-five commits carrying exactly one change a user could
# observe. This ceiling admits the largest healthy interval and refuses that one, which
# is `LAG_CEILING`'s own shape one axis over.
# 🆕 309 — AND THE CEILING MOVED OFF THAT NUMBER ONTO A DIFFERENT ONE, BECAUSE THE
# NUMBER ABOVE COULD NOT TELL PLUMBING FROM PRODUCT. Every commit past the newest tag
# counted the same, so eight commits of gate wiring and eight commits of unreleased
# user-facing work read identically — and the alarm was therefore about to refuse a
# session whose shipped trees had not moved by a single byte. That is 308 §2.3's finding
# one file over: an alarm that cannot distinguish cannot be answered, and 308 §5.1's, which
# is that a number unable to be wrong in the way that matters is not a measurement.
#
# 🔴 AND THE OLD CEILING HAD STOPPED DESCRIBING THIS REPOSITORY, WHICH IS THE SHARPER
# HALF. It was measured across twenty-five release intervals whose median TOTAL was two.
# The last four intervals are eleven, fourteen, fourteen and fifteen — every one of them
# above the ceiling that governed them, green only because a cut resets the count. The
# apparatus now moves several times for every time the product does, so a budget counted
# in commits was measuring the wrong population before it was measuring it wrongly.
#
# 🟢 THE REPLACEMENT IS MEASURED OVER THE SAME TWENTY-FIVE INTERVALS, counting only the
# commits that touch a tree the registry actually serves. Their median is one, their
# largest is `6` — `v1.83.0 -> v1.84.0`, a real MINOR — and this ceiling admits that
# largest healthy interval exactly, with no slack under it for a regression to hide in.
# 🔵 The population it counts over is NOT typed here: it is derived from
# `release_names.SHIPPED_SOURCE`, the map `--assert-map` already asserts in both
# directions, so the question *what does a user receive* has one answer in this tree
# rather than two that can drift.
UNSHIPPED_CEILING = 6

TAG_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


def shipped_paths() -> list[str]:
    """The tracked paths that produce what the registry serves, from ONE roster.

    🔴 DERIVED, NEVER TYPED. `release_names.SHIPPED_SOURCE` maps each root of the packed
    tarball to the tracked source that produces it, and `--assert-map` already asserts
    that map in both directions on every run. A second list here would be a second answer
    to *what does a user receive*, and two rosters that must agree are one roster and a
    latent disagreement — 246's finding, and the reason `discover` halves exist.
    """
    import release_names
    return sorted({src for src, _glob in release_names.SHIPPED_SOURCE.values()})


def parse_tags(names: list[str]) -> list[tuple[int, int, int]]:
    """Every `vX.Y.Z` tag as a sortable triple, ascending. Non-matching names drop."""
    return sorted(tuple(int(g) for g in m.groups())
                  for m in (TAG_RE.match(n.strip()) for n in names) if m)


def lag(registry_version: str, tag_names: list[str],
        tag_floor: int | None = None) -> tuple[int, str]:
    """(distance, explanation) — how many released tags are NEWER than the registry.

    🔴 `tag_floor` IS A PARAMETER RATHER THAN A READ OF THE GLOBAL, and that is not a
    style choice. The self-test has to drive rows both under the live floor and out from
    under it, and the first draft did that by ASSIGNING TO THE MODULE GLOBAL. That put
    three `TAG_FLOOR = ...` statements in this file, `floor_pin_gate.py`'s DISCOVER half
    read every one of them as a floor declaration, and two of them could never be pinned
    by anything because they are not the constant — they are a probe rewriting it.
    Threading it through the signature leaves exactly ONE assignment in the file, which
    is the one the gate pins.

    🔴 THE DISTANCE IS COUNTED IN TAGS, NOT IN SEMVER ARITHMETIC. "1.29.0 to 1.72.7"
    is not a number; "fifty tags were cut and none of them were published" is. The
    tag list is what this repository actually released, so it is the only honest
    denominator. A version on the registry that this repository never tagged is not
    a small lag — it is an ANOMALY, and it refuses separately below.
    """
    floor = TAG_FLOOR if tag_floor is None else tag_floor
    tags = parse_tags(tag_names)
    if len(tags) < floor:
        return -1, (f"the tag population collapsed to {len(tags)} (floor {floor}). "
                    f"This reader cannot compute a distance it cannot measure — check "
                    f"`git fetch --tags` before reading this as a real finding")
    m = TAG_RE.match(f"v{registry_version.strip()}")
    if not m:
        return -1, f"registry version {registry_version!r} is not a vX.Y.Z version"
    reg = tuple(int(g) for g in m.groups())
    if reg not in tags:
        return -1, (f"THE REGISTRY IS PUBLISHING {registry_version}, WHICH THIS "
                    f"REPOSITORY HAS NEVER TAGGED. That is not a lag, it is a "
                    f"provenance failure — something was published from a tree that "
                    f"is not in this history. Do not cut a release over it")
    newer = [t for t in tags if t > reg]
    return len(newer), (f"{len(newer)} tag(s) newer than the published "
                        f"{registry_version}: "
                        f"{', '.join('v%d.%d.%d' % t for t in newer) or '(none)'}")


def untagged(commits: int, tag_names: list[str],
             tag_floor: int | None = None) -> tuple[int, str]:
    """(commits past the newest tag, explanation) — the distance `lag()` cannot see.

    🔴 THE DENOMINATOR IS THE SAME TAG CORPUS, so it carries the same floor, and for the
    same reason: a reader whose population has silently emptied answers zero and reads as
    healthy. `git rev-list --count v0.0.0..HEAD` against a clone with no tags does not
    fail — it counts the whole history or nothing at all depending on how it is asked,
    and either answer is a number this file would print beside a 🟢.

    🔴 AND `commits` IS A PARAMETER, NOT A GIT CALL. `lag()`'s docstring records what
    happened when its floor was a module global the self-test reassigned: three
    `TAG_FLOOR = ...` statements in one file, two of which no gate could pin. The same
    rule applies to the reading itself — the pure half is driven by the table below and
    the impure half is `head_past_newest_tag()`, so the decision is provable without a
    repository and the repository is read in exactly one place.
    """
    floor = TAG_FLOOR if tag_floor is None else tag_floor
    tags = parse_tags(tag_names)
    if len(tags) < floor:
        return -1, (f"the tag population collapsed to {len(tags)} (floor {floor}). "
                    f"A commit distance measured from a tag that is not there is not a "
                    f"small number, it is no measurement")
    if commits < 0:
        return -1, (f"the commit count came back {commits}, which git does not produce "
                    f"— treat it as unread rather than as zero")
    newest = "v%d.%d.%d" % tags[-1]
    return commits, (f"{commits} commit(s) on HEAD that {newest} does not name"
                     if commits else f"HEAD is {newest}")


def unshipped(shipped: int, total: int, tag_names: list[str],
              tag_floor: int | None = None) -> tuple[int, str]:
    """(commits past the newest tag that touch shipped source, explanation).

    🔴 THIS IS THE ONE THE CEILING JUDGES, AND `untagged()` ABOVE IS NOW NEWS. The two
    are the same walk partitioned: every commit `untagged()` counts either touches a tree
    the registry serves or does not, and only the first kind is work waiting to reach a
    person. 308 §2.3 drew this line for the weekly sweep — *is there something someone
    must do that will not undo itself next week* — and a merge that moved no shipped byte
    fails that test however many of them there are.

    🔴 THE PARTITION IS ASSERTED, NOT ASSUMED. A commit touching shipped source is one of
    the commits past the tag, so `shipped` can never exceed `total`; a pair that says
    otherwise is a reader disagreeing with itself and is refused rather than reported.
    306 §5.1's membership arm, in the shape this population can carry it.

    🔵 AND `untagged()` KEEPS ITS NUMBER UNCHANGED. It is a header atom with a
    cross-block identity on it — `untagged(N) == untagged(N-1) + MOVED(N)`, 307's — and
    re-pointing the number under a claim that compares it across eighty registered blocks
    would have broken a population to fix a ceiling.
    """
    floor = TAG_FLOOR if tag_floor is None else tag_floor
    tags = parse_tags(tag_names)
    if len(tags) < floor:
        return -1, (f"the tag population collapsed to {len(tags)} (floor {floor}). "
                    f"A commit distance measured from a tag that is not there is not a "
                    f"small number, it is no measurement")
    if shipped < 0 or total < 0:
        return -1, (f"the commit counts came back {shipped} of {total}, which git does "
                    f"not produce — treat them as unread rather than as zero")
    if shipped > total:
        return -1, (f"{shipped} commit(s) touch shipped source out of {total} past the "
                    f"newest tag, which is not a partition — a commit that touches "
                    f"shipped source IS one of the commits past the tag, so this reader "
                    f"disagrees with itself and neither number can be spent")
    newest = "v%d.%d.%d" % tags[-1]
    if not total:
        return 0, f"HEAD is {newest}, so nothing is waiting to ship"
    if not shipped:
        return 0, (f"none of the {total} commit(s) past {newest} touch a tree the "
                   f"registry serves — the work is real and no user is waiting for it")
    return shipped, (f"{shipped} of {total} commit(s) past {newest} touch shipped "
                     f"source — that is what a cut would deliver")


def head_past_newest_tag() -> tuple[int, str]:
    """(commits from the newest vX.Y.Z tag to HEAD, problem) — reads the repository."""
    tags = parse_tags(git_tags())
    if not tags:
        return -1, "no vX.Y.Z tag in this clone — run `git fetch --tags`"
    newest = "v%d.%d.%d" % tags[-1]
    r = subprocess.run(["git", "rev-list", "--count", f"{newest}..HEAD"],
                       cwd=str(ROOT), capture_output=True, text=True)
    if r.returncode != 0:
        return -1, f"`git rev-list {newest}..HEAD` exited {r.returncode}"
    return int(r.stdout.strip() or -1), ""


def shipped_past_newest_tag() -> tuple[int, str]:
    """(commits from the newest tag to HEAD that touch shipped source, problem).

    🔴 THE IMPURE HALF, AND IT IS THE ONLY PLACE THE REPOSITORY IS READ for this number —
    `lag()`'s docstring records what happened the one time a reading and its decision
    shared a function. The path list is `shipped_paths()`, so a change to what this
    project ships moves this reading without anybody editing this file.
    """
    tags = parse_tags(git_tags())
    if not tags:
        return -1, "no vX.Y.Z tag in this clone — run `git fetch --tags`"
    newest = "v%d.%d.%d" % tags[-1]
    r = subprocess.run(["git", "rev-list", "--count", f"{newest}..HEAD", "--"]
                       + shipped_paths(), cwd=str(ROOT), capture_output=True, text=True)
    if r.returncode != 0:
        return -1, f"`git rev-list {newest}..HEAD -- <shipped>` exited {r.returncode}"
    return int(r.stdout.strip() or -1), ""


def registry_version() -> str | None:
    """`latest` on the registry, or None if the registry could not be reached."""
    try:
        r = subprocess.run(["npm", "view", PKG, "version"],
                           capture_output=True, text=True, timeout=45)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def local_version() -> str:
    return json.loads((ROOT / "host" / "package.json").read_text())["version"]


# ══ 🆕 279 — THE SECOND REGISTRY QUESTION, AND SIX SESSIONS ASKED IT OF ONE NAME ══════
#
# 🔴 `sdk-v2-migration` (226) HAS BEEN RE-READ AT 250, 257, 262, 267 AND 278, AND EVERY
# ONE OF THOSE READINGS RAN `npm view @modelcontextprotocol/sdk dist-tags`, SAW NO 2.x,
# AND RE-TARGETED THE ROW. All five readings were correct about that package and none of
# them could have answered the question: the TypeScript SDK's version 2 shipped on
# 2026-07-27 as `@modelcontextprotocol/core`, `/server`, `/client`, `/node` and
# `/express`, published from the same repository, while `@modelcontextprotocol/sdk`
# stayed frozen at its 1.x. The row's own text pinned the reader to one name — *check
# `npm view @modelcontextprotocol/sdk dist-tags` first* — and a Tier 1 row waited
# fifty-three sessions for a release that had already happened under different ones.
#
# So the population is DERIVED and never typed: every package the registry serves from
# the same repository as the dependency `host/package.json` actually pins. A rename, a
# split or a sixth sibling joins the reading by itself; a curated list of names is the
# thing that just cost fifty-three sessions.
#
# The comparison is on the MAJOR only. A minor upstream of the pinned range is
# `sdk-drift.yml`'s job — that workflow rebuilds against the newest version IN RANGE, and
# a range cannot contain a new major, which is why the early-warning built for exactly
# this class was structurally unable to see it.
UPSTREAM_SCOPE = "@modelcontextprotocol"


def major_of(spec: str) -> int:
    """The major a version or range denotes, or -1 when nothing in it is a version.

    PURE. `^1.29.0`, `~1.29.0`, `>=1.29.0 <2`, `1.29.0` and `v1.29.0` all read 1.
    """
    m = re.search(r"(\d+)\.\d+", str(spec or ""))
    return int(m.group(1)) if m else -1


def pinned_upstream(root: Path = ROOT) -> "dict[str, str]":
    """{package: range} — every `UPSTREAM_SCOPE` dependency `host/package.json` pins."""
    pkg = json.loads((root / "host" / "package.json").read_text())
    out = {}
    for field in ("dependencies", "devDependencies", "peerDependencies"):
        for name, spec in (pkg.get(field) or {}).items():
            if name.startswith(UPSTREAM_SCOPE + "/"):
                out[name] = str(spec)
    return out


def siblings_of(rows: "list[dict]", repo: str,
                scope: str = UPSTREAM_SCOPE) -> "dict[str, str]":
    """{package: newest version} for every search row published from `repo` — PURE.

    The repository is the join, not the scope: `@modelcontextprotocol/inspector` and
    `/conformance` carry the same scope and are different projects, and the repository
    tells them apart where the scope cannot.

    🆕 284 — AND THE SCOPE IS NOW A SECOND CONDITION, BECAUSE A REPOSITORY URL IS A CLAIM
    IN SOMEBODY ELSE'S `package.json` RATHER THAN A FACT ABOUT OWNERSHIP. Raising the
    search cap from npm's default of twenty made that visible immediately: the repo-only
    join returned twelve more "siblings", and they are FORKS AND RE-PUBLISHES —
    `@big-whale-labs/modelcontextprotocol-sdk`, `composiohq-modelcontextprotocol-
    typescript-sdk`, `modelcontextprotocol-cjs` and nine others. A fork keeps the
    upstream repository in its manifest, so every one of them answered the join, and the
    deferral row refused because a stranger had "joined the family".

    🔵 THE CONJUNCTION KEEPS BOTH ARGUMENTS AND COSTS ONE. Same repository excludes
    `inspector` and `conformance`, which is 281's reason for the join; same scope excludes
    the forks, which is 284's. What it gives up is 281's other case — a genuine sibling
    published OUTSIDE the scope would now be missed — and that is the smaller error by a
    wide margin: the cost of missing one is an unasked question, and the cost of admitting
    twelve is a gate that refuses every week about people we have no relationship with.
    Stated rather than silently traded, because it is a real narrowing.
    """
    want = repo_key(repo)
    if not want:
        return {}
    prefix = scope if scope.endswith("/") else scope + "/"
    out = {}
    for r in rows or []:
        name = str(r.get("name") or "")
        got = repo_key(str((r.get("links") or {}).get("repository")
                           or r.get("repository") or ""))
        if name and got and got == want and name.startswith(prefix):
            out[name] = str(r.get("version") or "")
    return out


def repo_key(url: str) -> str:
    """`git+https://github.com/owner/name.git` -> `github.com/owner/name` — PURE."""
    s = re.sub(r"^git\+", "", str(url or "")).strip()
    s = re.sub(r"^[a-z+]+://", "", s)
    s = re.sub(r"^[^@/]+@", "", s).replace(":", "/", 1) if s.startswith("git@") else s
    return re.sub(r"\.git$", "", s).rstrip("/").lower()


def upstream_problems(pins: "dict[str, str]",
                      family: "dict[str, str]",
                      deprecated: "dict[str, str] | None" = None,
                      deferred: "dict[str, dict] | None" = None,
                      reading: "dict[str, dict] | None" = None
                      ) -> "tuple[list[str], list[str]]":
    """(problems, notes) — is a MAJOR newer than what this tree pins on the registry?

    PURE over both readings, so every direction is drivable from a fixture and none of it
    needs a network — 235 §6.3, and the reason five hand-run readings of this question
    left nothing behind that a later session could re-run.

    🔴 A TREE THAT PINS NOTHING IN THE SCOPE IS UNREAD AND NOT GREEN. There is no newest
    major to compare against a pin that does not exist, and answering *no newer major*
    about a tree with no dependency is the confident-and-wrong shape this whole reader
    exists to stop.

    🆕 281 — `deferred` is the written argument for staying, `deprecated` is what the
    registry says about the packages that argument rests on. Both default to the shape
    that changes nothing: no deferral, and a deprecation reading nobody took. A caller
    that passes a deferral and no deprecation reading is refused by `deferral_problems`
    rather than believed.
    """
    if not pins:
        return ([], [f"SDK_UPSTREAM UNREAD — `host/package.json` pins nothing in "
                     f"{UPSTREAM_SCOPE}, so there is no major to compare"])
    if not family:
        return ([], ["SDK_UPSTREAM UNREAD — the registry listed no package published "
                     "from the same repository as the pinned dependency"])
    ours = max(major_of(s) for s in pins.values())
    ahead = sorted((n, v) for n, v in family.items() if major_of(v) > ours)
    if not ahead:
        return ([], [f"SDK_UPSTREAM 🟢 major {ours} — {len(family)} package(s) from that "
                     f"repository and none is ahead of what this tree pins"])
    held, why_held = deferral_problems(family, deprecated, deferred, reading)
    if held:
        return (held, [])
    if why_held:
        return ([], why_held)
    return ([f"🔴 SDK_UPSTREAM REFUSED — the tree pins major {ours} and the registry "
             f"serves major {max(major_of(v) for _, v in ahead)} from the same "
             f"repository: " + ", ".join(f"{n} {v}" for n, v in ahead)
             + ".\n  This is the reading `sdk-v2-migration` (226) has been re-targeted "
               "against five times while asking one package name. Migrate, or say in the "
               "row which packages the answer lives in and why they do not apply."], [])


# ══ 🆕 281 — A DEFERRAL A READER CAN REFUSE ═══════════════════════════════════════════
#
# 280 closed `sdk-v2-migration` (226) against a full measurement and NOT by migrating:
# v2 kept the four task RPCs and dropped the server-side implementation behind them, so
# the whole cost of moving is one import with no home. That is a decision, and a decision
# a reader cannot see is the thing this file was built at 279 to stop.
#
# 🔴 THE READING ABOVE REFUSES FOREVER UNTIL SOMEBODY MIGRATES, WHICH IS THE SAME DEFECT
# ONE TURN LATER. A check that is red for a reason everybody already knows is a check
# people stop reading — 279's own argument for keeping `--upstream` out of `ci.yml`, made
# there about a red that would train people to ignore it, and true here of a red that
# would sit in `sdk-drift.yml` every Monday for as long as the deferral holds. Silencing
# it is not the answer either: that is 205 §3's forty-two sessions.
#
# So a deferral is a ROW, and the row is refused the moment its argument stops holding.
# 279's own refusal text asked for exactly this — *migrate, or say in the row which
# packages the answer lives in and why they do not apply* — and had nowhere to say it.
#
# 🔴 AND THE ROW CANNOT BE WRITTEN WITHOUT NAMING THE UPSTREAM IT WAS ARGUED AGAINST.
# That is 280's finding-to-carry applied to the row that produced it: `PROVENANCE` found
# `npm.untagged`'s population because a table would not take a row without answering
# *TREE, CLONE or REMOTE*. This table will not take a row without `seen` — the family's
# API coordinates at the moment the argument was made — so the argument is pinned to a
# measurement rather than to a memory of one. 279 §9's rule is the whole point: AN
# EXEMPTION WHOSE REASON HAS EXPIRED READS EXACTLY LIKE ONE WHOSE REASON HOLDS, unless
# the reason is re-derived on every run.
#
# The coordinate is `MAJOR.MINOR` and not the full version, and that is semver's own
# line rather than a taste: a PATCH adds no API, so it cannot give the missing symbols a
# home and it does not move the argument. A MINOR can, and does move it.
DEFER_SEEN, DEFER_WHY, DEFER_BLOCKED = "seen", "why", "blocked_by"
# 🆕 325 — A PACKAGE THE ARGUMENT RESTS ON THAT THE REPOSITORY JOIN CANNOT SEE.
# `siblings_of` joins on the repository, so a package upstream publishes from ANOTHER
# repository is invisible to it however central it is to the deferral — and an entry in
# `seen` it cannot place would read as GONE and refuse every Monday. `also` names such
# packages; `upstream_reading` asks the registry for each one by name and holds its
# version against `seen` exactly like a sibling's. Every `also` name must be in `seen`.
DEFER_ALSO = "also"

UPSTREAM_DEFERRED: "dict[str, dict]" = {
    "@modelcontextprotocol/sdk": {
        # Measured at 281 by `npm search @modelcontextprotocol --json`, joined on the
        # repository exactly as `siblings_of` joins it.
        #
        # 🆕 284 — AND THE ROW DID ITS JOB: IT REFUSED, ON A SIBLING JOINING. `sdk-drift`
        # had been red for two weeks and this was one of its two causes.
        # `@modelcontextprotocol/hono` published at 2.0.0 and `deferral_problems` stopped
        # the run — not because anything about the argument had changed, but because
        # NOBODY HAD LOOKED, which is the only state 281 built this table to make
        # visible. 279 §9's rule, enforced: an exemption whose reason has expired reads
        # exactly like one whose reason holds.
        #
        # 🔵 SO IT WAS READ, NOT BUMPED. `npm pack @modelcontextprotocol/hono` at 2.0.0:
        # a Hono HTTP-transport adapter, ZERO dependencies, ONE entry point, and a
        # full-tree grep for all four blocked symbols returns nothing. It gives none of
        # them a home, so the deferral is unchanged and this line records the reading
        # rather than the conclusion. The distinction is the whole value of the row —
        # updating `seen` without opening the tarball would satisfy this gate forever
        # while meaning nothing, and that is the failure mode 205 §3 spent forty-two
        # sessions inside.
        DEFER_SEEN: {
            "@modelcontextprotocol/sdk": "1.32",
            "@modelcontextprotocol/core": "2.6",
            "@modelcontextprotocol/server": "2.6",
            "@modelcontextprotocol/client": "2.6",
            "@modelcontextprotocol/node": "2.1",
            "@modelcontextprotocol/express": "2.0",
            "@modelcontextprotocol/hono": "2.0",
            # 🆕 284, SECOND READING — and the first one had the wrong family. Raising the
            # search cap and adding the scope condition surfaced two more genuine siblings
            # that npm's default twenty rows had never shown: `codemod` (a migration
            # tool for the v1->v2 rename) and `fastify` (a transport adapter). Both
            # packed and read at 2.0.0; a full-tree grep for all four blocked symbols
            # returns nothing in either, exactly as in `hono`. The deferral is unchanged
            # for the third time today, and the value of writing that down is that the
            # NEXT sibling gets read rather than assumed.
            "@modelcontextprotocol/codemod": "2.6",
            "@modelcontextprotocol/fastify": "2.0",
            # 🆕 325 — READ, NOT BUMPED, a fourth time; the minor releases of 2026-09-28
            # reddened this row and the argument was re-derived before `seen` moved.
            # Packed and grepped for all four blocked symbols: sdk 1.31.0 still carries
            # them (14/10/8/8 files — the positive control), core/server/client/codemod
            # 2.2.0 and node 2.1.0 carry none. Both families still declare
            # LATEST_PROTOCOL_VERSION 2025-11-25, so the wire half of the argument stands.
            #
            # 🔵 AND THE ONE PACKAGE THAT COULD HAVE GIVEN THEM A HOME LIVES ELSEWHERE.
            # Tasks left the SDK repository for `modelcontextprotocol/ext-tasks`, which the
            # join cannot see, so it is named below under `also`. Read at 0.2.2: a
            # REQUESTER (`./client`, calling tools through tasks) and a RECEIVER whose
            # methods are only `sampling/createMessage` and `elicitation/create` — the
            # client side of tasks. No server-side `tools/call` task execution, no store,
            # none of the four symbols. The deferral holds; when ext-tasks gains a
            # server receiver, this row is the one that has to move.
            "@modelcontextprotocol/ext-tasks": "0.2",
            # 🆕 326 — READ, NOT BUMPED, a fifth time, one week after the fourth. `sdk-drift`
            # #29 refused on sdk 1.31 -> 1.32 and core/server/client/codemod 2.2 -> 2.3;
            # by the reading they stood at 1.32.1 and 2.3.1. Packed and grepped for all
            # four blocked symbols: sdk 1.32.1 and 1.32.0 carry them in 14/10/8/8 files,
            # the counts 1.31.0 had (the positive control); core, server, client and
            # codemod 2.3.1 carry none, and neither do node 2.1.1, express 2.0.2,
            # hono 2.0.2, fastify 2.0.1 or ext-tasks 0.2.2, which is the version 325 read.
            #
            # 🔵 AND THE ZERO WAS GIVEN A CONTROL OF ITS OWN. The v2 trees are not minified
            # past reading: `McpServer` is in 22 files of server 2.3.1, and the five
            # `tasks/*` method strings are in server and client. What they do not hold is
            # any identifier shaped like a task store or a task capability check, under
            # these names or another. LATEST_PROTOCOL_VERSION is 2025-11-25 in sdk 1.32.1
            # and in core 2.3.1. The deferral holds.
            #
            # 🔴 UPSTREAM NOW PUBLISHES TWICE A WEEK (09-23, 09-28, 10-02, 10-05), and
            # `seen` is held at major.minor, so this row refuses on most Mondays and each
            # refusal costs this reading by hand. That is a price, not a defect; whether
            # the canary should take the reading itself is a ruling this commit leaves
            # open (BP-0033). 🆕 331 — ruled (b) on 11-04 and built: `reading_problems`.
            #
            # 🆕 327 (BP-0038) — READ, NOT BUMPED, a sixth time, and this time late. `sdk-drift`
            # #33 (10-26) and #34 (11-02) refused on core/server/client/codemod 2.3 -> 2.4
            # (all published 10-23) and nobody read either run, which is the price the line
            # above named, paid twice. Packed and grepped for all four blocked symbols: sdk
            # 1.32.2 and 1.32.1 carry them in 14/10/8/8 files (the positive control, the
            # counts every v1 reading has had); core, server, client and codemod 2.4.0 carry
            # none, and neither do node 2.1.2, express 2.0.2, hono 2.0.2, fastify 2.0.1 or
            # ext-tasks 0.2.2. The zero's own control: `McpServer` is in 28 files of server
            # 2.4.0, and the five `tasks/*` method strings are in core, server and client.
            # LATEST_PROTOCOL_VERSION is 2025-11-25 in sdk 1.32.2 and in core 2.4.0. The
            # deferral holds.
            #
            # 🆕 331 (BP-0050) — AND THE SEVENTH READING IS THE JOB'S. A MINOR moving
            # inside its major line no longer refuses here: `--upstream` packs every
            # package below at the version the registry serves and `reading_problems`
            # decides. It goes red when a blocked symbol appears outside the sdk, when the
            # sdk itself stops carrying them, when a package cannot be read, when a major
            # line moves (for `ext-tasks`, `0.2 -> 0.3`: `major_line`), or when a package
            # joins or leaves. These coordinates stay what they were: the ones the
            # argument was MADE against by a person. Move them when a person re-argues it.
            #
            # 🆕 345 (BP-0090) — 🔴 AND THE ARGUMENT MOVED. RE-ARGUED, NOT BUMPED. sdk-drift
            # 50831300143 (2026-12-21) went red on `InMemoryTaskStore` in server 2.6.0, and
            # the name is not a coincidence: 2.6.0 (2026-12-17) ships a server-side Tasks
            # implementation at `@modelcontextprotocol/server/ext/tasks` (`TasksExtension`,
            # a `TaskStore` interface, `InMemoryTaskStore`). 280's *ONE with no v2 home* is
            # no longer true, so that symbol leaves `blocked_by` below.
            #
            # 🔵 WHAT IT IS, PROVEN AGAINST A LIVE SERVER AND NOT READ OFF THE CHANGELOG.
            # One stdio server on 2.6.0, one tool that answers with a task. A client that
            # negotiated 2026-07-28 and declared the extension got a handle, polled it to
            # its result, and a `tasks/cancel` aborted the worker's own signal, which is
            # what `GodotTaskStore` adds to v1 by hand. An sdk 1.32.3 client got -32601 on
            # all four `tasks/*` methods and an error result from the tool, unless the tool
            # carried its own synchronous path. So the class shares v1's name and not its
            # contract: v1's store is createTask / storeTaskResult / updateTaskStatus /
            # listTasks, this one is create / get / update / cancel. The three symbols left
            # in `blocked_by` are v1's 2025-11-25 task surface, in none of the ten packages
            # but the sdk, whose counts are 14/10/8/8 as they have always been.
        },
        DEFER_ALSO: ("@modelcontextprotocol/ext-tasks",),
        DEFER_BLOCKED: ("isTerminal", "ExperimentalMcpServerTasks",
                        "assertToolsCallTaskCapability"),
        DEFER_WHY:
            "280 §1 measured the whole migration: 115 import statements over 70 files, "
            "112 of them rename-only, and one, `sdk/experimental/tasks`, with no v2 home. "
            "Since server 2.6.0 (2026-12-17) it has half of one: `server/ext/tasks` runs a "
            "tool call as a task, on protocol 2026-07-28 only and for clients that declare "
            "the extension. On 2025-11-25 version 2 still serves no tasks at all, so a tool "
            "that runs as one needs a synchronous path written here, where v1 supplies it. "
            "Upstream marks the module experimental and free to change in a minor. "
            "The wire reason has gone too: `LATEST_PROTOCOL_VERSION` is still `2025-11-25` "
            "in both majors, but Claude Code asks stdio servers for 2026-07-28 by default "
            "since 2.1.292 and runs their tasks since 2.1.319. This server declines that "
            "question and connects on 2025-11-25 with every tool, so nothing is broken by "
            "waiting. What holds the row now is a schedule and not a missing symbol: the "
            "move is the core of the next major, ruled on 2026-09-30, and it breaks the "
            "task capability this server advertises in `initialize`.",
    },
}


def api_coord(version: str) -> str:
    """`2.0.0` -> `2.0` — the coordinates at which an API can gain a member. PURE.

    Semver's own line, not a taste: a PATCH publishes no new export, so it cannot give a
    missing symbol a home. A MINOR can. Anything unparseable returns "", which
    `deferral_problems` reads as a coordinate it cannot compare rather than as agreement.
    """
    m = re.match(r"v?(\d+)\.(\d+)", str(version or "").strip())
    return f"{m.group(1)}.{m.group(2)}" if m else ""


def major_line(version: str) -> str:
    """The line a release may break its API across — PURE. `2.4.0` -> `2`, `2.4` -> `2`,
    `0.2.2` -> `0.2`, anything unparseable -> "".

    🆕 331 — npm's caret line, not a taste: `^0.2.2` admits nothing past `0.2.x`, because
    below 1.0 the MINOR is where a package breaks. That matters for exactly one package
    here, and it is the one that matters most: `ext-tasks` is where a server-side task
    receiver would arrive, and `0.2 -> 0.3` is the release that could rename everything.
    A rename defeats a grep for four names, so that move stays a red a person reads.
    """
    m = re.match(r"v?(\d+)\.(\d+)", str(version or "").strip())
    if not m:
        return ""
    return m.group(1) if m.group(1) != "0" else f"0.{m.group(2)}"


def reading_problems(name: str, row: "dict", family: "dict[str, str]",
                     reading: "dict[str, dict]", moved: "list[str]"
                     ) -> "tuple[list[str], list[str]]":
    """(problems, notes) — does THIS RUN's reading of the family still hold the deferral?
    PURE over the reading, so every direction is a fixture.

    🆕 331 (BP-0034, ruled (b) on 11-04) — THE READING FIVE SESSIONS TOOK BY HAND, TAKEN
    BY THE JOB. `npm pack` every package the deferral names, at the version the registry
    serves, and count the files that carry each blocked symbol. Three outcomes:

      * a blocked symbol in ANY package other than `name` -> RED. This is the red the job
        exists for: version 2 may now be able to carry this server.
      * the control — `name`, the package this tree pins — missing any blocked symbol ->
        RED. A zero in the family means nothing until the same reading finds the symbols
        where they are known to be; and if the pinned package dropped them, that is news.
      * any package unread, read at another version, or empty -> RED. UNREAD IS NOT GREEN.

    Otherwise the deferral holds and the note says what was read. The protocol version
    each package declares is compared too, and a difference is a 🟡 note, not a red: the
    ruling named three reds, and a wire change is a reason to re-read `why`, not news
    that the four symbols have a home.
    """
    seen = row.get(DEFER_SEEN) or {}
    blocked = tuple(row.get(DEFER_BLOCKED) or ())
    wanted = sorted(set(seen) & set(family))
    unread = []
    for p in wanted:
        r = reading.get(p)
        if not r:
            unread.append(f"{p}: not in the reading")
        elif r.get("problem"):
            unread.append(f"{p}: {r['problem']}")
        elif str(r.get("version")) != str(family[p]):
            unread.append(f"{p}: read at {r.get('version')}, not the version the registry "
                          f"serves ({family[p]})")
        elif int(r.get("files") or 0) < 1:
            unread.append(f"{p}: the tarball held no file to read")
    if unread:
        return ([f"🔴 SDK_UPSTREAM REFUSED — the deferral for {name} needed a reading "
                 f"and this run could not take all of it, so nothing here knows whether "
                 f"it still holds. UNREAD IS NOT GREEN.\n  " + "\n  ".join(unread)], [])
    ctl = reading[name].get("symbols") or {}
    missing = [s for s in blocked if int(ctl.get(s) or 0) < 1]
    if missing:
        return ([f"🔴 SDK_UPSTREAM REFUSED — the control did not find {', '.join(missing)} "
                 f"in {name} {family[name]}, the package this tree pins and the one place "
                 f"they are known to be. A zero in the rest of the family means nothing "
                 f"until the reading finds them there; and if {name} has dropped them, "
                 f"that is news this row exists to carry."], [])
    found = sorted(f"{s} in {p} {family[p]} ({int((reading[p].get('symbols') or {}).get(s) or 0)} file(s))"
                   for p in wanted if p != name for s in blocked
                   if int((reading[p].get("symbols") or {}).get(s) or 0) > 0)
    if found:
        return ([f"🔴 SDK_UPSTREAM — A BLOCKED SYMBOL NOW APPEARS OUTSIDE {name}. The "
                 f"deferral rests on {', '.join(blocked)} having no home in the rest of "
                 f"the family, and this run's reading found: {'; '.join(found)}.\n"
                 f"  Read that package to see whether it is the server-side implementation "
                 f"the deferral was waiting for, then re-argue the row or migrate."], [])
    counts = "/".join(str(int(ctl.get(s) or 0)) for s in blocked)
    notes = [f"SDK_UPSTREAM 🟢 READ BY THIS RUN — {name}: "
             f"{'moved ' + '; '.join(moved) if moved else 'nothing moved, read on request'}"
             f". {len(wanted)} package(s) packed at the versions the registry serves; none "
             f"outside {name} carries {', '.join(blocked)}. The control, {name} "
             f"{family[name]}, carries them in {counts} file(s)."]
    lpv = reading[name].get("lpv") or ""
    drift = sorted(f"{p} {reading[p].get('lpv')}" for p in wanted
                   if p != name and reading[p].get("lpv") and reading[p].get("lpv") != lpv)
    if drift:
        notes.append(f"SDK_UPSTREAM 🟡 THE WIRE HALF HAS MOVED — {name} declares "
                     f"LATEST_PROTOCOL_VERSION {lpv or 'nothing'}, and {'; '.join(drift)}. "
                     f"The deferral's `{DEFER_WHY}` says version 2 buys nothing on the wire; "
                     f"re-read that sentence. The blocked symbols still have no home.")
    return ([], notes)


def deferral_problems(family: "dict[str, str]",
                      deprecated: "dict[str, str] | None",
                      deferred: "dict[str, dict] | None",
                      reading: "dict[str, dict] | None" = None
                      ) -> "tuple[list[str], list[str]]":
    """(problems, notes) — does a written deferral still hold against the live registry?

    PURE, so every direction is a fixture. `deprecated` is {package: message} for the
    packages the registry marks deprecated; `{}` means asked-and-none, and **None means
    NOT ASKED**, which is refused rather than assumed — a deferral resting on *v1 is not
    deprecated* cannot be honoured by a reading that never looked.

    Empty `deferred` is not a problem here: it means nothing is deferred, and the caller's
    own refusal is what should speak.

    🆕 331 — `reading` is THIS RUN's reading of the family (`npm_pack_reading`, one entry
    per package), and **None means NOT READ**. A MINOR moving inside its major line is
    the one change a reading can settle, so with a reading it goes to `reading_problems`
    instead of refusing; without one it refuses exactly as it did before 331. A new
    major line, a package joining and a package leaving still refuse with or without a
    reading: no grep for four names answers for a package nobody argued against.
    """
    if not deferred:
        return ([], [])
    live = {n: api_coord(v) for n, v in (family or {}).items()}
    if deprecated is None:
        return ([f"🔴 SDK_UPSTREAM REFUSED — {len(deferred)} deferral(s) on the record and "
                 f"the registry was never asked whether the pinned package is "
                 f"DEPRECATED.\n  A deferral is an argument about upstream's state, and "
                 f"an unasked question is not an answer. UNREAD IS NOT GREEN."], [])
    notes = []
    for name, row in sorted(deferred.items()):
        seen = row.get(DEFER_SEEN) or {}
        if not seen:
            return ([f"🔴 SDK_UPSTREAM REFUSED — the deferral for {name} names no "
                     f"upstream it was argued against. A row with no `{DEFER_SEEN}` is a "
                     f"memory, and this table takes measurements."], [])
        stray = sorted(set(row.get(DEFER_ALSO) or ()) - set(seen))
        if stray:
            return ([f"🔴 SDK_UPSTREAM REFUSED — the deferral for {name} reads "
                     f"{', '.join(stray)} by name under `{DEFER_ALSO}` and holds no "
                     f"`{DEFER_SEEN}` coordinate for it, so the reading would fetch it "
                     f"and never compare it."], [])
        if name not in live:
            return ([f"🔴 SDK_UPSTREAM REFUSED — {name} is deferred and the registry no "
                     f"longer serves it from that repository. The deferral is about a "
                     f"package nobody is offered; re-argue it against what is there."], [])
        gone = sorted(set(seen) - set(live))
        joined = sorted(set(live) - set(seen))
        both = set(seen) & set(live)
        crossed = sorted(f"{n} {seen[n]} -> {live[n]}" for n in both
                         if major_line(seen[n]) != major_line(live[n]))
        moved = sorted(f"{n} {seen[n]} -> {live[n]}" for n in both
                       if seen[n] != live[n] and major_line(seen[n]) == major_line(live[n]))
        if gone or joined or crossed or (moved and reading is None):
            return ([f"🔴 SDK_UPSTREAM REFUSED — the deferral for {name} was argued "
                     f"against an upstream that has since moved, so nothing here knows "
                     f"whether it still holds.\n"
                     + (f"  joined: {', '.join(joined)}\n" if joined else "")
                     + (f"  gone: {', '.join(gone)}\n" if gone else "")
                     + (f"  new major: {'; '.join(crossed)}\n" if crossed else "")
                     + (f"  moved: {'; '.join(moved)}\n" if moved else "")
                     + f"  The deferral rests on {', '.join(row.get(DEFER_BLOCKED) or ())}"
                       f" having no home in that family. Re-read it, then update "
                       f"`{DEFER_SEEN}` — or migrate."
                     + ("" if (gone or joined or crossed) else
                        "\n  `--upstream` takes this reading itself when a MINOR moves; "
                        "this caller passed none.")], [])
        if moved or reading is not None:
            held, read_notes = reading_problems(name, row, family, reading or {}, moved)
            if held:
                return (held, [])
            notes.extend(read_notes)
        bad = sorted(p for p in seen if deprecated.get(p))
        if bad:
            return ([f"🔴 SDK_UPSTREAM REFUSED — the deferral for {name} holds and the "
                     f"registry has DEPRECATED {', '.join(bad)}.\n"
                     f"  Staying is no longer the cheap door: upstream has said out loud "
                     f"that the version this tree pins is not the one to be on."], [])
        notes.append(f"SDK_UPSTREAM 🟢 DEFERRED — {name}: {len(seen)} package(s) at the "
                     f"coordinates the deferral was argued against, none deprecated. "
                     f"Blocked on {', '.join(row.get(DEFER_BLOCKED) or ())}.")
    return ([], notes)


def npm_deprecated(name: str) -> "tuple[str, str]":
    """(deprecation message, problem) for one package — NETWORK. Never raises.

    `npm view <pkg> deprecated` prints the message and nothing at all when the package is
    not deprecated, so an empty stdout on a clean exit IS the answer and not a silence.
    A non-zero exit is a silence, and it is returned as a problem.
    """
    try:
        r = subprocess.run(["npm", "view", name, "deprecated"],
                           capture_output=True, text=True, timeout=45)
    except (OSError, subprocess.TimeoutExpired) as e:
        return ("", f"`npm view {name} deprecated` could not run: {e}")
    if r.returncode != 0:
        return ("", f"`npm view {name} deprecated` exited {r.returncode}")
    return (r.stdout.strip(), "")


def npm_search_scope(scope: str = UPSTREAM_SCOPE) -> "tuple[list, str]":
    """(search rows, problem) — NETWORK. Never raises."""
    try:
        # 🆕 284 — `--searchlimit`, BECAUSE THE DEFAULT IS TWENTY AND THIS IS NOT A LIST.
        # `npm search` is a RANKED query with a result cap, not an enumeration of a scope.
        # Measured at 284: the same scope returned twelve packages on one machine and
        # twenty rows containing six of the family on another, on the same afternoon —
        # which is how 284 came to "add" `@modelcontextprotocol/hono` to `seen` and then
        # be told it was "gone" two hours later. Raising the cap makes under-reporting
        # rarer; it cannot make it impossible, which is what the confirmation in
        # `upstream_reading` is for.
        r = subprocess.run(["npm", "search", scope, "--json", "--searchlimit=250"],
                           capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired) as e:
        return ([], f"`npm search {scope}` could not run: {e}")
    if r.returncode != 0:
        return ([], f"`npm search {scope}` exited {r.returncode}")
    try:
        rows = json.loads(r.stdout or "[]")
    except ValueError as e:
        return ([], f"`npm search {scope} --json` did not return JSON: {e}")
    return (rows if isinstance(rows, list) else [], "")


def npm_version_of(name: str) -> "tuple[str, str]":
    """(newest version, problem) for one package — NETWORK. Never raises.

    🆕 284 — the other half of confirming a package a ranked search did not list. The
    search row carries a version; a direct read has to supply one too, or a confirmed
    survivor would rejoin the family with an empty version and read as MOVED.
    """
    try:
        r = subprocess.run(["npm", "view", name, "version"],
                           capture_output=True, text=True, timeout=45)
    except (OSError, subprocess.TimeoutExpired) as e:
        return ("", f"`npm view {name} version` could not run: {e}")
    if r.returncode != 0:
        return ("", f"`npm view {name} version` exited {r.returncode}")
    return (r.stdout.strip(), "")


def npm_repo_of(name: str) -> "tuple[str, str]":
    """(repository url, problem) for one package — NETWORK. Never raises."""
    try:
        r = subprocess.run(["npm", "view", name, "repository.url"],
                           capture_output=True, text=True, timeout=45)
    except (OSError, subprocess.TimeoutExpired) as e:
        return ("", f"`npm view {name} repository.url` could not run: {e}")
    if r.returncode != 0:
        return ("", f"`npm view {name} repository.url` exited {r.returncode}")
    return (r.stdout.strip(), "")


_LPV_RE = re.compile(r"LATEST_PROTOCOL_VERSION\s*=\s*['\"]([0-9-]+)['\"]")


def npm_pack_reading(name: str, version: str, symbols: "tuple[str, ...]") -> "dict":
    """{version, files, symbols: {symbol: files}, lpv, problem} for one package — NETWORK.
    Never raises.

    🆕 331 — `ci326/bp0033-sdk-read.sh`, the by-hand reading of 326 and 327, as a function
    the job calls. Same population (every file in the tarball), same count (files that
    contain the symbol, `grep -rl`'s count). The tarball is read IN MEMORY and never
    extracted, so no path inside somebody else's package is ever written to disk.
    """
    out = {"version": version, "files": 0, "symbols": {s: 0 for s in symbols},
           "lpv": "", "problem": ""}
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run(["npm", "pack", f"{name}@{version}", "--silent",
                                "--pack-destination", d],
                               capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            out["problem"] = f"`npm pack {name}@{version}` could not run: {e}"
            return out
        if r.returncode != 0:
            out["problem"] = f"`npm pack {name}@{version}` exited {r.returncode}"
            return out
        tgz = [f for f in os.listdir(d) if f.endswith(".tgz")]
        if len(tgz) != 1:
            out["problem"] = f"`npm pack {name}@{version}` left {len(tgz)} tarball(s), not one"
            return out
        lpv: "set[str]" = set()
        try:
            with tarfile.open(os.path.join(d, tgz[0]), "r:gz") as t:
                for m in t.getmembers():
                    if not m.isfile():
                        continue
                    f = t.extractfile(m)
                    if f is None:
                        continue
                    text = f.read().decode("utf-8", "replace")
                    out["files"] += 1
                    for s in symbols:
                        if s in text:
                            out["symbols"][s] += 1
                    lpv.update(_LPV_RE.findall(text))
        except (tarfile.TarError, OSError, EOFError) as e:
            out["problem"] = f"the tarball of {name}@{version} could not be read: {e}"
            return out
        out["lpv"] = ";".join(sorted(lpv))
    return out


def reading_line(name: str, r: "dict", symbols: "tuple[str, ...]") -> str:
    """One line per package read, for the job's log — PURE."""
    if r.get("problem"):
        return f"SDK_READ {name}@{r.get('version')} UNREAD — {r['problem']}"
    counts = " ".join(f"{s}={(r.get('symbols') or {}).get(s, 0)}" for s in symbols)
    return (f"SDK_READ {name}@{r.get('version')} files={r.get('files')} | {counts} | "
            f"LPV {r.get('lpv') or 'none'}")


def upstream_reading(root: Path = ROOT, force_read: bool = False
                     ) -> "tuple[list[str], list[str]]":
    """(problems, notes) — the dialled half. Everything it decides, it decides in
    `upstream_problems`; this function only fetches.

    🆕 331 — including the family reading, taken when any coordinate a deferral was argued
    against has moved (or when `--read` asks), so a MINOR upstream no longer needs a person
    to pack eleven tarballs before the Monday job can go green."""
    pins = pinned_upstream(root)
    if not pins:
        return upstream_problems(pins, {})
    anchor = sorted(pins)[0]
    repo, why = npm_repo_of(anchor)
    if why:
        return ([], [f"SDK_UPSTREAM UNREAD — {why}"])
    rows, why = npm_search_scope()
    if why:
        return ([], [f"SDK_UPSTREAM UNREAD — {why}"])
    family = siblings_of(rows, repo)
    # 🆕 284 — AND A NAME MISSING FROM A RANKED SEARCH IS NOT A NAME THAT LEFT.
    #
    # 🔴 281 BUILT THIS ROW TO RE-DERIVE ITS ARGUMENT EVERY RUN, WHICH IS RIGHT, AND
    # SOURCED THE POPULATION FROM A QUERY THAT IS NOT A POPULATION. `npm search` ranks and
    # caps; two machines asking the same scope on the same afternoon got different answers,
    # so `set(seen) - set(live)` flapped and `sdk-drift` refused in BOTH directions within
    # two hours — first because `@modelcontextprotocol/hono` had JOINED, then, once it was
    # recorded, because it had GONE. Neither was true of the registry.
    #
    # 🔵 THE ASYMMETRY IS THE FIX, AND IT IS THE SAME ONE 283 §2.2 DREW FOR THE BRIDGE. A
    # search that lists a package is DEFINITIVE — it cannot invent one. A search that omits
    # a package is an INFERENCE from a ranked cap, and an inference may only fill a gap it
    # has first tried to close. So every `seen` name absent from the rows is asked about
    # DIRECTLY, and only a package the registry itself will not place in this repository
    # counts as gone. A JOIN still needs no confirmation: the search found it, so it is
    # there.
    for _name in sorted({p for row in UPSTREAM_DEFERRED.values()
                         for p in (row.get(DEFER_SEEN) or {})}):
        if _name in family:
            continue
        _url, _why = npm_repo_of(_name)
        if _why:
            return ([], [f"SDK_UPSTREAM UNREAD — {_name} is on a deferral's record, the "
                         f"search did not list it, and the registry could not be asked "
                         f"whether it is still there: {_why}"])
        _also = {p for row in UPSTREAM_DEFERRED.values() for p in (row.get(DEFER_ALSO) or ())}
        if repo_key(_url) == repo_key(repo) or _name in _also:
            _ver, _vwhy = npm_version_of(_name)
            if _vwhy:
                return ([], [f"SDK_UPSTREAM UNREAD — {_name} is published from that "
                             f"repository and its version could not be read: {_vwhy}"])
            family[_name] = _ver
    # 🆕 281 — THE DEPRECATION READING IS TAKEN ONLY WHEN A DEFERRAL RESTS ON IT, and its
    # population is the deferral's own `seen` rather than the whole family: a question
    # asked of packages no argument depends on is a network call that cannot change an
    # answer. A package the registry will not answer for leaves `deprecated` as None,
    # which `deferral_problems` refuses — an unasked question is not an answer.
    deprecated: "dict[str, str] | None" = None
    wanted = sorted({p for row in UPSTREAM_DEFERRED.values()
                     for p in (row.get(DEFER_SEEN) or {})})
    if wanted:
        got: "dict[str, str]" = {}
        for name in wanted:
            msg, why = npm_deprecated(name)
            if why:
                return ([], [f"SDK_UPSTREAM UNREAD — {why}"])
            got[name] = msg
        deprecated = got
    reading: "dict[str, dict] | None" = None
    lines: "list[str]" = []
    live = {n: api_coord(v) for n, v in family.items()}
    for _row in (UPSTREAM_DEFERRED[k] for k in sorted(UPSTREAM_DEFERRED)):
        _seen = _row.get(DEFER_SEEN) or {}
        if not (force_read or any(_seen[n] != live[n] for n in set(_seen) & set(live))):
            continue
        reading = reading if reading is not None else {}
        _blocked = tuple(_row.get(DEFER_BLOCKED) or ())
        for _p in sorted(set(_seen) & set(family)):
            if _p not in reading:
                reading[_p] = npm_pack_reading(_p, family[_p], _blocked)
                lines.append(reading_line(_p, reading[_p], _blocked))
    probs, notes = upstream_problems(pins, family, deprecated, UPSTREAM_DEFERRED, reading)
    return (probs, lines + notes)


def git_tags() -> list[str]:
    r = subprocess.run(["git", "tag", "--list", "v*"], cwd=str(ROOT),
                       capture_output=True, text=True, check=True)
    return r.stdout.split()


# ── the refusal proof (204 §8.27 — a check that has never refused is unaudited) ──
# Every row drives the PURE function, so the proof needs no network and no registry.
#
# 🔴 EACH ROW DECLARES THE FLOOR IT RUNS UNDER, AND THAT IS NOT BOOKKEEPING.
# The rows about LAG DISTANCE carry deliberately tiny tag lists, so they must run with
# the floor lowered or the floor — not the distance — is what they would be measuring.
# The rows about THE FLOOR ITSELF run under the LIVE `TAG_FLOOR`. Without that split,
# zeroing `TAG_FLOOR` reddens nothing: an empty tag list falls through to the
# never-tagged branch and returns the same -1 for a different reason, so the table
# would agree with itself while the floor it is supposed to pin had been deleted.
# `floor_pin_gate.py` asked this question on this file's first run and that is the
# answer — 180 §7.3's shape on a new file.
#
# 🔴 THE FIRST ROW IS THE REAL INCIDENT, NOT A CONSTRUCTION: registry stuck on 1.29.0
# against the tags this repository actually cut while it sat there.
#
# (name, registry, tags, live_floor, want_distance, want_pass, want_reason_substring)
SELFTEST = [
    ("the 205 incident, at its worst",
     "1.29.0", [f"v1.{n}.0" for n in range(29, 73)], False, 43, False, "newer than"),
    ("the 205 incident, one release in",
     "1.29.0", ["v1.29.0", "v1.30.0"], False, 1, True, "newer than"),
    ("the 205 incident, at the ceiling",
     "1.29.0", ["v1.29.0", "v1.30.0", "v1.31.0", "v1.32.0"], False, 3, True, "newer than"),
    ("🔴 one past the ceiling — THE CEILING'S REFUSAL",
     "1.29.0", ["v1.29.0", "v1.30.0", "v1.31.0", "v1.32.0", "v1.33.0"],
     False, 4, False, "newer than"),
    ("current and healthy",
     "1.72.7", ["v1.72.6", "v1.72.7"], False, 0, True, "(none)"),
    ("a same-session patch burst stays legal",
     "1.72.1", ["v1.72.1", "v1.72.2", "v1.72.3", "v1.72.4"], False, 3, True, "newer than"),
    ("🔴 a version the repo never tagged — provenance, not lag",
     "9.9.9", ["v1.72.6", "v1.72.7"], False, -1, False, "NEVER TAGGED"),
    ("🔴 a tag list UNDER the floor — THE FLOOR'S REFUSAL",
     "1.72.7", ["v1.72.7"], True, -1, False, "tag population collapsed"),
    ("🔴 an empty tag list cannot yield a distance",
     "1.72.7", [], True, -1, False, "tag population collapsed"),
]

# 🔴 269 — THE SECOND TABLE, FOR THE SECOND DISTANCE, AND ITS FIRST ROW IS AN ADMISSION.
#
# 260's own instance was FOUR commits past the newest tag, and four is inside a ceiling
# of eight. This ceiling would NOT have refused it, and the row says so out loud rather
# than being sized down until it did: a ceiling tight enough to refuse four would refuse
# every ordinary mid-session state, because a session legitimately sits several merges
# past its last tag while it works. What 260 was missing is not a refusal — it is a
# NUMBER. `lag` printed 🟢 and nothing anywhere said *and four commits of user-reaching
# work are past the tag*. That number is printed now, on every run, beside the one it was
# being mistaken for. The ceiling is for the other failure, the one 248 measured at 26.
#
# (name, commits, tags, live_floor, want_distance, want_pass, want_reason_substring)
UNTAGGED_SELFTEST = [
    ("🟡 260's OWN INSTANCE — printed, and inside the ceiling; see the note above",
     4, [f"v1.{n}.0" for n in range(29, 76)], False, 4, True, "does not name"),
    ("HEAD is the newest tag — the healthy reading",
     0, ["v1.79.0", "v1.80.0"], False, 0, True, "HEAD is v1.80.0"),
    ("a session mid-flight, two merges past its tag",
     2, ["v1.79.0", "v1.80.0"], False, 2, True, "does not name"),
    ("a long interval — READ, not judged, since 309 took the ceiling off this number",
     9, ["v1.74.1", "v1.75.0"], False, 9, True, "does not name"),
    ("🆕 309 — the interval that used to refuse here and is now the sibling's business",
     15, ["v1.83.0", "v1.84.0"], False, 15, True, "does not name"),
    ("🆕 309 — THE 248 WINDOW, still read and no longer refused by this table",
     26, ["v1.74.0", "v1.74.1"], False, 26, True, "does not name"),
    ("🔴 a tag list UNDER the floor — THE FLOOR'S REFUSAL",
     3, ["v1.80.0"], True, -1, False, "tag population collapsed"),
    ("🔴 an empty tag list cannot anchor a commit distance",
     3, [], True, -1, False, "tag population collapsed"),
    ("🔴 a count git could not produce is UNREAD, never zero",
     -1, ["v1.79.0", "v1.80.0"], False, -1, False, "unread rather than as zero"),
]


# 🆕 309 — (name, shipped, total, tags, live_floor, want_shipped, want_pass, reason)
#
# 🔴 THE FIRST ROW IS THE LIVE READING THAT MADE THIS CHANGE, kept as a fixture so the
# case that motivated the split is the case that keeps it honest (308 §5.3). The third
# and fourth rows sit exactly on the ceiling and one over it, so the constant has a
# refusing neighbour rather than slack under it.
UNSHIPPED_SELFTEST = [
    ("🟡 309's OWN READING — commits past the tag, not one shipped byte among them",
     0, 8, ["v1.84.0", "v1.84.1"], False, 0, True, "none of the"),
    ("HEAD is the newest tag — nothing is waiting for anybody",
     0, 0, ["v1.79.0", "v1.80.0"], False, 0, True, "nothing is waiting to ship"),
    ("at the ceiling — the largest shipped interval this repository has cut",
     UNSHIPPED_CEILING, 15, ["v1.83.0", "v1.84.0"], False, UNSHIPPED_CEILING, True,
     "touch shipped source"),
    ("🔴 one past the ceiling — THE CEILING'S REFUSAL",
     UNSHIPPED_CEILING + 1, 15, ["v1.83.0", "v1.84.0"], False, UNSHIPPED_CEILING + 1,
     False, "touch shipped source"),
    ("🆕 THE 248 WINDOW RE-READ — twenty-six commits, and the old ceiling refused it",
     2, 26, ["v1.74.0", "v1.74.1"], False, 2, True, "touch shipped source"),
    ("🔴 every commit past the tag is shipped work, and there are many",
     12, 12, ["v1.79.0", "v1.80.0"], False, 12, False, "touch shipped source"),
    ("🔴 MORE SHIPPED THAN TOTAL — the partition refuses rather than reports",
     5, 3, ["v1.79.0", "v1.80.0"], False, -1, False, "not a partition"),
    ("🔴 a tag list UNDER the floor — THE FLOOR'S REFUSAL",
     1, 3, ["v1.80.0"], True, -1, False, "tag population collapsed"),
    ("🔴 an empty tag list cannot anchor a commit distance",
     1, 3, [], True, -1, False, "tag population collapsed"),
    ("🔴 a count git could not produce is UNREAD, never zero",
     -1, 3, ["v1.79.0", "v1.80.0"], False, -1, False, "unread rather than as zero"),
]


def selftest() -> int:
    """Drive `lag()` over the table. Asserts each constant REFUSES, not just that it runs."""
    bad = 0
    for name, reg, tags, live_floor, want_d, want_ok, want_msg in SELFTEST:
        # 🔴 PASSED, NOT ASSIGNED. See `lag()`'s docstring: writing to the global here is
        # what made two un-pinnable `TAG_FLOOR = ...` statements exist in this file. A
        # probe must not leave residue in the population it measures (203 §4) — and a
        # probe that rewrites a governed constant is the sharpest form of that.
        d, why = lag(reg, tags, tag_floor=None if live_floor else 0)
        ok = 0 <= d <= LAG_CEILING
        verdict = "PASS" if ok else "REFUSE"
        # 🔴 THE REASON IS CHECKED, NOT ONLY THE NUMBER. Two different defects both
        # return -1, and a table that reads only the distance cannot tell them apart —
        # which is how zeroing TAG_FLOOR stayed green before this line existed.
        agree = (d == want_d) and (ok == want_ok) and (want_msg.lower() in why.lower())
        print(f"  {'🟢' if agree else '🔴'} {verdict:<6} lag={d:<3} want={want_d:<3} "
              f"floor={'live' if live_floor else 'off ':<4} {name}")
        if not agree:
            bad += 1
            print(f"        want {want_msg!r} · got {why!r}")
    refusals = sum(1 for r in SELFTEST if not r[5])
    floor_rows = sum(1 for r in SELFTEST if r[3])
    print(f"\n  {len(SELFTEST)} rows · {refusals} REFUSE · {floor_rows} run under the "
          f"live TAG_FLOOR · {'🟢 all agree' if not bad else f'🔴 {bad} DISAGREE'}")
    if refusals < 4 or floor_rows < 2:
        print(f"  🔴 the table has stopped proving what it exists to prove "
              f"({refusals} refusing rows, {floor_rows} floor rows) — a constant with "
              f"no refusing row is a constant nobody re-derives")
        return 1

    # 🆕 269 — the second distance, driven the same way and held to the same rule.
    print("\n  UNTAGGED — the commits no tag names, which `lag()` cannot see")
    for name, commits, tags, live_floor, want_d, want_ok, want_msg in UNTAGGED_SELFTEST:
        d, why = untagged(commits, tags, tag_floor=None if live_floor else 0)
        # 🆕 309 — READABLE, NOT WITHIN A CEILING. This number is news now; the verdict
        # moved to `unshipped()` below, and the only way this reader can fail is by not
        # having a measurement to report.
        ok = d >= 0
        verdict = "PASS" if ok else "REFUSE"
        agree = (d == want_d) and (ok == want_ok) and (want_msg.lower() in why.lower())
        print(f"  {'🟢' if agree else '🔴'} {verdict:<6} past={d:<3} want={want_d:<3} "
              f"floor={'live' if live_floor else 'off ':<4} {name}")
        if not agree:
            bad += 1
            print(f"        want {want_msg!r} · got {why!r}")
    u_refusals = sum(1 for r in UNTAGGED_SELFTEST if not r[5])
    u_floor_rows = sum(1 for r in UNTAGGED_SELFTEST if r[3])
    print(f"\n  {len(UNTAGGED_SELFTEST)} rows · {u_refusals} REFUSE · {u_floor_rows} run "
          f"under the live TAG_FLOOR · "
          f"{'🟢 all agree' if not bad else f'🔴 {bad} DISAGREE'}")
    if u_refusals < 3 or u_floor_rows < 2:
        print(f"  🔴 the untagged table has stopped proving what it exists to prove "
              f"({u_refusals} refusing rows, {u_floor_rows} floor rows) — this reader "
              f"refuses only when it has no measurement, and those rows are the whole "
              f"of what it still asserts alone")
        return 1

    # 🆕 309 — THE PARTITION, AND THE CEILING THAT MOVED ONTO IT.
    print("\n  UNSHIPPED — the commits past the tag that touch a tree the registry serves")
    for name, shp, tot, tags, live_floor, want_d, want_ok, want_msg in UNSHIPPED_SELFTEST:
        d, why = unshipped(shp, tot, tags, tag_floor=None if live_floor else 0)
        ok = 0 <= d <= UNSHIPPED_CEILING
        verdict = "PASS" if ok else "REFUSE"
        agree = (d == want_d) and (ok == want_ok) and (want_msg.lower() in why.lower())
        print(f"  {'🟢' if agree else '🔴'} {verdict:<6} shipped={d:<3} want={want_d:<3} "
              f"of {tot:<3} floor={'live' if live_floor else 'off ':<4} {name}")
        if not agree:
            bad += 1
            print(f"        want {want_msg!r} · got {why!r}")
    s_refusals = sum(1 for r in UNSHIPPED_SELFTEST if not r[6])
    s_floor_rows = sum(1 for r in UNSHIPPED_SELFTEST if r[4])
    print(f"\n  {len(UNSHIPPED_SELFTEST)} rows · {s_refusals} REFUSE · {s_floor_rows} run "
          f"under the live TAG_FLOOR · "
          f"{'🟢 all agree' if not bad else f'🔴 {bad} DISAGREE'}")
    if s_refusals < 4 or s_floor_rows < 2:
        print(f"  🔴 the unshipped table has stopped proving what it exists to prove "
              f"({s_refusals} refusing rows, {s_floor_rows} floor rows) — a constant "
              f"with no refusing row is a constant nobody re-derives")
        return 1
    # 🔴 AND THE POPULATION IS DERIVED, WHICH IS A CLAIM AND NOT A COMMENT. A roster that
    # silently empties makes `shipped_past_newest_tag()` count over no paths, which git
    # answers with the WHOLE interval — the reading would jump rather than fall, but it
    # would be a number about a population nobody declared.
    _paths = shipped_paths()
    if len(_paths) < 2 or not any(p.startswith("host/") for p in _paths) \
            or not any(p.startswith("addons/") for p in _paths):
        print(f"  🔴 the shipped population collapsed to {_paths} — it is derived from "
              f"`release_names.SHIPPED_SOURCE` and must name both trees a release "
              f"delivers")
        return 1
    print(f"  🟢 shipped population derived from `SHIPPED_SOURCE`: "
          f"{len(_paths)} tracked path(s) — {', '.join(_paths)}")
    # 🔴 AND THE TWO CEILINGS MUST NOT BE ONE NUMBER, which is not pedantry. This row
    # exists because ONE reader was being read as the answer to two questions; two
    # constants that happened to be equal would invite exactly that collapse back the
    # next time somebody derived one from the other.
    if LAG_CEILING == UNSHIPPED_CEILING:
        print(f"  🔴 LAG_CEILING and UNSHIPPED_CEILING are both {LAG_CEILING} — they "
              f"bound populations that go stale in opposite directions, and one number "
              f"for both is how 260 happened")
        return 1
    # 🆕 279 — THE UPSTREAM SCOPE, AND THE ROW IT SHIPPED FOR IS THE FIRST FIXTURE.
    # Every row below is PURE over two readings, so none of it dials anything: 235 §6.3,
    # and the reason five hand-run readings of this question left nothing re-runnable.
    print("\n  SDK_UPSTREAM — a major on the registry the tree does not pin")
    _SDK = "@modelcontextprotocol/sdk"
    _REPO = "git+https://github.com/modelcontextprotocol/typescript-sdk.git"
    _rows = [
        {"name": _SDK, "version": "1.30.0", "links": {"repository": _REPO}},
        {"name": "@modelcontextprotocol/core", "version": "2.0.0",
         "links": {"repository": _REPO}},
        {"name": "@modelcontextprotocol/server", "version": "2.0.0",
         "links": {"repository": _REPO}},
        # 🔴 SAME SCOPE, DIFFERENT PROJECT — the join is the repository and not the scope.
        {"name": "@modelcontextprotocol/inspector", "version": "2.3.0",
         "links": {"repository": "git+https://github.com/modelcontextprotocol/inspector.git"}},
        {"name": "figma-mcp", "version": "0.1.4", "links": {}},
    ]
    _fam = siblings_of(_rows, _REPO)
    # 🆕 281 — A DEFERRAL AND THE UPSTREAM IT WAS ARGUED AGAINST. `_held` is the argument
    # in force; the rows below move exactly one thing about the world at a time and read
    # what the table says, which is the only way to know a deferral is refusable at all.
    _NONE: "dict[str, str]" = {}          # asked, and nothing is deprecated
    _held = {_SDK: {DEFER_SEEN: {n: api_coord(v) for n, v in _fam.items()},
                    DEFER_BLOCKED: ("InMemoryTaskStore",),
                    DEFER_WHY: "the fixture's argument"}}
    _patched = dict(_fam, **{"@modelcontextprotocol/core": "2.0.9"})
    _minor = dict(_fam, **{"@modelcontextprotocol/core": "2.1.0"})
    _joined = dict(_fam, **{"@modelcontextprotocol/tasks": "2.0.0"})
    _major = dict(_fam, **{"@modelcontextprotocol/core": "3.0.0"})

    # 🆕 331 — a reading as `npm_pack_reading` returns one, built over a family.
    def _rd(fam, hits=None, control=1, broken=None, lpv=None, at=None):
        out = {}
        for n, v in fam.items():
            k = control if n == _SDK else (hits or {}).get(n, 0)
            out[n] = {"version": (at or {}).get(n, v), "files": 3,
                      "symbols": {"InMemoryTaskStore": k},
                      "lpv": (lpv or {}).get(n, "2025-11-25"), "problem": ""}
        if broken:
            out[broken]["problem"] = "`npm pack` exited 1"
        return out
    _T = "@modelcontextprotocol/ext-tasks"
    _held_t = {_SDK: dict(_held[_SDK], **{DEFER_SEEN: dict(_held[_SDK][DEFER_SEEN],
                                                           **{_T: "0.2"}),
                                          DEFER_ALSO: (_T,)})}
    _fam_t = dict(_fam, **{_T: "0.2.2"})
    _caret = dict(_fam, **{_T: "0.3.0"})
    # (name, pins, family, deprecated, deferred, want_ok, want_msg[, reading])
    UPSTREAM_SELFTEST = [
        ("the reading five sessions could not make", {_SDK: "^1.29.0"}, _fam, None, None,
         False, "serves major 2"),
        ("a tree already on the newest major", {_SDK: "^2.0.0"}, _fam, None, None,
         True, "none is ahead"),
        ("an exact pin reads its major the same way", {_SDK: "2.0.0"}, _fam, None, None,
         True, "none is ahead"),
        ("a range spelling reads its major the same way", {_SDK: ">=1.29.0 <2"}, _fam,
         None, None, False, "serves major 2"),
        # 🔴 UNREAD IS NOT GREEN, in both of the two directions it can be unread.
        ("a tree that pins nothing in the scope", {}, _fam, None, None, True,
         "pins nothing"),
        ("a registry that listed no sibling", {_SDK: "^1.29.0"}, {}, None, None, True,
         "no package"),
        # 🆕 281 — the deferral, and every way it stops holding.
        ("🟢 a deferral argued against THIS upstream", {_SDK: "^1.29.0"}, _fam, _NONE,
         _held, True, "DEFERRED"),
        ("🟢 a PATCH upstream does not move the argument — semver's own line",
         {_SDK: "^1.29.0"}, _patched, _NONE, _held, True, "DEFERRED"),
        ("🔴 a MINOR upstream CAN give the missing symbol a home",
         {_SDK: "^1.29.0"}, _minor, _NONE, _held, False, "has since moved"),
        ("🔴 A SIXTH SIBLING JOINED — the population the whole reader is derived over",
         {_SDK: "^1.29.0"}, _joined, _NONE, _held, False, "joined"),
        ("🔴 upstream DEPRECATED the version the deferral rests on staying at",
         {_SDK: "^1.29.0"}, _fam, {_SDK: "use @modelcontextprotocol/core"}, _held,
         False, "DEPRECATED"),
        # 🔴 THE TWO SHAPES A DEFERRAL CAN TAKE THAT ARE NOT ARGUMENTS AT ALL.
        ("🔴 a deferral that names no upstream is a memory, not a measurement",
         {_SDK: "^1.29.0"}, _fam, _NONE,
         {_SDK: {DEFER_SEEN: {}, DEFER_BLOCKED: ("InMemoryTaskStore",), DEFER_WHY: "x"}},
         False, "memory"),
        # 🆕 325 — a package read by NAME outside the join must carry its coordinate.
        ("🔴 an `also` package with no `seen` coordinate is fetched and never compared",
         {_SDK: "^1.29.0"}, _fam, _NONE,
         {_SDK: dict(_held[_SDK], **{DEFER_ALSO: ("@modelcontextprotocol/ext-tasks",)})},
         False, "never compare"),
        ("🔴 a deferral honoured by a run that never asked about deprecation",
         {_SDK: "^1.29.0"}, _fam, None, _held, False, "UNREAD IS NOT GREEN"),
        ("🔴 a deferral for a package the registry no longer serves from that repository",
         {_SDK: "^1.29.0"}, _fam, _NONE,
         {"@modelcontextprotocol/gone": {DEFER_SEEN: {"a": "1.0"},
                                         DEFER_BLOCKED: ("X",), DEFER_WHY: "x"}},
         False, "no longer serves"),
        # 🆕 331 (BP-0050) — THE JOB TAKES THE READING, and every way the reading can fail.
        ("🟢 a MINOR moved and THIS RUN read the family: nothing outside the sdk, the "
         "control carries it", {_SDK: "^1.29.0"}, _minor, _NONE, _held, True,
         "READ BY THIS RUN", _rd(_minor)),
        ("🔴 a MINOR moved and the reading FOUND a blocked symbol outside the sdk",
         {_SDK: "^1.29.0"}, _minor, _NONE, _held, False, "now appears",
         _rd(_minor, hits={"@modelcontextprotocol/core": 2})),
        ("🔴 the control did not find the symbol in the package this tree pins",
         {_SDK: "^1.29.0"}, _minor, _NONE, _held, False, "control did not find",
         _rd(_minor, control=0)),
        ("🔴 a package the run could not pack is not a package that holds",
         {_SDK: "^1.29.0"}, _minor, _NONE, _held, False, "UNREAD IS NOT GREEN",
         _rd(_minor, broken="@modelcontextprotocol/server")),
        ("🔴 a reading of a version the registry does not serve is a reading of nothing",
         {_SDK: "^1.29.0"}, _minor, _NONE, _held, False, "not the version",
         _rd(_minor, at={"@modelcontextprotocol/core": "2.0.0"})),
        ("🔴 A NEW MAJOR is not a MINOR, and a clean reading does not answer for it",
         {_SDK: "^1.29.0"}, _major, _NONE, _held, False, "new major", _rd(_major)),
        ("🔴 a 0.x package moving its MINOR crosses npm's caret line",
         {_SDK: "^1.29.0"}, _caret, _NONE, _held_t, False, "new major", _rd(_caret)),
        ("🟢 ... and a 0.x PATCH does not", {_SDK: "^1.29.0"},
         dict(_fam_t, **{_T: "0.2.9"}), _NONE, _held_t, True, "DEFERRED", None),
        ("🔴 a sibling JOINED, and a reading cannot answer for a package nobody argued "
         "against", {_SDK: "^1.29.0"}, _joined, _NONE, _held, False, "joined",
         _rd(_joined)),
        ("🔴 a clean reading does not lift a DEPRECATION",
         {_SDK: "^1.29.0"}, _minor, {_SDK: "use @modelcontextprotocol/core"}, _held,
         False, "DEPRECATED", _rd(_minor)),
        ("🟡 the wire half moved: said, and not a red — the ruling named three reds",
         {_SDK: "^1.29.0"}, _minor, _NONE, _held, True, "WIRE HALF HAS MOVED",
         _rd(_minor, lpv={"@modelcontextprotocol/core": "2026-06-30"})),
    ]
    u2_bad = 0
    for row in UPSTREAM_SELFTEST:
        name, pins, fam, dep, defer, want_ok, want_msg = row[:7]
        probs, notes = upstream_problems(pins, fam, dep, defer,
                                         row[7] if len(row) > 7 else None)
        ok = not probs
        said = " ".join(probs + notes).lower()
        agree = (ok == want_ok) and (want_msg.lower() in said)
        print(f"  {'🟢' if agree else '🔴'} {'PASS' if ok else 'REFUSE':<6} {name}")
        if not agree:
            u2_bad += 1
            print(f"        want ok={want_ok} {want_msg!r} · got ok={ok} {said[:160]!r}")
    # The join itself, and the two shapes it has to reject.
    if sorted(_fam) != ["@modelcontextprotocol/core", "@modelcontextprotocol/sdk",
                        "@modelcontextprotocol/server"]:
        u2_bad += 1
        print(f"  🔴 siblings_of admitted the wrong population: {sorted(_fam)}")
    if repo_key(_REPO) != "github.com/modelcontextprotocol/typescript-sdk":
        u2_bad += 1
        print(f"  🔴 repo_key did not normalise the git+https spelling: {repo_key(_REPO)}")
    if major_of("^1.29.0") != 1 or major_of("") != -1 or major_of("v2.0.0") != 2:
        u2_bad += 1
        print("  🔴 major_of misread a range, an empty spec or a v-prefixed version")
    if api_coord("2.0.0") != "2.0" or api_coord("v1.30.7") != "1.30" or api_coord("") != "":
        u2_bad += 1
        print("  🔴 api_coord did not read MAJOR.MINOR off a version, a v-prefix or a blank")
    if (major_line("2.4.0"), major_line("2.4"), major_line("0.2.2"), major_line("")) \
            != ("2", "2", "0.2", ""):
        u2_bad += 1
        print("  🔴 major_line did not read the caret line off a version, a coordinate, a "
              "0.x version or a blank")
    # 🔴 AND THE SHIPPED ROW IS DRIVEN, IN BOTH DIRECTIONS, over a family derived from its
    # own `seen`. The PASS alone would be close to `X == X` — 280 §5's tautology, one file
    # over — so it is the REFUSAL beside it that makes the pair evidence: the same row,
    # against a world one MINOR different, must not hold.
    for _live_name, _live_row in sorted(UPSTREAM_DEFERRED.items()):
        _seen = _live_row.get(DEFER_SEEN) or {}
        _as_argued = {n: f"{c}.0" for n, c in _seen.items()}
        _one_minor = dict(_as_argued)
        _first = sorted(_as_argued)[0]
        _mj, _mn = api_coord(_as_argued[_first]).split(".")
        _one_minor[_first] = f"{_mj}.{int(_mn) + 1}.0"
        _p_hold, _n_hold = upstream_problems({_SDK: "^1.29.0"}, _as_argued, _NONE,
                                             {_live_name: _live_row})
        _p_move, _ = upstream_problems({_SDK: "^1.29.0"}, _one_minor, _NONE,
                                       {_live_name: _live_row})
        if _p_hold or not any("DEFERRED" in n for n in _n_hold):
            u2_bad += 1
            print(f"  🔴 the SHIPPED deferral for {_live_name} does not hold against the "
                  f"upstream it names: {' '.join(_p_hold)[:160]}")
        if not _p_move:
            u2_bad += 1
            print(f"  🔴 the SHIPPED deferral for {_live_name} survived a MINOR moving "
                  f"under it — a deferral nothing can refuse is not an argument")
        # 🆕 331 — and the shipped row against the job's own reading, in both directions:
        # held when the control carries every blocked symbol and nothing else does,
        # refused the moment one of them turns up in the package that moved.
        _bl = tuple(_live_row.get(DEFER_BLOCKED) or ())
        _clean = {n: {"version": v, "files": 1, "lpv": "", "problem": "",
                      "symbols": {s: (1 if n == _live_name else 0) for s in _bl}}
                  for n, v in _one_minor.items()}
        _dirty = {n: dict(r, symbols=dict(r["symbols"])) for n, r in _clean.items()}
        _dirty[_first]["symbols"][_bl[0]] = 1
        _p_clean, _ = upstream_problems({_SDK: "^1.29.0"}, _one_minor, _NONE,
                                        {_live_name: _live_row}, _clean)
        _p_dirty, _ = upstream_problems({_SDK: "^1.29.0"}, _one_minor, _NONE,
                                        {_live_name: _live_row}, _dirty)
        if _p_clean or not _p_dirty:
            u2_bad += 1
            print(f"  🔴 the SHIPPED deferral for {_live_name} did not read the job's "
                  f"reading both ways: clean refused={bool(_p_clean)}, a blocked symbol "
                  f"in {_first} refused={bool(_p_dirty)}")
        if not (_live_row.get(DEFER_BLOCKED) and _live_row.get(DEFER_WHY)):
            u2_bad += 1
            print(f"  🔴 the deferral for {_live_name} names no blocking symbol or no "
                  f"reason — the two things a reader of this table needs to re-argue it")
    u2_refusals = sum(1 for r in UPSTREAM_SELFTEST if not r[5])
    print(f"\n  {len(UPSTREAM_SELFTEST)} rows · {u2_refusals} REFUSE · "
          f"{'🟢 all agree' if not u2_bad else f'🔴 {u2_bad} DISAGREE'}")
    bad += u2_bad

    print(f"\nREGISTRY_LAG_SELFTEST {len(SELFTEST) + len(UNTAGGED_SELFTEST) + len(UPSTREAM_SELFTEST)} "
          f"rows · {refusals + u_refusals + u2_refusals} REFUSE")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true",
                    help="drive the pure reader over its table; no network")
    ap.add_argument("--upstream", action="store_true",
                    help="the upstream-major reading ALONE, for a workflow whose subject "
                         "is upstream and not this repository's own release state")
    ap.add_argument("--read", action="store_true",
                    help="pack and read the deferral's family even when nothing has moved")
    ap.add_argument("--offline-declared", action="store_true",
                    help="record on the record that the registry was unreachable "
                         "and the cut proceeded anyway")
    a = ap.parse_args()

    if a.selftest:
        print("REGISTRY_LAG selftest — the ceiling's refusal, proved without network")
        return selftest()

    # 🆕 279 — THE UPSTREAM READING GOES FIRST, AND THAT ORDER IS THE POINT.
    # Every refusal below returns immediately, so a reading placed after them is a reading
    # that only ever prints on a healthy tree — and this tree is not healthy today: it is
    # eleven commits past its newest tag, which returns 1 before the last line of this
    # function. 199 §9.2 and 277 §1.2 are the same finding twice: a gate that dies partway
    # reports only the failures it reached. This one reports before it can die.
    up_bad, up_notes = upstream_reading(force_read=a.read)
    for line in up_notes:
        print(f"              {line}")
    for line in up_bad:
        print(f"\n{line}", file=sys.stderr)

    # 🆕 279 — AND IT IS AVAILABLE ALONE, because the two subjects are different worlds.
    # `sdk-drift.yml` asks what UPSTREAM has done; the ceilings below ask what THIS
    # repository owes its own registry. Running the whole command there would redden the
    # early-warning workflow every time a release is owed, which is a check that trains
    # people to ignore it — the argument `python3 registry_lag.py`'s own `REPLAY_CI_EXEMPT`
    # row already makes about `ci.yml`, one workflow over.
    if a.upstream:
        return 1 if up_bad else 0

    local = local_version()
    reg = registry_version()
    if reg is None:
        if a.offline_declared:
            print(f"REGISTRY_LAG  ⚠️  DECLARED OFFLINE — registry unreachable, cut "
                  f"proceeding on a human's declaration. local {local}. "
                  f"🔴 Re-run `python3 scripts/registry_lag.py` before publishing.")
            return 0
        print(f"REGISTRY_LAG  🔴 REFUSED — could not reach the npm registry.\n"
              f"  This is RED and not a skip, on purpose. The 42-session publish "
              f"blocker was a command whose error got written down as a standing\n"
              f"  decision instead of being re-run (205 §3, §8.24). A reader that "
              f"goes quiet when it cannot see is how that happens.\n"
              f"  Fix the network, or pass --offline-declared to put the claim on "
              f"the record in this release commit.", file=sys.stderr)
        return 1

    d, why = lag(reg, git_tags())
    print(f"REGISTRY_LAG  local {local} · registry {reg} · ceiling {LAG_CEILING}")
    print(f"              distance {d} — {why}")
    if d < 0:
        print(f"\n🔴 REGISTRY_LAG REFUSED: {why}", file=sys.stderr)
        return 1
    if d > LAG_CEILING:
        print(f"\n🔴 REGISTRY_LAG REFUSED — {d} unpublished tag(s), ceiling is "
              f"{LAG_CEILING}.\n"
              f"  This repository has cut {d} releases the registry has never seen. "
              f"That is the 205 §3 failure in progress:\n"
              f"  the gap grows silently, the staged addon fossilises at the last "
              f"publish, and checks built around the\n"
              f"  consequences start costing more than the publish would have. "
              f"`cd host && npm publish` (let it prompt for the\n"
              f"  OTP — `prepublishOnly` takes ~18 s and burns an inline --otp "
              f"window), or raise LAG_CEILING ON PURPOSE.", file=sys.stderr)
        return 1
    print(f"              🟢 within ceiling")

    # 🆕 269 — AND THE OTHER DISTANCE, ALWAYS PRINTED, WHETHER OR NOT IT REFUSES. That is
    # the whole of what 260 was missing: `lag` said 🟢 twice around a publish that shipped
    # a tree four commits past its own tag, and no line anywhere carried the four. A
    # number printed beside the one it is mistaken for is what stops the mistake.
    n, problem = head_past_newest_tag()
    if problem:
        print(f"\n🔴 REGISTRY_LAG REFUSED — {problem}", file=sys.stderr)
        return 1
    u, u_why = untagged(n, git_tags())
    print(f"              untagged {u} — {u_why}")
    if u < 0:
        print(f"\n🔴 REGISTRY_LAG REFUSED: {u_why}", file=sys.stderr)
        return 1
    # 🆕 309 — AND THE HALF OF IT A PERSON WOULD HAVE TO ACT ON.
    sh, sh_problem = shipped_past_newest_tag()
    if sh_problem:
        print(f"\n🔴 REGISTRY_LAG REFUSED — {sh_problem}", file=sys.stderr)
        return 1
    v, v_why = unshipped(sh, u, git_tags())
    print(f"              unshipped {v} · ceiling {UNSHIPPED_CEILING} — {v_why}")
    if v < 0:
        print(f"\n🔴 REGISTRY_LAG REFUSED: {v_why}", file=sys.stderr)
        return 1
    if v > UNSHIPPED_CEILING:
        print(f"\n🔴 REGISTRY_LAG REFUSED — {v} commit(s) past the newest tag touch a "
              f"tree the registry serves, ceiling is {UNSHIPPED_CEILING}.\n"
              f"  `lag` above cannot see these: it counts TAGS the registry has not "
              f"got, so work that was never tagged is invisible to it\n"
              f"  in both directions — 🟢 before a publish that shipped it and 🟢 after "
              f"(260). Cut and tag a release, or raise\n"
              f"  UNSHIPPED_CEILING ON PURPOSE. Do not read the green above as an answer "
              f"to this question.", file=sys.stderr)
        return 1
    print("              🟢 within unshipped ceiling")
    return 1 if up_bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
