"""change_log.csv에 적힌 칸만 corrected_data/의 CSV에 반영한다.
실행: 저장소 루트에서 python analysis/data_fix_2027_01/apply_fix.py (커밋 f69eca3의 corrected_data/ 기준)
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "corrected_data"


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


def write(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)


# 1단계. 칸별 수정: 이전값이 기록과 다르면 멈춘다
log = read(HERE / "change_log.csv")[1:]
for name in sorted({r[0] for r in log}):
    rows = read(DATA / name)
    for _, line, sido, unit, col, old, new, _ in (r for r in log if r[0] == name):
        row, j = rows[int(line) - 1], rows[0].index(col)
        assert unit in row, (name, line, unit)
        assert row[j] == old, (name, unit, col, row[j], old)
        row[j] = new
    write(DATA / name, rows)

# 2단계. 20대 파일에 공식 결과 대조 상태를 붙인다
rows = read(DATA / "pe20res_corrected.csv")
check = read(HERE / "k20_district_check.csv")
c = {n: i for i, n in enumerate(check[0])}
rows[0].append("공식대조")
for row, st in zip(rows[1:], check[1:], strict=True):
    assert row[1] == st[c["구시군"]]
    row.append("불일치: " + st[c["사유"]] if st[c["상태"]] == "불일치 남음" else "일치")
write(DATA / "pe20res_corrected.csv", rows)

# 3단계. 21대 울릉군 14행을 제외 행으로 추가한다 (분류·재확인·K 칸은 비운다)
p = DATA / "k21_precinct_classified_recheck.csv"
rows = read(p)
head = rows[0]
assert not any(r[1] == "울릉군" for r in rows)
new = []
for s in read(HERE / "evidence/k21_ulleung_sheets.csv")[1:]:
    page, kind, town, unit, *votes, _ = s
    r = dict(zip(["시도명", "구시군명", "PDF쪽", "구분", "읍면동명", "투표구명"], ["경상북도", "울릉군", page + ".0", "제외:" + kind, town, unit]))
    r.update(zip(head[11:16], votes), 판독방식="제외", **{"제외 사유": "수작업 개표(분류기 미사용)"})
    new.append([r.get(h, "") for h in head])
r = dict(zip(["시도명", "구시군명", "구분", "읍면동명"], ["경상북도", "울릉군", "제외:잘못투입", "잘못 투입·구분된 투표지"]))
r.update(zip(head[11:16], "00000"), 판독방식="제외", **{"제외 사유": "잘못 투입·구분된 투표지"})
new.append([r.get(h, "") for h in head])
at = next(i for i, r in enumerate(rows) if r[1] == "울진군" and r[3].startswith("제외:"))
write(p, rows[:at] + new + rows[at:])
print(f"고친 칸 {len(log)}개, 추가한 행 {len(new)}개")
