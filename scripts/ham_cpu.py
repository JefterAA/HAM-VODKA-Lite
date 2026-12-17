"""Windows CPU and RAM sampling for HAM 0.9. Keep the child's log separate."""

import argparse
import csv
import json
import runpy
import ctypes as c
from datetime import datetime, timezone, timedelta
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
HANDLE = c.c_void_p
DWORD = c.c_uint32
U64 = c.c_uint64


class ProcessorTimes(c.Structure):
    _fields_ = [("idle", U64), ("kernel", U64), ("user", U64),
                ("dpc", U64), ("interrupt", U64), ("interrupt_count", DWORD)]


def busy_pct(before, after):
    if before is None or after is None:
        return None
    idle = after.idle - before.idle
    # Kernel time includes idle time on Windows.
    total = (after.kernel - before.kernel) + (after.user - before.user)
    if total <= 0 or not 0 <= idle <= total:
        return None
    return round(100 * (total - idle) / total, 1)


class Memory(c.Structure):
    _fields_ = [("length", DWORD), ("load", DWORD), ("total", U64),
                ("available", U64), ("other", U64 * 5)]


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes = args
    fn.restype = result
    return fn


class Counters:
    def __init__(self, pid):
        self.count = os.cpu_count() or 1
        ntdll = c.WinDLL("ntdll.dll", winmode=0x800)
        kernel = c.WinDLL("kernel32.dll", winmode=0x800)
        self.query = bind(ntdll, "NtQuerySystemInformation", c.c_int32, DWORD,
                          HANDLE, DWORD, c.POINTER(DWORD))
        self.close_handle = bind(kernel, "CloseHandle", c.c_int, HANDLE)
        self.times = bind(kernel, "GetProcessTimes", c.c_int, HANDLE, *([c.POINTER(U64)] * 4))
        self.memory = bind(kernel, "GlobalMemoryStatusEx", c.c_int, c.POINTER(Memory))
        self.process = bind(kernel, "OpenProcess", HANDLE, DWORD, c.c_int, DWORD)(0x1000, 0, pid)
        self.cores = self.core_times()
        self.last = self.process_seconds()

    def core_times(self):
        data = (ProcessorTimes * self.count)()
        length = DWORD()
        # SystemProcessorPerformanceInformation. Ignore incompatible layouts.
        if self.query(8, data, c.sizeof(data), length) or length.value != c.sizeof(data):
            return [None] * self.count
        return data

    def process_seconds(self):
        start, end, kernel, user = (U64() for _ in range(4))
        if self.process and self.times(self.process, start, end, kernel, user):
            return time.monotonic(), (kernel.value + user.value) / 10_000_000
        return None

    def sample(self):
        now = self.process_seconds()
        usage = None
        if now and self.last and now[0] > self.last[0]:
            usage = round(100 * (now[1] - self.last[1]) / (now[0] - self.last[0]) / self.count, 2)
        self.last = now
        mem = Memory(c.sizeof(Memory))
        free = mem.available >> 20 if self.memory(mem) else None
        cores = self.core_times()
        loads = [busy_pct(old, new) for old, new in zip(self.cores, cores)]
        self.cores = cores
        return [datetime.now(timezone.utc).isoformat(), usage, free, *loads]

    def close(self):
        if self.process:
            self.close_handle(self.process)


def monitor(child, path, period=2):
    counters = Counters(child.pid)
    try:
        with path.open("x", encoding="ascii", newline="") as f:
            rows = csv.writer(f)
            rows.writerow(["utc", "process_pct", "available_mib",
                           *(f"logical_{i}_pct" for i in range(len(counters.cores)))])
            while True:
                try:
                    return child.wait(timeout=period)
                except subprocess.TimeoutExpired:
                    rows.writerow(counters.sample())
                    f.flush()
    finally:
        counters.close()


def report(path):
    with path.open(encoding="ascii", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print("Sem amostras de CPU.")
        return {}
    result = {}
    for key in rows[0]:
        if key == "utc":
            continue
        values = [float(row[key]) for row in rows if row.get(key)]
        if values:
            result[key] = min(values) if key == "available_mib" else statistics.median(values)
    print("Amostras:", len(rows), "Medianas (%) e RAM livre minima (MiB):", result)
    return result


def self_test():
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as tmp:
        path = Path(tmp) / "sample.csv"
        with subprocess.Popen([sys.executable, "-I", "-c", "import time; end = time.monotonic()+2.6\nwhile time.monotonic()<end: pass"]) as child:
            if monitor(child, path, 1):
                return 1
        data = report(path)
        return int(len(data) != (os.cpu_count() or 1) + 2 or not data.get("available_mib"))


def interval_ram(path, windows):
    # Compare the UTC sampler only with eligible presentation intervals.
    if not windows or not path.is_file():
        return {}
    available = []
    periods = iter(sorted(windows))
    period = next(periods)
    with path.open(encoding="ascii", newline="") as source:
        for row in csv.DictReader(source):
            try:
                stamp = datetime.fromisoformat(row["utc"])
                free = int(row["available_mib"])
            except (KeyError, TypeError, ValueError):
                continue
            if stamp.tzinfo is None or free < 0:
                continue
            while period and period[1] < stamp:
                period = next(periods, None)
            if not period:
                break
            if period[0] <= stamp:
                available.append(free)
    if not available:
        return {}
    return {"ram_samples": len(available), "min_available_mib": min(available),
            "median_available_mib": statistics.median(available),
            "samples_below_2gib": sum(free < 2048 for free in available)}


def paired_generation_runs(direct, fluid):
    """Check the 53/54 controls before comparing original game frames."""
    if direct["frame_generation_at_start"] != "off" or fluid["frame_generation_at_start"] != "2x":
        return False
    pacing = fluid["fsr_pacing"]
    if direct["fsr_pacing"] or direct["fsr_contexts_mib"] or not pacing:
        return False
    if pacing["reports"] < 3 or not pacing["generated"] or not pacing["fsr_presents"] or pacing["failed"]:
        return False
    required = {"directional_shadow_quality": "low", "shadow_soft_shadows": "low",
                "mirror_quality": "low", "particle_quality": "low",
                "shadow_long_shadows": "off", "water_reflection_ssr": "off"}
    def applied(run):
        return {k: v["applied"] for k, v in run["effects_at_start"].items()}

    for run in (direct, fluid):
        if run["initial_draw_scale_pct"] != 20 or run["engine_build"] != "HAM-Lite-3.1":
            return False
    effects = applied(direct)
    return required.items() <= effects.items() and effects == applied(fluid)


def session_report(log):
    # Executed after the child exits. Isolated Python (-I) excludes scripts
    # from sys.path, so load only the local metrics module beside this file.
    metrics = runpy.run_path(str(ROOT / "scripts/ham_metrics.py"))
    summarize = metrics["summarize"]
    windows = []

    def record(stamp, us):
        try:
            end = datetime.fromisoformat(stamp)
            if end.tzinfo:
                windows.append((end - timedelta(microseconds=us), end))
        except (ValueError, OverflowError):
            pass

    with log.open(encoding="utf-8-sig", errors="replace") as source:
        stats = summarize(source, min_draws=2000, on_interval=record)
    fields = ("intervals", "median_fps", "median_ms", "paired_present_reports",
              "present_fps", "reports_at_least_20fps", "reports_at_least_25fps", "present_seconds",
              "median_of_present_p95_ms", "logged_hitches_ge_200ms", "sdr_correction_mode", "direct_sdr_recorded",
              "device_removed_logged", "removal_code", "partial_command", "max_pressure_seen", "fsr_max_render",
              "indirect_profile_loaded", "engine_build", "upload_batches", "fsr_pacing", "relay", "removal_queue",
              "effects_at_start", "median_draws", "fps_by_draw_count", "traffic_hook_warning",
              "timed_reports", "median_prepare_ms", "median_host_gpu_ms", "peak_sampled_card_mib",
              "card_in_windows", "fsr_contexts_mib", "frame_generation_at_start",
              "fsr_max_upscale", "output_size",
              "after_first_15s", "sharpening_at_start", "traffic_at_start", "reports_25fps_p95_40ms")
    data = {key: stats[key] for key in fields}
    if "-timing33-" in log.name:
        for key in ("gpu_reports", "gpu_top_ms_when_reported", "graphics_queue_median_ms"):
            data[key] = stats[key]
    # Treat a requested display mode and the observed swap chain separately.
    for marker, internal, curve in (("-field34-", "960x544", "Shore"),
                                    ("-cache34-", "960x544", "Shore"),
                                    ("-direct33-", "960x544", "Shore"),
                                    ("-timing33-", "960x544", "Shore"),
                                    ("-shore32-", "960x544", "Shore"),
                                    ("-light32-", "800x448", "Shore"),
                                    ("-control32-", "960x544", "Curve")):
        if marker in log.name:
            expected = dict(engine_build="HAM-Lite-3.4" if marker.endswith("34-") else "HAM-Lite-3.3" if marker.endswith("33-") else "HAM-Lite-3.2", output_size="1920x1080",
                            fsr_max_render=internal, fsr_max_upscale="1920x1080",
                            sdr_correction_mode=curve, frame_generation_at_start="off",
                            indirect_profile_loaded="combined")
            if marker.endswith("33-"):
                expected["direct_sdr_recorded"] = True
            data["unconfirmed_settings"] = [k for k, v in expected.items() if data[k] != v]
            if marker.endswith("34-"):
                data["detail34"] = stats["detail34"]
                if marker == "-field34-":
                    for field in ("grass_lod", "small_cull_threshold"):
                        if field not in stats["detail34"]:
                            data["unconfirmed_settings"].append(field)
                    data["unchanged_detail34"] = [k for k, v in stats["detail34"].items()
                                                  if v["before"] == v["after"]]
                elif stats["detail34"]:
                    data["unconfirmed_settings"].append("detail34")
            if data["effects_at_start"].get("water_reflection_ssr", {}).get("applied") != "on":
                data["unconfirmed_settings"].append("water_reflection_ssr")
            break
    worst = stats["worst_logged_hitch"]
    data["worst_pause_ms"] = None if not worst else {
        name: worst[name] for name in ("dt_ms", "gpu_wait_ms", "thin_wait_ms", "pso_wait_ms")}
    data["min_draws"] = 2000
    try:
        data.update(interval_ram(log.with_suffix(".cpu.csv"), windows))
    except (OSError, UnicodeError, csv.Error):
        pass
    data["last_card_mib"] = next(reversed(stats["memory_samples_mib"]), None)
    # The 51 trial needs both controls. Only 50 isolates the fog setting.
    comparisons = {
        "-field34-": [("shore32", 55)],
        "-cache34-": [("shore32", 55)],
        "-direct33-": [("shore32", 55)],
        "-city26-": [("balance25", 46)],
        "-detail26-": [("city26", 48)],
        "-crisp27-": [("city26", 48)],
        "-direct31-": [("engine30", 52), ("fluid31", 54)],
        "-fluid31-": [("engine30", 52), ("direct31", 53)],
        "-engine30-": [("city26", 48), ("crisp27", 50)],
        "-mist28-": [("city26", 48), ("crisp27", 50)],
    }
    marker = next((key for key in comparisons if key in log.name), None)
    for base, number in comparisons.get(marker, []):
        field = f"comparison_{number}"
        stamp = log.name.split(marker, 1)[1]
        candidates = [(p.name.split(f"-{base}-", 1)[1], p)
                      for p in log.parent.glob(f"ham-*-{base}-*.log")]
        previous = max((item for item in candidates if item[0] < stamp), default=None)
        data[field] = None
        if number == 55 and data.get("unconfirmed_settings"):
            continue
        if not previous:
            continue
        try:
            with previous[1].open(encoding="utf-8-sig", errors="replace") as source:
                reference = summarize(source, min_draws=2000)
            if marker in ("-direct31-", "-fluid31-"):
                if any(r["sharpening_at_start"] != 0.4 or r["traffic_at_start"] != 0.25
                       for r in [reference, stats]):
                    continue
                if number in (53, 54):
                    direct, fluid = (reference, stats) if number == 53 else (stats, reference)
                    if not paired_generation_runs(direct, fluid):
                        continue
                elif (reference["engine_build"], stats["engine_build"]) != ("HAM-Lite-3.0", "HAM-Lite-3.1"):
                    continue
            if marker in ("-crisp27-", "-mist28-", "-engine30-") and (
                reference["sharpening_at_start"] != (0.4 if number == 50 else 0.2)
                or stats["sharpening_at_start"] != 0.4
                or reference["traffic_at_start"] != 0.25 or stats["traffic_at_start"] != 0.25
            ):
                continue
            if marker == "-mist28-":
                fog = stats["effects_at_start"].get("volumetrics_quality", {})
                if fog.get("applied") != "medium" or fog.get("original") == "medium":
                    continue
                if "volumetrics_quality" in reference["effects_at_start"]:
                    continue
            comparison = metrics["compare_load"](reference, stats, detail=marker == "-detail26-",
                                                  engine_trial=marker == "-engine30-" or number in (52, 55))
            if comparison:
                comparison["reference_session"] = previous[0].removesuffix(".log")
                data[field] = comparison
        except (OSError, ValueError):
            continue
    with log.with_suffix(".summary.json").open("x", encoding="utf-8") as out:
        json.dump(data, out, indent=2)


def run():
    env = os.environ
    game = Path(env["GAME"]).resolve(strict=True)
    if game.suffix.lower() != ".exe" or not game.is_file():
        return 1
    log = ROOT / env["LOG"]
    engine = env.get("HAM_ENGINE", "ham8")
    if engine not in ("ham8", "ham15", "ham17", "ham18", "ham19", "ham21", "ham22", "ham25", "ham30", "ham31", "ham32", "ham33", "ham34"):
        return 1
    cmd = [ROOT / "target" / engine / "vodka.exe", "run", "--execute", "--console", "series-s",
           "--card-budget", env["HAM_CARD_MB"], "--stream-budget", "2048", game]
    with log.open("ab", buffering=0) as output:
        with subprocess.Popen(cmd, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT) as child:
            try:
                result = monitor(child, log.with_suffix(".cpu.csv"))
            except (OSError, AttributeError, c.ArgumentError) as error:
                print("Telemetria indisponivel:", error)
                result = child.wait()
    if env.get("HAM_SESSION_REPORT") == "1":
        try:
            session_report(log)
        except Exception as error:
            # A report failure must never mask the native exit code.
            print("Resumo indisponivel:", error, file=sys.stderr)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--self-test", action="store_true")
    group.add_argument("--report", type=Path)
    group.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if args.report:
        report(args.report)
    else:
        sys.exit(self_test() if args.self_test else run())
