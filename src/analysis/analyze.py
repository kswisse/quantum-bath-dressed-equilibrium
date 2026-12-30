"""Build result tables, baseline comparison, and publication figures.

Reads only the raw case JSON files produced by the safety-guarded workers
and the independent-validation JSON.  Writes CSV results, processed data,
and figures.  Does not modify any original project file.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

PACKAGE_ROOT = Path(__file__).resolve().parents[2]

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS = PACKAGE_ROOT / "results"
FIGURES = PACKAGE_ROOT / "figures"
PROCESSED = PACKAGE_ROOT / "data" / "processed"
RAW = PACKAGE_ROOT / "data" / "raw"

OBS_KEYS = [
    "min_full_stiffness_eigenvalue", "min_system_stiffness_eigenvalue",
    "min_schur_complement_eigenvalue", "min_system_symplectic_eigenvalue",
    "max_system_symplectic_eigenvalue", "max_abs_offdiagonal_deltaC",
    "deltaC_12", "deltaC_13", "deltaC_23",
    "deltaC_diag_1", "deltaC_diag_2", "deltaC_diag_3",
    "deltaC_frobenius_norm", "deltaC_trace",
    "Q_system_minus_bare_frobenius", "P_system_minus_bare_frobenius",
]


def load_index():
    idx = json.loads((RAW / "case_index.json").read_text(encoding="utf-8"))
    by_name = {c["name"]: c for c in idx["cases"]}
    aliases = idx.get("aliases", {})

    def load(name):
        if name in aliases:
            name = aliases[name]
        c = by_name[name]
        path = PACKAGE_ROOT / c["output"]
        d = json.loads(path.read_text(encoding="utf-8"))
        d["_case_name"] = name
        d["_wall_seconds"] = c["wall_seconds"]
        return d

    return idx, load


def write_csv(path: Path, rows: list[dict], fieldnames=None):
    if not rows:
        return
    if fieldnames is None:
        fieldnames = list(dict.fromkeys(k for r in rows for k in r.keys()))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def baseline_reproduction(load):
    """Compare clean 32-mode rerun to archived original run."""
    out = {"tolerance_definition": {
        "absolute": 1e-12, "relative": 1e-9,
        "criterion": "max(abs(new-old)) <= abs_tol + rel_tol*abs(old)",
    }}
    orig_path = PACKAGE_ROOT / "data" / "reference" / "archived_baseline_summary.json"
    orig = json.loads(orig_path.read_text(encoding="utf-8"))
    orig_rows = {r["topology"]: r for r in orig["results"]}
    checks = []
    for topo in ("chain", "triangle"):
        d = load(f"conv_{topo}_n32")
        o = d["observables"]
        old = orig_rows[topo]
        pairs = {
            "min_full_stiffness_eigenvalue": old["min_full_stiffness_eigenvalue"],
            "min_system_symplectic_eigenvalue": old["min_system_symplectic_eigenvalue"],
            "max_abs_bath_induced_offdiagonal_deltaC": old["max_abs_bath_induced_offdiagonal_deltaC"],
            "deltaC_12": old["deltaC_12_real"],
            "deltaC_13": old["deltaC_13_real"],
            "deltaC_23": old["deltaC_23_real"],
        }
        for key, old_val in pairs.items():
            new_key = "max_abs_offdiagonal_deltaC" if key == "max_abs_bath_induced_offdiagonal_deltaC" else key
            new_val = o[new_key]
            diff = abs(new_val - old_val)
            tol = 1e-12 + 1e-9 * abs(old_val)
            checks.append({
                "topology": topo, "observable": key,
                "original": old_val, "reproduced": new_val,
                "abs_diff": diff, "tolerance": tol, "passed": bool(diff <= tol),
            })
    out["comparison_table"] = checks
    out["all_passed"] = all(c["passed"] for c in checks)
    out["max_abs_diff"] = max(c["abs_diff"] for c in checks)
    out["original_source"] = str(orig_path.relative_to(PACKAGE_ROOT)).replace("\\", "/")
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "baseline_reproduction.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def convergence_table(load):
    out_rows = []
    rel_rows = []
    for topo in ("chain", "triangle"):
        prev = None
        for n in (16, 32, 64, 96, 128):
            d = load(f"conv_{topo}_n{n}")
            o = d["observables"]
            g = d["diagnostics"]
            row = {
                "topology": topo,
                "bath_modes_per_reservoir": n,
                "total_coordinates": g["dimension_full"],
                "lowest_bath_frequency": g["lowest_bath_frequency"],
                "min_full_stiffness_eigenvalue": o["min_full_stiffness_eigenvalue"],
                "min_system_stiffness_eigenvalue": o["min_system_stiffness_eigenvalue"],
                "min_schur_complement_eigenvalue": o["min_schur_complement_eigenvalue"],
                "schur_residual": o["max_abs_schur_minus_Ksys"],
                "min_system_symplectic_eigenvalue": o["min_system_symplectic_eigenvalue"],
                "max_abs_offdiagonal_deltaC": o["max_abs_offdiagonal_deltaC"],
                "deltaC_12": o["deltaC_12"],
                "deltaC_13": o["deltaC_13"],
                "deltaC_23": o["deltaC_23"],
                "deltaC_diag_1": o["deltaC_diag_1"],
                "deltaC_diag_2": o["deltaC_diag_2"],
                "deltaC_diag_3": o["deltaC_diag_3"],
                "deltaC_frobenius_norm": o["deltaC_frobenius_norm"],
                "counterterm_relative_difference_max": max(g["counterterm_relative_difference"]) if g["counterterm_relative_difference"] else 0.0,
                "max_abs_imag_deltaC": g["max_imag_deltaC"],
                "all_checks_passed": d["all_checks_passed"],
                "elapsed_seconds_compute": d["elapsed_seconds_compute"],
                "wall_seconds": d["_wall_seconds"],
                "peak_working_set_mib": (d["peak_working_set_bytes"] / (1024**2)) if d.get("peak_working_set_bytes") else None,
            }
            out_rows.append(row)
            # Relative differences from previous discretization (predefined tolerance).
            rel = {"topology": topo, "bath_modes_per_reservoir": n, "previous_bath_modes": None}
            if prev is not None:
                rel["previous_bath_modes"] = prev["bath_modes_per_reservoir"]
                for key in ("min_system_symplectic_eigenvalue", "max_abs_offdiagonal_deltaC",
                            "deltaC_12", "deltaC_13", "deltaC_23", "deltaC_frobenius_norm",
                            "deltaC_diag_1", "deltaC_diag_2", "deltaC_diag_3"):
                    ref = prev[key]
                    rel[f"rel_diff_{key}"] = abs(row[key] - ref) / max(abs(row[key]), 1e-300)
            rel_rows.append(rel)
            prev = row
    write_csv(RESULTS / "convergence.csv", out_rows)
    write_csv(PROCESSED / "convergence_relative_differences.csv", rel_rows)
    return out_rows, rel_rows


def topology_table(load):
    rows = []
    protocols = [
        ("A_equal_edge_coupling", "spring", 0.15),
        ("B1_equal_total_edge_spring", "spring", 0.225),
        ("B2_equal_interaction_frobenius_norm", "spring", 0.15 * (18.0 / 10.0) ** 0.5),
    ]
    specs = {
        "A_equal_edge_coupling": {"chain": "conv_chain_n96", "triangle": "conv_triangle_n96"},
        "B1_equal_total_edge_spring": {"chain": "topoB_trace_chain", "triangle": "topoB_trace_triangle"},
        "B2_equal_interaction_frobenius_norm": {"chain": "topoB_fro_chain", "triangle": "topoB_fro_triangle"},
    }
    for label, _, _ in protocols:
        vals = {}
        for topo in ("chain", "triangle"):
            d = load(specs[label][topo])
            o = d["observables"]
            row = {
                "protocol": label, "topology": topo,
                "spring_coupling": d["spring"],
                "n_edges": 2 if topo == "chain" else 3,
                "total_edge_spring": d["spring"] * (2 if topo == "chain" else 3),
                "interaction_frobenius_norm": d["spring"] * (np.sqrt(10.0) if topo == "chain" else np.sqrt(18.0)),
                "bath_modes_per_reservoir": d["bath_modes"],
                "beta": d["beta"], "eta_1": d["eta"][0], "eta_2": d["eta"][1], "eta_3": d["eta"][2],
                "min_system_symplectic_eigenvalue": o["min_system_symplectic_eigenvalue"],
                "deltaC_12": o["deltaC_12"], "deltaC_13": o["deltaC_13"], "deltaC_23": o["deltaC_23"],
                "max_abs_offdiagonal_deltaC": o["max_abs_offdiagonal_deltaC"],
                "deltaC_frobenius_norm": o["deltaC_frobenius_norm"],
                "Q_minus_bare_frobenius": o["Q_system_minus_bare_frobenius"],
                "P_minus_bare_frobenius": o["P_system_minus_bare_frobenius"],
            }
            rows.append(row)
            vals[topo] = row
        # Relative difference triangle vs chain.
        c, t = vals["chain"], vals["triangle"]
        for key in ("min_system_symplectic_eigenvalue", "max_abs_offdiagonal_deltaC",
                    "deltaC_frobenius_norm", "deltaC_12", "deltaC_13", "deltaC_23"):
            rows.append({
                "protocol": label, "topology": "triangle_minus_chain_relative",
                "spring_coupling": "",
                "n_edges": "", "total_edge_spring": "", "interaction_frobenius_norm": "",
                "bath_modes_per_reservoir": 96, "beta": 2.0,
                "eta_1": "", "eta_2": "", "eta_3": "",
                "min_system_symplectic_eigenvalue": "",
                "deltaC_12": "", "deltaC_13": "", "deltaC_23": "",
                "max_abs_offdiagonal_deltaC": "",
                "deltaC_frobenius_norm": "",
                "Q_minus_bare_frobenius": "", "P_minus_bare_frobenius": "",
                "relative_difference_observable": key,
                "relative_difference": (t[key] - c[key]) / c[key],
            })
    # Flatten: keep a clean main table plus separate relative-difference table.
    main = [r for r in rows if r["topology"] != "triangle_minus_chain_relative"]
    rel = [r for r in rows if r["topology"] == "triangle_minus_chain_relative"]
    write_csv(RESULTS / "topology_comparison.csv", main)
    write_csv(PROCESSED / "topology_relative_differences.csv", rel)
    return main, rel


def sensitivity_table(load):
    rows = []

    def add(family, param_name, param_value, topo, name):
        d = load(name)
        o = d["observables"]
        rows.append({
            "family": family, "parameter": param_name, "parameter_value": param_value,
            "topology": topo, "case_name": d["_case_name"],
            "bath_modes_per_reservoir": d["bath_modes"],
            "beta": d["beta"], "spring": d["spring"],
            "eta_1": d["eta"][0], "eta_2": d["eta"][1], "eta_3": d["eta"][2],
            "min_system_symplectic_eigenvalue": o["min_system_symplectic_eigenvalue"],
            "deltaC_12": o["deltaC_12"], "deltaC_13": o["deltaC_13"], "deltaC_23": o["deltaC_23"],
            "deltaC_diag_1": o["deltaC_diag_1"], "deltaC_diag_2": o["deltaC_diag_2"],
            "deltaC_diag_3": o["deltaC_diag_3"],
            "max_abs_offdiagonal_deltaC": o["max_abs_offdiagonal_deltaC"],
            "deltaC_frobenius_norm": o["deltaC_frobenius_norm"],
            "all_checks_passed": d["all_checks_passed"],
        })

    # Temperature.
    for topo in ("chain", "triangle"):
        for beta in (0.5, 1.0, 2.0, 4.0, 8.0):
            add("temperature_beta", "beta", beta, topo, f"temp_{topo}_b{beta:g}")

    # Bath asymmetry.
    asym = {
        "symmetric": [0.13 / 3.0] * 3,
        "moderate": [0.01, 0.04, 0.08],
        "strong": [0.005, 0.035, 0.09],
    }
    for label in ("symmetric", "moderate", "strong"):
        for topo in ("chain", "triangle"):
            add("bath_asymmetry", "eta_set_label", label, topo, f"asym_{label}_{topo}")

    # Coupling strength (n=96) and discretization robustness (n=64).
    for topo in ("chain", "triangle"):
        for s in (0.0, 0.25, 0.5, 1.0, 2.0):
            add("coupling_strength_n96", "eta_scale_s", s, topo, f"coup_{topo}_s{s:g}")
        for s in (0.5, 1.0, 2.0):
            add("coupling_strength_n64_robustness", "eta_scale_s", s, topo,
                f"coup_robust_{topo}_n64_s{s:g}")
    write_csv(RESULTS / "sensitivity_analysis.csv", rows)
    return rows


def independent_summary(indep):
    rows = []
    for topo in ("chain", "triangle"):
        c = indep["continuum_matsubara"][topo]
        rows.append({
            "method": "continuum_matsubara", "topology": topo, "bath_modes": "infinity",
            "deltaC_12": c["deltaC_12"], "deltaC_13": c["deltaC_13"], "deltaC_23": c["deltaC_23"],
            "max_abs_offdiagonal_deltaC": c["max_abs_offdiagonal_deltaC"],
            "min_symplectic_eigenvalue": c["min_symplectic_eigenvalue"],
        })
    for topo in ("chain", "triangle"):
        for n in (32, 64, 128):
            c = indep["gauss_laguerre_finite_bath"][f"{topo}_n{n}"]
            rows.append({
                "method": f"gauss_laguerre_n{n}", "topology": topo, "bath_modes": n,
                "deltaC_12": c["deltaC_12"], "deltaC_13": c["deltaC_13"], "deltaC_23": c["deltaC_23"],
                "max_abs_offdiagonal_deltaC": c["max_abs_offdiagonal_deltaC"],
                "min_symplectic_eigenvalue": c["min_symplectic_eigenvalue"],
            })
    write_csv(RESULTS / "independent_validation_summary.csv", rows)
    return rows


def configure_style():
    plt.rcParams.update({
        "font.size": 10,
        "axes.labelsize": 10,
        "axes.titlesize": 11,
        "legend.fontsize": 8.5,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "figure.dpi": 150,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    })


def make_figures(load, conv_rows, topo_main, sens_rows, indep):
    configure_style()
    colors = {"chain": "#1f4e79", "triangle": "#c0504d"}
    markers = {"chain": "o", "triangle": "s"}

    # Figure 1: convergence of deltaC components and continuum reference.
    lab_map = {"deltaC_12": "1-2", "deltaC_13": "1-3", "deltaC_23": "2-3"}
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), sharey=False)
    for ax, topo in zip(axes, ("chain", "triangle")):
        rows = [r for r in conv_rows if r["topology"] == topo]
        n = [r["bath_modes_per_reservoir"] for r in rows]
        for key, lab, mk in (("deltaC_12", "1-2", "o"), ("deltaC_13", "1-3", "^"), ("deltaC_23", "2-3", "s")):
            ax.plot(n, [r[key] for r in rows], marker=mk, color=colors[topo],
                    linestyle={"deltaC_12": "-", "deltaC_13": "--", "deltaC_23": ":"}[key],
                    label=f"$\\delta C_{{{lab}}}$ finite bath")
        cont = indep["continuum_matsubara"][topo]
        for key, ls in (("deltaC_12", "-"), ("deltaC_13", "--"), ("deltaC_23", ":")):
            ax.axhline(cont[key], color="gray", linestyle=ls, linewidth=0.9,
                       label=f"$\\delta C_{{{lab_map[key]}}}$ continuum")
        ax.set_yscale("log")
        ax.set_xscale("log", base=2)
        ax.set_xticks(n)
        ax.set_xticklabels([str(v) for v in n])
        ax.set_xlabel("Bath modes per reservoir, $n_b$")
        ax.set_ylabel("Bath-induced $\\delta C_{ij}$ (dimensionless)")
        ax.set_title(f"({chr(97 + list(('chain','triangle')).index(topo))}) {topo.capitalize()}")
        ax.legend(loc="best", frameon=True, ncol=1, fontsize=7.5)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig1_convergence_deltaC.png")
    plt.close(fig)

    # Figure 2: convergence of stability indicators and lowest bath node.
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0))
    for topo in ("chain", "triangle"):
        rows = [r for r in conv_rows if r["topology"] == topo]
        n = [r["bath_modes_per_reservoir"] for r in rows]
        axes[0].plot(n, [r["min_system_symplectic_eigenvalue"] for r in rows],
                     marker=markers[topo], color=colors[topo], label=topo)
        axes[1].plot(n, [r["min_full_stiffness_eigenvalue"] for r in rows],
                     marker=markers[topo], color=colors[topo], label=topo)
    axes[0].axhline(0.5, color="black", linestyle="--", linewidth=0.9, label="ground-state bound 0.5")
    axes[0].set_xscale("log", base=2); axes[1].set_xscale("log", base=2)
    for ax in axes:
        ax.set_xlabel("Bath modes per reservoir, $n_b$")
        ax.set_xticks([16, 32, 64, 96, 128]); ax.set_xticklabels(["16", "32", "64", "96", "128"])
        ax.legend()
    axes[0].set_ylabel("Minimum system symplectic eigenvalue $\\nu_{\\min}$")
    axes[1].set_ylabel("Minimum full stiffness eigenvalue $\\lambda_{\\min}(K_{full})$")
    axes[1].set_yscale("log")
    axes[1].set_title("Lowest bath quadrature mode $\\nu_1^2$")
    axes[0].set_title("Physical system uncertainty indicator")
    fig.tight_layout()
    fig.savefig(FIGURES / "fig2_convergence_stability.png")
    plt.close(fig)

    # Figure 3: topology comparison across protocols.
    protocols = ["A_equal_edge_coupling", "B1_equal_total_edge_spring", "B2_equal_interaction_frobenius_norm"]
    labels = ["A: equal edge\n$\\kappa=0.15$", "B1: equal total\nedge spring", "B2: equal interaction\nFrobenius norm"]
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.0))
    x = np.arange(3)
    width = 0.26
    pairs = [("deltaC_12", "12"), ("deltaC_13", "13"), ("deltaC_23", "23")]
    for ax, proto, lab in zip(axes, protocols, labels):
        for j, topo in enumerate(("chain", "triangle")):
            r = [row for row in topo_main if row["protocol"] == proto and row["topology"] == topo][0]
            vals = [r[k] for k, _ in pairs]
            ax.bar(x + (j - 0.5) * width, vals, width=width, color=colors[topo],
                   alpha=0.9, label=topo)
        ax.set_xticks(x); ax.set_xticklabels([f"$\\delta C_{{{p}}}$" for _, p in pairs])
        ax.set_yscale("log")
        ax.set_title(lab)
        ax.set_ylabel("$|\\delta C_{ij}|$ (dimensionless)" if ax is axes[0] else "")
    axes[0].legend()
    # annotate the protocol-B formulas in caption rather than figure
    fig.tight_layout()
    fig.savefig(FIGURES / "fig3_topology_comparison.png")
    plt.close(fig)

    # Figure 4: temperature dependence.
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    for ax, topo in zip(axes, ("chain", "triangle")):
        rows = [r for r in sens_rows if r["family"] == "temperature_beta" and r["topology"] == topo]
        rows = sorted(rows, key=lambda r: r["parameter_value"])
        beta = [r["parameter_value"] for r in rows]
        for key, lab, ls, mk in (("deltaC_12", "1-2", "-", "o"),
                                 ("deltaC_13", "1-3", "--", "^"),
                                 ("deltaC_23", "2-3", ":", "s")):
            ax.plot(beta, [abs(r[key]) for r in rows], marker=mk, linestyle=ls,
                    color=colors[topo], label=f"$|\\delta C_{{ {lab} }}|$")
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xticks([0.5, 1.0, 2.0, 4.0, 8.0])
        ax.set_xticklabels(["0.5", "1", "2", "4", "8"])
        ax.set_xlabel("Inverse temperature $\\beta = 1/T$ ($\\hbar=k_B=1$)")
        ax.set_ylabel("$|\\delta C_{ij}|$ (dimensionless)")
        ax.set_title(f"({chr(97 + list(('chain','triangle')).index(topo))}) {topo.capitalize()}")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig4_temperature.png")
    plt.close(fig)

    # Figure 5: bath coupling asymmetry.
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0), sharey=True)
    asym_labels = ["symmetric", "moderate", "strong"]
    x = np.arange(3)
    width = 0.12
    for ax, topo in zip(axes, ("chain", "triangle")):
        for k, (key, lab) in enumerate((("deltaC_12", "1-2"), ("deltaC_13", "1-3"), ("deltaC_23", "2-3"))):
            vals = []
            for labset in asym_labels:
                r = [row for row in sens_rows if row["family"] == "bath_asymmetry"
                     and row["topology"] == topo and row["parameter_value"] == labset][0]
                vals.append(abs(r[key]))
            ax.bar(x + (k - 1) * width, vals, width=width,
                   color=["#4472c4", "#ed7d31", "#70ad47"][k], label=f"$|\\delta C_{{{lab}}}|$")
        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(["symmetric\n(0.0433,0.0433,0.0433)",
                            "moderate\n(0.01,0.04,0.08)",
                            "strong\n(0.005,0.035,0.09)"], fontsize=8)
        ax.set_title(f"({chr(97 + list(('chain','triangle')).index(topo))}) {topo.capitalize()}")
        ax.set_ylabel("$|\\delta C_{ij}|$ (dimensionless)" if ax is axes[0] else "")
        ax.set_ylim(top=1.0e-3)
        ax.legend(fontsize=7.5, loc="upper center", ncol=3, framealpha=0.95)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig5_asymmetry.png")
    plt.close(fig)

    # Figure 6: coupling strength scaling and robustness.
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    for ax, topo in zip(axes, ("chain", "triangle")):
        rows96 = sorted([r for r in sens_rows if r["family"] == "coupling_strength_n96"
                         and r["topology"] == topo], key=lambda r: r["parameter_value"])
        rows64 = sorted([r for r in sens_rows if r["family"] == "coupling_strength_n64_robustness"
                         and r["topology"] == topo], key=lambda r: r["parameter_value"])
        s96 = [r["parameter_value"] for r in rows96]
        ax.plot(s96, [r["max_abs_offdiagonal_deltaC"] for r in rows96],
                marker="o", color=colors[topo], label="$n_b=96$")
        ax.plot([r["parameter_value"] for r in rows64],
                [r["max_abs_offdiagonal_deltaC"] for r in rows64],
                marker="x", linestyle="none", markersize=8, color="black", label="$n_b=64$")
        # linear guide through origin using s=0.25 point
        r0 = [r for r in rows96 if r["parameter_value"] == 0.25][0]
        slope = r0["max_abs_offdiagonal_deltaC"] / 0.25
        ax.plot(s96, [slope * s for s in s96], linestyle="--", color="gray",
                linewidth=0.9, label="linear guide")
        ax.set_xlabel("Coupling scale $s$ ($\\eta_i = s\\,\\eta_i^{base}$)")
        ax.set_ylabel("$\\max_{i\\neq j}|\\delta C_{ij}|$ (dimensionless)")
        ax.set_title(f"({chr(97 + list(('chain','triangle')).index(topo))}) {topo.capitalize()}")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig6_coupling_strength.png")
    plt.close(fig)

    # Figure 7: independent validation agreement (residual relative to continuum).
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    lag = indep["gauss_laguerre_finite_bath"]
    lag_n = [32, 64, 128]
    for ax, topo in zip(axes, ("chain", "triangle")):
        rows = [r for r in conv_rows if r["topology"] == topo]
        n = [r["bath_modes_per_reservoir"] for r in rows]
        cont = indep["continuum_matsubara"][topo]["max_abs_offdiagonal_deltaC"]
        ax.plot(n, [abs(r["max_abs_offdiagonal_deltaC"] - cont) for r in rows],
                marker="o", color=colors[topo], label="Gauss-Legendre finite bath (Q-Box)")
        ax.plot(lag_n, [abs(lag[f"{topo}_n{nn}"]["max_abs_offdiagonal_deltaC"] - cont) for nn in lag_n],
                marker="s", linestyle="none", color="#2e7d32", markersize=7,
                label="Gauss-Laguerre finite bath (independent)")
        ax.axhline(1e-9, color="black", linestyle=":", linewidth=1.0,
                   label="absolute tolerance $10^{-9}$")
        ax.set_yscale("log")
        ax.set_xscale("log", base=2)
        ax.set_xticks([16, 32, 64, 96, 128]); ax.set_xticklabels(["16", "32", "64", "96", "128"])
        ax.set_xlabel("Bath modes per reservoir, $n_b$")
        ax.set_ylabel("$|\\max|\\delta C_{ij}|| - \\mathrm{continuum}|$")
        ax.set_title(f"({chr(97 + list(('chain','triangle')).index(topo))}) {topo.capitalize()}")
        ax.legend(fontsize=7.5)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig7_independent_validation.png")
    plt.close(fig)

    return sorted(p.name for p in FIGURES.glob("*.png"))


def load_existing_results_for_figures():
    """Load existing result CSV/JSON files without rewriting any scientific data."""
    def read(name):
        with (RESULTS / name).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    conv_rows = read("convergence.csv")
    for r in conv_rows:
        r["bath_modes_per_reservoir"] = int(r["bath_modes_per_reservoir"])
        for key in ("min_full_stiffness_eigenvalue", "min_system_symplectic_eigenvalue",
                    "max_abs_offdiagonal_deltaC", "deltaC_12", "deltaC_13", "deltaC_23",
                    "deltaC_frobenius_norm"):
            r[key] = float(r[key])
    topo_main = read("topology_comparison.csv")
    for r in topo_main:
        for key in ("deltaC_12", "deltaC_13", "deltaC_23", "spring_coupling"):
            r[key] = float(r[key])
    sens_rows = read("sensitivity_analysis.csv")
    for r in sens_rows:
        r["parameter_value"] = (r["parameter_value"] if r["parameter_value"] in ("symmetric", "moderate", "strong")
                                 else float(r["parameter_value"]))
        for key in ("deltaC_12", "deltaC_13", "deltaC_23", "max_abs_offdiagonal_deltaC"):
            r[key] = float(r[key])
    indep = json.loads((PROCESSED / "independent_validation.json").read_text(encoding="utf-8"))
    return conv_rows, topo_main, sens_rows, indep


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    if "--figures-only" in sys.argv:
        conv_rows, topo_main, sens_rows, indep = load_existing_results_for_figures()
        figs = make_figures(None, conv_rows, topo_main, sens_rows, indep)
        print("Figures regenerated from existing result files (no numerical solver run):", figs)
        return 0
    RESULTS.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    idx, load = load_index()

    baseline = baseline_reproduction(load)
    conv_rows, rel_rows = convergence_table(load)
    topo_main, topo_rel = topology_table(load)
    sens_rows = sensitivity_table(load)
    indep = json.loads((PROCESSED / "independent_validation.json").read_text(encoding="utf-8"))
    independent_summary(indep)
    figs = make_figures(load, conv_rows, topo_main, sens_rows, indep)

    print("Baseline reproduction passed:", baseline["all_passed"],
          "max_abs_diff:", baseline["max_abs_diff"])
    print("Convergence rows:", len(conv_rows))
    print("Final relative differences (96 -> 128):")
    for r in rel_rows:
        if r["previous_bath_modes"] == 96:
            print(" ", r["topology"], "max_offdiag rel:", r.get("rel_diff_max_abs_offdiagonal_deltaC"),
                  "deltaC_12:", r.get("rel_diff_deltaC_12"),
                  "sympl:", r.get("rel_diff_min_system_symplectic_eigenvalue"))
    print("Figures:", figs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
