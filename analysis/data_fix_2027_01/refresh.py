"""고친 corrected_data/로 20대가 들어간 지표와 그림을 다시 만든다.

1단계  prepare  corrected_data/의 CSV를 기존 스크립트가 읽는 중간 파일로 바꾼다
2단계  run      analysis/k21_classified_recheck/의 기존 스크립트를 그대로 실행한다
3단계  bundle   summaries/의 JSON에서 20대와 관련된 값만 바꿔 쓴다

실행: python analysis/data_fix_2027_01/refresh.py <작업 폴더> [--check]
--check는 JSON을 쓰지 않고 지금 저장소의 값과 계산값의 차이만 보여 준다.
필요: pandas, numpy, scipy, statsmodels, matplotlib, openpyxl, NanumGothic 글꼴
"""
import json
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
DATA, SRC = ROOT / "corrected_data", ROOT / "analysis/k21_classified_recheck"
SCRIPTS = ["overlay4", "overlay3", "overlay", "knorm2", "sas_overlay", "k20fitplot", "k20fix", "explainfig"]
PNG = {"K18_K21_FitPlot_SAS": "k18_k21_fitplot_sas", "K18_K21_겹침": "k18_k21_overlay", "K19_K20_K21_겹침": "k19_k20_k21_overlay",
       "K20_K21_FitPlot_겹침": "k20_k21_fitplot_overlay", "K20_K21_정규성": "k20_k21_normality", "K20_FitPlot_보정": "k20_fitplot_corrected",
       "K20_FitDiagnostics_보정": "k20_fit_diagnostics_corrected", "K_설명_고령지지": "k_age_mechanism"}
R = lambda v, n=4: None if v is None or not np.isfinite(float(v)) else round(float(v), n)


def prepare(work, data=DATA):
    work.mkdir(parents=True, exist_ok=True)
    p18, p19, p20 = (pd.read_csv(data / f"pe{e}res_corrected.csv") for e in (18, 19, 20))
    pd.to_pickle(dict(p=p18, x=p18.assign(rel=p18["공개대조_차이비"])), work / "pe18_out.pkl")
    pd.to_pickle(dict(p=p19, x=p19.assign(rel=p19["공개대조_차이비"])), work / "pe19_out.pkl")
    # 기존 스크립트는 오산을 직접 복원하므로 복원 전 값(분류 열 = 최종득표)으로 되돌려 넘긴다
    o = p20.district == "오산시"
    for c in "YL":
        p20.loc[o, c + "1"] += p20.loc[o, c + "2"]
    p20.to_pickle(work / "pe20.pkl")
    pd.DataFrame(dict(district=p20.district, 윤석열=p20.Y1 + np.where(o, 0, p20.Y2), 이재명=p20.L1 + np.where(o, 0, p20.L2))).to_pickle(work / "pe20_check.pkl")
    d = pd.read_csv(data / "k21_precinct_classified_recheck.csv", low_memory=False)
    d = d[d.판독방식 != "제외"].copy()
    u = d.copy()
    d.loc[d.시도명 == "세종특별자치시", "구시군명"] = "세종시"
    d["시도명"] = d.시도명.replace({"세종특별자치시": "충청남도"})
    k = d.groupby(["시도명", "구시군명"], sort=False)[["분류_이재명", "분류_김문수", "재확인_이재명", "재확인_김문수"]].sum().reset_index()
    k.columns = ["region", "district", "L1", "Y1", "L2", "Y2"]
    k["R_1"], k["R_2"] = k.Y1 / (k.Y1 + k.L1), k.Y2 / (k.Y2 + k.L2)
    k["R1"], k["R2"], k["R_1sq"], k["K"] = k.R_1, k.R_2, k.R_1 ** 2, k.R_2 / k.R_1
    pd.to_pickle(dict(k=k), work / "k21reg_out.pkl")
    explain(work, data, p19, p20, u)


def explain(work, data, p19, p20, u):
    """explain.py와 같은 정의로 미분류율과 60대 이상 비율을 묶는다 (A 그림의 점은 공개된 JSON 값을 쓴다)."""
    n18 = pd.read_csv(data / "nec18_newstapa_district.csv")
    n19 = pd.read_csv(data / "nec19_classifier_district.csv")
    n18 = n18.assign(박근혜=n18["분류_박근혜"] + n18["미분류_박근혜"], 문재인=n18["분류_문재인"] + n18["미분류_문재인"])
    dist = {"18대": pd.DataFrame(dict(age=n18["60대이상"] / 100, urate=n18["미분류_계"] / n18["분류기개표_계"]))}
    a = p19.assign(age=p19.over60.astype(float))
    dist["19대"] = pd.DataFrame(dict(age=a.age, urate=a.U_all / a.vote_all))
    q = p20.dropna(subset=["Y1", "L1", "Y2", "L2", "over60"])
    dist["20대"] = pd.DataFrame(dict(age=q.over60.astype(float), urate=q.U_all / q.vote_all))
    # 21대 표의 60대 이상 비율은 20대 파일의 값과 같다 (data21 시트는 저장소에 없어 20대 파일에서 읽는다)
    w = p20.assign(district21=p20.district.replace({"진구": "부산진구", "여주군": "여주시", "울산울주군": "울주군"}))
    c = ["이재명", "김문수", "이준석", "권영국", "송진호"]
    g = u.groupby(["시도명", "구시군명"])[[f"{s}_{x}" for s in ("분류", "재확인") for x in c]].sum().reset_index()
    g = g.merge(w[["district21", "over60"]].drop_duplicates("district21"), left_on="구시군명", right_on="district21").dropna(subset=["over60"])
    C, U = g[[f"분류_{x}" for x in c]].sum(axis=1), g[[f"재확인_{x}" for x in c]].sum(axis=1)
    dist["21대"] = pd.DataFrame(dict(age=g.over60.astype(float), urate=U / (C + U)))
    pts = json.loads((ROOT / "summaries/k18_21_comparison.json").read_text("utf-8"))["candidates_all"]["mechanism"]["points"]
    A = pd.DataFrame(pts).rename(columns=dict(election="선거", candidate="후보", age_r="고령상관"))
    pd.to_pickle(dict(R=A.assign(logK=np.log(A.K)), dist=dist), work / "explain.pkl")


def run(work):
    for f in ("knorm.py", "k21reg.py"):
        (work / f).write_text((SRC / f).read_text("utf-8"), "utf-8")
    first, rest = SCRIPTS[:1], SCRIPTS[1:]
    for group in (first, rest):
        jobs = {s: subprocess.Popen([sys.executable, str(SRC / f"{s}.py")], cwd=work, stdout=open(work / f"{s}.log", "w"), stderr=subprocess.STDOUT) for s in group}
        for s, j in jobs.items():
            assert j.wait() == 0, f"{s}: {(work / f'{s}.log').read_text()[-1500:]}"


def fit_row(d, full=True):
    d = d.assign(R_1sq=d.R_1 ** 2)
    m, r = smf.ols("R_2 ~ R_1", d).fit(), None
    r = m.resid
    tail = dict(resid_sd=R(r.std()), skew=R(stats.skew(r), 3), kurt=R(stats.kurtosis(r), 3), shapiro_p=R(stats.shapiro(r).pvalue))
    if not full:
        return dict(n=int(m.nobs), params={k: R(v) for k, v in m.params.items()}, se={k: R(v) for k, v in m.bse.items()}, r2=R(m.rsquared), mse=R(m.mse_resid, 6), **tail)
    q = smf.ols("R_2 ~ R_1sq + R_1", d).fit()
    return dict(n=int(m.nobs), intercept=R(m.params.Intercept), slope=R(m.params.R_1), slope_se=R(m.bse.R_1), r2=R(m.rsquared), mse=R(m.mse_resid, 6),
                at_half=R(m.params.Intercept + .5 * m.params.R_1), quad=R(q.params.R_1sq, 3), quad_t=R(q.tvalues.R_1sq, 2), quad_r2=R(q.rsquared), **tail)


def compute(work, e="20대"):
    """build_compare.py, build_bundle.py와 같은 식으로 e 선거의 값을 계산한다."""
    O, KN = pd.read_pickle(work / "overlay4_out.pkl"), pd.read_pickle(work / "knorm4.pkl")
    D, P, N, (Mp, Mv) = O["D"], O["P"], O["N"], O["M"]
    d = D[D.선거 == e].copy()
    m = smf.ols("R_2 ~ R_1", d).fit()
    rs = m.get_influence().resid_studentized_external
    out = d.assign(rs=rs).iloc[np.argsort(-np.abs(rs))[:6]]
    k, ks = (d.Y2 / d.L2) / (d.Y1 / d.L1), d.R_2 / d.R_1
    el = dict(fit=fit_row(d), national=dict(OR=R(N.loc[e, "OR"]), lo=R(N.loc[e, "lo"]), hi=R(N.loc[e, "hi"]), K=R(N.loc[e, "K"]),
                                            R1=R(d.Y1.sum() / (d.Y1 + d.L1).sum()), R2=R(d.Y2.sum() / (d.Y2 + d.L2).sum())),
              k_defs=dict(K_sheet_mean=R(k.mean()), K_sheet_median=R(k.median()), OR_pooled=R(N.loc[e, "OR"]), Kshare_mean=R(ks.mean()), Kshare_pooled=R(N.loc[e, "K"])),
              outliers=[dict(province=r.시도, district=r.단위, R1=R(r.R_1), R2=R(r.R_2), K=R(r.R_2 / r.R_1), rstudent=R(r.rs, 2)) for _, r in out.iterrows()],
              points=[[R(a), R(b), s, u] for a, b, s, u in zip(d.R_1, d.R_2, d.시도, d.단위)])
    T = "C(선거, Treatment('20대'))[T.%s]"
    tests = [dict(election=x, vs="20대", slope_diff=R(Mp["c:" + T % x]), slope_p=R(Mv["c:" + T % x]), level_diff_at_half=R(Mp[T % x]), level_p=R(Mv[T % x], 6)) for x in ("18대", "19대", "21대")]
    z = P[P.선거 == e].set_index("시도")
    prov = {s: dict(OR=R(z.OR[s]), lo=R(z.lo[s]), hi=R(z.hi[s]), K=R(z.K[s]), n=int(z.n[s])) for s in z.index}
    Q = np.corrcoef(np.log(P.pivot(index="시도", columns="선거", values="OR").dropna().values.T))
    nt = [dict(K=i, n=int(t.n), mean=R(t.평균), median=R(t.중앙값), sd=R(t.SD), skew=R(t.왜도, 3), kurt=R(t.첨도, 3), sw_p=float(f"{t.SW_p:.3g}"), dag_p=float(f"{t.DAgostino_p:.3g}"),
               ad=R(t.AD_stat, 3), ad_5=R(t.AD_5pct, 3), normal=bool(t.SW_p >= .05 and t.AD_stat < t.AD_5pct),
               verdict="정규" if t.SW_p >= .05 and t.AD_stat < t.AD_5pct else "경계" if t.SW_p >= .05 and t.DAgostino_p >= .05 else "기각") for i, t in KN["T"].iterrows() if e in i]
    ht = [dict(K=i, n=int(h.n), z_sd=R(h.z_SD, 2), Q=R(h.Q, 1), df=int(h.df), I2=R(h.I2, 3), tau=R(h.tau, 3), r_R1=R(h.r_logK_R1, 2), k_below1=int(h["K<1"])) for i, h in KN["H"].iterrows() if e in i]
    ur = [dict(election=x, r=R(np.corrcoef(a.age, a.urate)[0, 1], 2), per10=R(np.polyfit(a.age, a.urate, 1)[0] * 10, 2))
          for x, a in ((x, a.dropna()) for x, a in pd.read_pickle(work / "explain.pkl")["dist"].items())]
    D2 = D[D.선거.isin(["20대", "21대"])].assign(c=lambda t: t.R_1 - .5, e=lambda t: t.선거)
    MI = smf.ols("R_2 ~ c * C(e)", D2).fit(cov_type="HC3")
    cmp21 = dict(slope_diff=R(MI.params["c:C(e)[T.21대]"]), slope_p=R(MI.pvalues["c:C(e)[T.21대]"]), level_diff_at_R1_0_5=R(MI.params["C(e)[T.21대]"]), level_p=R(MI.pvalues["C(e)[T.21대]"], 6))
    return dict(el=el, tests=tests, prov=prov, corr={"18대-19대": R(Q[0, 1], 2), "19대-20대": R(Q[1, 2], 2), "20대-21대": R(Q[2, 3], 2), "18대-21대": R(Q[0, 3], 2)},
                norm=nt, het=ht, urate=ur, lin=fit_row(d, False), cmp21=cmp21, k=pd.DataFrame(dict(시도=d.시도, 단위=d.단위, K=k)))


def invalid19():
    g = pd.read_csv(DATA / "nec19_classifier_district.csv")
    ks = "문 홍 안 유 심 기타".split()
    sc, su = (g[[a + k for k in ks]].sum().sum() for a in "CU")
    return g, ks, sc, su


def patch(v):
    """계산값을 JSON 묶음에 끼워 넣는다. 바뀐 자리의 (경로, 이전, 새 값)을 돌려준다."""
    log = []

    def put(o, key, new, path):
        old = o[key]
        if isinstance(new, dict) and isinstance(old, dict):
            for a, b in new.items():
                put(old, a, b, f"{path}.{a}")
        elif old != new:
            log.append((path, old, new))
            o[key] = new

    fa, fb = ROOT / "summaries/k18_21_comparison.json", ROOT / "summaries/k21_classified_recheck.json"
    A, B = json.loads(fa.read_text("utf-8")), json.loads(fb.read_text("utf-8"))
    i = [x["id"] for x in A["elections"]].index("20대")
    put(A["elections"], i, v["el"], "elections.20대")
    for a, b in zip(range(3), v["tests"]):
        assert A["tests_vs_20"][a]["election"] == b["election"]
        put(A["tests_vs_20"], a, b, f"tests_vs_20.{b['election']}")
    for p in A["provinces"]:
        put(p, "20대", v["prov"][p["province"]], f"provinces.{p['province']}.20대")
    put(A, "province_log_or_corr", v["corr"], "province_log_or_corr")
    for name, rows in (("tests", v["norm"]), ("heterogeneity", v["het"])):
        L = A["normality"][name]
        for r in rows:
            j = [x["K"] for x in L].index(r["K"])
            put(L, j, r, f"normality.{name}.{r['K']}")
    L = A["candidates_all"]["mechanism"]["urate"]
    for j, r in enumerate(v["urate"]):
        assert L[j]["election"] == r["election"]
        put(L, j, r, f"candidates_all.mechanism.urate.{r['election']}")
    g, ks, sc, su = invalid19()
    c = A["candidates19"]
    put(c, "invalid", dict(total=int(g.T무효.sum()), recheck_total=int(g.U계.sum())), "candidates19.invalid")
    put(c, "reference_share", dict(classified=R(g.C문.sum() / sc), recheck=R(g.U문.sum() / su)), "candidates19.reference_share")
    for j, (a, r) in enumerate(zip("홍 안 유 심 기타".split(), c["rows"])):
        put(c["rows"], j, dict(share_classified=R(g["C" + a].sum() / sc), share_recheck=R(g["U" + a].sum() / su),
                               K_pooled=R((g["U" + a].sum() / g.U문.sum()) / (g["C" + a].sum() / g.C문.sum()))), f"candidates19.rows.{r['candidate']}")
    put(B["regression"], "20대_보정_선형", v["lin"], "regression.20대_보정_선형")
    put(B["regression"], "20대21대_비교", v["cmp21"], "regression.20대21대_비교")
    for p in B["provinces"]:
        if isinstance(p.get("OR20"), dict):
            n = p["province"]
            put(p, "OR20", {a: v["prov"][n][a] for a in ("OR", "lo", "hi", "n")}, f"k21.provinces.{n}.OR20")
    return log, {fa: A, fb: B}


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    prepare(work)
    run(work)
    v = compute(work)
    pd.to_pickle(v, work / "v20.pkl")
    log, files = patch(v)
    for p, a, b in log:
        if not p.endswith(("points", "outliers")):
            print(p, a, "->", b)
    print(f"바뀐 자리 {len(log)}곳")
    if "--check" not in sys.argv:
        for f, o in files.items():
            f.write_text(json.dumps(o, ensure_ascii=False, indent=2), "utf-8")
        for a, b in PNG.items():
            (ROOT / "public/analysis" / f"{b}.png").write_bytes((work / f"{a}.png").read_bytes())
