"""One-command end-to-end offline reproduction & verification script for v3 final report."""
from pathlib import Path
import datetime, hashlib, importlib.metadata as im, json, os, platform, shutil, subprocess, sys, time
import pandas as pd

ROOT = Path(__file__).resolve().parent
REPO = ROOT / "p0_repro_baseline" / "wholesale-cluster-stability-aebec66a44efec24a99d495886b3285d87bbc54a"
SCRIPTS = ROOT / "scripts"


def run_step(label, cmd, cwd=ROOT, log_path=None, must_contain=None):
    print(f"\n=== [{label}] ===", flush=True)
    t0 = time.perf_counter()
    env = dict(os.environ, MPLBACKEND="Agg", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.perf_counter() - t0
    out = proc.stdout + ("\n" + proc.stderr if proc.stderr else "")
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(out, encoding="utf-8")
    if proc.stdout.strip():
        print(proc.stdout.strip(), flush=True)
    if proc.returncode != 0:
        if proc.stderr:
            print(proc.stderr, file=sys.stderr, flush=True)
        raise SystemExit(f"Step {label} failed with exit code {proc.returncode}")
    if must_contain:
        for tok in must_contain:
            assert tok in out, f"Step {label} missing expected marker: {tok}"
    print(f"[{label}] OK in {dt:.2f}s", flush=True)
    return out, dt


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def sync_v3_figure_data():
    """Populate v3_figures/data/ exclusively from freshly verified baseline + Wave 2 outputs and assert 12/12 SHA-256."""
    data_dir = ROOT / "v3_figures" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    orig_df = pd.read_csv(ROOT / "v3_figures" / "origin_sha256.csv")
    for _, row in orig_df.iterrows():
        src_rel = str(row["source"]).replace("v2_outputs/", "")
        src = ROOT / Path(src_rel)
        assert src.exists(), f"Missing expected source for v3_figures/data: {src}"
        dst = data_dir / row["file"]
        shutil.copy2(src, dst)
        got = sha256_file(dst)
        assert got == str(row["sha256"]).lower(), f"Input SHA-256 mismatch for {row['file']}: {got} != {row['sha256']}"
    print(f"Synced and verified {len(orig_df)}/{len(orig_df)} v3_figures/data inputs (SHA-256 exact match).", flush=True)


def verify_key_outputs():
    ref_hashes = {}
    for line in (ROOT / "wave2_sha256.txt").read_text(encoding="utf-8").splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2:
            ref_hashes[parts[1].replace("\\", "/")] = parts[0].lower()

    deterministic_files = [
        "p0_multiseed/multiseed_cluster_summary.csv",
        "p0_multiseed/multiseed_sensitivity_summary.csv",
        "p0_multiseed/multiseed_rounds.csv",
        "p0_multiseed/multiseed_labels_full.npy",
        "p0_customer_drift/base2026_labels_full.npy",
        "p0_customer_drift/customer_stability_440.csv",
        "p0_customer_drift/customer_spearman_summary.csv",
        "p0_customer_drift/tier_profile_summary.csv",
        "p0_customer_drift/tier_effect_sizes.csv",
        "p0_customer_drift/drift_expansion_source.csv",
        "p1_perturbations/perturb_rounds.csv",
        "p1_perturbations/perturb_summary.csv",
        "p1_perturbations/perturb_compare_with_boot.csv",
    ]
    matched = 0
    for rel in deterministic_files:
        p = ROOT / rel
        assert p.exists(), f"Missing output: {rel}"
        h = sha256_file(p)
        assert h == ref_hashes[rel], f"SHA-256 mismatch on {rel}: got {h}, expected {ref_hashes[rel]}"
        matched += 1
    print(f"Deterministic Wave 2 CSV/NPY byte-exact SHA-256 check: {matched}/{len(deterministic_files)} PASS", flush=True)

    g_ref = {}
    for line in (ROOT / "v3_geometry_sha256.txt").read_text(encoding="utf-8").splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2:
            g_ref[parts[1].replace("\\", "/")] = parts[0].lower()
    g_matched = 0
    for rel, exp in g_ref.items():
        p = ROOT / rel
        assert p.exists(), f"Missing geometry output: {rel}"
        h = sha256_file(p)
        assert h == exp, f"Geometry SHA-256 mismatch on {rel}: got {h}, expected {exp}"
        g_matched += 1
    print(f"Deterministic v3 geometry CSV byte-exact SHA-256 check: {g_matched}/{len(g_ref)} PASS", flush=True)
    print("V3 ALL REPRO CHECKS PASS", flush=True)


def main():
    if not __debug__:
        raise SystemExit("Please run Python without -O so assertions stay active.")
    py = sys.executable

    # 1. P0-0 Baseline reproduction + write env_manifest.json required by study.py
    log0 = ROOT / "p0_repro_baseline" / "repro_run.log"
    _, dt0 = run_step("P0-0 Baseline", [py, "-X", "utf8", str(REPO / "reproduce.py")], cwd=REPO, log_path=log0, must_contain=["R8 ALL CHECKS PASS"])
    pkgs = {d.metadata["Name"].lower(): d.version for d in im.distributions() if d.metadata and d.metadata.get("Name")}
    pins = {"numpy": "2.3.2", "scipy": "1.16.3", "scikit-learn": "1.7.2", "pandas": "2.3.3", "matplotlib": "3.11.2", "python-docx": "1.2.0"}
    matched = sys.version.startswith("3.12.") and all(pkgs.get(k) == v for k, v in pins.items())
    manifest = {
        "repro_status": "matched_environment_pass" if matched else "adapted_environment_pass",
        "timestamp": datetime.datetime.now().isoformat(),
        "elapsed_seconds": dt0,
        "python": sys.version,
        "executable": py,
        "os": platform.platform(),
        "packages": pkgs,
        "exit_code": 0,
        "log_sha256": sha256_file(log0),
    }
    (ROOT / "p0_repro_baseline" / "env_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2. P0-1 Multi-seed independent audit (10 seeds x B=100)
    run_step("P0-1 Multi-seed", [
        py, "-B", "-X", "utf8", str(SCRIPTS / "run_p0_multiseed.py"),
        "--repo", str(REPO), "--out", str(ROOT / "p0_multiseed"),
        "--seeds", "101", "202", "303", "404", "505", "606", "707", "808", "909", "1010",
        "--rounds", "100", "--starts", "10",
    ], log_path=ROOT / "p0_multiseed" / "run.log")

    # 3. P0-2 Customer-level stability & drift diagnosis
    run_step("P0-2 Customer drift", [
        py, "-B", "-X", "utf8", str(SCRIPTS / "run_p0_customer_drift.py"),
        "--repo", str(REPO), "--multiseed-dir", str(ROOT / "p0_multiseed"),
        "--out", str(ROOT / "p0_customer_drift"),
    ], log_path=ROOT / "p0_customer_drift" / "run.log")

    # 4. P1-1 Cross-mechanism perturbations
    run_step("P1-1 Perturbations", [
        py, "-B", "-X", "utf8", str(SCRIPTS / "run_p1_perturbations.py"),
        "--repo", str(REPO), "--multiseed-dir", str(ROOT / "p0_multiseed"),
        "--out", str(ROOT / "p1_perturbations"),
        "--base-seed", "2026", "--indep-seeds", "101", "202", "303", "404", "505",
        "--rounds", "100", "--starts", "10", "--sub-sizes", "278", "352", "--jitter-sigmas", "0.05", "0.10",
    ], log_path=ROOT / "p1_perturbations" / "run.log")

    # 5. Wave 2 chart hook & independent validation
    run_step("Plot legacy v2 charts", [
        py, "-B", "-X", "utf8", str(SCRIPTS / "plot_v2_charts.py"),
        "--repo", str(REPO), "--v2-root", str(ROOT), "--out", str(ROOT / "figures"),
    ], log_path=ROOT / "figures" / "run.log")
    run_step("Validate W2", [py, "-B", "-X", "utf8", str(SCRIPTS / "validate_w2.py")], log_path=ROOT / "validation.log", must_contain=["PASS"])

    # 6. Sync fresh outputs -> v3_figures/data & verify 12/12 input SHA-256
    sync_v3_figure_data()

    # 7. v3 Geometry + Visio flowchart and Python plots + Independent Verification
    run_step("v3 Geometry", [py, "-B", "-X", "utf8", "geometry.py"], cwd=ROOT / "v3_figures", log_path=ROOT / "v3_figures" / "geometry.log")
    run_step("v3 Publication Figures", [py, "-B", "-X", "utf8", "draw.py"], cwd=ROOT / "v3_figures", log_path=ROOT / "v3_figures" / "draw.log")
    run_step("v3 Independent Verify", [py, "-B", "-X", "utf8", "verify.py"], cwd=ROOT / "v3_figures", log_path=ROOT / "v3_figures" / "verify.log", must_contain=["V3 FIGURES PASS"])

    # Decompose each seed independently. Verify the baseline and seed-specific counts.
    from low_overlap import decompose
    decompose(ROOT)

    # 8. Byte-exact deterministic SHA-256 assertions
    verify_key_outputs()


if __name__ == "__main__":
    main()
