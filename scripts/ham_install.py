"""Build the isolated HAM 3.4 engine. Never launch the title."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args, cwd=ROOT):
    subprocess.run(args, cwd=cwd, check=True)


def source(work):
    # Build only from the shipped source tree, without touching historical engines.
    src = work / "src"
    src.mkdir()
    for name in ("Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".larp-root", "LICENSE", "README.md"):
        shutil.copyfile(ROOT / name, src / name)
    for name in (".cargo", "apps", "crates", "third-party", "shaders", "scripts"):
        shutil.copytree(ROOT / name, src / name,
                        ignore=shutil.ignore_patterns("target", "node_modules", "__pycache__"))
    if "fn ham_detail34(" not in (src / "crates/larp-hle/src/settings.rs").read_text("utf8"):
        raise ValueError("Use o ZIP da branch codex/ham-lite-3.4.")
    return src


def build(src):
    os.environ["VODKA_BUILD_ID"] = "HAM-Lite-3.4"
    os.environ["CARGO_TARGET_DIR"] = str(src / "target")
    run("cargo", "build", "--locked", "--profile", "ham21", "-p", "larp", "-j", "4", cwd=src)
    target = src / "target"
    shutil.copytree(target / "ham21/shader-replace", target / "ham6/shader-replace")
    for script, args in [("ham_no_dxr", []), ("ham_probes", ["--v08"]), ("ham_temporal", ["--v11"])]:
        run(sys.executable, "-I", "-B", f"scripts/{script}.py", *args, cwd=src)


def stage(src, out, local=None):
    engine = src / "target/ham21"
    out.mkdir()
    shutil.copy2(engine / "vodka.exe", out)
    shutil.copytree(engine / "shader-replace", out / "shader-replace")
    shaders = src / "target/ham11/combined/ham-no-dxr"
    expected = {p.name for p in (engine / "shader-replace").iterdir()
                if p.suffix in {".interface", ".dxil"}}
    if len(expected) != 113 or expected != {p.name for p in shaders.iterdir()}:
        raise ValueError("Conjunto Combined incompleto")
    shutil.copytree(shaders, out / "combined/ham-no-dxr")
    if local:
        for folder in ("D3D12", "fsr"):
            shutil.copytree(local / folder, out / folder)
    else:
        os.environ["HAM_STAGE"] = str(out)
        run("powershell.exe", "-NoProfile", "-Command",
            "& ./scripts/get-runtimes.ps1 -Destination $env:HAM_STAGE -Components D3D12,FSR",
            cwd=src)
    manifest = (src / "scripts/get-runtimes.ps1").read_text("utf8")
    for name in ("D3D12/D3D12Core.dll", "fsr/amd_fidelityfx_loader_dx12.dll",
                 "fsr/amd_fidelityfx_upscaler_dx12.dll", "fsr/amd_fidelityfx_framegeneration_dx12.dll"):
        dll = out / name
        digest = hashlib.sha256(dll.read_bytes()).hexdigest().upper()
        if f"'{dll.name}' '{digest}'" not in manifest:
            raise ValueError("DLL divergente: " + dll.name)


def main():
    target = ROOT / "target"
    target.mkdir(exist_ok=True)
    dest = target / "ham34"
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=target) as tmp:
            work = Path(tmp)
            src = source(work)
            build(src)
            out = work / "ready"
            stage(src, out)
            out.rename(dest)
    os.environ["LARP_FSR_PATH"] = str(dest / "fsr")
    run(dest / "vodka.exe", "gpu-diagnostic")
    exe = ROOT / "HAM-VODKA-Lite.exe"
    if not exe.exists():
        csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        run(csc, "/nologo", "/target:winexe", "/out:" + str(exe), ROOT / "scripts/HamLauncher.cs")
    saved = ROOT / ".ham-game.local.txt"
    if not saved.exists() or not Path(saved.read_text("utf-8-sig").strip()).is_file():
        from tkinter import filedialog
        choice = filedialog.askopenfilename(title="Selecione o executável da sua cópia autorizada",
                                          filetypes=[("Executável", "*.exe")])
        if not choice:
            raise SystemExit("Seleção cancelada. Execute PREPARAR-HAM.cmd novamente.")
        with saved.open("w", encoding="utf8") as f:
            f.write(str(Path(choice).resolve()))
    import runpy
    panel = runpy.run_path(str(ROOT / "scripts/ham_panel.py"))
    for profile in panel["config"](ROOT)[1]:
        if profile["engine"] == "ham34":
            panel["validate"](ROOT, profile)


if __name__ == "__main__":
    main()
