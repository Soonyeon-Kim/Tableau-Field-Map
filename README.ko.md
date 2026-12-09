# Tableau-Field-Map

**한국어** · [English](README.md)

**Tableau 워크북의 계산식이 어디서 와서 어디에 쓰이는지, 한 장의 지도로 보여주는 도구.**

> Map where every calculated field in a Tableau workbook comes from and where it is used.
> Drop in a `.twbx`, get an offline HTML lineage map plus a list of duplicate-logic candidates.
> Python standard library only — no install, no API key, no network.

![계산식 Win rate의 리니지: 원본 컬럼 → 계산식 → 시트 → 대시보드](docs/readme/lineage.png)

<sub>위 화면은 Salesforce가 대시보드 제작용으로 제공하는 샘플 기회 데이터([`examples/`](examples/salesforce-opportunities.twb))로 만들었다. `Win rate`가 어떤 원본 컬럼에서 만들어지고, 어떤 시트·대시보드에 쓰이는지 한눈에 보인다.</sub>

## 시작하기

**Claude Code (권장)**

```bash
claude plugin install tableau-field-map --marketplace Soonyeon-Kim/Tableau-Field-Map
```

설치 후 Claude Code를 재시작하고, 워크북이 있는 폴더에서 말하면 된다.

```text
이 Summary.twbx 계산식 리니지 맵 만들어줘
Win rate가 어떤 컬럼에서 만들어졌는지, 어느 대시보드에 쓰이는지 알려줘
중복되거나 안 쓰는 계산식이 있는지 찾아줘
```

Claude가 `map.html`을 만들고, 통합 후보와 미사용 후보를 요약해 준다.

**Claude Code 없이 (CLI)**

```bash
git clone https://github.com/Soonyeon-Kim/Tableau-Field-Map.git
cd Tableau-Field-Map
python twbmap.py "<내 워크북>.twbx" --out out/
```

영어 리포트가 필요하면 `--lang en`을 붙인다. `map.md`·콘솔 메시지·`map.html` 기본 UI가 영어가 된다(기본값은 `ko`).

Python 3.9+ 외에 필요한 것이 없다. 코드를 고칠 필요도 없다 — 워크북 경로만 바꿔 넣으면 된다.
먼저 써보고 싶으면 샘플로 실행한다.

```bash
python twbmap.py examples/salesforce-opportunities.twb --out out/sample
```

`out/sample/map.html`을 브라우저로 열면 위 화면이 나온다. 단일 파일이고 CDN이 없어서 인터넷이 막힌 사내망에서도 열린다.

## 무엇을 보여주나

`out/`에 세 파일이 만들어진다.

| 파일 | 용도 |
|---|---|
| `map.html` | 브라우저로 여는 리니지 맵. 단일 파일, 오프라인 |
| `map.md` | 통합 후보·재사용도·미사용 후보·이름 점검 리포트. git diff로 변경을 추적할 수 있다 |
| `map.json` | 위 둘의 원자료 |

### 리니지: 원본 → 계산식 → 시트 → 대시보드

왼쪽 목록에서 필드를 고르면 그 필드의 상류(무엇으로 만들어졌나)와 하류(어디에 쓰이나)가 그려진다.
`⇄ 역방향`은 대시보드에서 거슬러 올라가고, `전체 맵`은 모든 계산식을 한 화면에 보여준다.

![전체 맵: 원본 컬럼·계산식·시트·대시보드를 한 화면에](docs/readme/fullmap.png)

### 통합 후보: 비슷한 계산식 찾기

수식이 거의 같은 쌍을 찾아 준다. 카테고리 문자열만 다른 동일 구조는 파라미터 하나로 합칠 수 있는 경우가 많다.

![통합 후보 탭: 유사도 0.949, 0.908 쌍](docs/readme/merge.png)

그 밖에 **미사용 후보**, **복잡도**(수식 길이·층), **이름 점검** 탭이 있다.

## 믿어도 되는 만큼만 말한다

- **읽기 전용이다.** 워크북을 수정하지 않는다. 통합·리네임은 제안까지만 한다.
- **추측하지 않는다.** 해석하지 못한 필드 참조는 목록으로 출력하고 종료코드 `2`로 실패한다.
- **근거 강도를 구분한다.** 통합 후보(유사 로직)는 근거가 강하고, 이름 점검(리네임 제안)은 약하다. 화면에도 그렇게 표시된다.
- **"미사용"은 "미사용 후보"다.** 대시보드 파라미터 컨트롤은 시트 의존성에 잡히지 않으니 지우기 전에 Tableau에서 직접 확인하라.

## ⚠️ 산출물에는 워크북의 필드명이 그대로 들어간다

회사 워크북을 분석했다면 `out/`을 git에 올리거나 외부에 공유하지 마라. `.gitignore`가 `out/`·`descriptions.json`·`*.local.*`와
`.twbx`/`.twb`/`.hyper`를 막고 있다(워크북에는 데이터가 내장된다). 해제하지 마라.
이 저장소에 커밋된 워크북은 `examples/`의 공개 샘플 하나뿐이다.

## 개발

```bash
python test_twbmap.py      # 15/15 통과 기대
```

| 문서 | 내용 |
|---|---|
| [`ESSENTIAL.md`](ESSENTIAL.md) | 5분 요약 · 인수인계 |
| [`docs/PRD.md`](docs/PRD.md) | 무엇을·왜 |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | 어떻게 — 파이프라인, 이름 해석 규칙, **함정** |
| [`CLAUDE.md`](CLAUDE.md) | 코딩 에이전트용 작업 규칙 (영문: [`CLAUDE.en.md`](CLAUDE.en.md)) |

## 라이선스

MIT — [`LICENSE`](LICENSE)
