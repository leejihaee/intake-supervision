# 최소 구현 구조 (MINIMAL_BUILD)

작성일 2026-08-20 · [AGENT_TASKS.md](AGENT_TASKS.md)의 설계를 **실제로 구현 가능한 최소 형태**로 줄인 것입니다.

원칙 — **새 실행 환경을 만들지 않는다.** 파이썬 파이프라인도, 별도 서버도 없습니다.
저작은 Claude Code 대화로, 런타임은 기존 `index.html`에 최소 수정으로 해결합니다.

> **2026-08-20 현황 — 아래 네 가지 전부 완료.** (규칙 9 · 시범 페르소나 3종 저작 · 선택 드롭다운 · 고지 문구)
> 이후 추가된 것: OpenAI 호환 제공자(무료 Solar 경로, [FREE_API_PILOT.md](FREE_API_PILOT.md) 시범 대기),
> 지원 에이전트 5종(`.claude/agents/` — 검수·배포 점검·문서 대조 + 2차 분류·벤치마크).

---

## 구조도

```mermaid
flowchart TB
    subgraph OFF["① 저작 — Claude Code 대화 · 코드 0줄"]
        direction LR
        SRC["sources/ 사례집 2종"] --> EX["Claude가 추출 · 재서술 · 가명화<br/>10종 저작 완료 → 교수자 검수"]
    end

    PJ["personas.json<br/>10종 · 비공개 · LMS 배포"]
    RULE["intake_protocol.json<br/>규칙 9 한 줄 추가 — 파일 수정만"]

    subgraph APPX["② index.html 수정 — 딱 두 곳"]
        direction LR
        DD["수정 1 · 페르소나 드롭다운<br/>personas.json 로드 + 선택 + 세션 고정"]
        NOTE["수정 2 · 리포트 고지 1줄<br/>비언어 2종 평가 불가"]
        DD ~~~ NOTE
    end

    KEEP["③ 나머지는 수정 없음<br/>역할극 · 분석 12단계 · 검증 · 제출 그대로"]

    EX --> PJ
    PJ --> DD
    RULE --> DD
    DD --> KEEP --> NOTE

    classDef code fill:#eef1f7,stroke:#5b6b8c,stroke-width:2px,color:#232b36
    classDef llm fill:#f8f0f3,stroke:#8c5b6b,stroke-width:2px,color:#232b36
    classDef out fill:#eff5ef,stroke:#3c6b3c,stroke-width:2px,color:#232b36
    classDef src fill:#f2f4f7,stroke:#8a939e,stroke-width:2px,color:#232b36

    class SRC,RULE src
    class EX llm
    class PJ out
    class DD,NOTE code
    class KEEP src
```

---

## 해야 할 일 전부 — 네 가지

| # | 일 | 방법 | 코드 수정 |
|---|---|---|---|
| 1 | 역할연기 규칙 9 추가 ("자살·위기 연기 금지") | `intake_protocol.json`의 `personaRules`에 한 줄 | 없음 |
| 2 | 페르소나 10종 저작(완료) → 교수자 검수 | Claude Code 대화 — PDF 읽고 8필드 추출·재서술·가명화, 원문 인용 문자열 대조 | 없음 |
| 3 | 페르소나 선택 드롭다운 | `index.html` — `personas.json` 로드 + 목록 선택 + 세션 고정 + 리포트에 기록 | 1곳 |
| 4 | 리포트 고지 문구 | `index.html` — 기술 빈도표 아래 1줄 | 1곳 |

기존에 이미 있는 것 — 역할연기 규칙 1~8, 단계 루브릭 7항목, 기술 분류표 12종, 이중 판정·인용 검증, 위기 표현 코드 차단, 제출 경로. **전부 수정하지 않습니다.**

## 2차로 미뤘다가 착수된 것 (8/20)

| 항목 | 상태 |
|---|---|
| B라인 (자료집 앵커·변별 기준) | **저작 완료 + 앱 연동 구현** — 앵커 46개 정답지 + 변별 6쌍, 가져오면 채점 프롬프트에 자동 반영 |
| C1 정확도 벤치마크 | **측정 진행 중** — Claude 프록시 판정 (런타임 제공자 측정은 교수자 키 확보 후) |
| `source_map.json` | 별도 파일까지 필요 없음 | 페르소나별 원 사례 위치를 검수용 마크다운 표 하나로 |

## 저작 절차 (2번 작업의 순서)

1. Claude Code에서 `sources/` 사례집을 읽고 위기 사례를 제외한 목록을 교수자에게 확인받는다.
2. 그중 2~3건으로 시범 페르소나를 만든다 — 8필드 + `opening` + 원 사례 위치 표.
3. 교수자가 형식·말투·수위를 검수하고 기준을 확정한다.
4. 확정된 기준으로 나머지를 일괄 생성하고, 원문 직접 인용 검사(문자열 대조)를 돌린다.
5. `personas.json`으로 묶어 LMS에 올린다. **커밋하지 않는다** (`.gitignore`의 `personas/`가 차단).

---

*이 문서는 교수자 확인 전 가정 4건 위에 서 있습니다 — ① Claude Code 대화 저작 ② 드롭다운 선택 UI ③ B라인 2차 연기 ④ 2~3종 시범 후 확대. 다르게 정해지면 이 문서와 [AGENT_TASKS.md](AGENT_TASKS.md)를 함께 고칩니다.*
