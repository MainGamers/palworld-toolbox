"""Unit tests for detection, breeding formula, projection, cache, and i18n."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from palworld_toolbox import __version__, packaged_exe_filename
from palworld_toolbox.breeding.formula import (
    build_breeding_pal_index,
    build_unique_combo_index,
    calculate_breeding_child,
)
from palworld_toolbox.breeding.query import BreedingCalculator
from palworld_toolbox.cache_bundle import export_cache_bundle, import_cache_bundle
from palworld_toolbox.catalog.builder import (
    _build_items,
    _item_id_from_name_key,
    _keep_catalog_item,
    _pal_stats,
    _resolve_markup,
    canonical_bounty_id,
    is_source_only_pal,
    research_text_keys,
)
from palworld_toolbox.extract.world import RELIC_ACTORS, bounty_id_from_type
from palworld_toolbox.cache import cache_is_fresh, cache_key
from palworld_toolbox.detect import DetectedInstall, detect_palworld, pak_fingerprint
from palworld_toolbox.extract.icons import pal_icon_key_from_asset, soft_icon_asset
from palworld_toolbox.extract.world import component_world_locations
from palworld_toolbox.i18n import SUPPORTED_LOCALES, load_strings, normalize_locale
from palworld_toolbox.map.projection import bounds_from_ui_row, project_world_to_map, world_in_bounds


def _pal(source_key: str, **kwargs):
    row = {
        "IsPal": True,
        "BPClass": kwargs.get("bp", source_key),
        "Tribe": f"EPalTribeID::{kwargs.get('tribe', source_key)}",
        "Gender": "EPalGenderType::None",
        "CombiRank": kwargs.get("rank", 1000),
        "CombiDuplicatePriority": kwargs.get("priority", kwargs.get("rank", 1000) * 100),
        "IgnoreCombi": kwargs.get("ignored", False),
        "IsBoss": False,
        "IsTowerBoss": False,
        "IsRaidBoss": False,
        "ZukanIndex": kwargs.get("zukan", 1),
        "ZukanIndexSuffix": kwargs.get("suffix", ""),
    }
    return source_key, row


class TestPalworldToolbox(unittest.TestCase):
    def test_version_and_exe_name(self) -> None:
        self.assertEqual(__version__, "0.0.1")
        self.assertEqual(packaged_exe_filename(), "PalworldToolbox-0.0.1.exe")

    def test_i18n_locales(self) -> None:
        self.assertEqual(SUPPORTED_LOCALES, ("zh-CN", "ja", "en"))
        self.assertEqual(normalize_locale("zh-Hans"), "zh-CN")
        for code in SUPPORTED_LOCALES:
            strings = load_strings(code)
            self.assertIn("app.title", strings)
            self.assertTrue(strings["app.title"])

    def test_detect_from_fake_steam_library(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            game = root / "steamapps" / "common" / "Palworld"
            pak = game / "Pal" / "Content" / "Paks"
            pak.mkdir(parents=True)
            (pak / "Pal-Windows.pak").write_bytes(b"pak")
            (game / "Palworld.exe").write_bytes(b"exe")
            acf = root / "steamapps" / "appmanifest_1623730.acf"
            acf.write_text('"installdir" "Palworld"\n"buildid" "27405241"\n', encoding="utf-8")
            found = detect_palworld(steam_roots=[root], custom_dir="")
            self.assertTrue(found.installed)
            self.assertEqual(found.build_id, "27405241")
            self.assertTrue(found.pak_path and found.pak_path.is_file())

    def test_breeding_unique_and_formula(self) -> None:
        rows = dict(
            [
                _pal("SheepBall", rank=3050, zukan=1),
                _pal("ChickenPal", rank=1500, zukan=2),
                _pal("ElecPanda", rank=430, zukan=89, ignored=True, bp="ElecPanda", tribe="ElecPanda"),
                _pal("GrassPanda", rank=1490, zukan=90, tribe="GrassPanda"),
            ]
        )
        index = build_breeding_pal_index(rows)
        combo = build_unique_combo_index(
            [
                {
                    "ParentTribeA": "EPalTribeID::ElecPanda",
                    "ParentGenderA": "EPalGenderType::None",
                    "ParentTribeB": "EPalTribeID::ElecPanda",
                    "ParentGenderB": "EPalGenderType::None",
                    "ChildCharacterID": "ElecPanda",
                },
                {
                    "ParentTribeA": "EPalTribeID::GrassPanda",
                    "ParentGenderA": "EPalGenderType::None",
                    "ParentTribeB": "EPalTribeID::ElecPanda",
                    "ParentGenderB": "EPalGenderType::None",
                    "ChildCharacterID": "GrassPanda_Electric",
                },
            ]
        )
        elec = index["byId"]["elecpanda"]
        grass = index["byId"]["grasspanda"]
        self_result = calculate_breeding_child(elec, elec, combo, index["childCandidates"])
        self.assertEqual(self_result["childId"], "elecpanda")
        fusion = calculate_breeding_child(grass, elec, combo, index["childCandidates"])
        self.assertEqual(fusion["childId"], "grasspanda_electric")
        sheep = index["byId"]["sheepball"]
        chick = index["byId"]["chickenpal"]
        formula = calculate_breeding_child(sheep, chick, combo, index["childCandidates"])
        self.assertEqual(formula["method"], "formula")
        self.assertIsNotNone(formula["childId"])

    def test_breeding_query_filters_parents(self) -> None:
        pals = [
            {"id": "a", "sourceOnly": False},
            {"id": "b", "sourceOnly": False},
            {"id": "c", "sourceOnly": False},
        ]
        relations = [{"parentA": "a", "parentB": "b", "child": "c"}]
        calc = BreedingCalculator(pals, relations)
        result = calc.query(generation=1, parent_a="a", parent_b="b")
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["records"][0]["steps"][0]["child"], "c")

    def test_map_projection_corners(self) -> None:
        bounds = bounds_from_ui_row(
            {
                "landScapeRealPositionMin": {"X": -1099400.0, "Y": -724400.0},
                "landScapeRealPositionMax": {"X": 349400.0, "Y": 724400.0},
                "minMapTextureBlockSize": {"X": 8192.0, "Y": 8192.0},
            }
        )
        px, py = project_world_to_map(bounds["max_x"], bounds["min_y"], bounds, 8192, 8192)
        self.assertAlmostEqual(px, 0.0, places=3)
        self.assertAlmostEqual(py, 0.0, places=3)
        px2, py2 = project_world_to_map(bounds["min_x"], bounds["max_y"], bounds, 8192, 8192)
        self.assertAlmostEqual(px2, 8192.0, places=3)
        self.assertAlmostEqual(py2, 8192.0, places=3)
        self.assertTrue(world_in_bounds(0, 0, bounds))

    def test_b_variant_pals_are_not_source_only(self) -> None:
        self.assertFalse(
            is_source_only_pal(
                {"id": "penguin_electric", "sourceKey": "Penguin_Electric", "zukanIndex": 17, "zukanSuffix": "B"}
            )
        )
        self.assertTrue(is_source_only_pal({"id": "boss_penguin", "sourceKey": "BOSS_Penguin", "zukanIndex": -1}))

    def test_pal_icon_key_from_asset(self) -> None:
        self.assertEqual(
            pal_icon_key_from_asset("Pal/Content/Pal/Texture/PalIcon/Normal/T_SheepBall_icon_normal.uasset"),
            "sheepball",
        )

    def test_soft_icon_asset_converts_game_path(self) -> None:
        self.assertEqual(
            soft_icon_asset({"SoftIcon": {"AssetPathName": "/Game/Pal/Texture/BuildObject/PNG/T_icon_buildObject_CampFire.T_icon_buildObject_CampFire"}}),
            "Pal/Content/Pal/Texture/BuildObject/PNG/T_icon_buildObject_CampFire",
        )

    def test_minigame_tower_uses_parent_world_location(self) -> None:
        dumped = [
            {
                "Name": "DefaultSceneRoot",
                "Outer": {"ObjectName": "BP_LevelObject_ItemPickupTower_C'PL_MainWorld5:PersistentLevel.TowerActor'"},
                "Properties": {"RelativeLocation": {"X": -251985.2, "Y": 58771.582, "Z": 3973.67}},
            },
            {
                "Name": "Root",
                "Outer": {"ObjectName": "BP_LevelObject_TowerLockBarrier_C'PL_MainWorld5:PersistentLevel.BarrierActor'"},
                "Properties": {
                    "AttachParent": {"ObjectName": "SceneComponent'PL_MainWorld5:PersistentLevel.TowerActor.DefaultSceneRoot'"},
                    "RelativeLocation": {"X": 0.97, "Y": 1.44, "Z": 85.24},
                },
            },
        ]
        locations = component_world_locations(dumped)
        loc = locations["BarrierActor.Root"]
        self.assertAlmostEqual(loc["X"], -251984.23, places=2)
        self.assertAlmostEqual(loc["Y"], 58773.022, places=2)

    def test_cache_freshness_uses_fingerprint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pak = Path(tmp) / "Pal-Windows.pak"
            pak.write_bytes(b"abc")
            install = DetectedInstall(True, Path(tmp), pak, None, "1", "custom")
            self.assertEqual(cache_key(install), "1")
            fp = pak_fingerprint(pak)
            self.assertEqual(fp["size"], 3)
            self.assertFalse(cache_is_fresh(install))

    def test_pal_stats_and_item_id(self) -> None:
        stats = _pal_stats(
            {
                "ElementType1": "EPalElementType::Normal",
                "ElementType2": "EPalElementType::None",
                "Hp": 70,
                "WorkSuitability_Handcraft": 1,
                "WorkSuitability_Transport": 1,
                "BestWorkSuitability": "EPalWorkSuitability::MonsterFarm",
                "Size": "EPalSizeType::XS",
            }
        )
        self.assertEqual(stats["elements"], ["Normal"])
        self.assertEqual(stats["hp"], 70)
        self.assertEqual(stats["work"]["handiwork"], 1)
        self.assertEqual(_item_id_from_name_key("ITEM_NAME_Wood"), "Wood")

    def test_item_catalog_keeps_legal_rows_and_relics(self) -> None:
        self.assertTrue(_keep_catalog_item("Wood", {"bLegalInGame": True}))
        self.assertFalse(_keep_catalog_item("AnimalSkin", {"bLegalInGame": False}))
        self.assertTrue(_keep_catalog_item("Relic_06", {"bLegalInGame": False}))
        items = _build_items(
            {
                "item_zh": {"ITEM_NAME_Wood": "木材", "ITEM_NAME_AnimalSkin": "zh-hans text", "ITEM_NAME_Relic_06": "新叶猿雕像"},
                "item_en": {"ITEM_NAME_Wood": "Wood", "ITEM_NAME_AnimalSkin": "Animal Skin", "ITEM_NAME_Relic_06": "Tanzee Effigy"},
                "item_ja": {"ITEM_NAME_Wood": "木材", "ITEM_NAME_Relic_06": "エテッパ像"},
            },
            {
                "Wood": {"bLegalInGame": True, "TypeA": "EPalItemTypeA::Material", "IconName": "Wood", "SortId": 1},
                "AnimalSkin": {"bLegalInGame": False, "TypeA": "EPalItemTypeA::Material", "IconName": "AnimalSkin", "SortId": 9},
                "Relic_06": {"bLegalInGame": False, "TypeA": "EPalItemTypeA::Essential", "IconName": "Relic_06", "SortId": 2},
            },
        )
        self.assertEqual([item["id"] for item in items], ["Wood", "Relic_06"])
        self.assertEqual(items[1]["names"]["zh-CN"], "新叶猿雕像")
        self.assertEqual(RELIC_ACTORS["BP_LevelObject_Relic_Monkey_C"]["palId"], "monkey")
        self.assertEqual(_build_items({}, {}), [])

    def test_bounty_type_and_research_keys(self) -> None:
        self.assertEqual(bounty_id_from_type("BP_MonoNPCSpawnerBossBase_BOSS_Hunter_Rifle_C"), "BOSS_Hunter_Rifle")
        self.assertEqual(bounty_id_from_type("BP_SquadNPCSpawnerBossBase_Viking_C"), "Viking")
        self.assertEqual(bounty_id_from_type("BP_MonoNPCSpawner_C"), "")
        known = {"boss_viking": "BOSS_Viking", "boss_believer_fat_giantclub": "BOSS_Believer_Fat_GiantClub"}
        self.assertEqual(canonical_bounty_id("Viking", known), "BOSS_Viking")
        self.assertEqual(canonical_bounty_id("BOSS_Believer_Fat_GatlingGun", known), "BOSS_Believer_Fat_GiantClub")
        self.assertIn("NAME_HANDCRAFT5", research_text_keys("Handcraft5"))
        self.assertIn("NAME_EMITFIRE5", research_text_keys("EmitFlame5"))
        self.assertIn("NAME_GEN_ENERGY5", research_text_keys("GenerateEnergy5"))

    def test_tech_markup_resolves_ui_common(self) -> None:
        text = _resolve_markup(
            "具备「<uiCommon id=|COMMON_WORK_SUITABILITY_Handcraft|/>」适应性",
            {},
            {},
            {},
            {"COMMON_WORK_SUITABILITY_Handcraft": "手工作业"},
        )
        self.assertEqual(text, "具备「手工作业」适应性")
        styled = _resolve_markup(
            "造成<img id=|ElemIcon_Fire|/><uiCommon id=|COMMON_ELEMENT_NAME_Fire| style=|Elem_Fire|/>伤害",
            {},
            {},
            {},
            {"COMMON_ELEMENT_NAME_Fire": "火属性"},
        )
        self.assertEqual(styled, "造成火属性伤害")

    def test_cache_bundle_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            dest = Path(tmp) / "dest"
            (src / "raw").mkdir(parents=True)
            (src / "maps").mkdir()
            (src / "icons").mkdir()
            (src / "catalog.json").write_text(
                json.dumps({"catalogVersion": 8, "pals": [{"id": "a"}], "technologies": [{"id": "b"}], "counts": {"bounties": 1}}),
                encoding="utf-8",
            )
            (src / "meta.json").write_text(json.dumps({"build_id": "1", "path": "private", "counts": {"bounties": 0}}), encoding="utf-8")
            (src / "raw" / "technology.json").write_text("[]", encoding="utf-8")
            bundle = Path(tmp) / "data.zip"
            export_cache_bundle(src, bundle)
            result = import_cache_bundle(bundle, dest)
            self.assertEqual(result["catalog"]["catalogVersion"], 8)
            self.assertTrue((dest / "raw" / "technology.json").is_file())
            self.assertTrue((dest / "meta.json").is_file())

            meta = json.loads((dest / "meta.json").read_text(encoding="utf-8"))
            self.assertNotIn("path", meta)
            self.assertEqual(meta["counts"], {"bounties": 1})

    def test_invalid_bundle_keeps_existing_data(self) -> None:
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "current"
            dest.mkdir()
            catalog = dest / "catalog.json"
            catalog.write_text("old")
            bundle = Path(tmp) / "bad.zip"
            for entry in ("../escape", "raw/../../evil", "C:/file", "icons/plugin.dll", "maps/file:stream.png", "meta.json"):
                with zipfile.ZipFile(bundle, "w") as archive:
                    archive.writestr("catalog.json", "{}")
                    archive.writestr(entry, "{}")
                with self.assertRaises(ValueError):
                    import_cache_bundle(bundle, dest)
                self.assertEqual(catalog.read_text(), "old")

    def test_extractor_dependencies(self) -> None:
        import io
        from unittest import mock
        from palworld_toolbox.extract import runtime
        with mock.patch.object(runtime, "is_frozen", return_value=True):
            self.assertEqual(runtime.cue4parse_lib_candidates(), [runtime.vendor_dir() / "cue4parse"])
        with mock.patch.object(runtime, "find_cue4parse_libs", return_value=Path(".")), \
                mock.patch.dict("sys.modules", {"pythonnet": mock.Mock(load=mock.Mock(side_effect=RuntimeError))}):
            with self.assertRaisesRegex(runtime.ExtractError, "dotnet_missing"):
                runtime.load_runtime()
        import gzip
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(runtime, "data_dir", return_value=Path(tmp)), \
                mock.patch.object(runtime, "urlopen", return_value=io.BytesIO(gzip.compress(b"invalid"))):
            with self.assertRaisesRegex(runtime.ExtractError, "codec_failed"):
                runtime._codec("zlib-ng2.dll")
            self.assertFalse(list(Path(tmp).rglob("*.dll")))

    def test_frozen_paths_isolated_and_legacy_migration(self) -> None:
        import os
        from unittest import mock
        from palworld_toolbox import paths as pw_paths

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shared_exe_dir = root / "SharedTools"
            shared_exe_dir.mkdir()
            fake_exe = shared_exe_dir / "PalworldToolbox-0.0.1.exe"
            fake_exe.write_bytes(b"")
            fake_local = root / "LocalAppData"

            (shared_exe_dir / "data" / "cache" / "123").mkdir(parents=True)
            (shared_exe_dir / "data" / "cache" / "123" / "catalog.json").write_text("{}", encoding="utf-8")
            (shared_exe_dir / "data" / "backups").mkdir(parents=True)
            (shared_exe_dir / "data" / "backups" / "modbox.bin").write_bytes(b"MB")
            (shared_exe_dir / "data" / "config.json").write_text(
                json.dumps({"language": "zh-CN", "custom_install_dir": "C:/Palworld"}),
                encoding="utf-8",
            )

            with (
                mock.patch.object(pw_paths, "is_frozen", return_value=True),
                mock.patch.object(pw_paths.sys, "executable", str(fake_exe)),
                mock.patch.dict(os.environ, {"LOCALAPPDATA": str(fake_local)}, clear=False),
            ):
                os.environ.pop(pw_paths.DATA_DIR_ENV_VAR, None)
                expected_root = fake_local / "GameMods" / "PalworldToolbox"
                self.assertEqual(pw_paths.app_root(), expected_root)
                self.assertEqual(pw_paths.webview_data_dir(), expected_root / "webview")

                copied = pw_paths.migrate_legacy_exe_data(force=True)
                self.assertIn("data/cache", copied)
                self.assertIn("data/config.json", copied)
                self.assertTrue((expected_root / "data" / "cache" / "123" / "catalog.json").is_file())
                self.assertFalse((expected_root / "data" / "backups").exists())

                (shared_exe_dir / ".portable").write_text("", encoding="utf-8")
                self.assertEqual(pw_paths.app_root(), shared_exe_dir / "PalworldToolbox_Data")


if __name__ == "__main__":
    unittest.main()
