# -*- coding: utf-8 -*-
"""API 키 점검 — .env의 키가 작동하는지 확인한다. 키 값은 절대 출력하지 않는다.

사용법:  python check_api.py
"""
import json
import sys
import urllib.request
import urllib.error
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def load_env(path=".env"):
    env = {}
    p = Path(__file__).parent / path
    if not p.exists():
        print("[!] .env 파일이 없습니다. .env.example을 복사해 만드세요.")
        sys.exit(1)
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip()
    return env


def mask(v):
    return (v[:4] + "…" + v[-2:]) if len(v) > 8 else "(설정됨)"


def http(url, headers, body=None, timeout=30):
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json", **headers},
        method="POST" if body else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            detail = {}
        return e.code, detail
    except Exception as e:
        return None, {"error": str(e)}


def check_gemini(env):
    key = env.get("GEMINI_API_KEY")
    if not key:
        return "건너뜀 — GEMINI_API_KEY 비어 있음"
    status, data = http(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent",
        {"x-goog-api-key": key},
        {"contents": [{"parts": [{"text": "답변은 '확인' 두 글자만."}]}]},
    )
    if status == 200:
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        return f"작동 ({mask(key)}) — 응답: {text[:20]}"
    return f"실패 — HTTP {status}: {str(data)[:150]}"


def check_timely(env):
    key = env.get("TIMELY_API_KEY")
    base = env.get("TIMELY_OPENAI_BASE_URL")
    if not (key and base):
        return "건너뜀 — TIMELY_API_KEY 또는 TIMELY_OPENAI_BASE_URL 비어 있음", None
    # 공식 방식(OPENAI_SDK_GUIDE.md): tgpt_sk_ 키를 그대로 Bearer로 보낸다.
    # "유효하지 않은 API 키입니다" 응답이면 키가 무효 — 재발급 시 기존 키는 자동 비활성화되므로
    # 타임리 [내 계정 설정 → 연동 키 관리]의 현재 활성 키인지 확인할 것.
    bearer = key
    status, data = http(base.rstrip("/") + "/models", {"Authorization": "Bearer " + bearer})
    if status != 200:
        return f"실패 — HTTP {status}: {str(data)[:150]}", None
    models = [m.get("id") for m in data.get("data", [])] or ["(모델 목록 비어 있음)"]
    # 첫 모델로 응답까지 확인
    model = models[0]
    status2, data2 = http(
        base.rstrip("/") + "/chat/completions",
        {"Authorization": "Bearer " + bearer},
        {"model": model, "messages": [{"role": "user", "content": "답변은 '확인' 두 글자만."}], "max_tokens": 10},
    )
    if status2 == 200:
        text = data2["choices"][0]["message"]["content"].strip()
        return f"작동 ({mask(key)}) — 모델 {len(models)}종, '{model}' 응답: {text[:20]}", models
    return f"모델 목록은 성공, 대화는 실패 — HTTP {status2}: {str(data2)[:150]}", models


if __name__ == "__main__":
    env = load_env()
    print("Gemini :", check_gemini(env))
    timely, models = check_timely(env)
    print("Timely :", timely)
    if models:
        print("         사용 가능 모델:", ", ".join(str(m) for m in models[:10]))
