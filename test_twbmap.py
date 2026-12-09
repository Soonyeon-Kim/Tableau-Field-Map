#!/usr/bin/env python
"""twbmap 자체 검사.

    PYTHONUTF8=1 python test_twbmap.py

기준 워크북은 공개 샘플 `examples/salesforce-opportunities.twb`, 실측값은 옆의
`.fixture.json`이다. 둘 중 하나라도 없으면 구조에 의존하지 않는 검사만 돌린다.
(사내 워크북을 쓰는 검사는 이 파일에 두지 않는다 — 필드명이 새면 안 된다)
"""
import contextlib
import io
import json
import tempfile
from pathlib import Path

import twbmap

EX = Path(__file__).parent / "examples"
WB = EX / "salesforce-opportunities.twb"
FIXTURES = EX / "salesforce-opportunities.fixture.json"


def test_field_refs():
    """문자열 리터럴과 주석 안의 대괄호를 필드로 오인하면 없는 엣지가 생긴다."""
    assert twbmap.field_refs("[a] + [b]") == [(None, "[a]"), (None, "[b]")]
    assert twbmap.field_refs("IF [x] = '[가짜]' THEN 1 END") == [(None, "[x]")]
    assert twbmap.field_refs("// [주석]\n[real]") == [(None, "[real]")]
    # [DS].[field]가 먼저 잡혀야 [Parameters]가 필드로 오인되지 않는다
    assert twbmap.field_refs("[Parameters].[P1] + [z]") == [("Parameters", "[P1]"), (None, "[z]")]


def test_cycle_detection():
    nodes = {"a": {}, "b": {}}
    cycles = twbmap.add_layers(nodes, [("a", "b", "calc"), ("b", "a", "calc")])
    assert set(cycles) == {"a", "b"}, cycles
    nodes = {"a": {}, "b": {}, "c": {}}
    assert twbmap.add_layers(nodes, [("a", "b", "calc"), ("b", "c", "calc")]) == []
    assert nodes["c"]["layer"] == 2


def test_dtd_rejected():
    try:
        twbmap.safe_parse(b"<!DOCTYPE x [<!ENTITY a 'b'>]><x/>")
    except SystemExit:
        return
    raise AssertionError("DTD가 있는 XML을 통과시켰다")


def test_html_payload_cannot_break_out():
    """필드 이름에 </script>가 있어도 스크립트 태그를 탈출하면 안 된다."""
    import json as _json
    evil = {"nodes": [{"caption": "</script><img src=x onerror=alert(1)>", "desc": "a & b"}]}
    out = twbmap.html_payload(evil)
    assert "</script" not in out.lower(), out
    assert "<" not in out and ">" not in out and "&" not in out, out
    assert _json.loads(out)["nodes"][0]["caption"] == evil["nodes"][0]["caption"]
    assert _json.loads(out)["nodes"][0]["desc"] == "a & b"


def test_descriptions_never_overwritten():
    """사람이 쓴 설명이 재생성으로 사라지면 안 된다."""
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "desc.json"
        nodes = {"x": {"id": "x", "kind": "calc", "caption": "필드X"}}
        twbmap.sync_descriptions(p, nodes)
        data = json.loads(p.read_text("utf-8"))
        data["x"]["desc"] = "사람이 쓴 설명"
        data["x"]["reviewed"] = True
        p.write_text(json.dumps(data, ensure_ascii=False), "utf-8")

        nodes["y"] = {"id": "y", "kind": "calc", "caption": "필드Y"}
        after = twbmap.sync_descriptions(p, nodes)
        assert after["x"]["desc"] == "사람이 쓴 설명"
        assert after["x"]["reviewed"] is True
        assert after["y"]["desc"] == ""


def test_pointerdown_does_not_capture():
    """pointerdown에서 곧바로 setPointerCapture를 하면 click이 <svg>로 리타깃돼
    .node까지 내려오지 않는다 — 노드 클릭이 통째로 죽는다.

    사람 손은 누르고 떼는 사이에 1~3px 움직이므로 실제로는 항상 죽고,
    0px 합성 클릭으로는 재현되지 않아 한 번 그대로 나갔다. 여기서 막는다.
    """
    tpl = (Path(__file__).parent / "template.html").read_text("utf-8")
    assert tpl.count("svg.addEventListener('pointerdown'") == 1, "핸들러가 바뀌었다 — 이 검사를 고쳐라"
    handler = tpl.split("svg.addEventListener('pointerdown'")[1].split("});")[0]
    assert "setPointerCapture" not in handler, "pointerdown에서 포인터를 잡으면 노드 클릭이 죽는다"
    assert "setPointerCapture" in tpl, "드래그가 화면 밖으로 나가면 끊긴다 — pointermove에서는 잡아야 한다"


def _run_main(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = twbmap.main([str(a) for a in argv])
    return code, buf.getvalue()


def test_lang_en_outputs_english():
    """--lang en: map.md·콘솔·HTML 기본 언어가 영어. 기본값(ko)은 그대로 한국어여야 한다(기존 사용자 보호)."""
    import re
    hangul = re.compile(r"[가-힣]")
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        base = [WB, "--descriptions", d / "desc.json"]
        code, out = _run_main(*base, "--out", d / "ko")
        assert code == 0 and "계산식" in out
        assert "## 통합 후보" in (d / "ko" / "map.md").read_text("utf-8")
        assert "const DEFAULT_LANG = 'ko' ===" in (d / "ko" / "map.html").read_text("utf-8")

        code, out = _run_main(*base, "--out", d / "en", "--lang", "en")
        assert code == 0, out
        assert "calc" in out and not hangul.search(out), out    # 콘솔 요약에 한글이 없다
        md = (d / "en" / "map.md").read_text("utf-8")
        assert "## Merge candidates" in md and "## 통합 후보" not in md
        assert "Similarity" in md and "## Unused candidates" in md
        assert "const DEFAULT_LANG = 'en' ===" in (d / "en" / "map.html").read_text("utf-8")

        # 해석 실패 경로도 영어로 나온다
        wb = d / "x.twb"
        wb.write_text("<workbook><datasources><datasource name='DS'><column name='[a]'"
                      " caption='A'><calculation formula='[missing] + 1'/></column>"
                      "</datasource></datasources></workbook>", "utf-8")
        code, out = _run_main(wb, "--out", d / "u", "--descriptions", d / "d2.json", "--lang", "en")
        assert code == 2 and "[unresolved]" in out and "missing" in out, out
        assert "미해석" not in out, out
        _, out = _run_main(d / "none.twb", "--lang", "en")
        assert "[error]" in out, out


def test_render_md_translates_rename_reasons():
    """이름 점검의 사유는 분석 결과에 한국어 키로 들어 있다. 영어 리포트에서는 번역돼야 한다."""
    data = twbmap.build(twbmap.parse(twbmap.load_twb(WB)), twbmap.analyze(twbmap.parse(twbmap.load_twb(WB))), {})
    data["analyses"]["rename"] = [{"field": "X", "why": "기본 이름이 그대로 남아 있다"}]
    assert "Default name left unchanged" in twbmap.render_md(data, "en")
    assert "기본 이름이 그대로 남아 있다" in twbmap.render_md(data, "ko")


def test_claude_md_translations_in_sync():
    """CLAUDE.md(한글, 에이전트가 읽는 원본)와 CLAUDE.en.md의 구조가 어긋나면 안전 규칙이 한쪽에서만 사라진다.

    내용까지는 못 보지만, DON'T 항목 하나를 한쪽에서만 지우거나 추가하는 실수는 개수로 잡힌다.
    """
    import re
    root = Path(__file__).parent

    def shape(name):
        lines = (root / name).read_text("utf-8").splitlines()
        count = lambda pat: sum(bool(re.match(pat, ln)) for ln in lines)
        return {"h2": count(r"## "), "bullets": count(r"\s*- "),
                "numbered": count(r"\d+\. "), "fences": count(r"\s*```")}

    ko, en = shape("CLAUDE.md"), shape("CLAUDE.en.md")
    assert ko == en, f"CLAUDE.md와 CLAUDE.en.md 구조가 다르다: ko={ko} en={en}"


def test_fit_leaves_room_for_minimap():
    """가로로 넓은 그래프가 오른쪽 위 미니맵 밑으로 들어가면 마지막 열(대시보드)이 가려진다.

    fit()이 화면 폭 전체에 맞추던 때의 증상이다. 크기 계산을 순수 함수 fitScale로 빼 두었으므로
    Node로 그 함수만 꺼내 돌린다. Node가 없으면 건너뛴다(사용자 실행에는 Node가 필요 없다).
    """
    import shutil
    import subprocess
    import re
    node = shutil.which("node")
    if node is None:
        print("! node가 없어 test_fit_leaves_room_for_minimap은 건너뛴다")
        return
    tpl = (Path(__file__).parent / "template.html").read_text("utf-8")
    m = re.search(r"function fitScale\(.*?\n}\n", tpl, re.S)
    # 호출부 회귀: mini는 <svg>라 offsetWidth가 undefined다 → gutter NaN → 그래프가 통째로 깨진다
    assert "mini.offsetWidth" not in tpl, "mini는 SVG 요소다 — getBoundingClientRect().width를 써라"
    assert m, "fitScale 함수가 없다 — fit()이 미니맵 자리를 계산하지 않는다"
    js = m.group(0) + """
const [bw, bh, rw, rh, gutter] = [1500, 220, 1300, 500, 216];
const k = fitScale(bw, bh, rw, rh, gutter);
console.log(JSON.stringify({k, right: 20 + bw * k, limit: rw - gutter}));
"""
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, check=True).stdout
    r = json.loads(out)
    assert r["right"] <= r["limit"] + 1e-6, r   # 그래프 오른쪽 끝이 미니맵 띠 왼쪽에 머문다
    # 여유가 충분하면(작은 그래프) 줄이지 않는다
    js2 = m.group(0) + "console.log(fitScale(400, 200, 1300, 500, 216))"
    assert float(subprocess.run([node, "-e", js2], capture_output=True, text=True, check=True).stdout) == 1.0


def test_dashboard_scope_selector():
    """대시보드 선택기: 2개 미만이면 숨겨져야 하고, 전체 맵은 반드시 dashScope를 거친 뒤 그려야 한다.

    "전체(모든 대시보드)" 옵션은 없다 — 전체 맵의 기준은 항상 대시보드 하나다
    (대시보드가 하나도 없는 워크북에서만 dashScope가 ''로 빈다). `render()`가 `ALL`을
    직접 쓰면 대시보드를 골라도 전체 맵이 그대로라 조용히 무시된다 — `fullScope()`를
    거치는지 확인한다.
    """
    tpl = (Path(__file__).parent / "template.html").read_text("utf-8")
    assert 'id="dashwrap" style="display:none"' in tpl, "기본 숨김 상태가 바뀌었다 — 이 검사를 고쳐라"
    assert "if (DASHBOARDS.length >= 2) {" in tpl
    assert "dashwrap.style.display = 'inline-flex';" in tpl
    assert "const keep = full ? fullScope() : lineage(id);" in tpl, \
        "전체 맵이 ALL을 직접 참조하면 대시보드 선택이 무시된다"
    assert "dash_all" not in tpl, "전체(모든 대시보드) 옵션이 되살아났다 — 전체 맵은 대시보드 하나로 고정한다"
    assert "let dashScope = DASHBOARDS[0]?.id ?? '';" in tpl, \
        "대시보드가 있으면 기본으로 그중 하나를 스코프로 잡아야 한다"
    # dashboard -> sheet("show") · field -> sheet("use") 엣지 둘 다 필드/시트가 from이고
    # 대시보드/시트가 to다. 그래서 "대시보드가 포함한 시트"도 "시트가 쓰는 필드"도
    # DOWN이 아니라 UP으로 찾아야 한다. 반대로 하면 scopeOf()가 조용히 빈 집합만 반환한다
    # — 실제로 두 방향 다 한 번씩 틀렸다.
    assert "const sheets = (UP.get(dashId) ?? []).filter(s => N.get(s).kind === 'sheet');" in tpl, \
        "scopeOf가 DOWN으로 시트를 찾으면 모든 대시보드 스코프가 조용히 비어버린다"
    assert "for (const s of sheets) for (const f of UP.get(s) ?? []) {" in tpl, \
        "scopeOf가 DOWN으로 필드를 찾으면 모든 대시보드 스코프가 조용히 비어버린다"
    # 시트·대시보드는 이제 체크박스 없이 항상 포함된다 — scopeOf가 자기 자신도 keep에 넣는지 확인.
    assert "keep.add(dashId);" in tpl and "for (const s of sheets) keep.add(s);" in tpl, \
        "scopeOf가 대시보드·시트 자신을 keep에 안 넣으면 전체 맵에 시트가 안 보인다"
    assert 'id="ws"' not in tpl and "withSheets" not in tpl, \
        "시트·대시보드 포함 체크박스는 제거하고 항상 포함하기로 했다"


def test_dashboard_scope_is_top_level_filter():
    """대시보드 스코프는 맵뿐 아니라 좌측 목록·개별 리니지에도 걸리는 최상위 필터다.

    Dashboard 폴더만 스코프 필터에서 빼야 한다 — 안 그러면 다른 대시보드로 못 옮겨간다.
    대시보드 파라미터(dashsel)와 좌측 목록의 Dashboard 선택은 값이 항상 같아야 하므로
    양쪽 다 selectDashboard() 하나로 들어와야 한다 — 따로 두면 한쪽만 바꿨을 때
    다른 쪽이 조용히 안 맞아버린다.
    """
    tpl = (Path(__file__).parent / "template.html").read_text("utf-8")
    assert "const scope = dashScope ? scopeOf(dashScope) : null;   // 대시보드 스코프 = 최상위 필터" in tpl, \
        "lineage()의 하류가 대시보드 스코프를 안 타면 최상위 필터가 아니다"
    assert "walk(DOWN, n => !scope || scope.has(n));" in tpl
    assert "folder.key === 'dashboard' || !scope || scope.has(n.id)" in tpl, \
        "좌측 목록이 스코프를 안 타면 Sheet/Parameter/CustomDimension/CustomMeasure/DataSource가 안 걸러진다"
    assert "if (N.get(id).kind === 'dashboard') { selectDashboard(id); return; }" in tpl, \
        "그래프·좌측 목록 어디서 대시보드를 골라도 select()를 거치므로 여기서 갈라야 한다"
    assert "function selectDashboard(dashId) {" in tpl
    assert "dashsel.value = dashId;" in tpl, \
        "좌측 목록에서 대시보드를 고르면 dashsel 값도 따라가야 한다(반대 방향은 이미 dashsel이 select 값)"
    assert "dashsel.onchange = () => selectDashboard(dashsel.value);" in tpl, \
        "dashsel 변경도 selectDashboard 하나로 들어와야 좌측 목록과 어긋나지 않는다"


def test_counts_include_every_kind():
    """파라미터가 없는 워크북에서 counts에 param 키가 빠지면 화면 헤더가 'undefined'로 찍힌다."""
    data = twbmap.build(twbmap.parse(twbmap.load_twb(WB)), {}, {})
    counts = json.loads(json.dumps(data, default=str))["counts"]
    for kind in ("calc", "param", "source", "sheet", "dashboard"):
        assert kind in counts, counts


def test_unresolved_is_not_silent():
    """해석 못 한 참조가 있으면 조용히 성공하면 안 된다 (PRD 성공 기준: 환각 없음)."""
    with tempfile.TemporaryDirectory() as d:
        wb = Path(d) / "x.twb"
        wb.write_text("<workbook><datasources><datasource name='DS'><column name='[a]'"
                      " caption='A'><calculation formula='[없는필드] + 1'/></column>"
                      "</datasource></datasources></workbook>", "utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = twbmap.main([str(wb), "--out", str(Path(d) / "out"),
                                "--descriptions", str(Path(d) / "desc.json")])
    assert code == 2, code
    assert "없는필드" in buf.getvalue(), buf.getvalue()


def test_workbook():
    """공개 샘플 실측값(examples/*.fixture.json). 파서를 고치면 이 숫자들이 먼저 깨진다."""
    fx = json.loads(FIXTURES.read_text("utf-8"))
    model = twbmap.parse(twbmap.load_twb(WB))
    an = twbmap.analyze(model)
    kinds = {}
    for n in model["nodes"].values():
        kinds[n["kind"]] = kinds.get(n["kind"], 0) + 1

    for kind, want in fx["kinds"].items():
        assert kinds[kind] == want, (kind, kinds)

    # 추측으로 메우지 않는다 — 참조는 전부 실제 필드로 풀려야 한다
    assert model["unresolved"] == [], model["unresolved"]
    assert model["cycles"] == [], model["cycles"]
    assert an["max_layer"] == fx["max_layer"], an["max_layer"]
    assert len(an["similar"]) >= fx["min_similar"], len(an["similar"])

    # 접미 차이만 있는 쌍이 통합 후보에 실제로 올라오는가
    mark = fx["trend_marker"]
    trend = [s for s in an["similar"] if mark in s["a"] + s["b"]]
    assert len(trend) >= fx["min_trend_pairs"], trend

    # 대시보드 -> 시트. zone은 중복 등장하므로 엣지는 반드시 집합으로 모아야 한다.
    dash = [b for a, b, k in model["edges"] if k == "show" and b == fx["dashboard_id"]]
    assert len(dash) == fx["dashboard_sheets"], len(dash)

    # 리니지 1건 대조. 내부명(@name)은 캡션과 다르고 내용상 오도하기도 한다 —
    # 내부명을 신뢰하면 틀린다. 표시도 대조도 반드시 caption으로 한다.
    target = next(n for n in model["nodes"].values()
                  if n["caption"] == fx["lineage_target"])
    up = [model["nodes"][a]["caption"] for a, b, k in model["edges"] if b == target["id"]]
    assert sorted(up) == sorted(fx["lineage_upstream"]), up

    # 파라미터 상수 수식이 "동일 로직"으로 오탐되면 안 된다
    for g in an["identical"]:
        assert any(ch.isalpha() or ch == "[" for ch in g["formula"]), g


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    if not (WB.exists() and FIXTURES.exists()):
        tests = [t for t in tests if t.__name__ != "test_workbook"]
        print("! 샘플 워크북 또는 픽스처가 없어 워크북 검사는 건너뛴다")
    failed = 0
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"  FAIL  {t.__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} 통과")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
