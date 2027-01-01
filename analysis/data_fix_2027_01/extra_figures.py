"""그리기 스크립트가 저장소에 없던 그림 2장을 같은 정의와 배치로 다시 그린다.
  residuals_20_vs_21.png  잔차 분포 20대·21대
  or_ci_change.png        시도 OR 신뢰구간과 구·시·군 20→21 변화 (제천 제외, 245곳)
실행: refresh.py를 먼저 실행한 뒤 python analysis/data_fix_2027_01/extra_figures.py <작업 폴더> [--check]
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "NanumGothic", "axes.unicode_minus": False, "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
ROOT = Path(__file__).resolve().parents[2]
work = Path(sys.argv[1])
OUT = work if "--check" in sys.argv else ROOT / "public/analysis"
B, O = "#2a78d6", "#eb6834"
S = pd.read_pickle(work / "overlay4_out.pkl")
D, P, N = S["D"], S["P"], S["N"]

# 1단계. 잔차 분포
r = {e: smf.ols("R_2 ~ R_1", D[D.선거 == e]).fit().resid.values for e in ("20대", "21대")}
ks = stats.ks_2samp(r["20대"], r["21대"])
fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
bins = np.arange(-.12, .131, .01)
xs = np.linspace(-.12, .12, 400)
for e, c in (("20대", B), ("21대", O)):
    v, nm = r[e], "20대 보정" if e == "20대" else e
    ax[0].hist(v, bins=bins, weights=np.full(len(v), 100 / len(v)), histtype="step", lw=2, color=c, label=f"{nm} (n={len(v)})")
    ax[1].plot(xs, stats.gaussian_kde(v)(xs), color=c, lw=2.2, label=f"{nm} (커널 밀도)")
    ax[1].plot(xs, stats.norm.pdf(xs, 0, v.std(ddof=1)), "--", color=c, lw=1)
    ax[2].step(np.sort(v), np.arange(1, len(v) + 1) / len(v), color=c, lw=2.2, where="post", label=nm)
ax[0].set(title="① 같은 구간(0.01)으로 겹친 히스토그램", xlabel="Residual", ylabel="Percent")
ax[1].set(title="② 매끈한 밀도 곡선 (점선 = 정규분포)", xlabel="Residual", ylabel="밀도")
ax[2].set(title=f"③ 누적분포 (KS 검정 p = {ks.pvalue:.2f}, 최대 차이 {ks.statistic:.3f})", xlabel="Residual", ylabel="누적 비율")
for a, loc in zip(ax, ("upper right", "upper right", "lower right")):
    a.legend(frameon=False, loc=loc)
fig.tight_layout()
fig.savefig(OUT / "residuals_20_vs_21.png", dpi=150)
print(f"KS p {ks.pvalue:.3f} D {ks.statistic:.3f}")

# 2단계. 구·시·군을 같은 단위로 맞춘다 (age_merge.py와 같은 규칙)
p = pd.read_csv(ROOT / "corrected_data/pe20res_corrected.csv") if "--check" not in sys.argv else None
if p is None:
    p = pd.read_pickle(work / "pe20.pkl")
    o = p.district == "오산시"
    p.loc[o, "Y1"] -= p.loc[o, "Y2"]
    p.loc[o, "L1"] -= p.loc[o, "L2"]
REN = {("부산광역시", "진구"): ("부산광역시", "부산진구"), ("인천광역시", "남구"): ("인천광역시", "미추홀구"), ("경기도", "여주군"): ("경기도", "여주시"), ("경상북도", "군위군"): ("대구광역시", "군위군")}


def unit20(s, g):
    s, g = REN.get((s, g), (s, g))
    if s == "울산광역시":
        g = g.replace("울산", "")
    if s == "충청북도" and (g.startswith("청주시") or g == "청원군"):
        g = "청주시"
    return s, g


def unit21(s, g):
    if s == "세종특별자치시":
        return "충청남도", "세종시"
    for x in (("경기도", "부천시"), ("경기도", "화성시"), ("충청북도", "청주시")):
        if s == x[0] and g.startswith(x[1]):
            return x
    return s, g


p = p[p.district != "제천시"].copy()
p[["시도", "단위"]] = [unit20(*x) for x in zip(p.시도, p.district)]
a = p.groupby(["시도", "단위"])[["Y1", "L1", "Y2", "L2"]].sum()
d = pd.read_csv(ROOT / "corrected_data/k21_precinct_classified_recheck.csv", low_memory=False)
d[["시도", "단위"]] = [unit21(*x) for x in zip(d.시도명, d.구시군명)]
d["표"] = d[[c for c in d if c.startswith("최종_")]].sum(axis=1)
u = d[d.판독방식 != "제외"]
b = u.groupby(["시도", "단위"])[["분류_김문수", "분류_이재명", "재확인_김문수", "재확인_이재명"]].sum().set_axis(["y1", "l1", "y2", "l2"], axis=1)
b["cov"] = u.groupby(["시도", "단위"]).표.sum() / d.groupby(["시도", "단위"]).표.sum()
U = a.join(b, how="inner")
U["d"] = np.log(U.y2 / U.l2 / (U.y1 / U.l1)) - np.log(U.Y2 / U.L2 / (U.Y1 / U.L1))
U["v"] = (1 / U[["Y1", "L1", "Y2", "L2", "y1", "l1", "y2", "l2"]]).sum(axis=1)
w = 1 / U.v
mu = (w * U.d).sum() / w.sum()
Q = (w * (U.d - mu) ** 2).sum()
tau = np.sqrt(max(0, (Q - len(U) + 1) / (w.sum() - (w ** 2).sum() / w.sum())))
off = U.d.abs() > 1.96 * np.sqrt(U.v)  # ci_change.py의 n_sig와 같은 정의
print(len(U), "단위, 표본오차 범위 밖", int(off.sum()), f"mu {np.exp(mu):.3f} tau {tau:.3f}, 커버리지 95% 미만 {int((U['cov'] < .95).sum())}")

# 3단계. 그림
fig, (ax, bx) = plt.subplots(1, 2, figsize=(16, 7.4), gridspec_kw=dict(width_ratios=[1, 1.15]))
short = lambda s: {"충청남도": "충남(세종)", "충청북도": "충북", "경상북도": "경북", "경상남도": "경남", "전라남도": "전남"}.get(s, s[:2])
order = ["전국"] + P[P.선거 == "21대"].sort_values("OR", ascending=False).시도.tolist()
for i, s in enumerate(order):
    for e, c, y in (("21대", O, -.17), ("20대", B, .17)):
        z = N.loc[e] if s == "전국" else P[(P.선거 == e) & (P.시도 == s)].iloc[0]
        ax.plot([z.lo, z.hi], [i + y] * 2, color=c, lw=2.5, solid_capstyle="butt")
        ax.plot(z.OR, i + y, "o", color=c, ms=8, mec="white", label={"20대": "제20대 (윤석열)", "21대": "제21대 (김문수)"}[e] if i == 0 else None)
jj = P[(P.선거 == "20대") & P.시도.str.startswith("제주")].iloc[0]
ax.text(2.18, order.index(jj.시도) + .55, f"20대 제주: 구·시·군 2곳뿐이라 구간 {jj.lo:.2f}~{jj.hi:.2f} (잘림)", color=B, fontsize=9.5, ha="right", va="center")
ax.axvline(1, color="#555", lw=1)
ax.axhline(.5, color="#ddd", lw=1)
ax.set_xscale("log")
ax.set_xlim(.88, 2.2)
tk = [.9, 1, 1.2, 1.4, 1.6, 1.8, 2]
ax.set_xticks(tk, [f"{t:g}" for t in tk])
ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
ax.set_yticks(range(len(order)), ["전국" if s == "전국" else short(s) for s in order])
ax.invert_yaxis()
ax.set_xlabel("재확인 OR (로그 척도), 95% 신뢰구간")
ax.set_title("① 시도별 OR과 신뢰구간 (구·시·군 군집, 세종은 충남에)", loc="left")
ax.legend(frameon=False, loc="lower right")
x, y = 1 / np.sqrt(U.v), np.exp(U.d)
g = U["cov"] < .95
xs = np.linspace(x.min(), x.max(), 200)
half = 1.96 * np.sqrt(tau ** 2 + 1 / xs ** 2)
bx.fill_between(xs, np.exp(mu - half), np.exp(mu + half), color=O, alpha=.08, lw=0, label=f"실제 변화 τ={tau:.2f} 포함 범위")
for k in (-1, 1):
    bx.plot(xs, np.exp(mu + k * 1.96 / xs), "--", color="#666", lw=1.2, label="표본오차만의 95% 범위" if k == 1 else None)
bx.scatter(x[~g], y[~g], s=34, color=O, edgecolor="white", lw=.8)
bx.scatter(x[g], y[g], s=34, color="#b5b5b0", edgecolor="white", lw=.8, label="21대 커버리지 95% 미만")
zz = ((U.d - mu).abs() / np.sqrt(U.v + tau ** 2)).sort_values(ascending=False).index[:7]
for i in zz:
    bx.annotate(f"{short(i[0])} {i[1]}", (x[i], y[i]), xytext=(7, 0), textcoords="offset points", va="center", fontsize=10)
bx.axhline(1, color="#222", lw=1)
bx.axhline(np.exp(mu), color="#888", lw=1)
bx.set_yscale("log")
tk = [.6, .7, .8, .9, 1, 1.1, 1.25, 1.4]
bx.set_yticks(tk, [f"×{t:g}" for t in tk])
bx.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
bx.set(xlabel="정밀도 1/SE (재확인 표가 많을수록 오른쪽)", ylabel="21대 OR ÷ 20대 OR")
bx.set_title(f"② 구·시·군 {len(U)}곳의 20→21 변화 (표본오차 범위 밖 {int(off.sum())}곳 = {off.mean():.0%})", loc="left")
bx.legend(frameon=False, loc="lower right", fontsize=10)
for q in (ax, bx):
    q.grid(color="#eee", lw=.8)
    q.set_axisbelow(True)
fig.text(.01, .008, "①: 점 = OR, 선 = 구·시·군을 군집으로 한 95% 구간(t분포). ②: 20대 제천은 공식 결과와 맞지 않아 뺐다. 회색 점 = 수작업 개표 등으로 뺀 표가 5%를 넘는 곳.", color="#777", fontsize=9.5)
fig.tight_layout(rect=(0, .025, 1, 1))
fig.savefig(OUT / "or_ci_change.png", dpi=130)
