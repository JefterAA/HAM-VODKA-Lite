import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import ham_cpu, ham_launcher, ham_panel


@unittest.skipUnless(os.name == "nt", "Windows launcher")
class WindowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ham test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "scripts").mkdir()
        for filename in ("ham_panel.py", "ham_profiles.json"):
            shutil.copyfile(ham_launcher.ROOT / "scripts" / filename, self.root / "scripts" / filename)
        self.manifest = self.root / "scripts/ham_profiles.json"
        self.data = json.loads(self.manifest.read_text(encoding="utf8"))

    def test_31_launcher_to_monitor_isolated_and_missing_generator(self):
        version, profiles = ham_panel.config(self.root)
        direct, fluid = profiles[52:54]
        game = self.root / "synthetic test.exe"
        game.touch()
        (self.root / ".ham-game.local.txt").write_text(str(game), encoding="utf8")
        for name in ("ham_cpu.py", "ham_metrics.py"):
            shutil.copyfile(ham_launcher.ROOT / "scripts" / name, self.root / "scripts" / name)
        engine = self.root / "target/ham31"
        for name in ("vodka.exe", "D3D12/D3D12Core.dll", "fsr/amd_fidelityfx_loader_dx12.dll",
                     "fsr/amd_fidelityfx_upscaler_dx12.dll"):
            path = engine / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        for folder in (self.root / "target/ham25/shader-replace", direct["folder"]):
            folder.mkdir(parents=True)
            for n in range(113):
                (folder / f"synthetic{n}.dxil").touch()
        with patch.object(subprocess, "Popen") as spawn, patch.object(ham_cpu, "ROOT", self.root), \
                patch.object(ham_cpu, "monitor", return_value=0), \
                patch.dict(os.environ, LARP_FRAME_GENERATOR="dlss", LARP_FRAME_GENERATION="4x",
                           HAM_FX_FOG_QUALITY="low", HAM_ENGINE="ham8"):
            with self.assertRaisesRegex(ValueError, "FSR"):
                ham_panel.launch(self.root, version, fluid)
            spawn.assert_not_called()
            for profile, mode in ((direct, "off"), (fluid, "2x"), (direct, "off")):
                if profile is fluid:
                    (engine / "fsr/amd_fidelityfx_framegeneration_dx12.dll").touch()
                _, log = ham_panel.launch(self.root, version, profile)
                env = spawn.call_args.kwargs["env"]
                self.assertEqual(env.get("LARP_FRAME_GENERATOR"), "fsr" if profile is fluid else None)
                self.assertEqual(env["LARP_FRAME_GENERATION"], mode)
                self.assertNotIn("HAM_FX_FOG_QUALITY", env)
                self.assertEqual(Path(env["LARP_FSR_PATH"]), engine / "fsr")
                with patch.dict(os.environ, env, clear=True):
                    self.assertEqual(ham_cpu.run(), 0)
                command = spawn.call_args.args[0]
                self.assertEqual(command[0], engine / "vodka.exe")
                self.assertEqual(command[-1], game)
                self.assertTrue(log.with_suffix(".summary.json").is_file())
                self.assertNotIn(str(game), log.read_text(encoding="utf8"))
            self.assertEqual(spawn.call_count, 6)

    def test_32_actual_output_water_and_correction(self):
        for name, size, mode, output, water in (
            ("shore32", "960x544", "Shore", "1920", "on"),
            ("direct33", "960x544", "Shore", "1920", "on"),
            ("timing33", "960x544", "Shore", "1920", "on"),
            ("field34", "960x544", "Shore", "1920", "on"),
            ("cache34", "960x544", "Shore", "1920", "on"),
            ("light32", "800x448", "Shore", "1920", "on"),
            ("control32", "960x544", "Curve", "1920", "on"),
            ("shore32", "960x544", "Curve", "1280", "off"),
        ):
            version = name[-2:]
            details = ("HAM34 grass_lod 0.15 -> 0.1275\nHAM34 small_cull_threshold 4 -> 4\n"
                       if name == "field34" else "")
            log = self.root / f"ham-{version}-{name}-{output}.log"
            log.write_text(
                f"VODKA-BUILD-ID:HAM-Lite-3.{version[-1]};\n"
                f"{details}"
                "fixed by the environment: frame_generation=off (LARP_FRAME_GENERATION)\n"
                f"first settings apply: water_reflection_ssr {water} (the title's on)\n"
                f"swap chain: presenting to a window width={output} height=1080 format=28\n"
                f"FSR: max_render={size} max_upscale=1920x1080\n"
                "shader replaced ham25/combined/ham-no-dxr/34fb51b8a0312e82.compute.dxil\n"
                f"HAM SDR scene correction recorded direct_sdr={'true' if version == '33' else 'false'} correction={mode}\n"
                "times between presents over 70 frames: shortest 10, 95th percentile 90, total interval 5000000 us\n"
                "larp_gpu::host: 14.0 fps, 71.4 ms/frame, 4000 draws/frame\n",
                encoding="utf8")
            ham_cpu.session_report(log)
            stats = json.loads(log.with_suffix(".summary.json").read_bytes())
            status = ham_panel.session_status(log, 0)
            if name == "field34":
                self.assertEqual(stats["unchanged_detail34"], ["small_cull_threshold"])
                self.assertEqual(stats["detail34"]["grass_lod"]["after"], 0.1275)
            if output == "1920":
                self.assertEqual(stats["unconfirmed_settings"], [])
                self.assertIn("Perfil confirmado", status)
                self.assertIn(size, status)
            else:
                self.assertCountEqual(stats["unconfirmed_settings"],
                                      ["output_size", "sdr_correction_mode", "water_reflection_ssr"])
                self.assertIn("Verificar", status)

    def test_live_update(self):
        with patch.object(ham_launcher, "ROOT", self.root), patch.object(subprocess, "Popen") as spawn:
            window = ham_launcher.tk.Tk()
            window.withdraw()
            self.addCleanup(window.destroy)
            app = ham_launcher.Launcher(window, check=True)
            self.assertEqual(app.page.selected(), "stable161226")
            app.page.select(4)
            session = object()
            app.child = session
            self.data["version"] = "9.9"
            self.data["profiles"][4]["label"] = "Teste"
            self.manifest.write_text(json.dumps(self.data), encoding="utf8")
            app.reload()
            self.assertEqual(app.page.version, "9.9")
            self.assertEqual(app.page.selected(), "memory")
            self.assertIn("Teste", app.page.buttons[4]["text"])
            self.assertEqual(app.page.start_button["state"], "disabled")
            self.assertIs(app.child, session)
            active = app.page
            self.manifest.write_text("{", encoding="utf8")
            with self.assertRaises(ValueError):
                app.reload()
            self.assertIs(app.page, active)
            spawn.assert_not_called()

    def test_update_from_32_preserves_55_and_adds_58(self):
        with patch.object(ham_launcher, "ROOT", self.root), patch.object(subprocess, "Popen") as spawn:
            previous = dict(self.data, version="3.2", profiles=self.data["profiles"][:57])
            self.manifest.write_text(json.dumps(previous), encoding="utf8")
            window = ham_launcher.tk.Tk()
            window.withdraw()
            self.addCleanup(window.destroy)
            app = ham_launcher.Launcher(window, check=True)
            app.page.select(54)
            self.manifest.write_text(json.dumps(self.data), encoding="utf8")
            app.reload()
            self.assertEqual(app.page.version, "3.4")
            self.assertEqual(app.page.selected(), "shore32")
            app.page.buttons[57].invoke()
            self.assertEqual(app.page.selected(), "direct33")
            spawn.assert_not_called()

    def test_previous_version_keeps_selection_on_update(self):
        with patch.object(ham_launcher, "ROOT", self.root), patch.object(subprocess, "Popen") as spawn:
            previous = dict(self.data, version="1.4", profiles=self.data["profiles"][:11])
            self.manifest.write_text(json.dumps(previous), encoding="utf8")
            window = ham_launcher.tk.Tk()
            window.withdraw()
            self.addCleanup(window.destroy)
            app = ham_launcher.Launcher(window, check=True)
            app.page.select(10)
            self.manifest.write_text(json.dumps(self.data), encoding="utf8")
            app.reload()
            self.assertEqual(app.page.selected(), "dred")
            app.page.buttons[11].invoke()
            self.assertEqual(app.page.selected(), "aim20")
            spawn.assert_not_called()

    def test_update_from_16_keeps_previous_mode_and_exposes_17(self):
        with patch.object(ham_launcher, "ROOT", self.root), patch.object(subprocess, "Popen") as spawn:
            previous = dict(self.data, version="1.6", profiles=self.data["profiles"][:18])
            self.manifest.write_text(json.dumps(previous), encoding="utf8")
            window = ham_launcher.tk.Tk()
            window.withdraw()
            self.addCleanup(window.destroy)
            app = ham_launcher.Launcher(window, check=True)
            app.page.select(17)
            self.manifest.write_text(json.dumps(self.data), encoding="utf8")
            app.reload()
            self.assertEqual(app.page.selected(), "light20")
            app.page.buttons[18].invoke()
            self.assertEqual(app.page.selected(), "city17")
            app.page.buttons[19].invoke()
            self.assertEqual(app.page.selected(), "trace17")
            app.page.buttons[20].invoke()
            self.assertEqual(app.page.selected(), "city18")
            app.page.buttons[21].invoke()
            self.assertEqual(app.page.selected(), "trace18")
            app.page.buttons[22].invoke()
            self.assertEqual(app.page.selected(), "clear19")
            app.reload()
            self.assertEqual(app.page.selected(), "clear19")
            app.page.buttons[26].invoke()
            self.assertEqual(app.page.selected(), "interior20")
            spawn.assert_not_called()

    def test_report_in_panel(self):
        log = self.root / "example.log"
        log.write_text("times between presents over 75 frames: shortest 30.1 ms, median 60.0, "
                       "95th percentile 82.1, 99th 110.0, longest 130.0; total interval 5000000 us\n"
                       "larp_gpu::host: 12.0 fps, 83.3 ms/frame, 4500 draws/frame\n"
                       "hitch: frame interval exceeded threshold dt_ms=259 draws=3000\n"
                       "host GPU device removed after 12 submissions (0x887A0006)\n", encoding="utf8")
        self.assertIn("código 3", ham_panel.session_status(log, 3))
        ham_cpu.session_report(log)
        status = ham_panel.session_status(log, 3)
        self.assertIn("Falha da GPU", status)
        self.assertIn("0x887A0006", status)
        self.assertIn("1 pausa de 200 ms ou mais", status)
        self.assertIn("15,0 FPS", status)
        summary = log.with_suffix(".summary.json")
        self.assertNotIn(str(self.root), summary.read_text())
        summary.write_text("{", encoding="utf8")
        self.assertIn("código 3", ham_panel.session_status(log, 3))

    def test_22_update_preserves_stable_and_isolates_control(self):
        previous = dict(self.data, version="2.1", profiles=self.data["profiles"][:39])
        self.manifest.write_text(json.dumps(previous), encoding="utf8")
        with patch.object(ham_launcher, "ROOT", self.root), patch.object(subprocess, "Popen") as spawn:
            window = ham_launcher.tk.Tk()
            window.withdraw()
            self.addCleanup(window.destroy)
            app = ham_launcher.Launcher(window, check=True)
            stable = app.page.profiles[0]
            self.manifest.write_text(json.dumps(self.data), encoding="utf8")
            app.reload()
            self.assertEqual(app.page.selected(), "stable161226")
            self.assertEqual(stable, app.page.profiles[0])
            app.page.buttons[39].invoke()
            self.assertEqual(app.page.selected(), "balance22")
            spawn.assert_not_called()
            with patch.dict(os.environ, HAM_FX_FOG_LIGHTING="low", HAM_TREE_TESSELLATION="0"), \
                    patch.object(ham_panel, "validate", return_value=self.root / "fake.exe"):
                ham_panel.launch(self.root, "2.2", app.page.profiles[41])
                env = spawn.call_args.kwargs["env"]
                self.assertNotIn("HAM_FX_FOG_LIGHTING", env)
                self.assertNotIn("HAM_TREE_TESSELLATION", env)

    def test_23_update_from_22(self):
        previous = dict(self.data, version="2.2", profiles=self.data["profiles"][:42])
        self.manifest.write_text(json.dumps(previous), encoding="utf8")
        with patch.object(ham_launcher, "ROOT", self.root), patch.object(subprocess, "Popen") as spawn:
            window = ham_launcher.tk.Tk()
            window.withdraw()
            self.addCleanup(window.destroy)
            app = ham_launcher.Launcher(window, check=True)
            stable = app.page.profiles[0]
            self.manifest.write_text(json.dumps(self.data), encoding="utf8")
            app.reload()
            self.assertEqual(app.page.selected(), "stable161226")
            self.assertEqual(stable, app.page.profiles[0])
            self.assertEqual(int(app.page.buttons[2].grid_info()["column"]), 2)
            self.assertGreater(int(app.page.start_button.grid_info()["row"]),
                               int(app.page.buttons[-1].grid_info()["row"]))
            app.page.buttons[42].invoke()
            self.assertEqual(app.page.selected(), "flow23")
            spawn.assert_not_called()

    def test_refuse_bad_queue_limit(self):
        self.data["profiles"][30]["settings"]["LARP_LATE_MOST"] = "0"
        self.manifest.write_text(json.dumps(self.data), encoding="utf8")
        with self.assertRaises(ValueError):
            ham_panel.config(self.root)

    def test_safe_settings(self):
        self.data["settings"]["LARP_DROP_UNBUILT_RT"] = "0"
        self.manifest.write_text(json.dumps(self.data), encoding="utf8")
        with self.assertRaises(ValueError):
            ham_panel.config(self.root)

    def test_engine_allowlist(self):
        self.data["profiles"][0]["engine"] = "../other"
        self.manifest.write_text(json.dumps(self.data), encoding="utf8")
        with self.assertRaises(ValueError):
            ham_panel.config(self.root)

    def test_profiles_and_log(self):
        version, profiles = ham_panel.config(self.root)
        self.assertEqual(version, "3.4")
        game = self.root / "example & !.exe"
        with patch.object(ham_panel, "validate", return_value=game), patch.object(subprocess, "Popen") as spawn, \
                patch.dict(os.environ, HAM_STRICT_LISTS="1", LARP_LATE_MOST="999", HAM_DISPATCH_MARKERS="0"):
            self.assertEqual(profiles[38]["id"], "combined")
            self.assertEqual(profiles[0]["id"], "stable161226")
            self.assertIn("16/12/2026", profiles[0]["label"])
            for field in ("engine", "settings", "folder"):
                self.assertEqual(profiles[0][field], profiles[37][field])
            for position, profile in enumerate(profiles):
                # Use the original profile numbers for the historical assertions.
                i = {0: 37, 38: 0}.get(position, position)
                _, log = ham_panel.launch(self.root, version, profile)
                env = spawn.call_args.kwargs["env"]
                self.assertEqual(env["GAME"], str(game))
                self.assertEqual(env["HAM_SESSION_REPORT"], "1")
                self.assertNotIn(str(game), log.read_text())
                self.assertEqual(env["LARP_CARD_TIMES"], "1" if i in (5, 24, 44, 58) else "0")
                self.assertEqual(env["LARP_LITE_PLACEMENT_PERCENT"], "75" if i == 4 or 26 <= i < 30 or i == 35 else "80")
                self.assertEqual(env["LARP_DROP_UNBUILT_RT"], "1")
                engine = ("ham34" if i >= 59 else "ham33" if i >= 57 else "ham32" if i >= 54 else "ham31" if i >= 52 else "ham30" if i == 51 else "ham25" if i >= 45 else "ham8" if i < 11 else "ham15" if i < 18 else
                          "ham17" if i < 20 else "ham18" if i < 22 else "ham19" if i < 30 else "ham21" if i < 39 or i >= 42 else "ham22")
                self.assertEqual(env["HAM_ENGINE"], engine)
                self.assertEqual(Path(env["LARP_FSR_PATH"]), self.root / "target" / engine / "fsr")
                self.assertEqual(env["LARP_DRAW_SCALE"], "0.20" if i == 12 or i >= 16 else "0.30")
                scale = {6: "0.58", 7: "0.6666667", 23: "0.58", 28: "0.58", 40: "0.54", 48: "0.54", 55: "0.42"}.get(i, "0.50")
                self.assertEqual(env["LARP_UPSCALER_SCALE"], scale)
                self.assertEqual(env["LARP_SHARPENING"], "0.4" if i >= 49 else "0.2" if 39 <= i < 42 or i in (45, 47, 48) else "0.1" if i in (6, 7, 11, 12) or i >= 14 else "0")
                if i in (16, 17):
                    self.assertEqual(profile["settings"], profiles[12]["settings"] | {
                        "LARP_ARENA_KEEP": "64", "LARP_INFLATE_CACHE_MB": "96",
                        "LARP_D3D12_DRED": "1" if i == 16 else "hw"})
                self.assertTrue(log.name.startswith("ham-34-"))
                if i < 30:
                    self.assertNotIn("LARP_LATE_MOST", env)
                    self.assertNotIn("HAM_DISPATCH_MARKERS", env)
                if i >= 54:
                    expected = profiles[51]["settings"] | dict(LARP_RESOLUTION="1920x1080",
                        HAM_SDR_CURVE="1" if i == 56 else "3", LARP_UPSCALER_SCALE=scale)
                    if i >= 59:
                        self.assertIn("kept_mips_mb=48 arena_mb=32 inflate_mb=80", log.read_text())
                        expected.update(LARP_KEPT_MIPS_MB="48", LARP_ARENA_KEEP="32",
                                        LARP_INFLATE_CACHE_MB="80", HAM_DETAIL34="1" if i == 59 else "0")
                        self.assertEqual(profile["folder"], self.root / "target/ham34/combined/ham-no-dxr")
                    if i == 58:
                        expected["LARP_CARD_TIMES"] = "1"
                    if i == 57:
                        self.assertEqual(profile["settings"], profiles[54]["settings"])
                        self.assertEqual(profile["folder"], profiles[54]["folder"])
                    self.assertEqual(profile["settings"], expected)
                    if i < 59:
                        self.assertEqual(profile["folder"], profiles[51]["folder"])
                    self.assertEqual(env["LARP_FRAME_GENERATION"], "off")
                    self.assertEqual(env["LARP_RESOLUTION"], "1920x1080")
                    self.assertNotIn("HAM_FX_WATER_SSR", env)
                    self.assertIn("output 1920x1080", log.read_text())
                elif i in (49, 50, 51, 52, 53):
                    diff = {"LARP_SHARPENING": "0.4"}
                    if i >= 52:
                        diff.update(HAM_COPY_BATCH="1", HAM_FX_SUN="low", HAM_FX_SOFT="low",
                                    HAM_FX_LONG="off", HAM_FX_MIRROR="low", HAM_FX_PARTICLES="low",
                                    HAM_FX_WATER_SSR="off")
                        if i == 53:
                            diff.update(LARP_FRAME_GENERATION="2x", LARP_FRAME_GENERATOR="fsr")
                        self.assertEqual(env["LARP_FRAME_GENERATION"], "2x" if i == 53 else "off")
                        for k, v in diff.items():
                            self.assertEqual(env[k], v)
                    if i == 51:
                        diff["HAM_COPY_BATCH"] = "1"
                        self.assertEqual(env["HAM_COPY_BATCH"], "1")
                        self.assertEqual(profile["settings"], profiles[49]["settings"] | {"HAM_COPY_BATCH": "1"})
                    if i == 50:
                        diff["HAM_FX_FOG_QUALITY"] = "medium"
                        self.assertEqual(env["HAM_FX_FOG_QUALITY"], "medium")
                        self.assertNotIn("HAM_FX_FOG_LIGHTING", env)
                        self.assertNotIn("HAM_FX_FOG_UNCLAMPED", env)
                    self.assertEqual(profile["settings"], profiles[47]["settings"] | diff)
                    self.assertEqual(profile["folder"], profiles[47]["folder"])
                    self.assertEqual(env["LARP_TRAFFIC_DENSITY"], "0.25")
                    self.assertEqual(env["LARP_FRAME_RATE"], "25")
                    self.assertEqual(env["HAM_GRASS_TRIM"], "1")
                    self.assertIn("nitidez 0.4", log.read_text())
                elif i >= 45:
                    changes = dict(LARP_FRAME_RATE="25", HAM_GRASS_TRIM="0")
                    if i == 48:
                        changes.update(LARP_TRAFFIC_DENSITY="0.25", LARP_UPSCALER_SCALE="0.54")
                        self.assertEqual(profile["settings"], profiles[47]["settings"] |
                                         {"LARP_UPSCALER_SCALE": "0.54"})
                    if i == 47:
                        changes["LARP_TRAFFIC_DENSITY"] = "0.25"
                        self.assertEqual(profile["settings"], profiles[45]["settings"] |
                                         {"LARP_TRAFFIC_DENSITY": "0.25"})
                    if i in (45, 47, 48):
                        changes.update(HAM_GRASS_TRIM="1", HAM_FX_GRASS_SHADOWS="low",
                                       HAM_TREE_TESSELLATION="0", HAM_FX_PARTICLE_SHADOWS="off",
                                       LARP_SHARPENING="0.2")
                    self.assertEqual(profile["settings"], profiles[42]["settings"] | changes)
                    self.assertEqual(profile["shader"], "ham25/combined")
                    for k, v in changes.items():
                        self.assertEqual(env[k], v)
                elif i >= 42:
                    changes = {"LARP_OPT_VIEW_MIRROR": "1", "LARP_HITCH_MS": "200",
                               "LARP_OPT_RELEASE_HELD": "1" if i == 43 else "0"}
                    if i == 44:
                        changes["LARP_CARD_TIMES"] = "1"
                    self.assertEqual(profile["settings"], profiles[0]["settings"] | changes)
                    self.assertEqual(profile["folder"], profiles[0]["folder"])
                    for key, value in changes.items():
                        self.assertEqual(env[key], value)
                    self.assertIn("mirror 1 - release_held " + env["LARP_OPT_RELEASE_HELD"]
                                  + " - hitch_ms 200", log.read_text())
                elif i >= 39:
                    changes = {"LARP_SHARPENING": "0.2"}
                    if i in (39, 40):
                        changes.update(HAM_TREE_TESSELLATION="0", HAM_FX_FOG_QUALITY="low",
                                       HAM_FX_GRASS_SHADOWS="low", HAM_FX_PARTICLE_SHADOWS="off",
                                       HAM_FX_FOG_LIGHTING="low", HAM_FX_FOG_UNCLAMPED="off")
                    if i == 40:
                        changes["LARP_UPSCALER_SCALE"] = "0.54"
                    self.assertEqual(profile["settings"], profiles[0]["settings"] | changes)
                    self.assertEqual(profile["folder"], profiles[0]["folder"])
                    for key, value in changes.items():
                        self.assertEqual(env[key], value)
                    self.assertEqual(env["LARP_LATE_MOST"], "64")
                    self.assertEqual(env["LARP_GPU_DETILE"], "0")
                    self.assertEqual(env["LARP_ASYNC_COMPUTE"], "0")
                elif i >= 36:
                    key, value = ("LARP_GPU_DETILE", "1") if i == 36 else ("LARP_ASYNC_COMPUTE", "0")
                    self.assertEqual(profile["settings"], profiles[30]["settings"] | {key: value})
                    self.assertEqual(profile["folder"], profiles[30]["folder"])
                elif i >= 30:
                    limit = ("64", "32", "96", "128", "256", "64")[i-30]
                    base = profiles[17 if i < 35 else 27]
                    self.assertEqual(profile["settings"], base["settings"] | {
                        "LARP_LATE_MOST": limit, "HAM_DISPATCH_MARKERS": "1",
                        "LARP_GPU_DETILE": "1" if i == 35 else "0"})
                    self.assertEqual(profile["folder"], base["folder"])
                    self.assertEqual(env["LARP_LATE_MOST"], limit)
                    self.assertEqual(env["HAM_DISPATCH_MARKERS"], "1")
                    self.assertIn("late_most " + limit + " -", log.read_text())
                elif i >= 26:
                    self.assertEqual(profile["settings"], profiles[22]["settings"] | {
                        "HAM_STRICT_LISTS": "1", "LARP_D3D12_DRED": "1" if i == 26 else "hw",
                        "LARP_LITE_PLACEMENT_PERCENT": "75", "LARP_ARENA_KEEP": "32",
                        "LARP_INFLATE_CACHE_MB": "64", "LARP_UPSCALER_SCALE": scale})
                    self.assertEqual(profile["shader"], "ham11/combined" if i == 29 else "ham20/interior")
                elif i >= 22:
                    common = profiles[20]["settings"] | {
                        "HAM_SDR_CURVE": "2", "HAM_STRICT_LISTS": "0", "LARP_ASYNC_COMPUTE": "0",
                        "LARP_SUBMIT_AHEAD": "0", "HAM_TREE_TESSELLATION": "0", "LARP_HITCH_MS": "200"}
                    diff = {23: {"LARP_UPSCALER_SCALE": "0.58"},
                            24: {"LARP_D3D12_DRED": "1", "LARP_CARD_TIMES": "1"},
                            25: {"HAM_SDR_CURVE": "1"}}.get(i, {})
                    self.assertEqual(profile["settings"], common | diff)
                    self.assertIn("async_compute 0 - submit_ahead " + env["LARP_SUBMIT_AHEAD"], log.read_text())
                elif i >= 18:
                    self.assertEqual(profile["settings"], profiles[17 if i % 2 == 0 else 16]["settings"] |
                                     {"HAM_STRICT_LISTS": "1"})
                    self.assertIn("strict 1", log.read_text())
                else:
                    self.assertNotIn("HAM_STRICT_LISTS", env)
                if i == 15:
                    self.assertEqual(profile["settings"], profiles[14]["settings"] | {
                        "LARP_ARENA_KEEP": "64", "LARP_INFLATE_CACHE_MB": "96",
                        "LARP_SEND_AS_PREPARED": "0", "LARP_COALESCE_SENDS": "0"})
                if 11 <= i < 26 or i == 29:
                    self.assertEqual(profile["folder"], profiles[38]["folder"])
                    self.assertIn("engine " + engine, log.read_text())
                if i in (11, 12):
                    self.assertEqual(env["LARP_FRAME_RATE"], "20")
                    self.assertEqual(env["LARP_MIP_BIAS"], "0")
                    self.assertEqual(env["LARP_TRAFFIC_DENSITY"], "0.65" if i == 11 else "0.40")
                    self.assertEqual(env["LARP_CROWD_DENSITY"], "0.50" if i == 11 else "0.25")
                if i == 13:
                    self.assertEqual(profile["settings"], profiles[38]["settings"])
                if i == 14:
                    self.assertEqual(profile["settings"], profiles[11]["settings"] | {"LARP_D3D12_DRED": "hw"})
                if i in (6, 7):
                    self.assertEqual(profile["folder"], profiles[38]["folder"])
                    self.assertEqual(profile["settings"], profiles[38]["settings"] | {
                        "LARP_UPSCALER_SCALE": scale, "LARP_SHARPENING": "0.1"})
                    self.assertIn("nitidez 0.1", log.read_text())
                if i in (8, 9):
                    self.assertEqual(profile["folder"], profiles[38]["folder"])
                    change = {"LARP_THIN_TRACE_MS": "100"} if i == 8 else {"LARP_MIP_BIAS": "0"}
                    self.assertEqual(profile["settings"], profiles[38]["settings"] | change)
                    self.assertIn("trace_ms 100" if i == 8 else "mip 0 -", log.read_text())
                self.assertEqual(env["LARP_SHADER_REPLACE"], str(profile["folder"]))
                self.assertNotIn("LARP_PIPELINE_WORKERS", env)
                if i == 10:
                    self.assertEqual(profile["id"], "dred")
                    self.assertEqual(profile["folder"], profiles[38]["folder"])
                    self.assertEqual(profile["settings"], profiles[38]["settings"] | {"LARP_D3D12_DRED": "hw"})
                    self.assertEqual(env["LARP_D3D12_DRED"], "hw")
            self.assertEqual(spawn.call_count, 61)

    def test_26_session_comparison_uses_previous_profile_and_expected_size(self):
        def report(name, size, frames, sharp="0.2", fog="", build="2.5"):
            log = self.root / (name + ".log")
            log.write_text(f"VODKA-BUILD-ID:HAM-Lite-{build};\n"
                           f"fixed by the environment: upscaler_sharpening={sharp} (LARP_SHARPENING), "
                           "traffic_density=0.25 (LARP_TRAFFIC_DENSITY)\n"
                           "FSR: max_render=" + size + "\n"
                           "shader replaced ham25/combined/ham-no-dxr/34fb51b8a0312e82.compute.dxil\n"
                           "HAM SDR scene correction recorded correction=Curve\n" + fog +
                           (f"times between presents over {frames} frames: shortest 10, 95th percentile 91, "
                            "total interval 5000000 us\n"
                            "larp_gpu::host: 12.0 fps, 83.3 ms/frame, 4500 draws/frame\n") * 3,
                           encoding="utf8")
            ham_cpu.session_report(log)
            return ham_panel.session_status(log, 0)

        report("ham-25-balance25-20261217-010000-000000", "640x368", 60)
        city = report("ham-26-city26-20261217-020000-000000", "640x368", 65)
        detail = report("ham-26-detail26-20261217-030000-000000", "688x384", 60)
        self.assertIn("+1,00 FPS vs. 46", city)
        self.assertIn("-1,00 FPS vs. 48", detail)
        crisp = report("ham-27-crisp27-20261217-040000-000000", "640x368", 65, "0.4")
        self.assertIn("+0,00 FPS vs. 48", crisp)
        name = "ham-28-mist28-20261217-041000-000000"
        fog = "settings the title's first settings apply: ours put in: volumetrics_quality medium (the title's 4)\n"
        result = report(name, "640x368", 70, "0.4", fog)
        self.assertIn("+1,00 FPS vs. 50", result)
        stats = json.loads((self.root / (name + ".summary.json")).read_bytes())
        self.assertEqual(stats["comparison_48"]["delta_fps"], 1)
        self.assertEqual(stats["comparison_50"]["reference_session"], "20261217-040000-000000")
        name = "ham-30-engine30-20261217-041500-000000"
        result = report(name, "640x368", 70, "0.4",
                        "HAM30 uploads drains=33 lists=20 enabled=true\n", build="3.0")
        self.assertIn("+1,00 FPS vs. 50", result)
        stats = json.loads((self.root / (name + ".summary.json")).read_bytes())
        self.assertEqual(stats["comparison_48"]["delta_fps"], 1)
        self.assertEqual(stats["upload_batches"]["saved_lists"], 13)
        control = report("ham-31-direct31-20261217-041700-000000", "640x368", 75, "0.4", build="3.1")
        self.assertIn("+1,00 FPS vs. 52", control)
        trial = report("ham-31-fluid31-20261217-041800-000000", "640x368", 75, "0.4", build="3.1")
        self.assertIn("sem confirma", trial)
        no_fog = report("ham-28-mist28-20261217-042000-000000", "640x368", 70, "0.4")
        self.assertNotIn("vs.", no_fog)
        unapplied = report("ham-27-crisp27-20261217-050000-000000", "640x368", 70)
        self.assertNotIn("vs. 48", unapplied)

    def test_paced_rate_is_not_added_to_base(self):
        log = self.root / "ham-31-fluid31-example.log"
        stats = dict(device_removed_logged=False, present_fps=12.8, paired_present_reports=5,
                     fsr_pacing=dict(generated=132, fsr_present_rate=26.4, reports=2,
                                     base_rate=14.0, failed=1))
        log.with_suffix(".summary.json").write_text(json.dumps(stats))
        status = ham_panel.session_status(log, 0)
        self.assertIn("Base 14,0 FPS", status)
        self.assertIn("FSR 26,4", status)
        self.assertIn("2/5 intervalos", status)
        self.assertIn("geral 12,8 FPS", status)
        self.assertIn("Falhas FSR: 1", status)
        del stats["fsr_pacing"]["base_rate"]
        log.with_suffix(".summary.json").write_text(json.dumps(stats))
        self.assertIn("sem confirma", ham_panel.session_status(log, 0))

    def test_fsr_panel_excludes_first_unmatched_window(self):
        log = self.root / "ham-31-fluid31-synthetic.log"
        lines = []
        for sec, frames, title, generated, presented in [(5, 50, 50, 40, 90), (10, 70, 120, 108, 223)]:
            stamp = f"2026-12-17T15:00:{sec:02d}Z"
            lines.extend([
                f"{stamp} HAM30 uploads drains=30 lists=20 enabled=true",
                f"{stamp} HAM31 FSR title={title} generated={generated} presented={presented} failed=0",
                f"times between presents over {frames} frames: shortest 10, 95th percentile 90, total interval 5000000 us",
                f"{stamp} larp_gpu::host: 14.0 fps, 71.4 ms/frame, 4000 draws/frame",
            ])
        log.write_text("\n".join(lines), encoding="utf8")
        ham_cpu.session_report(log)
        status = ham_panel.session_status(log, 0)
        self.assertIn("Base 14,0 FPS", status)
        self.assertIn("FSR 26,6", status)
        self.assertIn("1/2 intervalos", status)
        self.assertIn("geral 12,0 FPS", status)
        self.assertNotIn("Falhas FSR", status)

    def test_compare_generation_in_either_order_uses_original_frames(self):
        def report(seq, fluid, sun="low", generated=True):
            profile = "fluid31" if fluid else "direct31"
            log = self.root / f"ham-31-{profile}-20261217-15000{seq}-000000.log"
            count = 65 if fluid else 75
            mode = "2x" if fluid else "off"
            lines = ["VODKA-BUILD-ID:HAM-Lite-3.1;",
                     f"fixed by the environment: frame_generation={mode} (LARP_FRAME_GENERATION), "
                     "upscaler_sharpening=0.4 (LARP_SHARPENING), traffic_density=0.25 (LARP_TRAFFIC_DENSITY)",
                     "FSR: max_render=640x368",
                     "shader replaced ham25/combined/ham-no-dxr/34fb51b8a0312e82.compute.dxil",
                     "HAM SDR scene correction recorded correction=Curve",
                     f"first settings apply: directional_shadow_quality {sun} (the title's medium), "
                     "shadow_soft_shadows low (the title's medium), mirror_quality low (the title's medium), "
                     "particle_quality low (the title's medium), shadow_long_shadows off (the title's on), "
                     "water_reflection_ssr off (the title's on), draw_scale 20%"]
            for i in range(1, 5):
                if fluid and generated:
                    lines.append(f"2026-12-17T15:00:{5*i:02d}Z HAM31 FSR title={count*i} "
                                 f"generated={60*i} presented={125*i} failed=0")
                lines.extend([f"times between presents over {count} frames: shortest 10, 95th percentile 90, "
                              "total interval 5000000 us",
                              "larp_gpu::host: 14.0 fps, 71.4 ms/frame, 4000 draws/frame"])
            log.write_text("\n".join(lines), encoding="utf8")
            ham_cpu.session_report(log)
            return json.loads(log.with_suffix(".summary.json").read_bytes())

        self.assertIsNone(report(1, True)["comparison_53"])
        self.assertEqual(report(2, False)["comparison_54"]["delta_fps"], 2)
        self.assertEqual(report(3, True)["comparison_53"]["delta_fps"], -2)
        self.assertIsNone(report(4, True, sun="medium")["comparison_53"])
        self.assertIsNone(report(5, True, generated=False)["comparison_53"])

    def test_720p_all_profiles_fit_with_taskbar_and_scaling(self):
        tk = ham_launcher.tk
        with patch.object(ham_launcher, "ROOT", self.root), patch.object(subprocess, "Popen") as spawn, \
                patch.object(tk.Frame, "winfo_screenheight", return_value=720), \
                patch.object(tk.Frame, "winfo_screenwidth", return_value=1280):
            window = tk.Tk()
            window.withdraw()
            self.addCleanup(window.destroy)
            original = window.tk.call("tk", "scaling")
            self.addCleanup(window.tk.call, "tk", "scaling", original)
            app = ham_launcher.Launcher(window, check=True)
            for dpi in (96, 120, 144):
                with self.subTest(dpi=dpi):
                    window.tk.call("tk", "scaling", dpi / 72)
                    app.page.buttons[53].invoke()
                    app.reload()
                    window.update_idletasks()
                    self.assertEqual(app.page.selected(), "fluid31")
                    self.assertLessEqual(window.winfo_reqwidth(), 1260)
                    self.assertLessEqual(window.winfo_reqheight(), 630)
                    self.assertEqual(len(app.page.buttons), 61)
                    app.page.buttons[54].invoke()
                    self.assertIn("1920x1080", app.page.subtitle["text"])
                    app.page.buttons[52].invoke()
                    self.assertIn("1280x720", app.page.subtitle["text"])
                    self.assertEqual(app.page.selected(), "direct31")
            spawn.assert_not_called()

    def test_clean_install_keeps_public_numbers(self):
        engine = self.root / "target/ham25"
        engine.mkdir(parents=True)
        (engine / "vodka.exe").touch()
        with patch.object(ham_launcher, "ROOT", self.root), patch.object(subprocess, "Popen") as spawn:
            window = ham_launcher.tk.Tk()
            window.withdraw()
            self.addCleanup(window.destroy)
            app = ham_launcher.Launcher(window, check=True)
            self.assertEqual(app.page.selected(), "balance25")
            self.assertEqual([b["text"].split()[0] for b in app.page.buttons], ["46", "47", "48", "49", "50", "51"])
            app.page.buttons[1].invoke()
            app.reload()
            self.assertEqual(app.page.selected(), "control25")
            spawn.assert_not_called()

    def test_executable_check(self):
        exe = ham_launcher.ROOT / "HAM-VODKA-Lite.exe"
        subprocess.run([exe, "--check"], cwd=self.root, check=True, timeout=20)
