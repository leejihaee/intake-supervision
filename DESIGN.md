# 설계도 — 상담심리 접수면접 실습 웹앱

이 문서의 그림은 모두 Mermaid로 그렸습니다. GitHub에서 그대로 렌더링됩니다.

> 2026-08-20 현행화 — 페르소나 풀(약 11종·학생 선택·세션 고정), 연기 규칙 9,
> 제공자 3종(Gemini·Timely·OpenAI 호환), 리포트의 비언어 2종 고지가 반영됐습니다.
> 전체 구성과 결정 기록은 [docs/FINAL_DESIGN.md](docs/FINAL_DESIGN.md)와 [docs/AGENT_TASKS.md](docs/AGENT_TASKS.md) 참조.

- 색 구분 — 파랑 계열 `코드가 처리하는 부분` · 자주 계열 `LLM이 판단하는 부분` · 붉은 계열 `사람 개입 / 차단·강등`
- 관련 문서 — [README.md](README.md) · 설계서 원본은 `class_material/상담심리_접수면접_Agent_워크플로우_설계.md`

---

## 1. 계층 구조 (L1~L5)

서브에이전트가 없는 **단일 HTML 앱**입니다. 층을 가르는 것은 에이전트가 아니라 **판단의 주체** — 무엇을 LLM에 맡기고 무엇을 코드가 확정하는가입니다.

```mermaid
flowchart TB
    subgraph L1["L1 · 사람"]
        direction LR
        PROF["교수자<br/>설정 배포 · Apps Script 배포<br/>최종 수퍼비전 평가"]
        STU["실습생<br/>본인 API 키 입력<br/>상담자 역할로 접수면접 진행"]
        PROF ~~~ STU
    end

    subgraph L2["L2 · 제어 — index.html 단일 파일"]
        direction LR
        MODE["모드 분기<br/>역할극 / 분석"]
        RUN["runAnalysis()<br/>12단계 순차 실행"]
        FAILH["실패 처리<br/>재시도 1회 → 건너뜀 → 경고 누적"]
        MODE ~~~ RUN ~~~ FAILH
    end

    subgraph L3["L3 · LLM 판단 지점 5종"]
        direction LR
        P1["내담자 역할 연기<br/>매 턴 · temp 0.8"]
        P2["상담기술 라벨링<br/>3회 · temp 0 / 0.3"]
        P3["단계 매핑<br/>1회 · temp 0"]
        P4["상호작용 해석<br/>1회 · temp 0.3"]
        P5["대안 발문<br/>1회 · temp 0.4"]
        P1 ~~~ P2 ~~~ P3 ~~~ P4 ~~~ P5
    end

    subgraph L4["L4 · 코드 처리 — 결정적 구간"]
        direction LR
        C1["transcript_parser<br/>화자 분리 · 순번 부여"]
        C2["pii_masker<br/>이름 · 전화 · 학교 · 주소"]
        C3["utterance_stats<br/>점유율 · 차례 교대"]
        C4["quote_verifier<br/>인용 원문 대조"]
        C5["guardrail<br/>위기 차단 · 진단 표현 제거"]
        C6["aggregator<br/>빈도 · 충족률 · 일치율"]
        C7["report_writer<br/>md · csv · txt · PDF"]
        C8["llm_provider<br/>Gemini · Timely · OpenAI 호환(무료)"]
        C1 ~~~ C2 ~~~ C3 ~~~ C4 ~~~ C5 ~~~ C6 ~~~ C7 ~~~ C8
    end

    subgraph L5["L5 · 상태 · 산출물"]
        direction LR
        T1["설정 · 페르소나<br/>intake_protocol.json<br/>personas.json (비공개)"]
        T2["localStorage<br/>세션 · 설정 · API 키"]
        T3["학생 산출물<br/>리포트 · 지표 · 전사록"]
        T4["교수자 드라이브<br/>제출 파일 + 현황 시트"]
        T1 ~~~ T2 ~~~ T3 ~~~ T4
    end

    STU -->|"면접 진행 · 분석 실행"| MODE
    RUN -->|"단계별 호출"| P2
    P2 -->|"출력은 검증을 거쳐야 확정"| C4
    C7 -->|"저장 · 제출"| T3

    classDef human fill:#fbf0f1,stroke:#a94f57,stroke-width:2px,color:#232b36
    classDef ctrl fill:#eef1f6,stroke:#2f4260,stroke-width:2px,color:#232b36
    classDef llm fill:#f8f0f3,stroke:#8c5b6b,stroke-width:2px,color:#232b36
    classDef code fill:#eef1f7,stroke:#5b6b8c,stroke-width:2px,color:#232b36
    classDef state fill:#eff5ef,stroke:#3c6b3c,stroke-width:2px,color:#232b36

    class PROF,STU human
    class MODE,RUN,FAILH ctrl
    class P1,P2,P3,P4,P5 llm
    class C1,C2,C3,C4,C5,C6,C7,C8 code
    class T1,T2,T3,T4 state
```

화살표는 아래로 내려가는 주 경로만 그렸습니다. 되돌아오는 흐름이 둘 더 있습니다 — 교수자가 배포한 설정은 L5의 `intake_protocol.json`이 되어 앱 시작 시 읽히고, L5의 산출물(리포트·경고·미확인 항목)은 다시 L1의 사람에게 돌아갑니다.

> **API 키는 학생 브라우저를 벗어나지 않습니다.** 단 하나의 예외 — 교수자가 Timely 중계를 켜면 Timely 요청만 교수자 Apps Script를 경유합니다.

---

## 2. 전체 워크플로우 (S0~S5)

게이트 세 개 중 **둘은 막고 하나는 통과시킵니다.** 신뢰도 미달은 진행을 멈추는 대신 리포트에 경고를 남깁니다 — 판정을 숨기지 않되 학습은 계속되게 하는 선택입니다.

```mermaid
flowchart TB
    S0["S0 · 초기화<br/>intake_protocol.json 로드<br/>없으면 내장 설정으로 대체"]
    S1["S1 · API 연결<br/>제공자 선택 → 키 입력<br/>내 키로 모델 목록 조회·갱신"]
    G1{"G1 · 키 연결 확인<br/>실제 호출 1회"}
    X1["시작 불가<br/>키 · 모델명 · base URL 확인"]

    subgraph SESS["S2 · 접수면접 세션 — 역할극 루프"]
        direction TB
        R1["학생(상담자) 발화 입력"]
        R2["LLM이 내담자로 응답 생성"]
        R3{"위기 표현 감지?"}
        R4["코드가 정형 문구로 교체<br/>전문기관 안내 배너"]
        R5["턴 저장"]
        R1 --> R2 --> R3
        R3 -->|"감지"| R4 --> R5
        R3 -->|"정상"| R5
        R5 -->|"면접 계속"| R1
    end

    G2{"G2 · 상담자 발화 3개 이상?"}
    X2["분석 불가<br/>면접을 더 진행"]
    S3["S3 · 분석 파이프라인 12단계<br/>그림 3 참조"]
    G3{"G3 · 2회 판정 일치율 80% 이상?"}
    WARN["경고 표시<br/>수치를 붉게 · 사람 확인 필요 명시"]
    S4["S4 · 리포트 8개 절<br/>지표 · 충족 · 빈도 · 신뢰도<br/>해석 · 대안 · 라벨 · 전사록"]
    S5["S5 · 산출 · 제출<br/>PDF · md · csv · txt<br/>또는 교수자 드라이브 제출"]

    S0 --> S1 --> G1
    G1 -->|"성공"| SESS
    G1 -->|"실패 · FAIL-CLOSED"| X1
    SESS -->|"면접 종료"| G2
    G2 -->|"충족"| S3
    G2 -->|"미달 · FAIL-CLOSED"| X2
    S3 --> G3
    G3 -->|"충족"| S4
    G3 -->|"미달 · FAIL-OPEN"| WARN --> S4
    S4 --> S5

    classDef code fill:#eef1f7,stroke:#5b6b8c,stroke-width:2px,color:#232b36
    classDef gate fill:#fbf0f1,stroke:#a94f57,stroke-width:2px,color:#232b36
    classDef stop fill:#f4e4e4,stroke:#a94f57,stroke-width:2px,color:#8a3f45
    classDef llm fill:#f8f0f3,stroke:#8c5b6b,stroke-width:2px,color:#232b36
    classDef warn fill:#faf4e9,stroke:#8a6a2e,stroke-width:2px,color:#232b36

    class S0,S1,S4,S5,R1,R5 code
    class G1,G2,G3,R3 gate
    class X1,X2,R4 stop
    class R2 llm
    class S3 code
    class WARN warn
```

S1과 S2 사이에 **페르소나 선택**이 있습니다 — 페르소나 파일을 가져온 경우 학생이 목록에서
1종을 고르고, 그 선택은 세션이 끝날 때까지 고정됩니다 (파일이 없으면 내장 김교육으로 진행).

| 게이트 | 판정 | 미달 시 |
|---|---|---|
| G1 키 연결 확인 | `FAIL-CLOSED` | 면접을 시작할 수 없음 |
| G2 상담자 발화 3개 이상 | `FAIL-CLOSED` | 분석을 시작할 수 없음 |
| G3 2회 판정 일치율 80% | `FAIL-OPEN` | **리포트는 생성**하되 경고를 남김 |

---

## 3. 분석 파이프라인 12단계

각 단계가 코드인지 LLM인지 실행 화면에 그대로 표시됩니다. 준비·확정·출력은 코드가, 판정과 서술은 LLM이 맡습니다.

```mermaid
flowchart LR
    subgraph PREP["준비 — 코드"]
        direction TB
        A1["1 · 전사록 파싱<br/>화자 분리 · turn_003 순번"]
        A2["2 · 식별정보 가명화<br/>마스킹 로그 기록"]
        A3["3 · 발화 통계<br/>점유율 · 평균 길이 · 차례 교대"]
        A1 --> A2 --> A3
    end

    subgraph JUDGE["판정 — LLM"]
        direction TB
        A4["4 · 상담기술 라벨링 1차<br/>temp 0 · 12개씩 배치"]
        A5["5 · 상담기술 라벨링 2차<br/>temp 0.3 · 독립 판정"]
        A6["6 · 불일치 건 재판정<br/>재판정 모델 · temp 0"]
        A7["7 · 접수면접 단계 매핑<br/>근거 인용 필수"]
        A4 --> A5 --> A6 --> A7
    end

    subgraph FIX["확정 — 코드"]
        direction TB
        A8["8 · 집계<br/>빈도 · 충족률 · 일치율"]
        A9["9 · 인용 검증<br/>원문 대조 → 미확인은 강등"]
        A8 --> A9
    end

    subgraph NARR["서술 — LLM"]
        direction TB
        A10["10 · 상호작용 적절성 해석"]
        A11["11 · 대안 발문 생성<br/>최대 8건"]
        A10 --> A11
    end

    subgraph OUT["출력 — 코드"]
        A12["12 · 안전 가드레일<br/>진단·처방 표현 차단·치환"]
    end

    A3 --> A4
    A7 --> A8
    A9 --> A10
    A11 --> A12
    A12 --> RPT["리포트 렌더"]

    classDef code fill:#eef1f7,stroke:#5b6b8c,stroke-width:2px,color:#232b36
    classDef llm fill:#f8f0f3,stroke:#8c5b6b,stroke-width:2px,color:#232b36
    classDef guard fill:#faf4e9,stroke:#8a6a2e,stroke-width:2px,color:#232b36

    class A1,A2,A3,A8,A9,RPT code
    class A4,A5,A6,A7,A10,A11 llm
    class A12 guard
```

12번 가드레일은 진단·처방 표현 차단과 함께 **비언어 2종(관심기울이기·관찰하기) 고지 문구**를
기술 빈도표에 삽입합니다 — 텍스트 실습에서 관찰되지 않아 평가하지 않는다는 안내입니다.

**실패 시 처리** — 파싱 실패는 재시도 1회 후 해당 묶음만 건너뜁니다. 단계 매핑이 실패하면 전체를 `확인 불가`로 두고 경고를 남긴 뒤 계속 진행합니다. 어느 단계가 실패해도 파이프라인 전체가 멈추지는 않습니다.

---

## 4. LLM 출력을 확정하기까지 — 두 개의 검증 경로

이 앱이 LLM을 다루는 방식의 핵심입니다. 라벨은 **두 번 판정해 엇갈린 것만 다시 묻고**, 단계 판정은 **인용이 원문에 없으면 강등합니다.**

```mermaid
flowchart LR
    SRC["전사록<br/>가명화 완료"]

    subgraph PATH1["① 판정 신뢰도 — 같은 발화를 두 번 판정한다"]
        direction LR
        B1["1차 판정<br/>LLM · temp 0"]
        B2["2차 판정<br/>LLM · temp 0.3"]
        CMP{"비교<br/>코드"}
        RE["재판정<br/>상위 모델 · temp 0"]
        FIN["최종 라벨<br/>기술 빈도 집계"]
        RATE["일치율<br/>기준 80%"]
        HOLD["판정 보류<br/>사람 확인 필요"]

        B1 --> CMP
        B2 --> CMP
        CMP -->|"일치 → 그대로 채택"| FIN
        CMP -->|"불일치"| RE
        RE -->|"재판정 성공"| FIN
        RE -->|"재판정도 실패"| HOLD
        FIN --> RATE
    end

    subgraph PATH2["② 근거 검증 — 인용이 원문에 있는지 대조한다"]
        direction LR
        M1["단계 매핑<br/>LLM · 근거 인용 필수"]
        VQ{"원문 대조<br/>코드 · 문자열 매칭"}
        KEEP["수행 확인<br/>그대로 유지"]
        DEMO["확인 불가로 강등<br/>충족률 재계산"]
        COV["충족률<br/>7단계 기준"]

        M1 --> VQ
        VQ -->|"인용 확인됨"| KEEP
        VQ -->|"원문에 없음"| DEMO
        KEEP --> COV
        DEMO --> COV
    end

    SRC --> B1
    SRC --> B2
    SRC --> M1
    RATE --> REP["리포트에 그대로 기재<br/>일치율 · 재판정 비율<br/>보류 건수 · 인용 미확인 건수"]
    COV --> REP

    classDef src fill:#f2f4f7,stroke:#8a939e,stroke-width:2px,color:#232b36
    classDef llm fill:#f8f0f3,stroke:#8c5b6b,stroke-width:2px,color:#232b36
    classDef code fill:#eef1f7,stroke:#5b6b8c,stroke-width:2px,color:#232b36
    classDef demote fill:#fbf0f1,stroke:#a94f57,stroke-width:2px,color:#8a3f45

    class SRC src
    class B1,B2,RE,M1 llm
    class CMP,FIN,RATE,VQ,KEEP,COV,REP code
    class DEMO,HOLD demote
```

---

## 설계 원칙

1. **결정적인 것은 코드가 한다.** 수치 계산·형식 검증·안전 차단을 LLM에 맡기지 않습니다. 위기 표현 차단은 판단이 아니라 문자열 검사입니다.
2. **LLM 출력은 검증을 거쳐야 확정된다.** 라벨은 두 번 판정해 일치율을 만들고, 모든 판정은 원문 인용을 달아야 하며, 그 인용은 코드가 대조합니다.
3. **불확실성을 숨기지 않는다.** 일치율·재판정 비율·판정 보류 건수·인용 미확인 건수를 리포트에 그대로 싣습니다. 종합 점수는 매기지 않습니다.
4. **학습을 막지 않는다.** 안전(G1·G2)은 막고, 품질(G3)은 경고만 남깁니다.
5. **최종 판단은 사람이 한다.** 산출물은 수퍼바이저 검토 전의 예비 자료이며, 진단·처방 표현은 출력 직전에 제거됩니다.
