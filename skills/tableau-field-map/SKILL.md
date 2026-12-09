---
name: tableau-field-map
description: Tableau 워크북(.twbx/.twb)의 계산식 리니지 맵을 만든다 — 원본 컬럼 → 계산식 → 시트 → 대시보드 흐름, 통합 후보(유사 로직), 미사용 후보, 이름 점검. Use when the user gives a Tableau workbook and asks to analyze calculated fields, trace where a field comes from or what depends on it, find duplicate or unused calculations, clean up a messy workbook, or "계산식 지도/리니지/의존관계/중복 계산식/태블로 정리" 같은 요청. 결과는 오프라인 단일 HTML(map.html)과 리포트(map.md).
---

# Tableau Field Map

워크북 하나를 읽어 **계산식이 원본 컬럼에서 어떻게 만들어졌는지** 그리고 **어디에 쓰이는지**를 정리한다. 읽기 전용이다 — 워크북을 수정하지 않는다.

## 실행

스크립트는 이 플러그인 루트의 `twbmap.py`다. 이 스킬 폴더(`skills/tableau-field-map/`) 기준으로 `../../twbmap.py`다.
Python 3.9+만 있으면 된다. 설치할 것이 없다.

```bash
python "<플러그인 루트>/twbmap.py" "<워크북>.twbx" --out "<사용자 작업 폴더>/out" [--lang en]
```

- `python`이 없으면 `python3`(macOS/Linux) 또는 `py`(Windows)를 쓴다.
- **사용자가 영어로 말하면 `--lang en`을 붙인다.** `map.md`·콘솔 메시지·`map.html`의 기본 UI가 영어가 된다. 한국어면 생략(기본 `ko`). 답변도 사용자가 쓴 언어로 한다.
- `--out`은 **사용자의 작업 폴더** 아래로 잡는다. 플러그인 폴더 안에 쓰지 마라(업데이트 때 사라진다).
- 사용자가 경로를 안 줬으면 현재 폴더의 `.twbx`/`.twb`를 찾아 어떤 파일을 쓸지 확인하라.
- 종료코드: `0` 성공 / `1` 입력 오류 / `2` **해석 못 한 필드 참조가 있음**. `2`면 출력된 `[미해석]` 목록을 사용자에게 그대로 보여주고, 추측으로 메우지 마라.

## 결과를 사용자에게 알리는 법

1. 요약 한 줄(계산식·파라미터·원본·시트·대시보드 수, 최대 층, 유사 쌍, 미해석)을 먼저 전한다.
2. `map.md`를 읽고 **통합 후보**와 **미사용 후보**를 상위 몇 개만 뽑아 설명한다. 전체를 붙여넣지 마라.
3. `map.html`의 절대 경로를 알려주고 브라우저로 열도록 안내한다. (Windows `start`, macOS `open`, Linux `xdg-open`. 사용자가 원하지 않으면 열지 마라.)
4. `map.html` 사용법: 왼쪽 목록에서 필드 선택 → 그래프(좌→우 = 원본→대시보드), `⇄ 역방향`은 대시보드에서 거슬러 올라감, `전체 맵`은 전체 계산식 한 화면.

## 지켜야 할 것

- **근거 강도를 구분해서 말한다.** 통합 후보(유사 로직)는 근거가 강하고, 이름 점검(리네임 제안)은 약하다. 같은 확신으로 말하지 마라.
- **"미사용"은 "미사용 후보"다.** 대시보드 파라미터 컨트롤은 시트 의존성에 잡히지 않는다. 삭제를 권하기 전에 Tableau에서 직접 확인하라고 말한다.
- 통합·리네임은 **제안까지만** 한다. 워크북을 고치려 들지 마라.
- 산출물(`out/`)에는 워크북의 필드명·시트명이 그대로 들어간다. 사용자가 회사 워크북을 분석했다면 `out/`을 git에 올리거나 외부에 공유하지 말라고 한 번 알려준다.
- `.hyper`(데이터 추출본)는 열지 않는다. 도구도 열지 않는다.

## 써볼 샘플

`examples/salesforce-opportunities.twb` — Salesforce가 대시보드 제작용으로 제공하는 샘플 기회 데이터. 계산식 11개·시트 8개·대시보드 1개라 한눈에 보기 좋다.

더 깊은 설계(이름 해석 규칙, 함정)는 `docs/ARCHITECTURE.md`.
