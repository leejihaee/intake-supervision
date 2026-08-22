# -*- coding: utf-8 -*-
"""시연 영상 원본 녹화 — Playwright로 실제 앱을 구동하며 15턴 접수면접 → 분석 → 리포트를 녹화한다.

산출물: video_raw/*.webm + events.json (장면 전환 시각 기록, 편집용)
키 값은 화면(password 칸)과 로그 어디에도 노출되지 않는다.
"""
import json
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("C:/apps/intake")
OUT = Path(__file__).parent
VIDEO_DIR = OUT / "video_raw"
APP_URL = "http://localhost:8765/index.html"

TURNS = [
    "안녕하세요, 저는 상담을 맡은 김실습입니다. 채린 씨라고 부르면 될까요? 간단히 자기소개 부탁드려요.",
    "오늘 나눈 이야기는 기록되고, 필요하면 지도교수님과 공유될 수 있어요. 괜찮을까요?",
    "오늘 상담실에는 어떻게 오게 되었나요?",
    "그랬군요. 요즘 학교에서 지내는 건 어떤가요?",
    "친구들 이야기를 꺼내기가 쉽지 않았을 텐데, 말해줘서 고마워요. 그때 어떤 마음이었어요?",
    "많이 외로웠겠어요. 혹시 그런 마음이 들 때 기대는 사람이나 방법이 있나요?",
    "어머니와는 요즘 어떻게 지내요?",
    "초등학교 때는 친구들과 어땠는지 궁금해요.",
    "그 일 이후로 채린 씨가 스스로 달라졌다고 느끼는 게 있나요?",
    "오늘 용기 내서 와 줬는데, 상담에서 어떤 게 달라지면 좋겠어요?",
    "요즘 잠은 잘 자요? 밥맛은 어떤지도 궁금해요.",
    "지금까지 들어보니, 그 일 이후로 사람을 믿기가 어려워졌고, 혼자가 편하면서도 외로운 마음이 같이 있는 것 같네요. 제가 맞게 이해했나요?",
    "그래도 오늘 이렇게 자기 이야기를 끝까지 해 준 걸 보면, 채린 씨 안에 이걸 풀어 보고 싶은 힘이 있는 것 같아요.",
    "다음 시간에는 오늘 나온 이야기 중 친구 관계를 조금 더 다뤄 보고 싶은데, 채린 씨 생각은 어때요?",
    "오늘 이야기는 여기까지 할게요. 마치기 전에 더 하고 싶은 말이나 궁금한 게 있어요?",
]


def load_env():
    env = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip()
    return env


def main():
    env = load_env()
    key = env["TIMELY_API_KEY"]           # Gemini 무료 티어는 분당 20회 한도로 시연 불가 — 브리지 사용
    bridge = env["TIMELY_OPENAI_BASE_URL"]
    personas = json.loads((ROOT / "personas/personas.json").read_text(encoding="utf-8"))
    taxonomy = json.loads((ROOT / "personas/work/taxonomy/skill_taxonomy.json").read_text(encoding="utf-8"))
    VIDEO_DIR.mkdir(exist_ok=True)

    events = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=str(VIDEO_DIR),
            record_video_size={"width": 1280, "height": 720},
        )
        page = ctx.new_page()
        page.on("dialog", lambda d: d.accept())
        t0 = time.monotonic()

        def mark(label):
            t = time.monotonic() - t0
            events.append({"label": label, "t": round(t, 2)})
            print(f"[{t:7.1f}s] {label}", flush=True)

        try:
            page.goto(APP_URL)
            page.wait_for_selector("#stuName", timeout=15000)
            mark("페이지 로드")

            # 페르소나 풀 + 상담기술 분류표 주입 (교수자 설정 가져오기와 동일 경로)
            page.evaluate(
                """([ps, tx]) => {
                    config.personas = ps.personas || ps;
                    config.skillTaxonomy = { skills: tx.skills, boundaries: tx.boundaries };
                    localStorage.setItem(LS.config, JSON.stringify(config));
                    renderPersonaSelect();
                }""",
                [personas, taxonomy],
            )
            time.sleep(1.0)
            mark("페르소나 로드")

            # ① 시작 설정
            page.locator("#stuName").click()
            page.locator("#stuName").press_sequentially("김실습", delay=90)
            page.locator("#stuId").click()
            page.locator("#stuId").press_sequentially("20261234", delay=60)
            time.sleep(0.5)
            # 제공자: OpenAI 호환(Timely 브리지) — 키는 password 칸이라 화면에는 점으로만 표시
            page.evaluate(
                """() => {
                    const sel = document.getElementById("providerSelect");
                    sel.value = "openai";
                    sel.dispatchEvent(new Event("change"));
                }"""
            )
            time.sleep(0.6)
            page.locator("#oaiBase").fill(bridge)
            page.locator("#oaiModel").click()
            page.locator("#oaiModel").press_sequentially("google/gemini-3.7-flash", delay=25)
            page.locator("#oaiKey").fill(key)
            time.sleep(0.8)
            mark("학생 정보 입력")

            ok = page.evaluate(
                """() => {
                    const sel = document.getElementById("personaSelect");
                    if (!sel) return "select 없음";
                    const opt = [...sel.options].find(o => o.textContent.includes("윤채린"));
                    if (!opt) return "윤채린 없음: " + [...sel.options].map(o => o.textContent).join(",");
                    sel.value = opt.value;
                    sel.dispatchEvent(new Event("change"));
                    return "OK";
                }"""
            )
            if ok != "OK":
                raise RuntimeError("페르소나 선택 실패 — " + str(ok))
            time.sleep(2.0)  # 첫 대면 정보 카드를 보여 주는 시간
            mark("내담자 선택(윤채린)")

            page.get_by_role("button", name=re.compile("접수면접 시작하기")).click()
            page.wait_for_selector("#chatInput", state="visible", timeout=10000)
            time.sleep(2.0)  # 첫 반응(오프닝) 읽는 시간
            mark("면접 시작")

            # ② 15턴 대화 — 내담자 응답이 실제로 도착했는지 history 길이로 확인한다
            for i, text in enumerate(TURNS, 1):
                h0 = page.evaluate("() => history.length")
                page.locator("#chatInput").click()
                page.locator("#chatInput").press_sequentially(text, delay=18)
                time.sleep(0.3)
                page.locator("#sendBtn").click()
                page.wait_for_function(
                    f"() => history.length >= {h0} + 2 && !document.getElementById('sendBtn').disabled",
                    timeout=150000,
                )
                time.sleep(1.2)  # 응답 읽는 시간
                mark(f"턴 {i} 완료")

            # ③ 분석
            # endSession()이 확인창(자동 수락) 뒤 분석까지 자동 실행한다 — 클릭은 이 한 번뿐
            page.get_by_role("button", name=re.compile("면접 종료")).click()
            time.sleep(1.0)
            mark("면접 종료")
            page.wait_for_function(
                "() => document.getElementById('analyzeBtn').disabled", timeout=20000
            )
            mark("분석 시작")
            page.wait_for_function(
                "() => !document.getElementById('analyzeBtn').disabled", timeout=480000
            )
            body = page.evaluate("() => (document.getElementById('reportContent').innerText || '').length")
            print(f"리포트 본문 길이: {body}", flush=True)
            time.sleep(2.0)
            mark("리포트 생성")

            # 리포트 훑어보기 (천천히 스크롤)
            page.mouse.move(640, 400)
            for _ in range(22):
                page.mouse.wheel(0, 260)
                time.sleep(0.9)
            time.sleep(1.5)
            mark("리포트 열람 끝")
        except Exception as e:
            mark("오류: " + str(e)[:200])
            page.screenshot(path=str(OUT / "error_shot.png"))
            raise
        finally:
            video = page.video
            ctx.close()  # 녹화 플러시
            browser.close()
            (OUT / "events.json").write_text(
                json.dumps(events, ensure_ascii=False, indent=1), encoding="utf-8"
            )
            if video:
                print("영상:", video.path(), flush=True)


if __name__ == "__main__":
    main()
