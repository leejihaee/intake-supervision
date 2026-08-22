# -*- coding: utf-8 -*-
"""원본 녹화를 3분 이내 시연 영상으로 편집.

구성: ① 설정(실속도) → ② 15턴 대화(실속도) → ③ 분석 파이프라인(빨리감기) → 리포트 열람(실속도)
배속은 절대 1 미만이 되지 않는다(슬로모션 금지).
"""
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
OUT = Path(__file__).parent
FONT = "C\\:/Windows/Fonts/malgunbd.ttf"
PIPE_TARGET = 20.0


def ev_time(events, label):
    for e in events:
        if e["label"] == label:
            return e["t"]
    raise KeyError(label)


def main():
    events = json.loads((OUT / "events.json").read_text(encoding="utf-8"))
    videos = sorted((OUT / "video_raw").glob("*.webm"), key=lambda p: p.stat().st_mtime)
    src = videos[-1]
    dur = float(subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
        capture_output=True, text=True).stdout.strip())
    print(f"원본: {src.name} ({dur:.1f}s)")

    t_start = ev_time(events, "면접 시작")
    t_analyze = ev_time(events, "분석 시작")
    t_report = ev_time(events, "리포트 생성")

    pipe_src = t_report - (t_analyze + 4.0)
    pipe_speed = max(pipe_src / PIPE_TARGET, 1.0)
    segs = [
        ("setup", 0.0, t_start, 1.0, "① 시작 설정 — 학생 정보 · 제공자(API) · 내담자 선택"),
        ("chat", t_start, t_analyze + 4.0, 1.0, "② 접수면접 — AI 내담자와 15턴 대화 (실시간)"),
        ("pipe", t_analyze + 4.0, t_report, pipe_speed,
         f"③ 12단계 자동 분석 파이프라인 (빨리감기 ×{pipe_speed:.0f})"),
        ("report", t_report, dur, 1.0, "관찰 및 피드백 리포트 — 발화 지표 · 단계 이행 · 상담기술 · 개선 제안"),
    ]

    parts, draws, cum = [], [], 0.0
    for i, (n, s, e, speed, txt) in enumerate(segs):
        out_len = (e - s) / speed
        parts.append(f"[0:v]trim=start={s:.2f}:end={e:.2f},setpts=(PTS-STARTPTS)/{speed:.4f}[v{i}]")
        safe = txt.replace(":", "\\:").replace("'", "")
        draws.append(
            f"drawtext=fontfile='{FONT}':text='{safe}':fontsize=25:fontcolor=white:"
            f"box=1:boxcolor=black@0.55:boxborderw=12:x=24:y=h-58:"
            f"enable='between(t,{cum:.2f},{cum + out_len - 0.05:.2f})'")
        print(f"  {n:7s} {e - s:6.1f}s -> {out_len:5.1f}s (x{speed:.1f})")
        cum += out_len
    print(f"최종 길이: {cum:.1f}s")

    concat = "".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0[vc]"
    fc = ";".join(parts) + ";" + concat + ";[vc]" + ",".join(draws) + "[vf]"

    out_file = OUT / "시연영상_접수면접실습.mp4"
    r = subprocess.run(
        ["ffmpeg", "-y", "-i", str(src), "-filter_complex", fc,
         "-map", "[vf]", "-r", "30", "-c:v", "libx264", "-crf", "20",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_file)],
        capture_output=True, text=True)
    if r.returncode != 0:
        print("ffmpeg 실패:", r.stderr[-800:])
        sys.exit(1)
    final = float(subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", str(out_file)],
        capture_output=True, text=True).stdout.strip())
    print(f"완료: {out_file.name} ({final:.1f}s, {out_file.stat().st_size / 1e6:.1f}MB)")


if __name__ == "__main__":
    main()
