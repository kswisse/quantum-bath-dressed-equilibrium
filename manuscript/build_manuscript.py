"""Build the Q-Box research manuscript (DOCX and PDF) from package results.

Author: Nguyen Dinh Trong Khang
Release: 1.0.0 release candidate
"""
from __future__ import annotations

import csv
import io
import json
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
OUT_DOCX = Path(__file__).resolve().parent / "research_paper.docx"
OUT_PDF = Path(__file__).resolve().parent / "research_paper.pdf"

# ----------------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------------

def load_csv(path):
    with Path(path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def fnum(x):
    return float(x)


conv = load_csv(ROOT / "results" / "convergence.csv")
topo = load_csv(ROOT / "results" / "topology_comparison.csv")
sens = load_csv(ROOT / "results" / "sensitivity_analysis.csv")
ivalsum = load_csv(ROOT / "results" / "independent_validation_summary.csv")
relconv = load_csv(ROOT / "data" / "processed" / "convergence_relative_differences.csv")
toporel = load_csv(ROOT / "data" / "processed" / "topology_relative_differences.csv")
base = json.loads((ROOT / "results" / "baseline_reproduction.json").read_text(encoding="utf-8"))
ind = json.loads((ROOT / "data" / "processed" / "independent_validation.json").read_text(encoding="utf-8"))
index = json.loads((ROOT / "data" / "raw" / "case_index.json").read_text(encoding="utf-8"))
env = json.loads((ROOT / "environment" / "environment_info.json").read_text(encoding="utf-8"))
literature = load_csv(ROOT / "literature" / "literature_matrix.csv")

C = {(r["topology"], int(r["bath_modes_per_reservoir"])): r for r in conv}
RC = {(r["topology"], int(r["bath_modes_per_reservoir"])): r
      for r in relconv if r["previous_bath_modes"]}
T = {(r["protocol"], r["topology"]): r for r in topo}
TR = {}
for r in toporel:
    if r["topology"] == "triangle_minus_chain_relative":
        TR.setdefault(r["protocol"], {})[r["relative_difference_observable"]] = fnum(r["relative_difference"])
S = {}
for r in sens:
    S.setdefault(r["family"], []).append(r)

REF_INDEX = {}
for i, r in enumerate(literature, start=1):
    REF_INDEX[r["ref_id"]] = i


def cite(*ids):
    nums = sorted(REF_INDEX[i] for i in ids)
    return "[" + ", ".join(str(n) for n in nums) + "]"


def sci(x, d=3):
    return f"{x:.{d}e}"


def pct(x, d=2):
    return f"{100.0 * x:+.{d}f}%"


def val(d, key):
    return fnum(d[key])


def get(row, key):
    return fnum(row[key])


# ----------------------------------------------------------------------------
# Inline mathematical notation formatting
# ----------------------------------------------------------------------------

_GREEK_BASES = {
    "deltaC": "δC",
    "omega": "ω",
    "Omega": "Ω",
    "nu": "ν",
    "eta": "η",
    "beta": "β",
    "kappa": "κ",
    "lambda": "λ",
    "Lambda": "Λ",
    "Sigma": "Σ",
    "delta": "δ",
}

_PROTECTED_TOKEN = (
    r"(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.(?:py|csv|json|md|txt|docx|pdf|png|toml|lock|bib|log|ps1)"
    r"|\b[A-Za-z0-9_-]+\.(?:py|csv|json|md|txt|docx|pdf|png|toml|lock|bib|log|ps1)\b"
    r"|\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+){2,}\b"
    r"|\b(?:OMP_NUM_THREADS|OPENBLAS_NUM_THREADS|MKL_NUM_THREADS|CUDA_VISIBLE_DEVICES|N_basis)\b"
)

_INLINE_MATH_RE = re.compile(
    r"(?P<protect>" + _PROTECTED_TOKEN + r")"
    r"|(?P<norm>\|\|)(?P<nsub>_[A-Za-z0-9]+)"
    r"|(?P<sum>\bsum)(?P<sumsub>_[A-Za-z0-9]+)"
    r"|(?P<greek>\b(?:deltaC|omega|Omega|nu|eta|beta|kappa|lambda|Lambda|Sigma|delta))(?![A-Za-z])"
    r"(?P<gsub>_\{[^{}]+\}|_[A-Za-z0-9]+)?"
    r"(?P<gsup>\^\{[^{}]+\}|\^[A-Za-z0-9+\-]+)?"
    r"|(?P<latin>(?<![A-Za-z0-9_])[KQPCAqpxcwnsakv])(?P<lsub>_\{[^{}]+\}|_[A-Za-z0-9]+)"
    r"(?P<lsup>\^\{[^{}]+\}|\^[A-Za-z0-9+\-]+)?"
    r"|(?P<suponly>\^\{[^{}]+\}|\^[A-Za-z0-9+\-]+)"
)


def _strip_math_marker(token):
    token = token[1:]
    if token.startswith("{") and token.endswith("}"):
        token = token[1:-1]
    return token


def inline_segments(text):
    """Split text into (text, kind) segments; kind is None, 'sub', or 'sup'."""
    segments = []
    pos = 0
    for m in _INLINE_MATH_RE.finditer(text):
        if m.start() > pos:
            segments.append((text[pos:m.start()], None))
        if m.group("protect"):
            segments.append((m.group("protect"), None))
        elif m.group("norm"):
            segments.append(("||", None))
            segments.append((_strip_math_marker(m.group("nsub")), "sub"))
        elif m.group("sum"):
            segments.append(("Σ", None))
            segments.append((_strip_math_marker(m.group("sumsub")), "sub"))
        elif m.group("greek"):
            segments.append((_GREEK_BASES[m.group("greek")], None))
            if m.group("gsub"):
                segments.append((_strip_math_marker(m.group("gsub")), "sub"))
            if m.group("gsup"):
                segments.append((_strip_math_marker(m.group("gsup")), "sup"))
        elif m.group("latin"):
            segments.append((m.group("latin"), None))
            segments.append((_strip_math_marker(m.group("lsub")), "sub"))
            if m.group("lsup"):
                segments.append((_strip_math_marker(m.group("lsup")), "sup"))
        elif m.group("suponly"):
            segments.append((_strip_math_marker(m.group("suponly")), "sup"))
        pos = m.end()
    if pos < len(text):
        segments.append((text[pos:], None))
    return [(t, k) for t, k in segments if t]


# ----------------------------------------------------------------------------
# Derived numbers used in text and tables
# ----------------------------------------------------------------------------

base_pass = base["all_passed"]
base_n = len(base["comparison_table"])
n_cases = index["n_unique_cases"]
n_alias = len(index["aliases"])
safety = index["safety"]
times = [fnum(c["wall_seconds"]) for c in index["cases"]]
ram = [fnum(c["available_ram_gib_before"]) for c in index["cases"]]
max_wall = max(times)
total_wall = (index["finished_utc"], index["started_utc"])
from datetime import datetime
t0 = datetime.fromisoformat(index["started_utc"])
t1 = datetime.fromisoformat(index["finished_utc"])
total_wall_s = (t1 - t0).total_seconds()
max_compute = max(fnum(r["elapsed_seconds_compute"]) for r in conv)
max_peak = max(fnum(r["peak_working_set_mib"]) for r in conv)

c16, c32, c64, c96, c128 = (C[("chain", n)] for n in (16, 32, 64, 96, 128))
t16, t32, t64, t96, t128 = (C[("triangle", n)] for n in (16, 32, 64, 96, 128))
rc128, rt128 = RC[("chain", 128)], RC[("triangle", 128)]

cont_c = ind["continuum_matsubara"]["chain"]
cont_t = ind["continuum_matsubara"]["triangle"]
glag = ind["gauss_laguerre_finite_bath"]
fock = ind["fock_benchmark"]
ht = ind["high_temperature_limit"]
ht2 = ind["high_temperature_limit_beta_1e-2"]
sym = ind["symmetry_checks"]
zero = ind["zero_coupling_limit"]
weak = ind["weak_coupling_scaling_chain_laguerre_n96"]

d128_c = abs(get(C[("chain", 128)], "max_abs_offdiagonal_deltaC") - cont_c["max_abs_offdiagonal_deltaC"])
d128_t = abs(get(C[("triangle", 128)], "max_abs_offdiagonal_deltaC") - cont_t["max_abs_offdiagonal_deltaC"])
d128_sym_c = abs(get(C[("chain", 128)], "min_system_symplectic_eigenvalue") - cont_c["min_symplectic_eigenvalue"])
d128_sym_t = abs(get(C[("triangle", 128)], "min_system_symplectic_eigenvalue") - cont_t["min_symplectic_eigenvalue"])
glag128_c = abs(glag["chain_n128"]["max_abs_offdiagonal_deltaC"] - cont_c["max_abs_offdiagonal_deltaC"])
glag128_t = abs(glag["triangle_n128"]["max_abs_offdiagonal_deltaC"] - cont_t["max_abs_offdiagonal_deltaC"])
d128_max = max(d128_c, d128_t)
glag128_max = max(glag128_c, glag128_t)

weak_ratio_lo = weak[1]["ratio_to_s"]
weak_ratio_hi = weak[-1]["ratio_to_s"]
weak_drop = 1.0 - weak_ratio_hi / weak_ratio_lo

A_chain, A_tri = T[("A_equal_edge_coupling", "chain")], T[("A_equal_edge_coupling", "triangle")]
B1_chain, B1_tri = T[("B1_equal_total_edge_spring", "chain")], T[("B1_equal_total_edge_spring", "triangle")]
B2_chain, B2_tri = T[("B2_equal_interaction_frobenius_norm", "chain")], T[("B2_equal_interaction_frobenius_norm", "triangle")]


def max_off(r):
    return get(r, "max_abs_offdiagonal_deltaC")


def frob(r):
    return get(r, "deltaC_frobenius_norm")


def symp(r):
    return get(r, "min_system_symplectic_eigenvalue")


def k_over_nu2(topo_name, n):
    r = C[(topo_name, n)]
    return get(r, "min_full_stiffness_eigenvalue") / (get(r, "lowest_bath_frequency") ** 2)


ratio_c16, ratio_t16 = k_over_nu2("chain", 16), k_over_nu2("triangle", 16)
ratio_c96, ratio_t96 = k_over_nu2("chain", 96), k_over_nu2("triangle", 96)
ratio_c128, ratio_t128 = k_over_nu2("chain", 128), k_over_nu2("triangle", 128)

CS_ALL = {(r["topology"], r["parameter_value"]): r for r in S["coupling_strength_n96"]}
R64_ALL = {(r["topology"], r["parameter_value"]): r
           for r in S["coupling_strength_n64_robustness"]}
cp_ratio = {tok: max_off(CS_ALL[("chain", tok)]) / float(tok) for tok in ("0.25", "1.0", "2.0")}
tr_ratio = {tok: max_off(CS_ALL[("triangle", tok)]) / float(tok) for tok in ("0.25", "1.0", "2.0")}
cp_drop = 100.0 * (cp_ratio["0.25"] - cp_ratio["2.0"]) / cp_ratio["0.25"]
tr_drop = 100.0 * (tr_ratio["0.25"] - tr_ratio["2.0"]) / tr_ratio["0.25"]

d3_abs, d3_rel = [], []
d3_pair_rel = []
for _topo in ("chain", "triangle"):
    for _s in ("0.5", "1.0", "2.0"):
        _x64 = get(R64_ALL[(_topo, _s)], "max_abs_offdiagonal_deltaC")
        _x96 = get(CS_ALL[(_topo, _s)], "max_abs_offdiagonal_deltaC")
        d3_abs.append(abs(_x64 - _x96))
        d3_rel.append(abs(_x64 - _x96) / abs(_x96))
        for _key in ("deltaC_12", "deltaC_13", "deltaC_23"):
            _p64 = get(R64_ALL[(_topo, _s)], _key)
            _p96 = get(CS_ALL[(_topo, _s)], _key)
            d3_pair_rel.append((abs(_p64 - _p96) / abs(_p96), _topo, _key, _s, abs(_p64 - _p96)))
_d3_pair_max = max(d3_pair_rel)

d5_other = [get(RC[("chain", 128)], k) for k in ("rel_diff_deltaC_12", "rel_diff_deltaC_23")] + [
    get(RC[("triangle", 128)], k) for k in ("rel_diff_deltaC_12", "rel_diff_deltaC_13", "rel_diff_deltaC_23")
]
d5_bound = max(d5_other)

# ----------------------------------------------------------------------------
# Content blocks
# ----------------------------------------------------------------------------

blocks = []


def title(t):
    blocks.append(("title", t))


def subtitle(t):
    blocks.append(("subtitle", t))


def author(t):
    blocks.append(("author", t))


def date(t):
    blocks.append(("date", t))


def h1(t):
    blocks.append(("h1", t))


def h2(t):
    blocks.append(("h2", t))


def para(t):
    blocks.append(("p", t))


def bullet(t):
    blocks.append(("bullet", t))


def eq(t, number=None):
    blocks.append(("eq", dict(kind="math", tex=t, number=number)))


def eq_matrix(prefix, rows, number=None):
    blocks.append(("eq", dict(kind="matrix", prefix=prefix, rows=rows, number=number)))


def caption(t):
    blocks.append(("caption", t))


def table(tid, cap, header, rows, widths, note=None):
    blocks.append(("table", dict(id=tid, caption=cap, header=header, rows=rows,
                                 widths=widths, note=note)))


def figure(fname, cap, width_cm=16.5):
    blocks.append(("figure", dict(path=str(FIG / fname), caption=cap, width_cm=width_cm)))


# ----------------------------------------------------------------------------
# Front matter
# ----------------------------------------------------------------------------

title("Bath-Dressed Equilibrium Correlations in Finite Three-Site Harmonic Networks: A Convergence, Topology-Normalization, and Validation Audit")
subtitle("A finite-discretized Gaussian equilibrium Caldeira-Leggett study of chain and triangle oscillator networks")
author("Nguyen Dinh Trong Khang")
date("Q-Box Research Release Candidate 1.0.0 - 26 December 2026")

h1("Abstract")
para(
    "We study how oscillator-network topology and asymmetric environmental coupling change bath-induced "
    "equilibrium correlations in finite three-site harmonic networks coupled to three independent "
    "harmonic reservoirs. The model is a finite-discretized Gaussian equilibrium Caldeira-Leggett model: "
    "the reservoirs are represented by n_b Gauss-Legendre bath modes per site (n_b up to 128), integrated "
    "out exactly, and the reduced covariance is obtained from the Schur complement of the total stiffness "
    "matrix at fixed temperature. We audit the Q-Box finite-bath formulation, implement a standalone solver, "
    "reproduce its archived 32-mode results "
    f"exactly (max absolute difference 0.0 over {base_n}/{base_n} comparisons), and run {n_cases} unique "
    "simulation cases under strict CPU-only safety limits. Convergence from n_b = 16 to 128 shows that the "
    f"dominant off-diagonal covariance shift settles to a relative change of {sci(get(rc128, 'rel_diff_max_abs_offdiagonal_deltaC'), 2)} "
    f"(chain) and {sci(get(rt128, 'rel_diff_max_abs_offdiagonal_deltaC'), 2)} (triangle) between n_b = 96 and 128. "
    f"At n_b = 128 the finite-bath result agrees with an independent continuum Matsubara benchmark to "
    f"{sci(d128_max, 2)} in absolute max|deltaC_ij|. Under equal edge springs the chain and triangle differ by only "
    f"{pct(TR['A_equal_edge_coupling']['max_abs_offdiagonal_deltaC'])} in max|deltaC_ij| and "
    f"{pct(TR['A_equal_edge_coupling']['deltaC_frobenius_norm'])} in the Frobenius norm, yet the pair pattern differs: "
    f"deltaC_13 is {get(A_tri, 'deltaC_13') / get(A_chain, 'deltaC_13'):.1f} times larger in the triangle. Under two fair "
    "coupling budgets (equal total edge spring and equal interaction Frobenius norm) the chain has a larger maximum "
    f"off-diagonal shift, by {abs(TR['B1_equal_total_edge_spring']['max_abs_offdiagonal_deltaC']) * 100:.1f}% and "
    f"{abs(TR['B2_equal_interaction_frobenius_norm']['max_abs_offdiagonal_deltaC']) * 100:.1f}% respectively, while the "
    "Frobenius norms stay within 1%. We also show that the original diagnostic min_full_stiffness_eigenvalue is the "
    "squared lowest quadrature frequency, not a system stability measure, and report a corrected Schur-complement "
    "diagnostic. Independent checks (continuum Matsubara sum, alternative Gauss-Laguerre discretization, Fock-space "
    "diagonalization, high-temperature expansion, symmetry and zero-coupling limits) pass their tolerances. The work "
    "does not claim a new physical mechanism; its contribution is a quantitative, reproducible benchmark and audit of "
    "finite-bath convergence and fair topology comparison. This is not a Redfield or Lindblad time-evolution method."
)

h1("Keywords")
para("open quantum systems; Caldeira-Leggett model; Gaussian equilibrium states; harmonic networks; "
     "bath discretization convergence; asymmetry; numerical validation; reproducibility.")

# ----------------------------------------------------------------------------
# 1 Introduction
# ----------------------------------------------------------------------------

h1("1. Introduction")
para(
    "A small set of coupled harmonic oscillators connected to local dissipative environments is a standard "
    "building block for open quantum systems " + cite("feynman1963", "caldeira1983annals", "caldeira1983physica") + ". "
    "When the total system-plus-bath Hamiltonian is quadratic, the equilibrium reduced state is Gaussian and its "
    "covariance matrix can be computed from a matrix Schur complement or an equivalent mean-force Gibbs-state "
    "construction " + cite("grabert1988", "hu1992", "yeo2025") + ". This makes harmonic networks an attractive test bed: "
    "every statement can be checked against exact algebra, convergence can be measured, and small numerical "
    "differences cannot be hidden behind statistical noise."
)
para(
    "The Q-Box V1 project implements a finite-discretized version of this model. "
    "Three sites form either an open chain or a closed triangle, each site is coupled to its own reservoir of "
    "n_b harmonic modes with an Ohmic spectral density and the standard Caldeira-Leggett counterterm, and the "
    "bath modes are integrated out at fixed inverse temperature beta. The archived 32-mode run reported "
    "bath-induced off-diagonal covariance shifts and a negative-looking diagnostic called "
    "min_full_stiffness_eigenvalue. Two questions naturally follow. First, are the reported numbers converged with "
    "respect to the bath discretization, and is the reported stability diagnostic meaningful? Second, do the "
    "reported chain-versus-triangle differences survive a fair comparison, given that a triangle has one more edge "
    "than a chain?"
)
para(
    "This paper answers these questions with a complete, reproducible audit of the solver and a systematic set of "
    "experiments. We proceed in six steps. Section 2 reviews the relevant literature and states the novelty position "
    "honestly. Section 3 defines the model and Section 4 gives the equations. Section 5 describes the numerical "
    "methods, safety limits, and independent validation benchmarks. Section 6 lists the computational experiments. "
    "Section 7 reports the results, Section 8 discusses them, Section 9 states the limitations, and Section 10 "
    "concludes. All quantitative tables and figures in this manuscript are generated from result files included in this "
    "release package. Table 1 is a narrative summary built from the cited primary works; its detailed machine-readable "
    "literature matrix is available in the GitHub repository only and is not part of the Zenodo archive."
)

# ----------------------------------------------------------------------------
# 2 Literature review
# ----------------------------------------------------------------------------

h1("2. Literature Review")
para(
    "The exact elimination of a linear harmonic bath was established by Feynman and Vernon " + cite("feynman1963") +
    " through the influence functional, and applied to dissipative quantum tunnelling and Brownian motion with the "
    "Ohmic spectral density and counterterm by Caldeira and Leggett " + cite("caldeira1983annals", "caldeira1983physica") + ". "
    "The equivalent independent-oscillator bath representation and its quantum Langevin equation were developed by "
    "Ford, Lewis and O'Connell " + cite("ford1988") + ". "
    "Grabert, Schramm and Ingold " + cite("grabert1988") + " and Hu, Paz and Zhang " + cite("hu1992") + " derived exact "
    "Gaussian master equations for quantum Brownian motion. The same Gaussian covariance structure is used in open "
    "harmonic networks " + cite("dhar2008", "depute2007", "hilt2011", "rieder1967") + " and in quantum thermodynamics of "
    "bath-dressed equilibrium states " + cite("campisi2009", "rivas2020") + "."
)
para(
    "Several recent papers treat coupled harmonic systems with multiple reservoirs directly. Yeo and Shim " + cite("yeo2025") +
        " derive the structure of quantum mean-force Gibbs states for coupled harmonic systems with multiple baths at the "
    "same temperature and identify a boundary skin effect of bath-induced correlations. Brenes et al. " + cite("brenes2024") +
    " analyze bath-induced interactions and transient strong-coupling dynamics in open quantum systems. Valido, Alonso and Correa " + cite("valido2015", "valido2013a", "valido2013b") +
    " and Correa et al. " + cite("correa2012") + " study Gaussian entanglement, discord and nonequilibrium correlations in open harmonic "
    "networks. Manzano and Zambrini " + cite("manzano2013") + " analyze dissipation-avoiding subspaces in a three-oscillator system. Methods for simulating "
    "finite-memory or finite-bath Gaussian models include chain-mapping and pseudomode approaches " + cite("tamascelli2018", "chin2010", "prior2010", "plenio2008") + ". "
    "Gaussian covariance and entanglement measures are reviewed in " + cite("weedbrook2012", "adesso2014", "simon1994") + ". "
    "The full metadata of all 31 references was verified against Crossref and OpenAlex on 25 December 2026. "
    "The detailed literature matrix and BibTeX database remain in the GitHub repository but are not included in the "
    "Zenodo archive because they contain third-party bibliographic material."
)
para(
    "Two further works on finite-temperature harmonic networks with multiple baths, references " + cite("timofeev2022", "burke2024", "du2025", "henkel2021", "hsiang2022") +
    ", confirm that exact Gaussian covariance calculations for harmonic networks with several baths are an active and "
    "well-developed area. Table 1 summarizes the closest prior art and its overlap with the present study. In short, "
    "bath-induced equilibrium correlations and bath-mediated interactions in coupled harmonic systems are already "
    "established. The present study does not claim a new physical effect or priority. Its contribution is a "
    "quantitative benchmark and audit: finite-bath discretization convergence, fair topology normalization, "
    "independent cross-checks, a corrected stability diagnostic, and a deterministic reproducible release with "
    "verified references."
)

table(
    "T1",
    "Table 1. Closest prior art and overlap with the present contribution. Reference numbers match Section 2 and the reference list. The table is a narrative summary built from the cited primary works; the machine-readable literature matrix is GitHub-only and is not part of the Zenodo archive.",
    ["Work", "System", "Bath", "Main contribution", "Overlap / difference from present work"],
    [
        ["Feynman & Vernon (1963) " + cite("feynman1963"), "General linear quantum system", "Continuum harmonic bath", "Influence functional; exact bath elimination",
         "Shared Gaussian linear-bath framework; no chain/triangle comparison or finite-bath convergence audit."],
        ["Caldeira & Leggett (1983) " + cite("caldeira1983annals", "caldeira1983physica"), "Single particle, double well / harmonic", "Ohmic continuum bath with counterterm", "Ohmic spectral density and counterterm; high-T classical limit",
         "Shared Hamiltonian convention; single site, not a three-site network."],
        ["Grabert et al. (1988); Hu et al. (1992) " + cite("grabert1988", "hu1992"), "Quantum Brownian particle", "Continuum Ohmic / general bath", "Exact Gaussian master equations and covariance equations",
         "Shared covariance formalisms; no network topology or discrete-bath convergence study."],
        ["Yeo & Shim (2025) " + cite("yeo2025"), "Coupled harmonic systems", "Multiple baths at one temperature", "Exact mean-force Gibbs-state covariances; skin-effect localization",
         "Closest prior art: already predicts bath-induced pair correlations in multi-bath harmonic systems. Present work adds convergence, fair normalization, and audit."],
        ["Valido et al. (2013, 2015); Brenes et al. (2024) " + cite("valido2013a", "valido2013b", "valido2015", "brenes2024"), "Open harmonic networks and spin clusters", "Local structured reservoirs", "Gaussian entanglement, discord and steady-state correlations in networks",
         "Shared network-of-oscillators setting; present work is equilibrium, finite-discretized, and focused on numerical reliability."],
    ],
    [1.35, 1.15, 1.0, 1.55, 1.95],
)

# ----------------------------------------------------------------------------
# 3 Theoretical model
# ----------------------------------------------------------------------------

h1("3. Theoretical Model")
para(
    "The model contains three system oscillators of unit mass and bare frequency omega_0 = 1, with coordinates "
    "q = (q_1, q_2, q_3)^T and momenta p. The system potential is quadratic (Eq. 1),"
)
eq(r"V_{\mathrm{sys}}(q) = \frac{1}{2} q^{T} K_{\mathrm{sys}} q, \qquad K_{\mathrm{sys}} = \omega_0^{2} I + K_{\mathrm{int}}", 1)
para(
    "where K_int is the topology matrix. For the chain (edges 1-2 and 2-3, no 1-3 edge), Eq. (2) applies:"
)
eq_matrix(r"K_{\mathrm{int}}^{\mathrm{chain}} = \kappa", [["1", "-1", "0"], ["-1", "2", "-1"], ["0", "-1", "1"]], 2)
para("For the triangle (edges 1-2, 2-3 and 1-3), Eq. (3) applies:")
eq_matrix(r"K_{\mathrm{int}}^{\mathrm{triangle}} = \kappa", [["2", "-1", "-1"], ["-1", "2", "-1"], ["-1", "-1", "2"]], 3)
para(
    "Each site i is coupled to its own reservoir of n_b harmonic modes with frequencies nu_{i,k} and coordinates x_{i,k}. "
    "The total Hamiltonian is the Caldeira-Leggett form (Eq. 4),"
)
eq(r"H = \frac{1}{2} p^{T} p + \frac{1}{2} q^{T} K_{\mathrm{sys}} q + \sum_{i,k} \left[ \frac{p_{i,k}^{2}}{2} + \frac{1}{2} \nu_{i,k}^{2} \left( x_{i,k} - \frac{c_{i,k}}{\nu_{i,k}^{2}} q_i \right)^{2} \right]", 4)
para(
    "Expanding the square gives the bath potential (1/2) nu^2 x^2, the bilinear coupling -c q_i x_{i,k}, and the "
    "counterterm (1/2) q_i^2 sum_k c_{i,k}^2 / nu_{i,k}^2, which is added to the diagonal of K_sys. The spectral density "
    "of each reservoir is Ohmic with an exponential cutoff (Eq. 5),"
)
eq(r"J(\nu) = \eta_i \nu e^{-\nu/\omega_c}, \qquad \omega_c = 6.0, \qquad \nu \in [0, \nu_{\mathrm{max}}], \qquad \nu_{\mathrm{max}} = 60.0", 5)
para(
    "The coupling constants are fixed by the standard discretization rule (Eq. 6), "
    "where nu_{i,k} and w_k are Gauss-Legendre nodes and weights on [0, nu_max]. The reservoirs are independent: "
    "reservoir i couples only to site i. Bath coupling strengths eta_i are asymmetric unless stated otherwise. Three "
    "coupling patterns at fixed total sum_i eta_i = 0.13 are used: symmetric (0.043333, 0.043333, 0.043333), moderate "
    "(0.01, 0.04, 0.08) and strong (0.005, 0.035, 0.09). The default inverse temperature is beta = 2.0, and "
    "hbar = k_B = 1."
)
eq(r"c_{i,k}^{2} = \frac{2}{\pi} J(\nu_{i,k}) \nu_{i,k} w_k", 6)

table(
    "T2",
    "Table 2. Model parameters and conventions. The counterterm is applied to the system diagonal before the bath is integrated out.",
    ["Parameter", "Symbol", "Value used", "Comment"],
    [
        ["System mass and frequency", "m, omega_0", "1.0, 1.0", "Identical sites; no on-site detuning"],
        ["On-site detuning", "delta_i", "(0, 0, 0)", "Zero in all reported cases"],
        ["Inverse temperature", "beta", "2.0 default; scan {0.5, 1, 2, 4, 8}", "Also coupling and asymmetry scans"],
        ["Bath coupling (moderate)", "eta_i", "(0.01, 0.04, 0.08)", "Fixed total 0.13"],
        ["Cutoff frequency", "cutoff", "6.0", "Exponential Ohmic cutoff"],
        ["Quadrature upper limit", "nu_max", "60.0", "Gauss-Legendre interval [0, 60]"],
        ["Bath modes per reservoir", "n_b", "96 default; convergence {16, 32, 64, 96, 128}", "Max 128 by safety limit"],
        ["Edge spring (protocol A)", "kappa", "chain 0.15, triangle 0.15", "Equal edge coupling"],
        ["Edge spring (protocol B1)", "kappa", "chain 0.225 (2 edges), triangle 0.15 (3 edges)", "Equal total edge spring 0.45"],
        ["Edge spring (protocol B2)", "kappa", "chain 0.201246, triangle 0.15", "Equal interaction Frobenius norm"],
        ["Spectral density", "J(nu)", "eta_i nu exp(-nu/cutoff)", "Ohmic with exponential cutoff"],
        ["Discretization rule", "c_{i,k}^2", "(2/pi) J(nu_{i,k}) nu_{i,k} w_k", "Gauss-Legendre on [0, nu_max]; per site i and mode k"],
    ],
    [1.45, 0.85, 2.05, 2.15],
)

# ----------------------------------------------------------------------------
# 4 Mathematical formulation
# ----------------------------------------------------------------------------

h1("4. Mathematical Formulation")
h2("4.1 Total stiffness and elimination of the bath")
para(
    "At fixed temperature T = 1/beta, the equilibrium state of the quadratic Hamiltonian is Gaussian. Let q_tot = (q, x) "
    "collect system and bath coordinates. The total potential is (1/2) q_tot^T K_full q_tot, with the block form of Eq. (7),"
)
eq_matrix(r"K_{\mathrm{full}} =", [[r"K_{\mathrm{sys}} + \mathrm{diag}(\Lambda_i)", "-V"], [r"-V^{T}", r"\mathrm{diag}(\nu_i^{2})"]], 7)
para(
    "where V is the system-bath coupling block and Lambda_i is the static counterterm of Eq. (8)."
)
eq(r"\Lambda_i = \sum_k \frac{c_{i,k}^{2}}{\nu_{i,k}^{2}}", 8)
para(
    "The coupling block V is block diagonal: block i connects site i to its own bath modes with entries c_{i,k}. "
    "Because V is block diagonal, integrating out the bath is equivalent to taking the Schur complement of the bath "
    "block with respect to the system block, Eq. (9):"
)
eq(r"K_S = K_{\mathrm{sys}} + \mathrm{diag}(\Lambda) - V\,\mathrm{diag}(\nu^{-2})\,V^{T} = K_{\mathrm{sys}}", 9)
para(
    "Here K_S is the Schur-complement (effective static) stiffness; it is not the full thermal stiffness matrix K_full. "
    "This identity is exact: the counterterm cancels the static bath-induced shift. This is a short derivation "
    "of a standard result " + cite("feynman1963", "caldeira1983annals", "grabert1988") + ", not a new result, and it is "
    "checked numerically in every case through min_schur_complement_eigenvalue and the residual "
    "||K_S - K_sys||. The physical system stiffness is therefore K_sys, whose eigenvalues are positive in all cases."
)
h2("4.2 Equilibrium covariance")
para(
    "For a quadratic Hamiltonian with positive stiffness matrix K and mass matrix M (here M = I), the classical "
    "covariance is k_B T K^{-1}. The quantum covariance of the full system-plus-bath coordinates is given by "
    "Eq. (10) and Eq. (11), with the symmetrized definitions Q_ij = (1/2)<q_i q_j + q_j q_i> and "
    "P_ij = (1/2)<p_i p_j + p_j p_i>, so the covariance matrices are symmetric."
)
eq(r"Q_{ij} = \frac{1}{2}\langle q_i q_j + q_j q_i\rangle = \frac{1}{2}\left[ K_{\mathrm{full}}^{-1/2} \coth\left(\frac{\beta K_{\mathrm{full}}^{1/2}}{2}\right) \right]_{ij}", 10)
eq(r"P_{ij} = \frac{1}{2}\langle p_i p_j + p_j p_i\rangle = \frac{1}{2}\left[ K_{\mathrm{full}}^{1/2} \coth\left(\frac{\beta K_{\mathrm{full}}^{1/2}}{2}\right) \right]_{ij}", 11)
para(
    "In the eigenbasis of the full stiffness matrix K_full, both Q and P are functions of K_full and are therefore "
    "diagonal in the same basis; the position-momentum cross block vanishes. In that eigenbasis their product is "
    "diagonal and satisfies Eq. (12),"
)
eq(r"Q P = \frac{1}{4}\coth^{2}\left(\frac{\beta K_{\mathrm{full}}^{1/2}}{2}\right)", 12)
para(
    "The reduced system covariance is obtained from the 3x3 system block of the full equilibrium covariance after bath "
    "elimination " + cite("grabert1988", "hu1992", "yeo2025") + ". This is the same Gaussian equilibrium model as the "
    "original Q-Box solver; it is not a Redfield or Lindblad master equation and it does not simulate time evolution."
)
para(
    "The local annihilation operators are defined in Eq. (13) with hbar = 1,"
)
eq(r"a_i = \frac{\omega_0 q_i + i p_i}{\sqrt{2\omega_0}}", 13)
para(
    "and the coherence matrix is the normal-ordered expectation C_ij = <a_i† a_j> (row index i, column index j). "
    "Expanding the product gives Eq. (14):"
)
eq(r"C_{ij} = \langle a_i^{\dagger} a_j\rangle = \frac{1}{2\omega_0}\left[ \omega_0^{2} Q_{ij} + P_{ij} + i\omega_0\left(\langle q_i p_j\rangle - \langle p_i q_j\rangle\right) \right]", 14)
para(
    "For this real quadratic Hamiltonian the equilibrium covariance has a vanishing symmetrized position-momentum cross "
    "covariance, <{q_i,p_j}> = <{p_i,q_j}> = 0, and [q_i,p_j] = i delta_ij. Hence <q_i p_j> = i delta_ij/2 and "
    "<p_i q_j> = -i delta_ij/2, so <q_i p_j> - <p_i q_j> = i delta_ij. Substitution into Eq. (14) gives Eq. (15):"
)
eq(r"C_{ij} = \frac{1}{2}\left(\omega_0 Q_{ij} + \frac{P_{ij}}{\omega_0}\right) - \frac{1}{2}\delta_{ij}, \qquad \delta C = C - C_{\mathrm{bare}}", 15)
para(
    "where (Q, P) are the system block of the bath-dressed covariance, (Q_0, P_0) are the bare-system covariance "
    "matrices at the same beta, and omega_0 = 1 in all reported cases. C is the bath-dressed coherence matrix and "
    "C_bare is the bare coherence matrix; deltaC is their difference. The matrix C is Hermitian because "
    "(C_ij)* = <(a_i† a_j)†> = <a_j† a_i> = C_ji, and it is real symmetric in this model. The "
    "numerical implementation evaluates Eq. (15) directly from the real symmetric system blocks Q and P, which is "
    "consistent with the vanishing cross covariance stated above."
)
para(
    "We report the three off-diagonal entries deltaC_12, deltaC_13, deltaC_23, the diagonal entries, the maximum "
    "absolute off-diagonal shift max|deltaC_ij| and the Frobenius norm ||deltaC||_F. In all computed cases deltaC is "
    "real (max imaginary part 0.0), as required for a real symmetric Hamiltonian."
)
h2("4.3 Stability diagnostics")
para(
    "The archived Q-Box run reported min_full_stiffness_eigenvalue = lambda_min(K_full). This quantity is dominated by "
    "the smallest bath node: for Gauss-Legendre quadrature on [0, nu_max], nu_1 ~ nu_max * const / n_b^2, so "
    "lambda_min(K_full) ~ nu_1^2 scales as n_b^{-4}. It is therefore a quadrature property, not a system stability "
    "indicator. The physical stability conditions are (i) K_sys positive definite, checked through "
    "lambda_min(K_sys) and the Schur complement, and (ii) the symplectic eigenvalues of the system covariance above "
    "the uncertainty floor 1/2 (in hbar = 1 units). These are standard Gaussian-state conditions "
    + cite("weedbrook2012", "simon1994") + ". The corrected diagnostics were added without changing any original file."
)

# ----------------------------------------------------------------------------
# 5 Numerical methods
# ----------------------------------------------------------------------------

h1("5. Numerical Methods")
h2("5.1 Solver implementation and audit")
para(
    "The Q-Box finite-bath formulation was audited line by line. The audit confirmed that the counterterm is "
    "applied to the system diagonal, that the Ohmic spectral density is discretized with Gauss-Legendre nodes on "
    "[0, nu_max], that the coupling rule c_{i,k}^2 = (2/pi) J(nu_{i,k}) nu_{i,k} w_k matches the standard Caldeira-Leggett convention, "
    "and that the Schur complement equals K_sys. The audit identified one interpretational issue: "
    "min_full_stiffness_eigenvalue was presented as a stability indicator although it equals the lowest bath "
    "quadrature mode squared. No original source file, data file, or archived run was modified. For this public "
    "release, a clean standalone solver was implemented directly from the documented Hamiltonian in "
    "src/simulation/standalone_solver.py. It preserves the same stiffness construction, quadrature, counterterm, "
    "and covariance equations and does not import the external Q-Box application. The wrapper "
    "src/simulation/model_core.py adds diagnostics and the standalone solver reproduces all 12 archived 32-mode "
    "comparison observables with absolute difference 0.0."
)
para(
    "Every case runs 11 internal checks: positive definite full stiffness; positive definite system stiffness; Schur "
    "complement equal to K_sys; finite Q and P; symmetric Q and P; positive eigenvalues of Q and P; symplectic "
    "eigenvalues at or above 1/2; real deltaC to machine precision; and nonnegative counterterms. A case with a "
    "failed check is marked failed and is not used."
)
h2("5.2 Safety limits and experiment runner")
para(
    "All simulations were run on the user's local Windows 11 computer under strict limits: CPU only, CUDA disabled; "
    "at most two numerical threads (OMP_NUM_THREADS, OPENBLAS_NUM_THREADS, MKL_NUM_THREADS and related variables set "
    "to 2); below-normal process priority set before NumPy is imported; at least 8.0 GiB of available physical RAM "
    "checked before each case; at most 128 bath modes per reservoir; one worker process at a time; and a 60 s timeout "
    "per case. These limits are stricter than the archived original Q-Box configuration (4 GiB); the research runner "
    "enforces its own limits and does not depend on that configuration. The orchestrator "
    "src/simulation/run_experiments.py deduplicates cases, runs them sequentially through a fail-closed worker, and "
    "records timings and RAM in data/raw/case_index.json. The worker and solver validate the specification with the "
    "standard library only and enforce the 128-mode cap before NumPy/SciPy import or stiffness-matrix allocation; "
    "non-integer, boolean, out-of-range, and non-finite parameters are refused. Two distinct one-job mechanisms "
    "protect the numerical entry points. In-process thread synchronization: run_experiments.py holds a non-blocking "
    "threading.Lock so one orchestrator process cannot launch two workers at once. Cross-process exclusive OS lock: "
    "the worker entry point (worker_case.py) and the independent validation entry point (independent_validation.py) "
    "acquire the same non-blocking OS-level exclusive lock on .runtime/numerical_job.lock before any numerical work "
    "or NumPy/SciPy import. On Windows the lock is an exclusive byte-range lock through msvcrt; on POSIX it is "
    "fcntl.flock. If another process owns the lock, the new process refuses with exit code 7 and does not import "
    "NumPy/SciPy or allocate matrices. The operating system releases the lock when the process exits or crashes, "
    "and the lock file is kept. Only Windows 11 was tested; the POSIX path is implemented but untested. The lock "
    "coordinates only code that takes the same lock through these package entry points; it does not constrain "
    "unrelated programs and cannot stop code that deliberately bypasses the entry points. The worker also starts "
    "its own 60 s watchdog timer in addition to the orchestrator subprocess timeout. The independent validation "
    "script applies the same priority, RAM, thread, GPU, and timeout preflight before numerical imports."
)

table(
    "T3",
    "Table 3. Safety limits and observed resource budget for the experiment run (36 unique cases).",
    ["Limit / quantity", "Enforced or observed value", "Comment"],
    [
        ["CPU only; no GPU", "CUDA_VISIBLE_DEVICES empty", "No GPU use"],
        ["Numerical threads", "max 2", "Environment variables set by runner"],
        ["Process priority", "below normal", "Set in worker before NumPy import"],
        ["Available RAM before each case", ">= 8.0 GiB (observed {:.2f} to {:.2f} GiB)".format(min(ram), max(ram)), "Stricter than original 4 GiB config"],
        ["Timeout per simulation", "60 s", "Orchestrator timeout plus worker watchdog"],
        ["Bath modes per reservoir", "max 128", "Enforced before matrix allocation"],
        ["Concurrency", "1 worker process", "Sequential loop; in-process thread lock plus cross-process OS lock; exit 7 on contention"],
        ["Cases run", "{} unique ({} listed, {} aliases)".format(n_cases, n_cases + n_alias, n_alias), "All status ok"],
        ["Total wall time", "{:.2f} s".format(total_wall_s), "{} to {}".format(index["started_utc"], index["finished_utc"])],
        ["Max single-case wall time", "{:.3f} s".format(max_wall), "Includes interpreter start and safety checks"],
        ["Max in-process compute time", "{:.4f} s".format(max_compute), "From convergence table"],
        ["Max peak working set", "{:.1f} MiB".format(max_peak), "From convergence table"],
    ],
    [1.85, 2.35, 2.3],
    note="Source: data/raw/case_index.json and results/convergence.csv. The research runner enforces its own 8 GiB safety limit.",
)

h2("5.3 Independent validation benchmarks")
para(
    "Four independent calculations were implemented in src/validation/independent_validation.py to check the "
    "finite-bath results without reusing the same discretization:"
)
bullet(
    "(a) Continuum-bath Matsubara sum. The continuum Ohmic self-energy of each reservoir is used in a Matsubara sum "
    "over imaginary frequencies, with an asymptotic tail correction. This gives an independent expression for the "
    "system covariance and deltaC. This benchmark "
    "uses the continuum limit only as a numerical reference; the production model is always finite-discretized. "
    "Symplectic eigenvalues are extracted from the eigenvalues of i Omega Sigma by value, with imaginary-residual "
    "and mode-count checks, and cross-checked against the canonical sqrt(Q) P sqrt(Q) eigenvalues for all three modes."
)
bullet(
    "(b) Alternative finite-bath discretization. The Ohmic integral is discretized on [0, infinity) with "
    "Gauss-Laguerre quadrature at n_b = 32, 64 and 128, which uses different nodes and weights from Gauss-Legendre "
    "on [0, 60]."
)
bullet(
    "(c) Fock-space exact diagonalization. Two coupled oscillators with no bath are diagonalized in a truncated Fock "
    "basis with N_basis = 8 per mode (dimension 64), and the thermal covariances Q and P are compared with the Gaussian "
    "result. This checks the covariance and convention algebra, not the finite-bath discretization."
)
bullet(
    "(d) Analytic limits. For the high-temperature check, the deviation of the finite-bath system covariance C from "
    "the classical limit obeys C - C_classical = (beta/24)(omega_0 I + A_0/omega_0) + O(beta^2) to leading order, with "
    "A_0 = K_sys + diag((2/pi) eta cutoff). This is checked against numerics, together with symmetry under equal "
    "couplings and under end-site exchange, the zero-coupling limit, and weak-coupling linear scaling."
)

para(
    "Symplectic eigenvalues are defined with the symplectic form Omega and the covariance Sigma = diag(Q, P) in Eq. (16):"
)
eq_matrix(r"\Omega =", [["0", r"\mathrm{I}"], [r"-\mathrm{I}", "0"]], 16)

table(
    "T4",
    "Table 4. Error budget and tolerances used for the quantitative claims in this manuscript.",
    ["Source / check", "Tolerance or observed size", "Where reported"],
    [
        ["Baseline reproduction tolerance", "abs 1e-12 + rel 1e-9", "baseline_reproduction.json"],
        ["Baseline reproduction observed", "max abs diff 0.0 (12/12 passed)", "Table 6"],
        ["Convergence 96 to 128, chain", "max rel {}; deltaC_13 rel {}".format(sci(get(rc128, "rel_diff_max_abs_offdiagonal_deltaC"), 2), sci(get(rc128, "rel_diff_deltaC_13"), 2)), "Table 8"],
        ["Convergence 96 to 128, triangle", "max rel {}; deltaC_12 rel {}".format(sci(get(rt128, "rel_diff_max_abs_offdiagonal_deltaC"), 2), sci(get(rt128, "rel_diff_deltaC_12"), 2)), "Table 8"],
        ["n_b = 128 vs continuum Matsubara", "max abs diff in max|deltaC| = {} (chain), {} (triangle)".format(sci(d128_c, 2), sci(d128_t, 2)), "Table 14"],
        ["Gauss-Laguerre n_b = 128 vs continuum", "max abs diff = {} (chain), {} (triangle)".format(sci(glag128_c, 2), sci(glag128_t, 2)), "Table 14"],
        ["Fock diagonalization vs Gaussian", "Q max diff {}; P max diff {}; truncation population {}".format(sci(fock["max_abs_Q_diff"], 2), sci(fock["max_abs_P_diff"], 2), sci(fock["truncation_high_level_population"], 2)), "Table 15"],
        ["High-T expansion relative error (beta = 0.001)", "{} (chain), {} (triangle)".format(sci(ht["chain"]["max_abs_deltaC_analytic_relative_error"], 2), sci(ht["triangle"]["max_abs_deltaC_analytic_relative_error"], 2)), "Table 15"],
        ["Symmetry residual (equal eta)", "{} (chain), {} (triangle)".format(sci(sym["chain_symmetric_eta"]["max_pair_difference"], 2), sci(sym["triangle_symmetric_eta"]["max_pair_difference"], 2)), "Table 15"],
        ["Weak-coupling linearity (s = 0.125 to 1)", "ratio max|deltaC|/s changes by {:.2f}%".format(100 * weak_drop), "Table 15"],
        ["Counterterm quadrature difference", "{} at all n_b (nu_max truncation)".format(sci(get(C[("chain", 16)], "counterterm_relative_difference_max"), 2)), "Table 7 note"],
    ],
    [2.15, 2.85, 1.5],
)

# ----------------------------------------------------------------------------
# 6 Experiments
# ----------------------------------------------------------------------------

h1("6. Computational Experiments")
para(
    "Six experiment families were run, giving 36 unique cases after deduplication (46 listed entries, 10 aliases). "
    "All use the model and safety limits of Section 5."
)
bullet("Convergence scan: chain and triangle at n_b in {16, 32, 64, 96, 128}, moderate asymmetry eta = (0.01, 0.04, 0.08), "
       "beta = 2, protocol A spring kappa = 0.15.")
bullet("Topology comparison: chain and triangle at n_b = 96 under three protocols: A equal edge coupling (kappa = 0.15); "
       "B1 equal total edge spring (chain kappa = 0.225, triangle 0.15, total 0.45); B2 equal interaction Frobenius norm "
       "(chain kappa = 0.2012461, triangle 0.15).")
bullet("Temperature scan: beta in {0.5, 1, 2, 4, 8} at n_b = 96 for both topologies.")
bullet("Asymmetry scan: symmetric, moderate and strong eta patterns at fixed total 0.13, beta = 2, n_b = 96.")
bullet("Coupling-strength scan: global scale s in {0, 0.25, 0.5, 1, 2} applied to eta, at n_b = 96 for both topologies.")
bullet("Robustness: coupling scales s in {0.5, 1, 2} repeated at n_b = 64 to confirm that the scaling conclusion does not "
       "depend on the largest bath size.")

table(
    "T5",
    "Table 5. Experiment matrix. Fixed parameters unless stated: omega_0 = 1, cutoff = 6, nu_max = 60, beta = 2, moderate eta = (0.01, 0.04, 0.08), kappa = 0.15, Gauss-Legendre quadrature.",
    ["Family", "Topologies", "Varied parameter", "Values", "n_b", "Rows in results"],
    [
        ["Convergence", "chain, triangle", "bath modes n_b", "16, 32, 64, 96, 128", "16-128", "10 (convergence.csv)"],
        ["Topology A", "chain, triangle", "none (equal kappa)", "kappa = 0.15", "96", "2 (topology_comparison.csv)"],
        ["Topology B1", "chain, triangle", "kappa at fixed sum", "0.225 (chain), 0.15 (triangle)", "96", "2 (topology_comparison.csv)"],
        ["Topology B2", "chain, triangle", "kappa at fixed ||K_int||_F", "0.2012461 (chain), 0.15 (triangle)", "96", "2 (topology_comparison.csv)"],
        ["Temperature", "chain, triangle", "beta", "0.5, 1, 2, 4, 8", "96", "10 (sensitivity_analysis.csv)"],
        ["Asymmetry", "chain, triangle", "eta pattern at fixed sum 0.13", "symmetric, moderate, strong", "96", "6 (sensitivity_analysis.csv)"],
        ["Coupling scale", "chain, triangle", "global factor s on eta", "0, 0.25, 0.5, 1, 2", "96", "10 (sensitivity_analysis.csv)"],
        ["Robustness", "chain, triangle", "global factor s on eta", "0.5, 1, 2", "64", "6 (sensitivity_analysis.csv)"],
    ],
    [1.0, 1.05, 1.25, 1.65, 0.6, 1.35],
)

# ----------------------------------------------------------------------------
# 7 Results
# ----------------------------------------------------------------------------

h1("7. Results")
h2("7.1 Baseline reproduction")
para(
    "The new package reproduces the archived original 32-mode run with "
    f"max_abs_diff = {base['max_abs_diff']} over {base_n}/{base_n} comparisons "
    f"(all_passed = {base_pass}). Table 6 lists the comparison. The tolerance was abs 1e-12 plus rel 1e-9 times the "
    "original magnitude. Because the standalone solver implements the same equations and uses the same inputs, the agreement is exact to double precision. "
    "The archived summary is stored in data/reference/archived_baseline_summary.json."
)

base_rows = []
for r in base["comparison_table"]:
    base_rows.append([r["topology"], r["observable"], sci(r["original"], 6), sci(r["reproduced"], 6),
                      sci(r["abs_diff"], 2), "yes" if r["passed"] else "no"])
table(
    "T6",
    "Table 6. Reproduction of the archived original 32-mode baseline (12 comparisons).",
    ["Topology", "Observable", "Original", "Reproduced", "Abs diff", "Passed"],
    base_rows,
    [0.7, 2.05, 1.1, 1.1, 0.7, 0.55],
)

h2("7.2 Bath-discretization convergence")
para(
    "Table 7 lists the convergence scan. At n_b = 16 the lowest bath mode is nu_1 = {:.4f}, and lambda_min(K_full) = "
    "{:.4f}; both decrease rapidly with n_b, reaching nu_1 = {:.5f} and lambda_min(K_full) = {:.3e} at n_b = 128. "
    "The ratio lambda_min(K_full)/nu_1^2 approaches 1 as n_b increases but is not exactly 1 at finite n_b: it is "
    "{:.5f} (chain) and {:.5f} (triangle) at n_b = 16, {:.5f} and {:.5f} at n_b = 96, and {:.5f} and {:.5f} at "
    "n_b = 128. Thus lambda_min(K_full) is dominated by nu_1^2 but retains a finite-n_b coupling correction that "
    "vanishes as n_b grows, consistent with Section 4.3. The "
    "Schur-complement minimum eigenvalue stays at 1.0 (K_sys has unit diagonal and eigenvalues above 0.7), and the "
    "minimum system symplectic eigenvalue is 0.6037 (chain) and 0.6016 (triangle), well above 0.5. Thus the physical "
    "state is stable at every n_b, even when lambda_min(K_full) is small.".format(
        get(c16, "lowest_bath_frequency"), get(c16, "min_full_stiffness_eigenvalue"),
        get(c128, "lowest_bath_frequency"), get(c128, "min_full_stiffness_eigenvalue"),
        ratio_c16, ratio_t16, ratio_c96, ratio_t96, ratio_c128, ratio_t128))
conv_rows = []
for topo_name, n in (("chain", 16), ("chain", 32), ("chain", 64), ("chain", 96), ("chain", 128),
                     ("triangle", 16), ("triangle", 32), ("triangle", 64), ("triangle", 96), ("triangle", 128)):
    r = C[(topo_name, n)]
    conv_rows.append([topo_name, str(n), r["total_coordinates"], sci(get(r, "lowest_bath_frequency"), 3),
                      sci(get(r, "min_full_stiffness_eigenvalue"), 3),
                      "{:.6f}".format(get(r, "min_schur_complement_eigenvalue")),
                      "{:.6f}".format(symp(r)),
                      sci(max_off(r), 4), sci(frob(r), 4)])
table(
    "T7",
    "Table 7. Convergence scan versus bath modes per reservoir n_b. All 11 internal checks pass in every row; max|imag deltaC| = 0. The counterterm quadrature difference is 4.54e-5 at all n_b (finite nu_max tail), identical across rows.",
    ["Topology", "n_b", "Coords", "nu_1", "lambda_min K_full", "min Schur", "min symplectic", "max|deltaC_ij|", "||deltaC||_F"],
    conv_rows,
    [0.62, 0.4, 0.5, 0.72, 0.88, 0.68, 0.8, 0.95, 0.85],
)

para(
    "Table 8 gives the relative changes between successive n_b. From 16 to 32 the dominant shifts change by about "
    f"{sci(get(RC[('chain', 32)], 'rel_diff_max_abs_offdiagonal_deltaC'), 2)} (chain) and {sci(get(RC[('triangle', 32)], 'rel_diff_max_abs_offdiagonal_deltaC'), 2)} "
    f"(triangle). From 32 to 64 the change is already {sci(get(RC[('chain', 64)], 'rel_diff_max_abs_offdiagonal_deltaC'), 2)} and {sci(get(RC[('triangle', 64)], 'rel_diff_max_abs_offdiagonal_deltaC'), 2)}. "
    f"Between 96 and 128 the maximum off-diagonal shift changes by {sci(get(rc128, 'rel_diff_max_abs_offdiagonal_deltaC'), 2)} "
    f"(chain) and {sci(get(rt128, 'rel_diff_max_abs_offdiagonal_deltaC'), 2)} (triangle), and the symplectic eigenvalue "
    "changes by less than 5e-13. The largest relative change is the small chain endpoint pair deltaC_13: "
    f"{sci(get(rc128, 'rel_diff_deltaC_13'), 2)}, an absolute change of about 2.2e-13 because deltaC_13 is about 1.5e-6. "
    "Between 64 and 96 the maximum shift changes by 1.94e-9 (chain) and 3.39e-9 (triangle), and the largest relative "
    "change is again chain deltaC_13 at 1.48e-8. Convergence is therefore at or below 3.4e-9 for the maximum shift "
    f"at n_b = 96, and at or below {sci(d5_bound, 2)} for every off-diagonal entry at n_b = 128 except the tiny chain deltaC_13 "
    "(1.49e-7 relative, 2.2e-13 absolute)."
)

rel_rows = []
obs = [("rel_diff_max_abs_offdiagonal_deltaC", "max|deltaC_ij|"),
       ("rel_diff_deltaC_12", "deltaC_12"),
       ("rel_diff_deltaC_13", "deltaC_13"),
       ("rel_diff_deltaC_23", "deltaC_23"),
       ("rel_diff_deltaC_frobenius_norm", "||deltaC||_F"),
       ("rel_diff_min_system_symplectic_eigenvalue", "min symplectic")]
for topo_name in ("chain", "triangle"):
    for key, label in obs:
        rel_rows.append([topo_name, label, sci(get(RC[(topo_name, 32)], key), 2),
                         sci(get(RC[(topo_name, 64)], key), 2),
                         sci(get(RC[(topo_name, 96)], key), 2),
                         sci(get(RC[(topo_name, 128)], key), 2)])
table(
    "T8",
    "Table 8. Relative change of observables between successive bath sizes: |x(n_b) - x(n_b/2)| / |x(n_b)|.",
    ["Topology", "Observable", "16 to 32", "32 to 64", "64 to 96", "96 to 128"],
    rel_rows,
    [0.75, 1.6, 1.05, 1.05, 1.05, 1.05],
)

figure("fig1_convergence_deltaC.png",
       "Figure 1. Convergence of the bath-induced equilibrium covariance shifts with bath discretization at beta = 2. (a) Chain and (b) Triangle. Markers are finite-bath Gauss-Legendre values of deltaC_12, deltaC_13 and deltaC_23 versus n_b on a logarithmic axis; lines are the continuum Matsubara benchmark. All three pairs converge to the continuum value; the smallest shift, chain deltaC_13 (about 1.5e-6), has the largest relative discretization error at n_b = 16.")
figure("fig2_convergence_stability.png",
       f"Figure 2. Discretization dependence of the stability indicators at beta = 2. Left panel: minimum system symplectic eigenvalue nu_min versus n_b, with the ground-state uncertainty bound 0.5; it stays near 0.60 for both topologies. Right panel: minimum eigenvalue of the full stiffness matrix K_full, which is dominated by nu_1^2, the square of the lowest bath quadrature mode (ratio lambda_min(K_full)/nu_1^2 = {ratio_c16:.4f} chain and {ratio_t16:.4f} triangle at n_b = 16, rising to {ratio_c128:.4f} and {ratio_t128:.4f} at n_b = 128); it falls roughly as n_b^{{-4}}. lambda_min(K_full) is therefore a quadrature diagnostic, not a system stability indicator.")

h2("7.3 Topology comparison under fair normalization")
para(
    "A triangle has three edges while a chain has two. Comparing them at equal edge spring kappa makes the triangle "
    "stiffer overall; comparing them at equal total spring or equal interaction norm requires a larger kappa in the "
    "chain. Table 9 reports all three protocols. Under protocol A (kappa = 0.15), the two topologies are close in "
    f"aggregate size: max|deltaC_ij| differs by {pct(TR['A_equal_edge_coupling']['max_abs_offdiagonal_deltaC'])} and the "
    f"Frobenius norm by {pct(TR['A_equal_edge_coupling']['deltaC_frobenius_norm'])} (triangle minus chain). However, the "
    f"pair pattern is different: deltaC_13 is {get(A_tri, 'deltaC_13') / get(A_chain, 'deltaC_13'):.1f} times larger in "
    "the triangle because sites 1 and 3 are directly connected. Under protocol B1 (equal total edge spring 0.45), the "
    f"chain has larger max|deltaC_ij| by {abs(TR['B1_equal_total_edge_spring']['max_abs_offdiagonal_deltaC']) * 100:.2f}% "
    f"and larger ||deltaC||_F by {abs(TR['B1_equal_total_edge_spring']['deltaC_frobenius_norm']) * 100:.2f}%. Under "
    f"protocol B2 (equal interaction Frobenius norm), the chain is larger by "
    f"{abs(TR['B2_equal_interaction_frobenius_norm']['max_abs_offdiagonal_deltaC']) * 100:.2f}% in max|deltaC_ij| and by "
    f"{abs(TR['B2_equal_interaction_frobenius_norm']['deltaC_frobenius_norm']) * 100:.2f}% in ||deltaC||_F. In both fair "
    "protocols the aggregate Frobenius difference is below 1%, while the maximum entry difference is 25% to 32%. The "
    "symplectic eigenvalue is 1.8% to 2.7% larger in the triangle in B1 and B2. The honest conclusion is that topology "
    "changes the pattern and the largest local entry, but not the overall size of the covariance response once the "
    "coupling budget is fixed fairly."
)

topo_rows = []
for proto, short in (("A_equal_edge_coupling", "A: equal kappa"), ("B1_equal_total_edge_spring", "B1: equal total spring"),
                     ("B2_equal_interaction_frobenius_norm", "B2: equal ||K_int||_F")):
    for topo_name in ("chain", "triangle"):
        r = T[(proto, topo_name)]
        topo_rows.append([short, topo_name, "{:.4f}".format(float(r["spring_coupling"])), sci(get(r, "deltaC_12"), 4),
                          sci(get(r, "deltaC_13"), 4), sci(get(r, "deltaC_23"), 4),
                          sci(max_off(r), 4), sci(frob(r), 4), "{:.6f}".format(symp(r))])
table(
    "T9",
    "Table 9. Topology comparison under three coupling protocols at n_b = 96, beta = 2 and moderate asymmetry eta = (0.01, 0.04, 0.08). Protocol A uses equal kappa; B1 equal total edge spring; B2 equal interaction Frobenius norm.",
    ["Protocol", "Topology", "kappa", "deltaC_12", "deltaC_13", "deltaC_23", "max |deltaC_ij|", "||deltaC||_F", "min symplectic"],
    topo_rows,
    [0.90, 0.85, 0.48, 0.78, 0.78, 0.78, 1.00, 0.85, 0.90],
)

trel_rows = []
for proto, short in (("A_equal_edge_coupling", "A: equal kappa"), ("B1_equal_total_edge_spring", "B1: equal total spring"),
                     ("B2_equal_interaction_frobenius_norm", "B2: equal ||K_int||_F")):
    d = TR[proto]
    trel_rows.append([short,
                      pct(d["max_abs_offdiagonal_deltaC"]),
                      pct(d["deltaC_frobenius_norm"]),
                      pct(d["deltaC_12"]), pct(d["deltaC_13"]), pct(d["deltaC_23"]),
                      pct(d["min_system_symplectic_eigenvalue"])])
table(
    "T10",
    "Table 10. Relative topology difference (triangle minus chain) / chain in percent for each protocol. Large positive values for deltaC_13 reflect the direct 1-3 edge of the triangle, not a larger total response.",
    ["Protocol", "max|deltaC_ij|", "||deltaC||_F", "deltaC_12", "deltaC_13", "deltaC_23", "min symplectic"],
    trel_rows,
    [1.5, 1.0, 0.95, 0.85, 0.9, 0.85, 1.05],
)

figure("fig3_topology_comparison.png",
       "Figure 3. Pair-resolved bath-induced correlations under fair topology normalization (n_b = 96, beta = 2). Bars show |deltaC_12|, |deltaC_13| and |deltaC_23| for chain and triangle under protocol A (equal edge kappa = 0.15), B1 (equal total edge spring) and B2 (equal interaction Frobenius norm), on a logarithmic axis. The direct 1-3 edge makes deltaC_13 large in the triangle; under B1 and B2 the chain has the larger maximum entry (deltaC_23) while the overall size stays close.")

h2("7.4 Temperature dependence")
TM = {(r["topology"], r["parameter_value"]): r for r in S["temperature_beta"]}
para(
    "Table 11 shows the temperature scan. The bath-induced shift is non-monotonic in beta: it grows from beta = 0.5 "
    f"({sci(max_off(TM[('chain', '0.5')]), 2)} for the chain) to a maximum at beta = 4 "
    f"({sci(max_off(TM[('chain', '4.0')]), 2)}), then decreases at beta = 8 "
    f"({sci(max_off(TM[('chain', '8.0')]), 2)}). At beta = 0.5 the shift is smaller because "
    "thermal fluctuations are large and the relative effect of the bath on the covariance is reduced; at large beta the "
    "system approaches its ground state and the relative covariance shift falls again. The minimum symplectic eigenvalue "
    "decreases toward 0.5 as beta increases (0.5015 for the chain at beta = 8), which is expected as the state becomes "
    "purer. At beta = 8 the chain deltaC_13 changes sign (to -3.11e-6) while the triangle deltaC_13 stays positive, a "
    "qualitative topology difference in the weak thermal regime."
)
temp_rows = []
for r in S["temperature_beta"]:
    temp_rows.append([r["parameter_value"], r["topology"], sci(get(r, "deltaC_12"), 3), sci(get(r, "deltaC_13"), 3),
                      sci(get(r, "deltaC_23"), 3), sci(max_off(r), 3), sci(frob(r), 3),
                      "{:.4f}".format(symp(r))])
table(
    "T11",
    "Table 11. Temperature scan at n_b = 96, protocol A (kappa = 0.15), moderate asymmetry eta = (0.01, 0.04, 0.08).",
    ["beta", "Topology", "deltaC_12", "deltaC_13", "deltaC_23", "max|deltaC_ij|", "||deltaC||_F", "min symplectic"],
    temp_rows,
    [0.5, 0.72, 0.92, 0.92, 0.92, 0.95, 0.85, 0.78],
)

figure("fig4_temperature.png",
       "Figure 4. Temperature dependence of the bath-induced covariance shifts at n_b = 96. (a) Chain and (b) Triangle. Markers show |deltaC_12|, |deltaC_13| and |deltaC_23| versus inverse temperature beta on a logarithmic axis. All pairs reach a maximum near beta = 4 and decrease at beta = 8. In the chain deltaC_13 changes sign at beta = 8 (Table 11); in the triangle it stays positive.")

h2("7.5 Asymmetry of bath coupling")
para(
    "Table 12 compares symmetric, moderate and strong asymmetry at fixed total coupling sum eta = 0.13. With symmetric "
    "coupling the triangle has full permutation symmetry, so all three pair shifts are equal within 4e-13 "
    "(8.34356e-5 each). The chain has only the reflection symmetry 1<->3, so deltaC_12 = deltaC_23 = 8.34356e-5 "
    "within 4e-13 (difference 2.7e-14), while the endpoint pair deltaC_13 = 1.499e-6 is distinct and much smaller; "
    "the chain does not have full permutation symmetry. With moderate asymmetry the central site 2 is coupled more strongly (eta_2 = 0.04), so the pairs "
    "involving site 2 dominate: chain deltaC_23 = 1.153e-4 vs deltaC_12 = 4.81e-5, and the endpoint pair deltaC_13 is "
    "only 1.50e-6. Strong asymmetry (eta_3 = 0.09, eta_1 = 0.005) further suppresses deltaC_12 (to 3.85e-5) and "
    "increases deltaC_23 (to 1.20e-4). The asymmetric environment redistributes which pairs carry the largest "
    "correlation but does not change the sign of the shifts. In the triangle, the direct 1-3 edge keeps deltaC_13 "
    "large (9.10e-5 at strong asymmetry) even when site 1 is weakly coupled."
)
asym_rows = []
for r in S["bath_asymmetry"]:
    eta_label = r["parameter_value"]
    eta_txt = "({:.4f}, {:.4f}, {:.4f})".format(get(r, "eta_1"), get(r, "eta_2"), get(r, "eta_3"))
    asym_rows.append([eta_label, eta_txt, r["topology"], sci(get(r, "deltaC_12"), 3), sci(get(r, "deltaC_13"), 3),
                      sci(get(r, "deltaC_23"), 3), sci(max_off(r), 3), sci(frob(r), 3)])
table(
    "T12",
    "Table 12. Bath-asymmetry scan at fixed sum eta = 0.13, n_b = 96, beta = 2, protocol A (kappa = 0.15).",
    ["Pattern", "eta_1, eta_2, eta_3", "Topology", "deltaC_12", "deltaC_13", "deltaC_23", "max|deltaC_ij|", "||deltaC||_F"],
    asym_rows,
    [0.65, 1.45, 0.65, 0.88, 0.88, 0.88, 0.92, 0.82],
)

figure("fig5_asymmetry.png",
       "Figure 5. Effect of bath-coupling asymmetry at fixed total coupling sum(eta_i) = 0.13 (n_b = 96, beta = 2). (a) Chain and (b) Triangle. Grouped bars show |deltaC_12|, |deltaC_13| and |deltaC_23| for symmetric (0.0433, 0.0433, 0.0433), moderate (0.01, 0.04, 0.08) and strong (0.005, 0.035, 0.09) patterns on a logarithmic axis. Asymmetry redistributes which pairs carry the largest shift; in the triangle the direct 1-3 edge keeps |deltaC_13| large.")

h2("7.6 Coupling strength")
CS = {(r["topology"], r["parameter_value"]): r for r in S["coupling_strength_n96"]}
para(
    "Table 13 reports the global coupling scale s at n_b = 96. For the chain, max|deltaC_ij| equals 2.910036e-5 at "
    "s = 0.25, 1.152976e-4 at s = 1 and 2.277153e-4 at s = 2. The ratio max|deltaC_ij|/s is therefore "
    f"{cp_ratio['0.25']:.4e} at s = 0.25, {cp_ratio['1.0']:.4e} at s = 1 and {cp_ratio['2.0']:.4e} at s = 2; "
    f"from s = 0.25 to s = 2 it falls by {cp_drop:.2f}% relative to the s = 0.25 value. The response is therefore "
    "linear in the coupling to within about 2.2% between s = 0.25 and s = 2. The same holds for the triangle: the ratio "
    f"is {tr_ratio['0.25']:.4e} at s = 0.25, {tr_ratio['1.0']:.4e} at s = 1 and {tr_ratio['2.0']:.4e} at s = 2 "
    f"({tr_drop:.2f}% change from s = 0.25 to s = 2). At s = 0 all shifts are exactly zero and the covariance equals the "
    "bare covariance. The n_b = 64 robustness scan reproduces the n_b = 96 values closely: for max|deltaC_ij| the "
    f"absolute difference is {min(d3_abs):.2e} to {max(d3_abs):.2e}, and the relative difference normalised by the "
    f"n_b = 96 value is {min(d3_rel):.2e} to {max(d3_rel):.2e}. The largest relative difference among the individual "
    f"pair entries is {_d3_pair_max[0]:.2e} for {_d3_pair_max[1]} {_d3_pair_max[2]} at s = {_d3_pair_max[3]} "
    f"(absolute difference {_d3_pair_max[4]:.2e}), so the scaling conclusion does not depend on bath size."
)
coup_rows = []
for r in S["coupling_strength_n96"]:
    s = get(r, "parameter_value")
    ratio = max_off(r) / s if s != 0 else float("nan")
    coup_rows.append([r["parameter_value"], r["topology"], sci(max_off(r), 4), sci(frob(r), 4),
                      "n/a" if s == 0 else "{:.4e}".format(ratio), "{:.5f}".format(symp(r))])
for r in S["coupling_strength_n64_robustness"]:
    s = get(r, "parameter_value")
    ratio = max_off(r) / s
    coup_rows.append([r["parameter_value"] + " (n_b=64)", r["topology"], sci(max_off(r), 4), sci(frob(r), 4),
                      "{:.4e}".format(ratio), "{:.5f}".format(symp(r))])
table(
    "T13",
    "Table 13. Global coupling-strength scan: eta scaled by s (default s = 1, eta = (0.01, 0.04, 0.08)). n_b = 96 for the first ten rows and n_b = 64 for the robustness rows.",
    ["s", "Topology", "max|deltaC_ij|", "||deltaC||_F", "max|deltaC_ij| / s", "min symplectic"],
    coup_rows,
    [0.85, 0.72, 1.05, 0.95, 1.15, 0.88],
)

figure("fig6_coupling_strength.png",
       "Figure 6. System-bath coupling strength dependence and discretization robustness (beta = 2). (a) Chain and (b) Triangle. Markers show max|deltaC_ij| versus coupling scale s at n_b = 96; crosses show n_b = 64; the dashed line is a linear guide through the origin. The near-linear growth shows coupling scaling to about 2.2%, and the n_b = 64 and n_b = 96 points nearly coincide.")

h2("7.7 Independent validation")
para(
    "Table 14 compares the finite-bath results with the independent continuum Matsubara benchmark and the alternative "
    f"Gauss-Laguerre discretization; Table 15 reports the analytic limits, symmetry checks and Fock-space diagonalization. At n_b = 128 the Gauss-Legendre finite-bath result "
    f"differs from the continuum benchmark by at most {sci(d128_max, 2)} in max|deltaC_ij| (chain {sci(d128_c, 2)}, "
    f"triangle {sci(d128_t, 2)}) and by {sci(max(d128_sym_c, d128_sym_t), 2)} in the minimum symplectic eigenvalue. "
    "The continuum symplectic spectrum is [0.603707, 0.638442, 0.663922] for the chain and [0.601561, 0.606365, "
    "0.663469] for the triangle; the minimum values are unchanged by the corrected extraction. The "
    f"Gauss-Laguerre discretization converges to the same continuum value (max difference {sci(glag128_max, 2)} at "
    f"n_b = 128), and the two discretizations agree with each other to {sci(abs(get(C[('chain', 128)], 'max_abs_offdiagonal_deltaC') - glag['chain_n128']['max_abs_offdiagonal_deltaC']), 2)} "
    "(chain) and "
    f"{sci(abs(get(C[('triangle', 128)], 'max_abs_offdiagonal_deltaC') - glag['triangle_n128']['max_abs_offdiagonal_deltaC']), 2)} "
    f"(triangle). Fock-space diagonalization with a basis of 8 levels per mode matches the Gaussian Q and P to "
    f"{sci(fock['max_abs_Q_diff'], 2)} and {sci(fock['max_abs_P_diff'], 2)} with truncation population "
    f"{sci(fock['truncation_high_level_population'], 2)}."
)
val_rows = [
    ["continuum Matsubara", "chain", "inf", sci(cont_c["max_abs_offdiagonal_deltaC"], 5), "{:.6f}".format(cont_c["min_symplectic_eigenvalue"]), "-"],
    ["continuum Matsubara", "triangle", "inf", sci(cont_t["max_abs_offdiagonal_deltaC"], 5), "{:.6f}".format(cont_t["min_symplectic_eigenvalue"]), "-"],
]
for n in (32, 64, 128):
    for topo_name in ("chain", "triangle"):
        g = glag[f"{topo_name}_n{n}"]
        cc = cont_c if topo_name == "chain" else cont_t
        val_rows.append(["Gauss-Laguerre", topo_name, str(n), sci(g["max_abs_offdiagonal_deltaC"], 5),
                         "{:.6f}".format(g["min_symplectic_eigenvalue"]),
                         sci(abs(g["max_abs_offdiagonal_deltaC"] - cc["max_abs_offdiagonal_deltaC"]), 2)])
for topo_name in ("chain", "triangle"):
    n = 128
    r = C[(topo_name, n)]
    cc = cont_c if topo_name == "chain" else cont_t
    val_rows.append(["Gauss-Legendre (this work)", topo_name, str(n), sci(max_off(r), 5), "{:.6f}".format(symp(r)),
                     sci(abs(max_off(r) - cc["max_abs_offdiagonal_deltaC"]), 2)])
table(
    "T14",
    "Table 14. Independent validation: continuum Matsubara benchmark, alternative Gauss-Laguerre finite-bath discretization, and the Gauss-Legendre results of this work. Last column is the absolute difference in max|deltaC_ij| from the continuum benchmark.",
    ["Method", "Topology", "n_b", "max|deltaC_ij|", "min symplectic", "Abs diff vs continuum"],
    val_rows,
    [1.55, 0.68, 0.42, 1.0, 0.85, 1.2],
)

para(
    "Table 15 lists the remaining analytic and limiting checks. For the high-temperature check (deviation of the "
    "finite-bath system covariance C from its classical limit), the leading expansion has relative error "
    f"{sci(ht['chain']['max_abs_deltaC_analytic_relative_error'], 2)} (chain) and {sci(ht['triangle']['max_abs_deltaC_analytic_relative_error'], 2)} "
    f"(triangle) at beta = 0.001, and {sci(ht2['chain']['max_abs_deltaC_analytic_relative_error'], 2)} and "
    f"{sci(ht2['triangle']['max_abs_deltaC_analytic_relative_error'], 2)} at beta = 0.01, consistent with the expected "
    "leading-order truncation. With symmetric couplings the triangle pair differences are below 4e-13 (full permutation "
    "symmetry), and in the chain the reflection-related pair deltaC_12 = deltaC_23 to 3.3e-13 while deltaC_13 is "
    "distinct. Swapping the two end baths "
    f"maps deltaC_12 to deltaC_23 with residual {sci(sym['chain_eta_swap']['swap_residual_12_23'], 2)} while deltaC_13 is "
    f"invariant to {sci(sym['chain_eta_swap']['swap_residual_13_same'], 2)}. At zero coupling deltaC is exactly zero and "
    "Q and P equal the bare values. In the independent Gauss-Laguerre check, the ratio max|deltaC|/s changes by "
    "1.11% between s = 0.125 and s = 1."
)
checks_rows = [
    ["High-T leading expansion, beta = 0.001", "Rel. error in max|C - C_classical|", "{} (chain), {} (triangle)".format(sci(ht["chain"]["max_abs_deltaC_analytic_relative_error"], 2), sci(ht["triangle"]["max_abs_deltaC_analytic_relative_error"], 2)), "pass"],
    ["High-T leading expansion, beta = 0.01", "Rel. error in max|C - C_classical|", "{} (chain), {} (triangle)".format(sci(ht2["chain"]["max_abs_deltaC_analytic_relative_error"], 2), sci(ht2["triangle"]["max_abs_deltaC_analytic_relative_error"], 2)), "pass"],
    ["Symmetric eta, chain", "Max |deltaC_12 - deltaC_23| (reflection symmetry)", sci(sym["chain_symmetric_eta"]["max_pair_difference"], 2), "pass"],
    ["Symmetric eta, triangle", "Max pairwise difference (S3 symmetry)", sci(sym["triangle_symmetric_eta"]["max_pair_difference"], 2), "pass"],
    ["End-bath swap", "Residual deltaC_12 vs deltaC_23", sci(sym["chain_eta_swap"]["swap_residual_12_23"], 2), "pass"],
    ["End-bath swap", "Residual deltaC_13 invariance", sci(sym["chain_eta_swap"]["swap_residual_13_same"], 2), "pass"],
    ["Zero coupling", "max|deltaC|; Q, P difference", "0.0; 0.0 (chain and triangle)", "pass"],
    ["Weak-coupling scaling, s = 0.125 to 1 (Gauss-Laguerre)", "Relative drift of max|deltaC|/s", "{:.2f}%".format(100 * weak_drop), "pass"],
    ["Fock basis N = 8, dimension 64", "Q diff; P diff; truncation population", "{}; {}; {}".format(sci(fock["max_abs_Q_diff"], 2), sci(fock["max_abs_P_diff"], 2), sci(fock["truncation_high_level_population"], 2)), "pass"],
]
table(
    "T15",
    "Table 15. Analytic limits, symmetry checks, and Fock-space benchmark. All checks pass.",
    ["Check", "Quantity", "Result", "Status"],
    checks_rows,
    [1.55, 1.75, 1.85, 0.45],
)

figure("fig7_independent_validation.png",
       "Figure 7. Independent method residuals relative to the continuum Matsubara result (beta = 2). (a) Chain and (b) Triangle. The solid line shows |max|deltaC_ij| minus the continuum value| for the Gauss-Legendre finite bath (this work); squares show the independent Gauss-Laguerre finite bath; the dotted line marks the 1e-9 absolute tolerance. Both discretizations fall below 5e-11 at n_b = 128.")

# ----------------------------------------------------------------------------
# 8 Discussion, 9 Limitations, 10 Conclusion
# ----------------------------------------------------------------------------

h1("8. Discussion")
para(
    "The first main result is about numerical reliability. The archived 32-mode results are reproduced exactly by the "
    "standalone solver, so the formulation and implementation are internally consistent. The convergence scan shows that the maximum off-diagonal covariance "
    "shift changes by 1.94e-9 relative (chain) and 3.39e-9 (triangle) from n_b = 64 to 96, and by 1.33e-10 "
    "(chain) and 1.72e-9 (triangle) from n_b = 96 to 128; the small chain deltaC_13 has the largest relative "
    "change (1.49e-7, absolute 2.2e-13). The "
    "n_b = 128 finite-bath result agrees with an independent continuum calculation to 4.3e-11 absolute. The earlier "
    "apparent warning from min_full_stiffness_eigenvalue (values as small as 0.0067 at n_b = 32) is not a stability "
    "problem: it is dominated by the squared lowest quadrature node (the ratio approaches 1 as n_b grows), which "
    "necessarily decreases with n_b. The corrected "
    "diagnostics (Schur-complement minimum = 1.0 and symplectic minimum near 0.60) show that the physical state is "
    "well behaved at every bath size."
)
para(
    "The second main result is about topology. Under equal edge coupling the chain and triangle have almost the same "
    "aggregate response (differences below 1%), but the pair-resolved pattern is very different: the direct 1-3 edge "
    "makes deltaC_13 about 58 times larger in the triangle. Under fair coupling budgets the sign of the aggregate "
    "extreme reverses: the chain has a 25% to 32% larger maximum off-diagonal shift than the triangle, while the "
    "Frobenius norms remain within 1%. Thus a claim such as 'the triangle has stronger bath-induced correlations' is "
    "true only for the specific pair deltaC_13 at equal kappa, and false for the maximum entry when the total coupling "
    "budget is matched. Any topology claim must state the normalization explicitly."
)
para(
    "The third result is about parameters. The response is non-monotonic in temperature with a peak near beta = 4 in "
    "the tested range, asymmetric coupling redistributes correlations toward pairs involving strongly coupled sites, "
    "and the response is linear in the coupling strength to within about 2.2% over s = 0.25 to 2. These trends are "
    "consistent with the Gaussian equilibrium theory and with prior work on coupled harmonic systems with multiple "
    "baths " + cite("yeo2025") + ". The qualitative existence of bath-mediated equilibrium correlations is not new; "
    "what is new here is the quantitative convergence and normalization audit."
)

h1("9. Limitations")
para(
    "This study has clear limits. (i) The model is a finite-discretized Gaussian equilibrium Caldeira-Leggett model "
    "with three sites and three independent Ohmic baths. It does not treat non-Gaussian or anharmonic systems, "
    "non-Markovian time evolution, transport, or steady-state currents. (ii) It is not a Redfield or Lindblad "
    "calculation and not a continuum-bath solver; the continuum Matsubara sum is used only as an independent "
    "benchmark. (iii) Only a single set of bare frequencies (omega_0 = 1), cutoff = 6, and nu_max = 60 is explored; "
    "the counterterm has a residual quadrature difference of 4.54e-5 from the finite nu_max tail, which is constant "
    "across n_b and does not affect convergence or topology comparisons. (iv) The temperature grid is coarse (five "
    "points), so the reported peak near beta = 4 is a grid feature; the true peak may lie between grid points. "
    "(v) The Fock benchmark is a small two-oscillator check with no bath, so it checks covariance conventions but not "
    "the finite-bath discretization or a three-site Fock calculation. (vi) All results "
    "are numerical and were run on one Windows 11 machine under the stated safety limits; no laboratory data are "
    "involved. (vii) The literature audit verified bibliographic metadata, not the full text of every reference; the "
    "novelty position is based on the closest works identified and does not exclude other related literature. "
    "(viii) This research has not undergone peer review. See SCIENTIFIC_LIMITATIONS.md for the full list."
)

h1("10. Conclusion")
para(
    "We audited the Q-Box finite-bath Gaussian equilibrium formulation, implemented a standalone solver, and reproduced its archived 32-mode baseline exactly, "
    "and ran 36 safety-guarded cases covering convergence, topology, temperature, asymmetry and coupling strength. "
    "The numerical scheme converges: from n_b = 96 to 128 the maximum off-diagonal shift changes by 1.3e-10 relative "
    "(chain) and 1.7e-9 (triangle), every off-diagonal entry changes by at most 2.4e-9 relative except the tiny chain "
    "deltaC_13 (1.5e-7 relative, 2.2e-13 absolute), and at n_b = 128 the results agree with an independent continuum Matsubara "
    "benchmark to 4.3e-11 absolute. The original min_full_stiffness_eigenvalue diagnostic is not a stability measure; "
    "a corrected Schur-complement diagnostic is positive definite in all cases. Under equal edge springs chain and "
    "triangle differ by less than 1% in aggregate response, but deltaC_13 is about 58 times larger in the triangle; "
    "under equal total spring or equal interaction norm the chain has a 25% to 32% larger maximum off-diagonal shift "
    "while the Frobenius norms agree within 1%. Temperature dependence is non-monotonic with a peak near beta = 4, "
    "asymmetry redistributes pair correlations, and coupling scaling is linear to about 2.2%. All independent checks "
    "pass. The contribution is a reproducible benchmark and audit, not a new physical mechanism. Future work could "
    "extend the approach to larger networks, anharmonic sites, non-Ohmic spectral densities, and time-dependent "
    "protocols, and could compare with full counting-statistics or tensor-network simulations."
)

h1("Data and Code Reproducibility")
para(
    "The public repository contains all code, data, results, figures, literature metadata, environment files, tests "
    "and documents. The core solver is the standalone implementation src/simulation/standalone_solver.py; it does not "
    "require the external Q-Box V1 application. The archived 32-mode baseline summary is stored unmodified in "
    "data/reference/archived_baseline_summary.json. Main entry points: src/simulation/run_experiments.py (36 cases, "
    "about 24 s), src/validation/independent_validation.py (about 1 s), src/analysis/analyze.py (tables and figures), "
    "literature/build_literature.py, environment/collect_environment.py, tests/test_research_package.py and "
    "manuscript/build_manuscript.py. The environment was Python 3.12.10 with numpy 2.5.5, scipy 1.18.1, matplotlib "
    "3.11.2, python-docx 1.2.0, reportlab 5.2.0 and pillow 13.0.0 on Windows 11 (10.0.26300, AMD64); the exact "
    "package list is in environment/requirements-lock.txt and pyproject.toml. The original Q-Box V1 application is "
    "not included and was not modified; the standalone solver reproduces the archived baseline exactly. File hashes "
    "are in environment/checksums_sha256.txt. Step-by-step commands and expected outputs are in REPRODUCIBILITY.md. "
    "All results in this manuscript come from the files in results/, data/processed/ and figures/. Table 1 is a "
    "narrative summary of the cited primary works; the detailed literature matrix and BibTeX database are GitHub-only "
    "and are not included in the Zenodo archive, so rebuilding the reference list from the Zenodo archive requires "
    "those files from the GitHub repository."
)

# ----------------------------------------------------------------------------
# References
# ----------------------------------------------------------------------------

h1("References")
ref_lines = []
for i, r in enumerate(literature, start=1):
    parts = [f"[{i}] {r['authors']} ({r['year']}). {r['title']}."]
    venue = r.get("journal", "").strip()
    vol = r.get("volume", "").strip()
    pages = r.get("pages", "").strip()
    if venue:
        s = venue
        if vol:
            s += f", {vol}"
        if pages:
            s += f", {pages}"
        parts.append(s + ".")
    doi = r.get("doi", "").strip()
    if doi:
        parts.append(f"DOI: {doi}.")
    ref_lines.append(" ".join(parts))
for line in ref_lines:
    blocks.append(("ref", line))

# ----------------------------------------------------------------------------
# Equation image rendering (matplotlib mathtext, no system LaTeX needed)
# ----------------------------------------------------------------------------

EQ_CACHE = {}


def _png_size(data):
    from PIL import Image as PILImage
    with PILImage.open(io.BytesIO(data)) as im:
        return im.size


def render_equation(spec, dpi=300, fontsize=11.0):
    """Render one numbered equation to PNG bytes and return (bytes, width_cm, height_cm)."""
    import matplotlib
    matplotlib.rcParams["mathtext.fontset"] = "stix"
    key = (spec.get("kind"), spec.get("tex"), spec.get("prefix"),
           tuple(tuple(r) for r in spec.get("rows", [])), spec.get("number"))
    if key in EQ_CACHE:
        return EQ_CACHE[key]
    number = spec.get("number")
    if spec.get("kind") == "matrix":
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        rows = [list(r) for r in spec["rows"]]
        nrows, ncols = len(rows), len(rows[0])
        col_w = []
        for j in range(ncols):
            longest = max(len(str(rows[i][j])) for i in range(nrows))
            col_w.append(0.065 * longest + 0.18)
        prefix = spec.get("prefix", "")
        prefix_w = (0.045 * len(prefix) + 0.06) if prefix else 0.0
        num_w = 0.55 if number else 0.0
        total_w = max(prefix_w + 0.28 + sum(col_w) + num_w + 0.15, 1.0)
        row_h = 0.27
        total_h = max(nrows * row_h + 0.28, 0.5)
        fig = Figure(figsize=(total_w, total_h), dpi=dpi)
        FigureCanvasAgg(fig)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_axis_off()
        ax.set_xlim(0, total_w)
        ax.set_ylim(0, total_h)
        mid_y = total_h / 2.0
        x = 0.04
        if prefix:
            ax.text(x, mid_y, "$" + prefix + "$", fontsize=fontsize, ha="left", va="center", color="#111111")
            x += prefix_w
        xL = x
        xR = xL + 0.14 + sum(col_w)
        half = nrows * row_h / 2.0
        ax.plot([xL + 0.05, xL, xL, xL + 0.05], [mid_y + half, mid_y + half, mid_y - half, mid_y - half],
                color="#111111", lw=1.0, solid_capstyle="butt")
        ax.plot([xR - 0.05, xR, xR, xR - 0.05], [mid_y + half, mid_y + half, mid_y - half, mid_y - half],
                color="#111111", lw=1.0, solid_capstyle="butt")
        cx = xL + 0.14
        for j in range(ncols):
            center = cx + col_w[j] / 2.0
            for i in range(nrows):
                y = mid_y + (nrows - 1) / 2.0 * row_h - i * row_h
                ax.text(center, y, "$" + str(rows[i][j]) + "$", fontsize=fontsize, ha="center", va="center", color="#111111")
            cx += col_w[j]
        if number:
            ax.text(total_w - 0.04, mid_y, "$(%d)$" % number, fontsize=fontsize, ha="right", va="center", color="#111111")
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.02)
        data = buf.getvalue()
    else:
        from matplotlib import mathtext
        from matplotlib.font_manager import FontProperties
        tex = spec["tex"]
        if number:
            tex = tex + r"\qquad (%d)" % number
        buf = io.BytesIO()
        mathtext.math_to_image("$" + tex + "$", buf, prop=FontProperties(size=fontsize),
                               dpi=dpi, format="png", color="#111111")
        data = buf.getvalue()
    w_px, h_px = _png_size(data)
    result = (data, w_px / dpi * 2.54, h_px / dpi * 2.54)
    EQ_CACHE[key] = result
    return result


# ----------------------------------------------------------------------------
# DOCX builder
# ----------------------------------------------------------------------------

def build_docx(path):
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    for side in ("left_margin", "right_margin"):
        setattr(sec, side, Cm(1.75))
    sec.top_margin = Cm(1.8)
    sec.bottom_margin = Cm(1.8)

    FONT_NAME = "Times New Roman"

    def apply_rfonts(rpr, name):
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(attr), name)

    def set_run_font(run, name=FONT_NAME):
        run.font.name = name
        apply_rfonts(run._element.get_or_add_rPr(), name)

    def set_style_font(style, name=FONT_NAME):
        style.font.name = name
        apply_rfonts(style.element.get_or_add_rPr(), name)

    normal = doc.styles["Normal"]
    set_style_font(normal)
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.08
    for style_name, size in (("Heading 1", 13), ("Heading 2", 11)):
        try:
            st = doc.styles[style_name]
        except KeyError:
            continue
        set_style_font(st)
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.italic = False
        st.font.color.rgb = RGBColor(0, 0, 0)

    def add_marked(par, text, base_bold=False, base_italic=False, size=None, color=None):
        pieces = re.split(r"(\*\*.*?\*\*)", text)
        for piece in pieces:
            if not piece:
                continue
            bold = base_bold
            if piece.startswith("**") and piece.endswith("**") and len(piece) >= 4:
                piece = piece[2:-2]
                bold = True
            for seg_text, seg_kind in inline_segments(piece):
                run = par.add_run(seg_text)
                run.bold = bold
                run.italic = base_italic
                set_run_font(run)
                if seg_kind == "sub":
                    run.font.subscript = True
                elif seg_kind == "sup":
                    run.font.superscript = True
                if size:
                    run.font.size = Pt(size)
                if color:
                    run.font.color.rgb = color

    def shade(cell, fill):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        tcPr.append(shd)

    def set_row_props(row, header=False):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if header:
            th = OxmlElement("w:tblHeader")
            th.set(qn("w:val"), "true")
            trPr.append(th)

    def add_page_field(par):
        run = par.add_run()
        begin = OxmlElement("w:fldChar")
        begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = " PAGE "
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        run._r.append(begin)
        run._r.append(instr)
        run._r.append(end)

    # footer
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = footer.add_run("Q-Box Research Release Candidate 1.0.0 | Nguyen Dinh Trong Khang | page ")
    set_run_font(fr)
    fr.font.size = Pt(9)
    fr.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    add_page_field(footer)
    for run in footer.runs:
        set_run_font(run)
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    for kind, val in blocks:
        if kind == "title":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(6)
            add_marked(p, val, base_bold=True, size=17, color=RGBColor(0, 0, 0))
        elif kind == "subtitle":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_marked(p, val, base_italic=True, size=11, color=RGBColor(0x22, 0x22, 0x22))
        elif kind == "author":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(8)
            add_marked(p, val, base_bold=True, size=12)
        elif kind == "date":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_marked(p, val, size=10, color=RGBColor(0x44, 0x44, 0x44))
        elif kind == "h1":
            p = doc.add_paragraph(style="Heading 1")
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_marked(p, val, base_bold=True, size=13, color=RGBColor(0, 0, 0))
        elif kind == "h2":
            p = doc.add_paragraph(style="Heading 2")
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            add_marked(p, val, base_bold=True, size=11, color=RGBColor(0, 0, 0))
        elif kind == "p":
            p = doc.add_paragraph()
            if any(len(tok.strip("(),.;:")) > 28 for tok in val.split()):
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_marked(p, val)
        elif kind == "bullet":
            p = doc.add_paragraph(style="List Bullet")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_marked(p, val)
        elif kind == "eq":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_together = True
            data, w_cm, h_cm = render_equation(val)
            max_w = 16.5
            if w_cm > max_w:
                h_cm *= max_w / w_cm
                w_cm = max_w
            p.add_run().add_picture(io.BytesIO(data), width=Cm(w_cm))
        elif kind == "caption":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            add_marked(p, val, size=9, color=RGBColor(0x22, 0x22, 0x22))
        elif kind == "ref":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.left_indent = Cm(0.6)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            add_marked(p, val, size=9)
        elif kind == "table":
            cap = doc.add_paragraph()
            cap.paragraph_format.space_before = Pt(6)
            cap.paragraph_format.space_after = Pt(3)
            cap.paragraph_format.keep_with_next = True
            add_marked(cap, val["caption"], base_bold=False, size=9, color=RGBColor(0, 0, 0))
            ncol = len(val["header"])
            tbl = doc.add_table(rows=1, cols=ncol)
            tbl.style = "Table Grid"
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_row_props(tbl.rows[0], header=True)
            hdr = tbl.rows[0].cells
            for j, htxt in enumerate(val["header"]):
                hdr[j].text = ""
                p = hdr[j].paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                add_marked(p, str(htxt), base_bold=True, size=9, color=RGBColor(0, 0, 0))
                shade(hdr[j], "E6E6E6")
            for irow, row in enumerate(val["rows"]):
                cells = tbl.add_row().cells
                set_row_props(tbl.rows[-1])
                for j, txt in enumerate(row):
                    cells[j].text = ""
                    p = cells[j].paragraphs[0]
                    p.paragraph_format.space_after = Pt(0)
                    add_marked(p, str(txt), size=9)
                    if irow % 2 == 1:
                        shade(cells[j], "F7F7F7")
            if val.get("note"):
                np_ = doc.add_paragraph()
                np_.paragraph_format.space_before = Pt(2)
                np_.paragraph_format.space_after = Pt(8)
                add_marked(np_, val["note"], base_italic=True, size=9, color=RGBColor(0x33, 0x33, 0x33))
            else:
                sp = doc.add_paragraph()
                sp.paragraph_format.space_after = Pt(6)
        elif kind == "figure":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(val["path"], width=Cm(val["width_cm"]))
            cp = doc.add_paragraph()
            cp.paragraph_format.space_after = Pt(8)
            cp.paragraph_format.keep_together = True
            add_marked(cp, val["caption"], size=9, color=RGBColor(0, 0, 0))

    doc.save(str(path))


# ----------------------------------------------------------------------------
# PDF builder
# ----------------------------------------------------------------------------

def build_pdf(path):
    import matplotlib
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm, inch
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                    Image, KeepTogether)
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from PIL import Image as PILImage

    from matplotlib.font_manager import FontProperties, findfont

    selected_paths = None
    for family in ("Times New Roman", "STIXGeneral", "DejaVu Serif"):
        paths = {}
        ok = True
        for key, style, weight in (("normal", "normal", "normal"), ("bold", "normal", "bold"),
                                   ("italic", "italic", "normal"), ("bolditalic", "italic", "bold")):
            try:
                paths[key] = findfont(FontProperties(family=family, style=style, weight=weight),
                                      fallback_to_default=False)
            except Exception:
                ok = False
                break
        if ok:
            selected_paths = paths
            break
    if selected_paths is None:
        raise RuntimeError("No suitable serif font found for PDF")
    pdfmetrics.registerFont(TTFont("TNR", selected_paths["normal"]))
    pdfmetrics.registerFont(TTFont("TNR-B", selected_paths["bold"]))
    pdfmetrics.registerFont(TTFont("TNR-I", selected_paths["italic"]))
    pdfmetrics.registerFont(TTFont("TNR-BI", selected_paths["bolditalic"]))
    pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-B", italic="TNR-I", boldItalic="TNR-BI")

    LIGHT = colors.HexColor("#F7F7F7")
    HEADER_FILL = colors.HexColor("#E6E6E6")
    GRID = colors.HexColor("#808080")

    def fmt(text):
        parts = []
        for piece in re.split(r"(\*\*.*?\*\*)", text):
            if not piece:
                continue
            bold = False
            if piece.startswith("**") and piece.endswith("**") and len(piece) >= 4:
                piece = piece[2:-2]
                bold = True
            inner = []
            for seg_text, seg_kind in inline_segments(piece):
                seg = seg_text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                if seg_kind == "sub":
                    seg = "<sub>" + seg + "</sub>"
                elif seg_kind == "sup":
                    seg = "<super>" + seg + "</super>"
                inner.append(seg)
            chunk = "".join(inner)
            if bold:
                chunk = "<b>" + chunk + "</b>"
            parts.append(chunk)
        return "".join(parts)

    styles = {
        "title": ParagraphStyle("title", fontName="TNR-B", fontSize=17, leading=21, alignment=TA_CENTER,
                                textColor=colors.black, spaceBefore=6, spaceAfter=8),
        "subtitle": ParagraphStyle("subtitle", fontName="TNR-I", fontSize=11, leading=14, alignment=TA_CENTER,
                                   textColor=colors.HexColor("#222222"), spaceAfter=6),
        "author": ParagraphStyle("author", fontName="TNR-B", fontSize=12, leading=15, alignment=TA_CENTER, spaceAfter=2),
        "date": ParagraphStyle("date", fontName="TNR", fontSize=10, leading=12, alignment=TA_CENTER,
                               textColor=colors.HexColor("#444444"), spaceAfter=8),
        "h1": ParagraphStyle("h1", fontName="TNR-B", fontSize=13, leading=17, textColor=colors.black, spaceBefore=12, spaceAfter=5),
        "h2": ParagraphStyle("h2", fontName="TNR-B", fontSize=11, leading=14.4, textColor=colors.black, spaceBefore=8, spaceAfter=3),
        "p": ParagraphStyle("p", fontName="TNR", fontSize=11, leading=15.2, alignment=TA_JUSTIFY, spaceAfter=5.5),
        "p_left": ParagraphStyle("p_left", fontName="TNR", fontSize=11, leading=15.2, alignment=TA_LEFT, spaceAfter=5.5),
        "bullet": ParagraphStyle("bullet", fontName="TNR", fontSize=11, leading=15.2, alignment=TA_JUSTIFY,
                                 leftIndent=16, bulletIndent=4, bulletFontName="TNR", spaceAfter=4.5),
        "eq": ParagraphStyle("eq", fontName="TNR-I", fontSize=11, leading=15.2, alignment=TA_CENTER,
                             spaceBefore=2, spaceAfter=5),
        "caption": ParagraphStyle("caption", fontName="TNR", fontSize=9, leading=11.8, alignment=TA_JUSTIFY,
                                  textColor=colors.HexColor("#222222"), spaceBefore=3, spaceAfter=6),
        "ref": ParagraphStyle("ref", fontName="TNR", fontSize=9, leading=11.8, leftIndent=20, firstLineIndent=-20,
                              spaceAfter=2.5, alignment=TA_JUSTIFY),
        "cell": ParagraphStyle("cell", fontName="TNR", fontSize=9, leading=11.5),
        "cellh": ParagraphStyle("cellh", fontName="TNR-B", fontSize=9, leading=11.5, textColor=colors.black),
    }

    usable_w = A4[0] - 2 * 1.75 * cm
    usable_h = A4[1] - 2 * 1.8 * cm

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("TNR", 9)
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.drawCentredString(A4[0] / 2.0, 0.9 * cm,
                                 "Q-Box Research Release Candidate 1.0.0 | Nguyen Dinh Trong Khang | page %d" % doc_.page)
        canvas.restoreState()

    eq_tmp = tempfile.TemporaryDirectory()
    eq_count = 0

    story = []
    for kind, val in blocks:
        if kind == "p":
            st = styles["p_left"] if any(len(tok.strip("(),.;:")) > 28 for tok in val.split()) else styles["p"]
            story.append(Paragraph(fmt(val), st))
        elif kind in ("title", "subtitle", "author", "date", "h1", "h2", "caption", "ref"):
            story.append(Paragraph(fmt(val), styles[kind]))
            if kind in ("title",):
                story.append(Spacer(1, 2))
        elif kind == "bullet":
            story.append(Paragraph(fmt(val), styles["bullet"], bulletText="\u2022"))
        elif kind == "eq":
            data_img, w_cm, h_cm = render_equation(val)
            max_w = usable_w / cm - 0.2
            if w_cm > max_w:
                h_cm *= max_w / w_cm
                w_cm = max_w
            eq_count += 1
            eq_path = Path(eq_tmp.name) / f"equation_{eq_count}.png"
            eq_path.write_bytes(data_img)
            img = Image(str(eq_path), width=w_cm * cm, height=h_cm * cm)
            img.hAlign = "CENTER"
            story.append(Spacer(1, 2))
            story.append(img)
            story.append(Spacer(1, 4))
        elif kind == "table":
            data = [[Paragraph(fmt(h), styles["cellh"]) for h in val["header"]]]
            for row in val["rows"]:
                data.append([Paragraph(fmt(str(c)), styles["cell"]) for c in row])
            weights = val["widths"]
            tot = sum(weights)
            colw = [usable_w * w / tot for w in weights]
            tbl = Table(data, colWidths=colw, repeatRows=1)
            ts = [("BACKGROUND", (0, 0), (-1, 0), HEADER_FILL),
                  ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                  ("GRID", (0, 0), (-1, -1), 0.4, GRID),
                  ("LEFTPADDING", (0, 0), (-1, -1), 3),
                  ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                  ("TOPPADDING", (0, 0), (-1, -1), 2.2),
                  ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2)]
            for i in range(1, len(data)):
                if i % 2 == 0:
                    ts.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
            tbl.setStyle(TableStyle(ts))
            cap = Paragraph(fmt(val["caption"]), styles["caption"])
            story.append(Spacer(1, 4))
            story.append(KeepTogether([cap, tbl]))
            if val.get("note"):
                story.append(Paragraph(fmt(val["note"]), styles["caption"]))
            story.append(Spacer(1, 4))
        elif kind == "figure":
            with PILImage.open(val["path"]) as im:
                iw, ih = im.size
            w = usable_w
            h = w * ih / iw
            max_h = usable_h * 0.62
            if h > max_h:
                h = max_h
                w = h * iw / ih
            img = Image(val["path"], width=w, height=h)
            img.hAlign = "CENTER"
            cap = Paragraph(fmt(val["caption"]), styles["caption"])
            story.append(Spacer(1, 6))
            story.append(KeepTogether([img, cap]))
            story.append(Spacer(1, 6))

    docu = SimpleDocTemplate(str(path), pagesize=A4,
                             leftMargin=1.75 * cm, rightMargin=1.75 * cm,
                             topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                             title="Bath-Dressed Equilibrium Correlations in Finite Three-Site Harmonic Networks",
                             author="Nguyen Dinh Trong Khang",
                             subject="Q-Box Research Release Candidate 1.0.0")
    try:
        docu.build(story, onFirstPage=footer, onLaterPages=footer)
    finally:
        eq_tmp.cleanup()


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def count_blocks(kind):
    return sum(1 for k, _ in blocks if k == kind)


if __name__ == "__main__":
    words = sum(len(v.split()) for k, v in blocks if k in ("p", "bullet", "caption"))
    n_tables = count_blocks("table")
    n_figs = count_blocks("figure")
    print(f"blocks: {len(blocks)}; body words ~{words}; tables {n_tables}; figures {n_figs}; refs {len(ref_lines)}")
    build_docx(OUT_DOCX)
    print("wrote", OUT_DOCX, OUT_DOCX.stat().st_size, "bytes")
    build_pdf(OUT_PDF)
    print("wrote", OUT_PDF, OUT_PDF.stat().st_size, "bytes")
