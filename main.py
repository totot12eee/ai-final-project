# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import io
from datetime import date
from pathlib import Path
import tkinter as tk
from contextlib import redirect_stdout

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    경로 = Path(경로)
    if not 경로.is_absolute():
        경로 = Path(__file__).resolve().parent / 경로
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {
        "수치가 비어 있음": 0,
        "숫자가 아님": 0,
        "범위 밖": 0,
        "날짜가 유효하지 않음": 0,
    }

    for 행 in 행들:
        분류 = 행.get(설정["분류열"], "")
        원값 = 행.get(설정["수치열"])

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값.strip().replace(",", "").replace('"', ""))
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        날짜문자열 = (행.get(설정["날짜열"]) or "").strip()
        try:
            date.fromisoformat(날짜문자열)
        except ValueError:
            버림["날짜가 유효하지 않음"] += 1
            continue

        남김.append((날짜문자열, 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값] 을 한 번에 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]
        결과[분류][0] = 결과[분류][0] + 값
        결과[분류][1] = 결과[분류][1] + 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print(제목)
    for 분류 in sorted(표, key=표.get, reverse=True):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    결과 = 묶기(남김)

    표_찍기(
        "[분류별 합계]",
        {분류: 값[0] for 분류, 값 in 결과.items()},
        단위,
    )
    표_찍기(
        "[분류별 건수]",
        {분류: 값[1] for 분류, 값 in 결과.items()},
        "건",
    )
    표_찍기(
        "[분류별 최댓값]",
        {분류: 값[2] for 분류, 값 in 결과.items()},
        단위,
    )

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 창(내용):
    """주별·월별 비교표를 작은 스크롤 창에 표시한다."""
    루트 = tk.Tk()
    루트.title("주별 · 월별 비교")
    루트.geometry("760x520")
    본문 = tk.Text(루트, wrap="none", font=("Consolas", 10))
    세로스크롤 = tk.Scrollbar(루트, orient="vertical", command=본문.yview)
    가로스크롤 = tk.Scrollbar(루트, orient="horizontal", command=본문.xview)
    본문.configure(
        yscrollcommand=세로스크롤.set,
        xscrollcommand=가로스크롤.set,
    )
    본문.insert("1.0", 내용)
    본문.configure(state="disabled")
    본문.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=(10, 0))
    세로스크롤.grid(row=0, column=1, sticky="ns", padx=(0, 10), pady=(10, 0))
    가로스크롤.grid(row=1, column=0, sticky="ew", padx=(10, 0), pady=(0, 10))
    루트.grid_rowconfigure(0, weight=1)
    루트.grid_columnconfigure(0, weight=1)
    루트.mainloop()


def 기간별_묶기(남김, 기준):
    """주별은 1~7일씩, 월별은 연-월별로 유효한 행을 묶는다."""
    결과 = {}
    for 날짜문자열, 분류, 값 in 남김:
        날짜 = date.fromisoformat(날짜문자열)
        if 기준 == "주":
            주차 = (날짜.day - 1) // 7 + 1
            기간 = "%04d-%02d-W%02d" % (
                날짜.year, 날짜.month, 주차)
        elif 기준 == "월":
            기간 = 날짜.strftime("%Y-%m")
        else:
            raise ValueError("기준은 '주' 또는 '월'이어야 합니다")

        합계, 건수 = 결과.setdefault((기간, 분류), [0, 0])
        결과[(기간, 분류)] = [합계 + 값, 건수 + 1]
    return 결과


def 기간별_비교표_찍기(남김, 기준, 단위):
    """기간과 분류별 합계 및 건수를 비교표로 출력한다."""
    이름 = {
        "주": "주별",
        "월": "월별",
    }[기준]
    print()
    print("[%s 비교]" % 이름)
    print("  기간        분류            합계        건수")

    표 = 기간별_묶기(남김, 기준)
    if not 표:
        print("  비교할 행이 없습니다")
        return

    for (기간, 분류), (합계, 건수) in sorted(표.items()):
        if 기준 == "주":
            연도, 월, 주차 = 기간.split("-")
            기간표시 = "%s년 %d월 %d주차" % (
                연도, int(월), int(주차[1:]))
        else:
            기간표시 = 기간
        금액표시 = "%s %s" % (format(합계, ","), 단위)
        print("  %-17s %-12s %10s %7d건" % (
            기간표시, 분류, 금액표시, 건수))


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    if 설정["이름"] == "가계부":
        표내용 = io.StringIO()
        with redirect_stdout(표내용):
            기간별_비교표_찍기(남김, "주", 설정["단위"])
            기간별_비교표_찍기(남김, "월", 설정["단위"])
        창(표내용.getvalue())
    else:
        기간별_비교표_찍기(남김, "주", 설정["단위"])
        기간별_비교표_찍기(남김, "월", 설정["단위"])


if __name__ == "__main__":
    main()

