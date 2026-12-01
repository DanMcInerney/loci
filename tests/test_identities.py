"""Identity (BUILD-PLAN §2.1): groups, names, kinds and duplicate hints."""
from __future__ import annotations

import pytest
from beliefs_kit import MINUTE, T0, World, ask, beliefs, detail

from loci import asking, explore_data, identities
from loci.errors import LociError

MUG, MUG_2, MUG_3, CUP = "mug-1a2b", "mug-9f00", "mug-5c5c", "cup-7d7d"


def two_mugs() -> World:
    world = World()
    world.see(T0, MUG, "mug", 1.0)
    world.see(T0 + MINUTE, MUG_2, "mug", 1.2)
    return world


# --- what was claimed about last ----------------------------------------------------------------------------------------------

def test_latest_things_are_the_things_last_claimed_about_newest_first_each_once_by_its_canonical_handle():
    world = two_mugs()
    world.see(T0 + 2 * MINUTE, CUP, "cup", 2.0)
    world.run(T0 + 3 * MINUTE, same=[(MUG_2, MUG)])
    world.see(T0 - MINUTE, MUG_3, "mug", 5.0)                   # written last, but said about an earlier time
    b = beliefs(world, T0 + 5 * MINUTE)
    assert b.latest_things() == [CUP, MUG, MUG_3] == b.core.ident.latest()
    assert MUG_2 not in b.latest_things(), "an alias is its thing, offered once"


def test_one_owner_offers_the_latest_things_to_remember_forget_recall_and_the_explorer():
    """A reference that names no thing is offered the things of its kind, else the latest, newest first; the explorer cuts the same
    offer at its own count."""
    world = two_mugs()
    for index, kind in enumerate(("cup", "door", "lamp", "sofa", "desk", "rug")):
        world.see(T0 + (2 + index) * MINUTE, f"{kind}-{index}a{index}b", kind, float(index))
    b = beliefs(world, T0 + 10 * MINUTE)
    latest = b.latest_things()
    assert latest[:3] == ["rug-5a5b", "desk-4a4b", "sofa-3a3b"] and len(latest) == 8
    assert identities.unknown_thing("nothing-ffff", "id", b.handles, b.latest_things).allowed == latest
    with pytest.raises(LociError) as refusal:
        asking.resolve_thing(b, "nothing-ffff", "id")
    assert refusal.value.allowed == latest
    assert explore_data.unknown_thing(b, "nothing-ffff").allowed == latest[:explore_data.OFFERED]
    assert explore_data.unknown_thing(b, "mug-ffff").allowed == [MUG, MUG_2]


# --- groups --------------------------------------------------------------------------------------------------------------------

def test_same_joins_two_handles_into_one_thing_with_the_earliest_handle_canonical_and_the_sum_of_sightings():
    """Canonical is the member whose first claim is earliest by (recorded_at, id); the other handle resolves to it and is an alias,
    and `seen` counts the runs of both."""
    world = two_mugs()
    world.run(T0 + 2 * MINUTE, same=[(MUG_2, MUG)])
    b = beliefs(world, T0 + 5 * MINUTE)
    assert b.resolve(MUG_2) == MUG == b.resolve(MUG)
    assert b.group(MUG) == frozenset({MUG, MUG_2}) == b.group(MUG_2)
    data = detail(b, MUG_2)
    assert data["id"] == MUG and data["aliases"] == [MUG_2] and data["seen"] == 2
    assert b.handles == frozenset({MUG, MUG_2})                   # aliases stay in `handles`


def test_the_latest_word_on_a_pair_wins():
    """same, then different, then same again: one thing. different last: two."""
    world = two_mugs()
    world.run(T0 + 2 * MINUTE, same=[(MUG, MUG_2)])
    world.run(T0 + 3 * MINUTE, different=[(MUG, MUG_2)])
    assert beliefs(world, T0 + 9 * MINUTE).resolve(MUG_2) == MUG_2
    world.run(T0 + 4 * MINUTE, same=[(MUG, MUG_2)])
    assert beliefs(world, T0 + 9 * MINUTE).resolve(MUG_2) == MUG
    world.run(T0 + 5 * MINUTE, different=[(MUG_2, MUG)])          # the pair is unordered
    assert beliefs(world, T0 + 9 * MINUTE).resolve(MUG_2) == MUG_2


def test_same_pairs_join_transitively():
    world = two_mugs()
    world.see(T0 + 2 * MINUTE, MUG_3, "mug", 1.1)
    world.run(T0 + 3 * MINUTE, same=[(MUG, MUG_2), (MUG_2, MUG_3)])
    b = beliefs(world, T0 + 9 * MINUTE)
    assert {b.resolve(h) for h in (MUG, MUG_2, MUG_3)} == {MUG} and len(b.group(MUG_3)) == 3


def test_a_group_reads_the_claims_of_all_its_members_in_time_order():
    """The latest kind, state and position over both handles win."""
    world = two_mugs()
    world.run(T0 + 2 * MINUTE, same=[(MUG, MUG_2)])
    world.see(T0 + 3 * MINUTE, MUG_2, "red mug", 1.1, state="full")
    data = detail(beliefs(world, T0 + 9 * MINUTE), MUG)
    assert data["kind"] == "red mug" and data["kinds"] == ["mug", "red mug"] and data["state"]["value"] == "full"


def test_a_same_naming_a_forgotten_thing_is_ignored():
    """E4's spirit: the pair names a handle with no claims left, so nothing joins and nothing is invented."""
    world = two_mugs()
    world.run(T0 + 2 * MINUTE, same=[(MUG_2, MUG)])               # written on MUG, naming MUG_2
    b = beliefs(world.without(lambda claim: claim.subject == MUG_2), T0 + 9 * MINUTE)
    assert b.resolve(MUG_2) is None and b.group(MUG_2) == frozenset({MUG_2}) and b.handles == frozenset({MUG})


# --- names and kinds -------------------------------------------------------------------------------------------------------------

def test_resolve_accepts_handles_in_any_case_and_names_after_normalising():
    world = World()
    world.name("kitchen-4c1d", "Kitchen  Area")
    b = beliefs(world, T0)
    assert b.resolve("KITCHEN-4C1D") == "kitchen-4c1d" == b.resolve("  kitchen area ") == b.resolve("KITCHEN AREA")
    assert b.resolve("pantry") is None and b.resolve(None) is None


def test_a_name_shaped_like_a_handle_but_without_a_hex_letter_is_a_name():
    """E5: `bay-0012` is a label. A handle-shaped reference that names nothing resolves to nothing."""
    world = World()
    world.name("bay-3f3f", "bay-0012")
    b = beliefs(world, T0)
    assert b.resolve("Bay-0012") == "bay-3f3f" and b.resolve("mug-ffff") is None


def test_of_two_things_with_one_name_the_most_recently_named_wins_and_an_old_name_no_longer_matches():
    world = World()
    world.name("aisle-1a1a", "aisle", T0)
    world.name("aisle-2b2b", "aisle", T0 + MINUTE)
    world.name("aisle-1a1a", "lane", T0 + 2 * MINUTE)
    b = beliefs(world, T0 + 5 * MINUTE)
    assert b.resolve("aisle") == "aisle-2b2b" and b.resolve("lane") == "aisle-1a1a"


def test_a_thing_made_from_a_name_is_its_name_by_kind_until_a_kind_is_claimed():
    """E6: no kind claim; the kind falls back to the name, and to `thing` with neither."""
    world = World()
    world.name("kitchen-4c1d", "kitchen")
    world.run(T0 + 1, seen=[{"id": "blob-0c0c"}])
    b = beliefs(world, T0 + 10)
    assert detail(b, "kitchen")["kind"] == "kitchen" and detail(b, "blob-0c0c")["kind"] == "thing"
    world.see(T0 + 20, "kitchen-4c1d", "room")
    assert detail(beliefs(world, T0 + 30), "kitchen")["kind"] == "room"


def test_nouns_and_tokens_drop_a_plural_s_but_not_from_short_words_or_double_s():
    assert [identities.noun(k) for k in ("Red Mugs", "bus", "glass", "boxes", "")] == ["mug", "bus", "glass", "box", ""]
    assert identities.tokens("Two RED mugs, 3 bays") == ["two", "red", "mug", "3", "bay"]


# The singular and the plural of a common noun are one token, whichever of them a thing's kind or a query uses.
PLURALS = [("bench", "benches"), ("box", "boxes"), ("bus", "buses"), ("glass", "glasses"), ("dish", "dishes"),
           ("berry", "berries"), ("key", "keys"), ("chair", "chairs"), ("person", "people"), ("shelf", "shelves"),
           ("knife", "knives"), ("mouse", "mice"), ("tomato", "tomatoes"), ("house", "houses"), ("axe", "axes"), ("tax", "taxes"),
           ("lens", "lenses"), ("pie", "pies"), ("class", "classes"), ("ash", "ashes"), ("man", "men"), ("child", "children"),
           ("lamp", "lamps"), ("bay", "bays"), ("café", "cafés"), ("杯", "杯"), ("Стол", "СТОЛ")]


@pytest.mark.parametrize("one, many", PLURALS)
def test_a_singular_and_its_plural_are_one_token_and_one_noun(one, many):
    assert identities.tokens(one) == identities.tokens(many) != []
    assert identities.noun(f"big red {one}") == identities.noun(f"Big Red {many.upper()}") == identities.tokens(one)[0]


def test_words_of_any_script_are_tokens_casefolded_and_composed():
    assert identities.tokens("杯") == ["杯"]
    assert identities.tokens("红色杯子, red-cup_2") == ["红色杯子", "red", "cup", "2"]      # a CJK run is one word
    assert identities.tokens("Café") == identities.tokens("CAFÉ") == identities.tokens("café") == ["café"]   # composed or not
    assert identities.tokens("Straße") == identities.tokens("STRASSE") == ["strasse"]
    assert identities.tokens("Ｍug １２") == ["mug", "12"]                                                 # full-width forms
    assert identities.tokens("") == identities.tokens("--, _ !") == [] and identities.noun("???") == ""


def test_a_search_finds_a_plural_by_its_singular_and_the_other_way_and_in_any_script(memory):
    kinds = ("park benches", "tomato", "杯", "Стол")
    for kind in kinds:
        memory.remember({"seen": [{"id": "new", "kind": kind}]})
    for query, kind in (("bench", kinds[0]), ("Benches", kinds[0]), ("tomatoes", kinds[1]), ("杯", kinds[2]), ("стол", kinds[3])):
        assert [item["kind"] for item in memory.recall({"what": query}).data["items"]] == [kind], query
    assert memory.recall({"what": "Park Bench"}).data["items"][0]["kind"] == "park benches"
    assert memory.recall({"what": "cat"}).data["items"] == []


# --- duplicate hints -------------------------------------------------------------------------------------------------------------

def hints(world: World, now: float) -> list[dict]:
    return ask(beliefs(world, now), brief=True)[1]["hints"]


def test_two_close_look_alikes_never_seen_together_get_a_hint_that_says_why():
    """0.3 m apart; the gate is 2.4477 * sqrt(0.1^2 + 0.1^2) = 0.346 m. The hint names both, the distance and the gate."""
    world = World()
    world.see(T0, MUG, "mug", 1.0)
    world.see(T0 + MINUTE, MUG_2, "mugs", 1.3)
    (hint,) = hints(world, T0 + 2 * MINUTE)
    assert (hint["a"], hint["b"]) == (MUG, MUG_2) and hint["distance_m"] == pytest.approx(0.3, abs=1e-3)
    assert hint["within_m"] == pytest.approx(0.346, abs=1e-3) and "never seen together" in hint["why"] and "mug" in hint["why"]


@pytest.mark.parametrize("change, reason", [
    ("far", "farther than the 95% radius of their combined doubt"),
    ("together", "seen together in one observation: two things"),
    ("different", "judged different by the agent"),
    ("kind", "different kind nouns"),
    ("mobile", "a mobile thing is never offered"),
    ("gone", "a thing believed gone"),
])
def test_no_hint_when(change, reason):
    world = World()
    world.see(T0, MUG, "mug", 1.0)
    if change == "together":
        world.run(T0 + MINUTE, seen=[{"id": MUG_2, "kind": "mug", "at": {"x": 1.3, "y": 0, "sigma_m": 0.1}}, {"id": MUG}])
    elif change == "kind":
        world.see(T0 + MINUTE, CUP, "cup", 1.3)
    elif change == "mobile":
        world.see(T0 + MINUTE, MUG_2, "mug", 1.3, dynamics="mobile")
    else:
        world.see(T0 + MINUTE, MUG_2, "mug", 4.0 if change == "far" else 1.3)
    if change == "different":
        world.run(T0 + 2 * MINUTE, different=[(MUG, MUG_2)])
    if change == "gone":
        for step in range(3):
            world.miss(T0 + (2 + step) * MINUTE, MUG_2)
    assert hints(world, T0 + 6 * MINUTE) == [], reason


SOFA, COUCH = "sofa-2bb8", "couch-4b1e"


def sized(world: World, t: float, handle: str, kind: str, x: float, side: float = 1.8, **fields) -> None:
    """One sighting of a thing with a stated footprint of `side` by half of it."""
    world.see(t, handle, kind, x, size_m={"w": side, "d": side / 2, "h": 0.8}, **fields)


def test_two_overlapping_things_of_different_kinds_never_seen_together_get_a_hint_that_says_why():
    """Reach 0.9 m each, 0.3 m apart: each centre is inside the other's footprint."""
    world = World()
    sized(world, T0, SOFA, "sofa", 1.0)
    sized(world, T0 + MINUTE, COUCH, "grey couch", 1.3)
    (hint,) = hints(world, T0 + 2 * MINUTE)
    assert (hint["a"], hint["b"]) == (COUCH, SOFA) and hint["distance_m"] == pytest.approx(0.3, abs=1e-3) and hint["within_m"] == pytest.approx(0.9, abs=1e-3)
    assert "grey couch and sofa" in hint["why"] and "each inside the other's footprint" in hint["why"] and "never seen together" in hint["why"]


def test_a_radius_is_a_footprint_too():
    world = World()
    world.see(T0, SOFA, "barrel", 1.0, size_m={"r": 0.4, "h": 1.0})
    world.see(T0 + MINUTE, COUCH, "drum", 1.2, size_m={"r": 0.5, "h": 1.0})
    assert hints(world, T0 + 2 * MINUTE)[0]["within_m"] == pytest.approx(0.4, abs=1e-3)


@pytest.mark.parametrize("change, reason", [
    ("apart", "beyond the footprint of the smaller"),
    ("small", "a book near a table's middle lies outside its own small footprint"),
    ("unsized", "a thing with no stated size has no footprint"),
    ("together", "seen together in one observation: two things"),
    ("different", "judged different by the agent"),
    ("on", "one is on the other"),
    ("mobile", "a mobile thing is never offered"),
    ("frames", "placed in different frames nothing says they overlap"),
])
def test_no_overlap_hint_when(change, reason):
    world, near = World(), {"apart": 2.0}.get(change, 1.3)
    sized(world, T0, SOFA, "sofa", 1.0)
    if change == "small":
        sized(world, T0 + MINUTE, COUCH, "book", 1.3, side=0.2)
    elif change == "unsized":
        world.see(T0 + MINUTE, COUCH, "couch", 1.3)
    elif change == "together":
        world.run(T0 + MINUTE, seen=[{"id": COUCH, "kind": "couch", "at": {"x": 1.3, "y": 0, "sigma_m": 0.1}, "size_m": {"w": 1.8, "d": 0.9, "h": 0.8}}, {"id": SOFA}])
    elif change == "on":
        sized(world, T0 + MINUTE, COUCH, "couch", 1.3, on=SOFA)
    elif change == "mobile":
        sized(world, T0 + MINUTE, COUCH, "couch", 1.3, dynamics="mobile")
    elif change == "frames":
        world.run(T0 + MINUTE, seen=[{"id": COUCH, "kind": "couch", "at": {"x": 1.3, "y": 0, "frame": "floor3", "sigma_m": 0.1}, "size_m": {"w": 1.8, "d": 0.9, "h": 0.8}}])
    else:
        sized(world, T0 + MINUTE, COUCH, "couch", near)
    if change == "different":
        world.run(T0 + 2 * MINUTE, different=[(SOFA, COUCH)])
    assert hints(world, T0 + 3 * MINUTE) == [], reason


def test_things_at_one_spot_on_the_plan_are_not_offered_when_their_heights_say_one_is_above_the_other():
    def pair(z: float) -> list[dict]:
        world, size = World(), {"w": 1.8, "d": 0.9, "h": 0.8}
        world.run(T0, seen=[{"id": SOFA, "kind": "sofa", "at": {"x": 1.0, "y": 0, "z": 0.4, "sigma_m": 0.1}, "size_m": size}])
        world.run(T0 + MINUTE, seen=[{"id": COUCH, "kind": "lamp", "at": {"x": 1.0, "y": 0, "z": z, "sigma_m": 0.1}, "size_m": size}])
        return hints(world, T0 + 2 * MINUTE)
    assert pair(2.4) == [] and len(pair(0.6)) == 1


def test_saying_same_after_an_overlap_hint_makes_both_words_find_the_one_thing():
    world = World()
    sized(world, T0, SOFA, "sofa", 1.0)
    sized(world, T0 + MINUTE, COUCH, "couch", 1.3)
    world.run(T0 + 2 * MINUTE, same=[(COUCH, SOFA)])
    assert hints(world, T0 + 3 * MINUTE) == []
    assert ask(beliefs(world, T0 + 3 * MINUTE), what="sofa")[1]["items"][0]["id"] == ask(beliefs(world, T0 + 3 * MINUTE), what="couch")[1]["items"][0]["id"]


def test_two_unplaced_things_in_one_container_get_a_hint_and_in_different_containers_do_not():
    world = World()
    world.name("kitchen-4c1d", "kitchen")
    world.name("garage-5e6f", "garage")
    world.see(T0, MUG, "mug", **{"in": "kitchen-4c1d"})
    world.see(T0 + MINUTE, MUG_2, "mug", **{"in": "kitchen-4c1d"})
    world.see(T0 + 2 * MINUTE, MUG_3, "mug", **{"in": "garage-5e6f"})
    (hint,) = hints(world, T0 + 5 * MINUTE)
    assert (hint["a"], hint["b"]) == (MUG, MUG_2) and "kitchen-4c1d" in hint["why"] and "distance_m" not in hint


def test_two_things_placed_in_different_named_frames_get_the_container_hint_and_the_gate_still_decides_within_a_frame():
    """The same coordinates in the map and on floor2 are no distance at all: the pair is judged by its container. In one frame the
    95% gate decides as before, in a container or not."""
    world = World()
    world.name("kitchen-4c1d", "kitchen")
    world.name("garage-5e6f", "garage")
    world.run(T0, seen=[{"id": MUG, "kind": "mug", "in": "kitchen-4c1d", "at": {"x": 1, "y": 1, "frame": "map", "sigma_m": 0.1}}])
    world.run(T0 + MINUTE, seen=[{"id": MUG_2, "kind": "mug", "in": "kitchen-4c1d", "at": {"x": 1, "y": 1, "frame": "floor2", "sigma_m": 0.1}}])
    world.run(T0 + 2 * MINUTE, seen=[{"id": MUG_3, "kind": "mug", "in": "garage-5e6f", "at": {"x": 1, "y": 1, "frame": "floor3", "sigma_m": 0.1}}])
    (hint,) = beliefs(world, T0 + 3 * MINUTE).hints()
    assert {hint.a, hint.b} == {MUG, MUG_2} and "in kitchen-4c1d, never seen together" in hint.why
    assert hint.distance_m is None and hint.within_m is None
    world.run(T0 + 4 * MINUTE, seen=[{"id": "mug-0e0e", "kind": "mug", "in": "garage-5e6f", "at": {"x": 9, "y": 9, "frame": "floor3", "sigma_m": 0.1}}])
    assert {frozenset((h.a, h.b)) for h in beliefs(world, T0 + 5 * MINUTE).hints()} == {frozenset((MUG, MUG_2))}   # 11 m apart in floor3


def test_placed_things_whose_distance_is_unknown_for_lack_of_a_shared_frame_get_the_container_hint():
    """Things kept in view frames (or any two frames) cannot be measured against each other, so the container rule stands in, as for
    things with no place at all. Where the distance is known the gate decides, and one placed and one unplaced thing are not
    compared."""
    world = World()
    world.name("kitchen-4c1d", "kitchen")
    world.name("garage-5e6f", "garage")
    kitchen, map_a, map_b, bare = {"in": "kitchen-4c1d"}, "mug-0e0e", "mug-0f0f", "mug-0a0a"

    def pairs(now: float) -> set[frozenset[str]]:
        return {frozenset((hint.a, hint.b)) for hint in beliefs(world, now).hints()}
    world.run(T0, seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 2, "sigma_m": 0.1}, **kitchen}])                 # a view frame
    world.run(T0 + MINUTE, seen=[{"id": MUG_2, "kind": "mug", "at": {"ahead_m": 2, "sigma_m": 0.1}, **kitchen}])      # another view frame
    world.run(T0 + 2 * MINUTE, seen=[{"id": MUG_3, "kind": "mug", "at": {"ahead_m": 2, "sigma_m": 0.1}, "in": "garage-5e6f"}])
    (hint,) = beliefs(world, T0 + 3 * MINUTE).hints()
    assert {hint.a, hint.b} == {MUG, MUG_2} and "kitchen-4c1d" in hint.why and hint.distance_m is None
    world.run(T0 + 4 * MINUTE, seen=[{"id": map_a, "kind": "mug", "at": {"x": 40, "y": 0, "sigma_m": 0.1}, **kitchen}])    # in the map
    assert pairs(T0 + 5 * MINUTE) == {frozenset(pair) for pair in ((MUG, MUG_2), (MUG, map_a), (MUG_2, map_a))}
    world.run(T0 + 6 * MINUTE, seen=[{"id": map_b, "kind": "mug", "at": {"x": 44, "y": 0, "sigma_m": 0.1}, **kitchen}])   # 4 m on: past the gate
    found = pairs(T0 + 7 * MINUTE)
    assert frozenset((map_a, map_b)) not in found and frozenset((MUG, map_b)) in found, "one frame: the gate; two frames: the container"
    world.run(T0 + 8 * MINUTE, seen=[{"id": bare, "kind": "mug", **kitchen}])                                             # no place at all
    assert not any(bare in pair for pair in pairs(T0 + 9 * MINUTE)), "one placed and one not: nothing to compare"


def test_the_hint_matches_kinds_by_their_noun_in_the_singular_and_the_plural():
    """The same function tokenises a kind for search and for the duplicate gate: a bench and the benches are one noun."""
    world = World()
    world.see(T0, "bench-1a2b", "bench", 1.0)
    world.see(T0 + MINUTE, "bench-9f00", "park Benches", 1.3)
    world.see(T0 + MINUTE, "berry-5c5c", "berries", 1.3)
    world.see(T0 + 2 * MINUTE, "berry-6d6d", "Berry", 1.35)
    pairs = {(hint["a"], hint["b"]): hint["why"] for hint in hints(world, T0 + 3 * MINUTE)}
    assert set(pairs) == {("bench-1a2b", "bench-9f00"), ("berry-5c5c", "berry-6d6d")}
    assert "of kind bench," in pairs[("bench-1a2b", "bench-9f00")] and "of kind berry," in pairs[("berry-5c5c", "berry-6d6d")]


def test_a_hint_goes_away_once_the_agent_says_same():
    world = two_mugs()
    assert len(hints(world, T0 + 5 * MINUTE)) == 1
    world.run(T0 + 3 * MINUTE, same=[(MUG, MUG_2)])
    assert hints(world, T0 + 5 * MINUTE) == []
