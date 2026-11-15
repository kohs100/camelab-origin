# CAMELab 논문 그래프 (Origin 2020)

CAMELab 연구실 논문용 그래프를 Origin 2020으로 만들기 위한 레포입니다. 디자인 규칙, Python 자동화 코드, Claude Code skill이 들어 있습니다.

`data/` 아래에 데이터(TSV)와 참고 그림(PNG)을 넣고 Claude Code에 그래프를 만들어 달라고 하면, `origin-figures` skill이 연구실 디자인 규칙에 맞는 Origin 프로젝트(`.opju`)와 미리보기 이미지를 만듭니다.

## 필요 환경

- Windows와 OriginPro 2020 (9.70). 2021 이상용 `originpro` 패키지는 2020에서 동작하지 않아 `originext==1.0.9`를 씁니다.
- [uv](https://docs.astral.sh/uv/). Python 3.8은 uv가 설치합니다(`originext` 1.0.9가 cp37/cp38 wheel만 제공).
- (선택) Claude Code. 레포를 열면 `.claude/skills/origin-figures`의 skill이 자동으로 잡힙니다.

```
uv sync
```

## 구성

| 경로 | 내용 |
|---|---|
| `docs/origin_style.md` | 수치 서식 규격: 캔버스(최대 7 × 2.3 in), 글꼴, 축·눈금, 범례, 색 팔레트, 해칭, 내보내기 |
| `docs/origin_style_aesthetic.md` | 레이아웃·표현 판단 기준: 공간 사용, 라벨 거리, 범례 위치, 색과 그레이스케일, 패널 |
| `.claude/skills/origin-figures/SKILL.md` | Origin 자동화 방법, API, 서식 트리 노드, 레시피, 함정 정리 |
| `src/origin/` | 공통 로직 Python 패키지 (아래 참고). 그림별 코드는 두지 않습니다 |
| `templates/` | 차트 종류별 빌드 스크립트 템플릿. 새 그림은 여기서 복사해 시작합니다 |
| `examples/` | 손으로 만든 참고 그래프 `.opju`와 컬러·그레이스케일 렌더링 |
| `themes/Paper2.oth` | 연구실 기본 그래프 테마 |
| `data/` | 그림별 데이터, 빌드 스크립트(`build.py`), 결과물. **git에 올리지 않습니다** (`.gitignore`) |

`src/origin/`:

| 모듈 | 역할 |
|---|---|
| `session.py` | Origin COM 세션(`Origin`), LabTalk 실행, 워크시트 입출력, 서식 트리 적용, 오브젝트 배치(`place`), 저장, 내보내기 |
| `style.py` | 디자인 규칙 상수와 헬퍼: 팔레트, 범례, 텍스트, 좌표 변환(`Frame`), 테마 적용 |
| `figure.py` | 빌드 스크립트 뼈대: 데이터 폴더, TSV 읽기, 워크시트(`Col`), 그래프 생성, 내보내기·저장, 멈춤 감시 |
| `layout.py` | 배치 헬퍼: 범례 줄 나누기, 페이지 폭, 축 제목, 묶음 라벨, 기준선·구분선 |
| `charts.py` | 자주 쓰는 서식 트리 조각: 묶음 막대, 누적 막대, 축, 해칭·선 코드 |
| `oc/*.c` | Origin C 헬퍼 (서식 트리 저장·적용, 프로젝트 구조 덤프) |
| `inspect.py` | 기존 `.opju`의 구조와 서식 트리 덤프 (원본은 건드리지 않음) |
| `render.py` | `.opju`를 PNG와 그레이스케일 PNG로 렌더링 |
| `toy_data.py` | 템플릿용 합성 데이터를 `data/toy_*/`에 생성 |

`templates/`: `grouped_bar.py`(묶음 막대), `grouped_stacked.py`(누적 막대 + 축 끊김), `timeline_line.py`(계단선), `panels.py`(X축 공유 패널), `heatmap_hatch.py`(히트맵 + 해칭).

## 사용법

Claude Code로 만들 때는 `data/<번호_이름>/`에 TSV와 참고 PNG를 넣고 그림을 요청하면 됩니다. Claude가 가장 가까운 템플릿을 `data/<번호_이름>/build.py`로 복사해 그 그림에 맞게 고칩니다. 공통으로 쓸 기능은 `src/origin/`에 추가합니다. 직접 실행할 때는:

```
# 그림 빌드 (data/<폴더>/에 .opju, *_origin.png, *_origin_gray.png 생성)
uv run python data/08_waterfall/build.py

# 새 그림: 템플릿을 복사해서 CONFIG와 read()를 고친 뒤 실행
cp templates/grouped_bar.py data/09_new/build.py

# 템플릿을 토이 데이터로 실행: 입력 데이터 생성 후 빌드
uv run python -m origin.toy_data
uv run python templates/grouped_bar.py data/toy_grouped_bar

# 기존 프로젝트 분석 / 렌더링
uv run python -m origin.inspect examples/example_grouped_bar.opju <출력 폴더>
uv run python -m origin.render examples/*.opju
```

- Origin은 화면에 보이지 않는 별도 인스턴스로 실행됩니다. 열려 있는 Origin 창은 건드리지 않습니다.
- PNG를 내보낼 때마다 Origin의 그레이스케일 내보내기로 `*_gray.png`를 함께 만듭니다. 흑백에서도 시리즈가 구분되는지 확인하는 용도입니다.
- 다른 PC에서 연구실 기본 테마를 쓰려면 그래프를 만든 뒤 `style.apply_theme(og)`를 호출합니다.

## 디자인 규칙 추가

새 규칙은 코드 주석이 아니라 문서에 적습니다. 수치 규격은 `docs/origin_style.md`에, 배치와 표현에 관한 판단 기준은 `docs/origin_style_aesthetic.md`에 추가합니다. 그림을 만들거나 고칠 때는 두 문서를 먼저 읽습니다.

## 주의: EPS 내보내기 폰트 설정 (Type 3 / Built-In)

Origin의 EPS 내보내기 대화상자 **Fonts** 항목은 그림 속 글자를 파일에 담는 방식을 정합니다.

| 선택지 | 동작 | 문제 |
|---|---|---|
| **Use Outline Fonts** (Origin 기본값) | 글자를 **Type 3 폰트**로 파일에 넣습니다(글자 모양을 도형 경로로 저장) | 어디서 열어도 똑같이 보이지만, **Type 3 폰트를 금지하는 학회 PDF 검사에 걸립니다.** 연구실에서 실제로 걸린 적이 있습니다 |
| **Use Built-In Fonts** (연구실 기본값) | 폰트를 넣지 않고 이름(Arial)만 적습니다 | EPS를 PDF로 바꾸는 쪽(LaTeX, Ghostscript 등)에 Arial이 없으면 **다른 글꼴로 바뀝니다** |
| **Use Substitution** | `Origin2020/oeps.ini`의 `[FontTable]` 표대로 PostScript 기본 폰트로 바꾸고, 표에 없는 폰트는 Outline으로 보냅니다 | 기본 설치에서는 표가 비어 있어 Outline과 결과가 같습니다(Type 3) |

- **Adobe Type (1 / 3 / 42) 드롭다운:** Origin 2020에서는 위 세 방식 어느 것에서도 결과가 바뀌지 않았습니다. 이 값으로 Type 3를 피할 수 없습니다.
- **코드:** 이 레포의 `export_graph`는 EPS를 기본으로 **Built-In Fonts**로 내보냅니다.
- **GUI:** Origin에서 직접 내보낼 때는 대화상자에서 Built-In으로 바꿔야 합니다.
- **제출 전 확인:** 최종 PDF에서 Type 3 폰트가 없는지, 글꼴이 Arial로 들어갔는지 확인합니다. Acrobat의 문서 속성 → 글꼴, 또는 `pdffonts`로 볼 수 있습니다.
