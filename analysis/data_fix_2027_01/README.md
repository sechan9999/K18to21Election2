# 공개 데이터 불일치 수정 (2027-01-01)

`corrected_data/`에서 공식 결과와 맞지 않던 값을 원본 자료로 고쳤다. 불일치는 [김명래의 k18-21-kvalue-verification](https://github.com/kimmyungrae80/k18-21-kvalue-verification)이 찾았고, 세 가지 모두 맞는 지적이었다.

*English summary: values in `corrected_data/` that did not match the official results were corrected from original records, following the findings in the repository linked above. The 19th Bonghwa-gun row is fixed, 103 of the 119 mismatching districts in the 20th now match, and the 21st Ulleung-gun rows were added as excluded rows because every ballot there was hand-counted. Pooled K for the 20th moves from 1.198 to 1.201.*

## 무엇을 고쳤나

| 선거 | 불일치 | 결과 |
|---|---|---|
| 19대 | 봉화군 소계가 2,159표 적음 | 개표단위 31곳 합계 22,808표로 고침. 거소 139표를 더하면 공식 투표수 22,947표와 같음 |
| 20대 | 249곳 가운데 119곳이 공식 득표와 다름 | 103곳을 고쳐 233곳이 일치. 16곳은 남김 |
| 21대 | 울릉군이 빠짐 | 원본 13장이 모두 분류기 미사용이라 분류·재확인 값이 없음. 최종 득표만 담은 제외 행 14개를 더함 |

고친 칸은 252개다. 비율로 늘리거나 추정해 넣은 값은 없다. 이전 값은 `change_log.csv`와 커밋 `f69eca3`에 그대로 있다.

## 20대에서 남은 16곳

| 까닭 | 시군구 |
|---|---|
| 아카이브에 원본 개표상황표가 없음 (13곳) | 원주시, 수원시권선구, 용인시기흥구, 부산 금정구·동래구·부산진구·사상구·사하구·해운대구, 세종시, 서귀포시, 제천시, 진천군 |
| 원본 한 장이 아카이브에 없음 (2곳) | 김천시(구성면제2투), 울산 남구(관외사전투표) |
| 원본 합계가 공식 결과와 1표 다름 (1곳) | 양산시(동면제3투 이재명: 원본 489표, 공식 490표) |

이 16곳은 `pe20res_corrected.csv`의 새 열 `공식대조`에 `불일치`로 표시했다. 가장 큰 차이는 울산 남구로 윤석열 11,496표, 이재명 7,850표가 적다.

## 20대 K의 변화 (제천 제외 248곳, 윤석열/이재명)

| | 이전 | 새 값 | 공식과 일치하는 233곳만 |
|---|---|---|---|
| 전국 합산 | 1.1978 | 1.2010 | 1.1994 |
| 구·시·군 평균 | 1.2808 | 1.2768 | 1.2779 |
| 구·시·군 중앙값 | 1.2783 | 1.2779 | 1.3009 |
| K > 1인 곳 | 223 | 223 | |

가장 크게 바뀐 곳은 영덕군(2.477 → 1.472)이다. 보고서가 튀는 값으로 들었던 영덕 2.48은 입력 오류였다. 18·19·21대의 K는 바뀌지 않는다. 바뀐 공개 수치 전체는 `published_figures_before_after.csv`에 있다.

## 값을 정한 방법

1. 20대 개표상황표의 공개 판독값을 시군구별로 더해 정리 파일과 칸별로 비교했다.
2. 판독값이 없거나 공식 득표와 맞지 않는 표는 원본 이미지를 직접 읽었다. 이 읽기에는 AI를 썼다.
3. 시군구 합계가 공식 득표와 정확히 같을 때만 그 합계로 고쳤다.
4. 이미 맞던 칸 52개로 시험했더니 원본 합계가 모두 기존 값과 같았다.

손으로 개표한 표(거소·선상, 재외, 분류기를 쓰지 않은 관외사전)는 기존 파일의 방식대로 분류 열에 넣었다. `청주시흥덕구` 행은 흥덕구와 서원구의 합이다.

`U_all`은 득표 칸이 크게 틀렸던 12곳과 청주시흥덕구에서만 개표상황표 합계로 바꿨다. 다른 곳의 `U_all`에도 개표상황표와 작은 차이가 남아 있다.

## 확인만 하고 고치지 않은 것

- 20대 파일의 연령 열은 2022년 자료가 아니다. `over60`은 18대 파일, `under50`은 19대 파일의 값과 같다. 20대의 연령 관련 수치(60대 이상 10%p 당 미분류율 +1.78%p)는 이 값으로 계산되었다. 2022년 연령 자료로 바꾸거나 2012·2017년 값이라고 표시할 것을 제안한다.
- 오산시는 원본 쪽 상당수를 읽을 수 없어 재확인 값을 확인하지 못했다. 기존 복원값을 그대로 뒀다.
- 원래 공식 득표와 맞던 130곳은 분류와 재확인 사이에 서로 상쇄되는 오류가 있는지 표마다 다시 읽지 않았다. 판독값 합계와 견줘 큰 차이가 없는 것만 확인했다.

## 파일

| 파일 | 내용 |
|---|---|
| `change_log.csv` | 고친 칸마다 파일, 시군구, 열, 이전값, 새값, 근거 |
| `k20_district_check.csv` | 20대 249곳의 공식 득표와 수정 전후 차이, 남은 까닭 |
| `k20_K_by_district.csv` | 20대 시군구별 K의 이전 값과 새 값 |
| `published_figures_before_after.csv` | 보고서와 대시보드에서 바뀐 수치 |
| `evidence/` | 20대 개표상황표별 값, 19대 봉화군 개표단위, 21대 울릉군 원본 13장 |

## 다시 실행하기

```bash
# 1단계. 고치기 전 데이터를 받아 수정 칸만 반영한다
git checkout f69eca3 -- corrected_data
python analysis/data_fix_2027_01/apply_fix.py

# 2단계. 공식 결과와 대조한다
python analysis/data_fix_2027_01/verify.py

# 3단계. 20대가 들어간 수치와 그림을 다시 만든다
python analysis/data_fix_2027_01/refresh.py /tmp/k20_refresh
python analysis/data_fix_2027_01/extra_figures.py /tmp/k20_refresh
python analysis/k21_classified_recheck/build_winner_k.py
```

`refresh.py`는 고치기 전 데이터로 돌렸을 때 이미 공개된 20대 수치를 모두 그대로 재현했다. `residuals_20_vs_21.png`와 `or_ci_change.png`는 그리기 스크립트가 저장소에 없어 `extra_figures.py`로 새로 그렸다. `or_ci_change.png`의 오른쪽 그림에서는 공식 결과와 맞지 않는 제천을 뺐다.
