from commands import (
    CATALOG, MCF, NORMAL, UNKNOWN, SportMaps, _FALLBACK_SPORT_CMD,
    _FALLBACK_SPORT_CMD_MCF, parse_motion_switcher_mode,
)

maps = SportMaps(_FALLBACK_SPORT_CMD, _FALLBACK_SPORT_CMD_MCF)


def test_basics_share_ids():
    for key, expected in [("sit", 1009), ("stand", 1004), ("down", 1005),
                          ("hello", 1016), ("stop", 1003), ("dance1", 1022)]:
        assert maps.id_for(key, NORMAL) == expected
        assert maps.id_for(key, MCF) == expected
        assert maps.id_for(key, UNKNOWN) == expected


def test_divergent_tricks_follow_the_map():
    assert maps.id_for("back_flip", NORMAL) == 1044
    assert maps.id_for("back_flip", MCF) == 2043
    assert maps.id_for("handstand", NORMAL) == 1301
    assert maps.id_for("handstand", MCF) == 2044
    assert maps.id_for("cross_step", NORMAL) == 1302
    assert maps.id_for("cross_step", MCF) == 2051


def test_unknown_mode_withholds_divergent_tricks():
    for key in ("back_flip", "handstand", "cross_step", "left_flip", "wiggle"):
        assert maps.id_for(key, UNKNOWN) is None


def test_normal_only_tricks_unavailable_in_mcf():
    assert maps.id_for("wiggle", NORMAL) == 1033
    assert maps.id_for("wiggle", MCF) is None
    assert maps.id_for("moonwalk", MCF) is None


def test_legacy_ids_translate():
    assert maps.translate_legacy_id(1044, MCF) == 2043
    assert maps.translate_legacy_id(1301, MCF) == 2044
    assert maps.translate_legacy_id(1009, MCF) == 1009
    assert maps.translate_legacy_id(1033, MCF) is None   # WiggleHips not in MCF
    assert maps.translate_legacy_id(1044, NORMAL) == 1044


def test_catalog_names_exist_in_sdk_tables():
    for c in CATALOG:
        if c.normal:
            assert c.normal in _FALLBACK_SPORT_CMD, c.key
        if c.mcf:
            assert c.mcf in _FALLBACK_SPORT_CMD_MCF, c.key


def test_parse_motion_switcher():
    assert parse_motion_switcher_mode({"data": {"data": '{"name": "normal"}'}}) == NORMAL
    assert parse_motion_switcher_mode({"data": {"data": '{"name": "mcf"}'}}) == MCF
    assert parse_motion_switcher_mode({"data": {"data": '{"name": ""}'}}) == UNKNOWN
    assert parse_motion_switcher_mode(None) == UNKNOWN
