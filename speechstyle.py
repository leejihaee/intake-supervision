#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""문체검사.py — 교재 본문에서 피하기로 한 표현을 찾아낸다.

  왜 필요한가:
    피해야 할 표현이 수십 가지라 눈으로 훑어서는 놓친다. 주차를 쓸 때마다
    이 검사를 돌려 0건인지 확인하고 넘어간다.

  무엇을 검사하는가:
    집필본.md 에서 '내가 쓴 부분'(<제N주차> 블록)만 본다. 서식 원문(제목·표
    항목명·수업계획서)은 손대면 안 되므로 검사 대상에서 뺀다.

  전문용어 예외:
    구조화·비구조화·반구조화 면담, 검사 결과, 성취 기준처럼 이 분야에서
    바꿀 수 없는 말은 통과시킨다. 예외는 아래 EXEMPT 에 모아 두었다.

  사용:
    python 문체검사.py 작업/집필본.md
    python 문체검사.py 작업/집필본.md --주차 1     # 특정 주차만
    python 문체검사.py 작업/집필본.md --자세히      # 걸린 문장까지 출력
"""
import argparse
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# (이름, 정규식) — 되도록 좁게 잡아 오탐을 줄인다.
RULES = [
    ("em dash",          r"—"),
    ("en dash",          r"–"),
    ("않는다/않습니다",   r"않(는다|습니다)"),
    ("-지 않다(부정)",    r"지\s*않"),
    # '못한다' 는 못+한+다 라서 '못하' 로는 잡히지 않는다. '못' 까지만 본다.
    ("-지 못하다(부정)",  r"지(는|도)?\s*못"),
    ("아니라",           r"아니라"),
    ("-가 아니라 -",      r"[이가]\s*아니라"),
    ("구조",             r"구조"),
    ("기준",             r"기준"),
    ("축",               r"(?<![위축적])축(?![적])"),
    ("흐름",             r"흐름"),
    ("붙는다/붙습니다",   r"붙(는다|습니다|인다)"),
    ("로 본다/봅니다",    r"로\s*(본다|봅니다|보지)"),
    ("로 읽는다/읽습니다", r"로\s*(읽는다|읽습니다)"),
    # 왼쪽·오른쪽·양쪽 같은 방향어는 평범한 말이라 뺀다.
    ("-쪽/-쪽으로",      r"(?<![왼양한이저앞뒤위])(?<!오른)(?<!반대)(?<!아래)쪽(으로|입니다|이었고|에)"),
    ("넓히다/좁히다",     r"(넓히|좁히)"),
    ("열다/닫다",        r"(열어\s*두|닫아\s*두)"),
    ("굴리다",           r"굴리"),
    ("두께/두텁다",      r"(두께|두텁)"),
    ("척추/등뼈",        r"(척추|등뼈)"),
    ("해자",             r"해자"),
    ("레이어",           r"레이어"),
    ("-지는 않았습니다",  r"지는\s*않"),
    ("위에서/토대 위에",  r"(토대\s*위|기반\s*위|그\s*위에서)"),
    ("로 자리합니다",     r"로\s*자리"),
    ("자연스럽게 맞",     r"자연스럽게\s*맞"),
    ("잘/딱 맞습니다",    r"(잘|딱)\s*맞(습니다|는다)"),
    ("하는 공간으로",     r"하는\s*공간"),
    ("을 보장하며",       r"보장하며"),
    ("을 반영하며",       r"반영하며"),
    ("역할을 합니다",     r"역할을\s*(한다|합니다)"),
    ("중대한 전환점",     r"(중대한\s*전환|전환점)"),
    ("중요성을 보여주",   r"중요성을\s*보여"),
    ("여기서 알아둘 점",  r"(여기서\s*알아둘|알아둘\s*점)"),
    ("하고자 합니다",     r"하고자\s*합니다"),
    ("-하기보다",         r"[가-힣]기보다"),
    ("상황입니다",        r"상황입니다"),
    ("가능한 범위 안에서", r"가능한\s*범위"),
    ("박하게/박다",       r"(박하게|박는다|박습니다)"),
    ("묶이다/하나로 묶",  r"(하나로\s*묶|에\s*묶(인|입))"),
    ("다투다",           r"다툰|다투"),
    ("그 지점은",         r"그\s*지점"),
    ("라고 봅니다",       r"라고\s*(봅니다|본다)"),
    ("들어갑니다/나갑니다", r"(들어갑니다|나갑니다|넘어갑니다)"),
    ("무너집니다/덮습니다", r"(무너집니다|덮습니다)"),
    ("판도가 바뀌",       r"판도가\s*바뀌"),
    ("과언이 아닙니다",   r"과언이\s*아"),
    ("한끗차",           r"한\s*끗"),
    ("통과게이트/경로",   r"(통과\s*게이트|통과게이트)"),
    ("말씀하신 대로",     r"말씀(하신\s*대로|이\s*맞)"),
    ("것이 아닙니다",     r"것(이|은)\s*아닙니다"),
]

# 이 분야에서 바꿀 수 없는 말 — 이 문자열 안에 걸린 것은 통과시킨다.
EXEMPT = [
    "구조화", "비구조화", "반구조화",
    # 주교재가 쓰는 용어 그대로 둔다 (교수님 확인)
    "구조적 요소",
    "검사 결과", "결과지", "평가 결과",
    "성취 기준",          # 서식이 요구하는 항목명
    "진단기준", "판단 기준", "채점 기준",   # 검사학의 고정 표현
    "축적", "축소", "위축", "압축", "축약", "구축",
    # 서식이 정해 둔 표 항목명 — 바꾸면 제출 서식이 달라진다
    "강의흐름안내", "학습동기유발", "학습목표제시",
    # 명사 + 조사 '보다' 는 '-하기보다' 구문과 무관하다
    "초기보다", "후기보다", "시기보다", "학기보다", "동기보다",
    # K-WISC-V 소검사 이름 + 조사 '보다' 도 마찬가지다
    "동형찾기보다", "기호쓰기보다", "토막짜기보다", "따라하기보다", "그림기억보다",
    # 순박·소박은 '박하게'(인색하게) 와 무관하다
    "순박하게", "소박하게",
    # 가해자·피해자는 '해자'(성 둘레의 물길) 와 무관하다
    "가해자", "피해자", "이해자", "변해자",
]


def 예외인가(line, start, end):
    for w in EXEMPT:
        for m in re.finditer(re.escape(w), line):
            if m.start() <= start and end <= m.end():
                return True
    return False


def 추가문단_읽기():
    """서식에 자리가 모자라 JSON 으로 빼 둔 문단도 함께 검사한다."""
    import json
    f = Path(__file__).parent.parent / "작업" / "문단추가.json"
    if not f.exists():
        return []
    out = []
    for 항 in json.loads(f.read_text(encoding="utf-8")):
        out += 항.get("문단들", [])
    return out


def main():
    ap = argparse.ArgumentParser(description="교재 본문 문체 검사")
    ap.add_argument("집필본")
    ap.add_argument("--주차", type=int, default=0, help="특정 주차만 검사")
    ap.add_argument("--자세히", action="store_true")
    a = ap.parse_args()

    text = Path(a.집필본).read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    # 서식에 자리가 모자라 JSON 으로 빼 둔 문단도 함께 본다.
    lines += 추가문단_읽기()
    marks = [(i, int(re.search(r"\d+", l).group()))
             for i, l in enumerate(lines) if re.fullmatch(r"<제\d+주차>", l.strip())]
    if not marks:
        sys.exit("주차 블록을 찾지 못했습니다.")

    구간 = []
    for k, (i, n) in enumerate(marks):
        j = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        if a.주차 in (0, n):
            구간.append((n, i, j))

    총 = 0
    표 = {}
    for n, i, j in 구간:
        for ln in range(i, j):
            line = lines[ln]
            s = line.strip()
            # 표 안(<tr>…)도 검사 대상이다. 껍데기 줄과 주차 머리표만 건너뛴다.
            if (not s or s == "○" or s in ("<table>", "</table>")
                    or re.fullmatch(r"<제\d+주차>", s)):
                continue
            # 표 안의 태그는 벗기고 본다
            plain = re.sub(r"<[^>]+>", "", line)
            for 이름, pat in RULES:
                for m in re.finditer(pat, plain):
                    if 예외인가(plain, m.start(), m.end()):
                        continue
                    표.setdefault(이름, []).append((n, ln + 1, plain, m.group()))
                    총 += 1

    if not 표:
        print(f"✓ 걸린 표현 없음 (검사 주차: "
              f"{', '.join(str(n) for n, _, _ in 구간)})")
        return 0

    print(f"걸린 표현 {총}건 (검사 주차: {', '.join(str(n) for n, _, _ in 구간)})\n")
    for 이름 in sorted(표, key=lambda k: -len(표[k])):
        항목 = 표[이름]
        주차별 = {}
        for n, *_ in 항목:
            주차별[n] = 주차별.get(n, 0) + 1
        꼬리 = " ".join(f"{k}주차:{v}" for k, v in sorted(주차별.items()))
        print(f"  {이름:<20} {len(항목):>3}건   {꼬리}")
        if a.자세히:
            for n, ln, line, hit in 항목[:4]:
                앞 = line[:70]
                print(f"      {ln:>5}행 [{hit}]  {앞}…")
    return 1


if __name__ == "__main__":
    sys.exit(main())
