/**
 * 상담심리 접수면접 실습 — 결과 제출 수신 스크립트 (Google Apps Script)
 *
 * 학생이 웹앱에서 [결과 제출] 버튼을 누르면, 이 스크립트가 전사록과 분석 리포트를
 * 교수자의 Google Drive 폴더에 저장하고, 제출 현황 스프레드시트에 지표를 기록합니다.
 *
 * ★★ 반드시 '새 프로젝트'로 만드세요 ★★
 * 기존 프로젝트에 이 코드를 덮어쓰면, 처음 승인 때 없던 '외부 서비스 연결' 권한이
 * 뒤늦게 필요해져서 "UrlFetchApp.fetch을(를) 호출할 수 있는 권한이 없습니다" 오류가
 * 계속 납니다. 새 프로젝트로 만들면 첫 승인에서 두 권한을 한 번에 받으므로 문제가 없습니다.
 *
 * ※ 심리검사 수업의 '기초면담' 제출 스크립트와는 별개의 프로젝트로 두세요.
 *   (app 이름과 저장 폴더가 달라서, 한 프로젝트에 섞으면 제출물이 뒤섞입니다.)
 *
 * ── 설정 방법 (1회, 약 5분) ──────────────────────────────────────
 * 1. https://script.google.com 접속 → [새 프로젝트]
 * 2. 편집기의 기존 내용을 모두 지우고 이 파일 내용을 전부 붙여넣기 → Ctrl+S 저장
 *    (프로젝트 이름: 예. 접수면접제출)
 * 3. 오른쪽 위 [배포] → [새 배포] → 유형 선택(톱니바퀴) → [웹 앱]
 *    - 실행 계정: "나" (본인 계정)  ← 중요
 *    - 액세스 권한: "모든 사용자"   ← 중요 (학생이 로그인 없이 사용 가능)
 * 4. [배포] → [액세스 승인] → 계정 선택
 *    → "Google에서 확인하지 않은 앱" 화면이 나오면 [고급] → [(프로젝트명)(으)로 이동]
 *    → 권한 목록에 아래 두 가지가 모두 있는지 확인 후 [허용]
 *        · Google Drive의 모든 파일 보기/수정/삭제
 *        · 외부 서비스에 연결                    ← 이것이 있어야 Timely 중계가 작동
 * 5. 발급된 "웹 앱 URL" (https://script.google.com/macros/s/.../exec) 을 복사해
 *    웹앱의 [⚙ 교수자 설정 → 7. 결과 제출 설정]에 붙여넣고 설정을 내보내
 *    intake_protocol.json 을 교체 배포하세요.
 *
 * ※ 이후 코드를 고쳤을 때는 [배포] → [배포 관리] → 연필 → 버전 "새 버전" → [배포]
 * ─────────────────────────────────────────────────────────────
 */

// 제출물이 저장될 드라이브 폴더 이름 (없으면 자동 생성)
const FOLDER_NAME = "상담심리_접수면접_제출";
// 제출 현황이 기록될 스프레드시트 이름 (같은 폴더에 자동 생성)
const LOG_SHEET_NAME = "제출현황";
// 이 스크립트가 받아들이는 앱 이름 (웹앱의 APP_ID 와 같아야 함)
const APP_ID = "intake-supervision";

function doPost(e) {
  try {
    const data = JSON.parse(e.postData.contents);

    // Timely GPT 중계 요청 (웹앱에서 '중계' 옵션을 켠 경우)
    if (data.app === "timely-proxy") return timelyProxy_(data);

    if (data.app !== APP_ID || typeof data.transcript !== "string") {
      return json_({ ok: false, error: "잘못된 요청 형식" });
    }

    const folder = getOrCreateFolder_(FOLDER_NAME);
    const now = new Date();
    const ts = Utilities.formatDate(now, "Asia/Seoul", "yyyyMMdd_HHmmss");
    const who = [data.studentId, data.studentName].filter(String).join("_") || "무기명";
    const m = data.metrics || {};

    // 리포트는 마크다운 그대로 저장한다(표가 살아 있어 그대로 읽기 좋다).
    const reportName = who + "_" + ts + "_리포트.md";
    const reportBody =
      (data.title || "접수면접 실습 관찰 및 피드백 보고서") + "\n\n" +
      "- 제출자: " + (data.studentName || "(이름 없음)") + " " + (data.studentId || "") + "\n" +
      "- 제출 시각: " + Utilities.formatDate(now, "Asia/Seoul", "yyyy-MM-dd HH:mm:ss") + "\n" +
      "- 사용 모델: " + (data.model || "") + (data.strongModel ? " (재판정: " + data.strongModel + ")" : "") + "\n\n" +
      "---\n\n" + (data.report || "(리포트 없음)") + "\n";
    folder.createFile(reportName, reportBody, "text/plain");

    // 전사록은 별도 파일로 남긴다(원자료 확인용).
    const transcriptName = who + "_" + ts + "_전사록.txt";
    folder.createFile(transcriptName, data.transcript, "text/plain");

    appendLog_(folder, [
      Utilities.formatDate(now, "Asia/Seoul", "yyyy-MM-dd HH:mm:ss"),
      data.studentId || "",
      data.studentName || "",
      data.model || "",
      num_(m.counselorTurns),
      num_(m.clientTurns),
      num_(m.counselorShare),
      num_(m.stageCoverage),
      num_(m.agreementRate),
      num_(m.pendingCount),
      reportName
    ]);

    return json_({ ok: true, file: reportName });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  }
}

// 브라우저로 URL을 직접 열었을 때 동작 확인용
function doGet() {
  return json_({ ok: true, message: "접수면접 제출 스크립트가 정상 동작 중입니다." });
}

/**
 * Timely GPT 중계
 *
 * Timely 서버가 브라우저에서의 직접 호출을 차단(CORS)하기 때문에,
 * 학생 브라우저 → 이 스크립트 → Timely 서버 순으로 요청을 전달한다.
 * 서버끼리의 통신에는 CORS 제한이 없으므로 정상 동작한다.
 *
 * 주의: 이 기능을 사용하면 학생의 Timely API 키가 이 스크립트를 경유한다.
 *       (스크립트는 키를 저장하지 않고 Timely 서버로 전달만 한다.)
 *       사용하지 않으려면 웹앱의 교수자 설정에서 '중계' 체크를 해제하면 된다.
 */
const TIMELY_BASE = "https://hello.timelygpt.co.kr/api/v2/chat";

/**
 * ★ 중계 기능을 쓰려면 이 함수를 편집기에서 한 번 실행해 주세요. ★
 *
 * 편집기 위쪽 함수 목록에서 '권한승인_및_중계테스트'를 고르고 [실행]을 누르면
 * "외부 서비스에 연결" 권한 승인 창이 뜹니다. 승인하면 중계가 작동합니다.
 *
 * 실행 결과 로그에 응답 코드 401이 찍히면 정상입니다.
 * (일부러 잘못된 키를 보내므로 Timely가 401로 답하는 것이 정상 동작입니다.)
 */
function 권한승인_및_중계테스트() {
  const res = UrlFetchApp.fetch(TIMELY_BASE + "/sdk-auth/authenticate", {
    method: "get",
    headers: { "X-Timely-API": "permission_test" },
    muteHttpExceptions: true
  });
  Logger.log("응답 코드: " + res.getResponseCode() + "  (401이면 정상입니다)");
  Logger.log("응답 내용: " + res.getContentText());
}

function timelyProxy_(data) {
  try {
    if (data.kind === "auth") {
      const res = UrlFetchApp.fetch(TIMELY_BASE + "/sdk-auth/authenticate", {
        method: "get",
        headers: { "X-Timely-API": String(data.apiKey || "") },
        muteHttpExceptions: true
      });
      return json_({ ok: true, status: res.getResponseCode(), body: res.getContentText() });
    }
    if (data.kind === "chat") {
      const res = UrlFetchApp.fetch(TIMELY_BASE + "/llm-completion", {
        method: "post",
        contentType: "application/json",
        headers: { "Authorization": "Bearer " + String(data.token || "") },
        payload: JSON.stringify(data.body || {}),
        muteHttpExceptions: true
      });
      return json_({ ok: true, status: res.getResponseCode(), body: res.getContentText() });
    }
    return json_({ ok: false, error: "알 수 없는 중계 요청 유형: " + data.kind });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  }
}

function getOrCreateFolder_(name) {
  const it = DriveApp.getFoldersByName(name);
  return it.hasNext() ? it.next() : DriveApp.createFolder(name);
}

function appendLog_(folder, row) {
  let ss;
  const files = folder.getFilesByName(LOG_SHEET_NAME);
  if (files.hasNext()) {
    ss = SpreadsheetApp.open(files.next());
  } else {
    ss = SpreadsheetApp.create(LOG_SHEET_NAME);
    const f = DriveApp.getFileById(ss.getId());
    f.moveTo(folder);
    ss.getActiveSheet().appendRow([
      "제출시각", "학번", "이름", "모델",
      "상담자발화수", "내담자발화수", "상담자점유율(%)",
      "단계충족률(%)", "2회판정일치율(%)", "판정보류건수", "리포트파일"
    ]);
  }
  ss.getActiveSheet().appendRow(row);
}

function num_(v) {
  return (v === undefined || v === null || v === "") ? "" : v;
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
