# Origin 그래프 서식 규격

Origin 2020으로 만드는 그림에 공통으로 적용하는 수치 서식입니다. 항목은 계속 추가합니다.
레이아웃과 배치에 관한 판단 기준은 [origin_style_aesthetic.md](origin_style_aesthetic.md)에 따로 정리합니다.

## 캔버스

| 항목 | 값 |
|---|---|
| 최대 크기 | 7 in × 2.3 in |
| 방향 | Landscape |

## 그래프 테마

- 기본 테마는 `themes/Paper2.oth`입니다(사용자 PC의 시스템 그래프 테마).
- 다른 PC에서는 `style.apply_theme(og)`로 적용합니다. 이 함수는 테마 파일을 Origin User Files의 `Themes/Graph`에 복사한 뒤 이름으로 적용합니다.
- 테마가 정하는 값: 눈금 방향(Out)·길이 4·색, tick label 16 pt, axis title 18 pt, 점선 Y 그리드, 범례 서식(글꼴 크기, 줄 간격, 기호 크기, 테두리, 마진), 색 순서.
- 코드는 테마가 정하는 값을 다시 지정하지 않고, 테마가 정하지 않는 값(축·눈금 두께, 범례 글꼴, 막대·선 서식, 텍스트 오브젝트 등)만 지정합니다.
- 테마는 적용하는 순간에 있는 레이어·범례에만 들어갑니다. 레이어나 범례를 나중에 만들면 테마를 그 뒤에 적용합니다.

## 글꼴

| 항목 | 값 |
|---|---|
| 글꼴 | Arial |
| Tick label | 16 pt |
| Axis title | 18 pt |
| Axis title이 두 줄일 때 Line spacing | -30% |
| 그림 안 주석 텍스트 | 16 pt 굵게 (작은 보조 주석은 14 pt 굵게) |

## 색

시리즈 색은 아래 팔레트에서 고릅니다. 코드 상수는 `src/origin/style.py`에 있습니다.

| 이름 | RGB | 쓰임 |
|---|---|---|
| Gray | `#515151` | 기준선(dense, cuBLAS 등), 기준 시리즈 |
| Red | `#F14040` | 제안 기법(Ours) |
| Blue | `#1A6FDF` | 비교 기법 |
| Green | `#37AD6B` | 비교 기법, 주요 구성 요소 |
| Light red / Salmon / Dark red | `#F89A9A` / `#F47575` / `#C00E0E` | 빨강 계열의 밝기 단계 (ablation 등) |
| Pink | `#FBC4C4` | 빨강 계열의 밝기 단계 (ablation 등) |
| Light blue / Light green | `#8DB8F1` / `#99DFB9` | 파랑·초록 계열의 밝기 단계 |

## 그리드

| 항목 | 값 |
|---|---|
| Y major 그리드 | 표시, 점선(Dot), 연회색(색 인덱스 18), 0.5 pt |
| X major 그리드 | 기본은 끔. 시간축 그래프에서는 점선, 회색(색 인덱스 19), 0.5 pt |

## 데이터 플롯

| 항목 | 값 |
|---|---|
| 막대 테두리 | 검정 1 pt |
| 막대 간격 (Gap between bars) | 20% (stacked 묶음은 10%) |
| 묶음 사이 간격 (Subset gap) | 15% (묶음이 9개 이상 막대로 이루어지면 10%, 막대 간격 0%) |
| 선 그래프 선 두께 | 3 pt |
| Scatter symbol 크기 | 3 |
| 기준선 (예: y = 1) | 검정 short dot 2 pt (Line style 6). 회색 실선 기준 시리즈는 3 pt |
| 구간 구분선 | 검정 dash 2 pt (Line style 5) |
| 화살표 | 검정 2–3 pt, 끝에 화살촉 |

## 패널 이름 상자

| 항목 | 값 |
|---|---|
| 테두리 | 검정 1 |
| 배경 | 흰색 |
| 내부 마진 | 모두 0 |

## 플롯 테두리

| 항목 | 값 |
|---|---|
| 색 | 검정 |
| 두께 | 1.5 pt |

## 축 선과 눈금 (Line and Ticks)

| 항목 | 값 |
|---|---|
| 선·눈금 색 | 검정 |
| 선·눈금 두께 | 1.5 pt |
| Major / Minor 눈금 방향 | 둘 다 Out |
| Major 눈금 길이 | 4 |
| 눈금 위치 | 2nd Y축을 쓰지 않으면 left와 bottom에만 |

### 범위(카테고리)에 붙는 tick label

히트맵의 행·열처럼 tick label이 한 점이 아니라 구간에 붙는 축에는 다음 hack을 씁니다.

- tick length를 2배(8)로 늘립니다.
- Major 눈금은 끄고 Minor 눈금만 남깁니다(Out). Minor 눈금이 구간 경계에 오도록 major 사이에 minor 1개를 둡니다.

## 해칭 (Pattern fill)

| 항목 | 값 |
|---|---|
| 해칭 선 두께 (Pattern width) | 1 |

## 범례 (Legend)

| 항목 | 값 |
|---|---|
| 글꼴 | Arial 16 pt |
| Line spacing | -9% |
| Symbol-line gap | 30 |
| Scatter symbol size | 100% |
| Pattern block width / height | 80% |
| Line thickness | 100% |
| Legend symbol width | 50% (기호가 정사각형에 가깝게 나오도록) |
| Font size | 100% |

### 범례 프레임

| 항목 | 값 |
|---|---|
| 두께 | 1 |
| 색 | 검정 |
| 내부 마진 | 모두 0 |

## 내보내기 (EPS)

| 항목 | 값 |
|---|---|
| Fonts | **Use Built-In Fonts** (Origin 기본값 Outline이 아님) |

- Origin 기본값인 Outline은 글자를 Type 3 폰트로 넣는데, Type 3 폰트 금지 규정에 걸린 적이 있습니다.
- Built-In은 폰트를 넣지 않고 이름(Arial)으로만 참조합니다. 그래서 EPS를 PDF로 바꾸는 쪽(LaTeX, Ghostscript 등)에 Arial이 없으면 다른 글꼴로 대체됩니다. 최종 PDF에서 글꼴이 Arial로 들어갔는지 확인합니다.
- 코드에서는 `export_graph`가 EPS를 기본으로 Built-In으로 내보냅니다(`eps_fonts`).

## 자동화 메모

- 범례 서식 트리의 % 값은 음수로 저장됩니다(`Symbol.BlockWidth = -80`, `LegendSymbolWidth = -50` 등). 양수를 넣으면 무시됩니다. 참고: `examples/example_grouped_bar.opju`.
