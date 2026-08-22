# 프로젝트 루트 — C:\apps\intake

이 폴더가 **상담심리 접수면접 실습 웹앱** 프로젝트의 유일한 작업 폴더입니다.
`C:\apps\claude0713\접수면접-실습-웹앱`, `C:\Users\user01\Documents\claude0713\접수면접-실습-웹앱`,
`C:\apps\class_material` 에 있던 관련 파일은 2026-08-19 이 폴더로 통합했습니다.
그 원본 위치의 파일은 참고용으로만 남아 있고, 앞으로의 수정은 여기서만 합니다.

## 구조

```
index.html                    앱 본체 (내담자 선택 + 역할극 + 12단계 분석 + 리포트)
intake_protocol.json          교수자 배포 설정 (연기 규칙 9 · 단계 7항목 · 상담기술 12종)
구글드라이브-제출-스크립트.gs   제출 수신 + Timely 중계
speechstyle.py                문체 검사기 (발표자료 문안 검사)
DESIGN.md                     Mermaid 설계도 4장 (계층·워크플로우·파이프라인·검증경로)
docs/                         과업지시서(AGENT_TASKS)·최종설계서(FINAL_DESIGN)·도식 HTML·발표자료
.claude/agents/               에이전트 정의 7종 — 저작 2(sonnet·opus) + 지원 5
personas/                     페르소나·후보 목록·검수 자료 (git 추적 제외 · LMS 배포)
demo/                         시연 영상 재촬영 스크립트 (record_demo.py 녹화 · edit_video.py 편집)
figures/                      설계 그림 (PNG/JPG/PDF)
sources/                      원자료 — 상담사례집 2종, 상담기술 자료집 (git 추적 제외)
```

## 지켜야 할 것

- **`sources/` 는 절대 커밋하지 않습니다.** 사례집 두 종은 판권지에 "사전승인 없이 전재 금지"가 명시된 자료입니다. `.gitignore`가 막고 있으니 강제로 add하지 마세요.
- 사례에서 만든 페르소나(`personas/`, 아직 미생성)도 같은 이유로 비공개 배포 대상입니다. `intake_protocol.json`에 원문을 그대로 옮기지 않습니다.
- git 원격은 `origin` → `https://github.com/leejihaee/intake-supervision.git`, GitHub Pages로 배포 중입니다.
- 로컬 프리뷰는 `.claude/launch.json`의 `static-web` 설정으로 이 폴더(`C:\apps\intake`)를 직접 서빙하도록 고정해 두었습니다 — 세션의 기본 작업 디렉터리가 무엇이든 이 폴더가 뜹니다.

## 결정 사항 (2026-08-20 확정 — 과업지시서는 `docs/AGENT_TASKS.md`)

1. 상담기술 분류는 **12종으로 판정** (비언어 2종 관심기울이기·관찰하기 제외). 리포트에 "텍스트 실습에서 평가 불가" 고지 문구를 명시.
2. 페르소나는 **비공개 배포** — LMS·교내 드라이브로 전달, 앱의 [설정 파일 가져오기]로 로드.
3. 페르소나는 **위기 사례 제외 후 사례당 1종, 10종 확정** (자살 1 + 성 영역 2 + 추출 단계 위기 필터 1건 제외). 학생이 목록에서 직접 선택(무작위 아님), 첫반응 지침은 페르소나별.
4. 저작 실행은 난이도별 모델 — 추출 sonnet · 재서술 opus. 지원 에이전트 5종을 `.claude/agents/`에 정의 (trial-checker 검수 보조 · release-checker 배포 점검 · doc-sync 문서 대조 · taxonomy-curator / label-benchmarker는 2차).
5. 앱 제공자 3종 — Gemini(기본 gemini-3.6-flash) · Timely · **OpenAI 호환**(429 자동 재시도). Timely는 OpenAI 호환 브리지(`https://hello.timelygpt.co.kr/api/v2/chat/bridge/openai`)로 접속 — 2026-08-20 앱에서 역할극·라벨링 실전 완주 검증 (제공자 [OpenAI 호환] + 브리지 주소 + `tgpt_sk_` 키 + 모델 `google/gemini-3.7-flash`, 중계 스크립트 불필요). 인증 후 모델 416종. 무료 경로 학생 안내는 `docs/FREE_API_PILOT.md` 시범 통과 후에만. API 키는 루트 `.env`(gitignore 등록, 템플릿 `.env.example`) — 점검은 `python check_api.py`.

현재 상태 (8/20) — **페르소나 10종 전체 저작 완료** + skill_taxonomy(앵커 46·변별 6쌍) 저작 완료. 교수자 검수 대기 (`personas/REVIEW_ALL.md`). 정확도 벤치마크 85.9%(프록시) · 배포 전 점검 전체 PASS. 다음: 검수 → LMS 배포 → 무료 API 시범.
