"""고친 파일을 공식 결과와 다시 대조한다. 실행: 저장소 루트에서 python analysis/data_fix_2027_01/verify.py"""
import csv
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "f69eca3"  # 고치기 전 커밋


def rows(text):
    return list(csv.DictReader(text.splitlines()))


def now(name):
    return rows((ROOT / "corrected_data" / name).read_text("utf-8"))


def old(name):
    return rows(subprocess.run(["git", "show", f"{BASE}:corrected_data/{name}"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8"))


# 1. change_log.csv에 적힌 칸 말고는 바뀐 값이 없다
log = rows((HERE / "change_log.csv").read_text("utf-8"))
for name in ("nec19_classifier_district.csv", "pe19res_corrected.csv", "pe20res_corrected.csv"):
    a, b = old(name), now(name)
    diff = {(i + 2, c, x[c], y[c]) for i, (x, y) in enumerate(zip(a, b, strict=True)) for c in x if x[c] != y[c]}
    assert diff == {(int(r["줄번호"]), r["열"], r["이전값"], r["새값"]) for r in log if r["파일"] == name}, name
a, b = old("k21_precinct_classified_recheck.csv"), now("k21_precinct_classified_recheck.csv")
ul = [r for r in b if r["구시군명"] == "울릉군"]
assert [r for r in b if r["구시군명"] != "울릉군"] == a

# 2. 20대: 분류 + 재확인 = 공식 득표
ok = 0
for r, s in zip(now("pe20res_corrected.csv"), rows((HERE / "k20_district_check.csv").read_text("utf-8")), strict=True):
    same = int(r["Y1"]) + int(r["Y2"]) == int(s["공식_윤석열"]) and int(r["L1"]) + int(r["L2"]) == int(s["공식_이재명"])
    assert same == (r["공식대조"] == "일치"), r["district"]
    ok += same

# 3. 20대: 고친 시군구는 개표상황표 합계와 칸별로 같다
ev = {}
for r in rows((HERE / "evidence/k20_sheet_readings.csv").read_text("utf-8")):
    for c, k in (("Y1", "분류_윤석열"), ("Y2", "재확인_윤석열"), ("L1", "분류_이재명"), ("L2", "재확인_이재명")):
        ev.setdefault((int(r["파일_행"]), c), []).append(r[k])
cells = 0
for r in log:
    if r["파일"] == "pe20res_corrected.csv" and r["열"] in ("Y1", "Y2", "L1", "L2"):
        v = ev[int(r["줄번호"]) - 2, r["열"]]
        assert "" not in v and sum(map(int, v)) == int(r["새값"]), r
        cells += 1

# 4. 19대 봉화군 = 개표단위 합계, 21대 울릉군 = 공식 득표
bh, units = [r for r in now("nec19_classifier_district.csv") if r["구"] == "봉화군"][0], rows((HERE / "evidence/k19_bonghwa_counting_units.csv").read_text("utf-8"))
T = [c for c in bh if c[:1] in "TCU" and c[1:]]
assert [int(bh[c]) for c in T] == [sum(int(u[c]) for u in units) for c in units[0] if c not in ("시도", "구시군", "종류", "읍면동", "투표구")]
assert [sum(int(r["최종_" + c]) for r in ul) for c in ("이재명", "김문수", "이준석", "권영국", "송진호")] == [1814, 4351, 454, 30, 5]
print(f"20대 일치 {ok}곳 / 249곳, 원본 합계와 같은 수정 칸 {cells}개, 봉화군 개표단위 {len(units)}곳, 울릉군 {len(ul)}행: 모두 통과")
