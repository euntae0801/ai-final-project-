# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py
    python3 main.py --find 수영
    python3 main.py --find 2026-04
"""
import argparse
import csv

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    try:
        with open(경로, encoding="utf-8") as f:
            for 행 in csv.DictReader(f):
                행들.append(행)
    except (FileNotFoundError, OSError):
        return []
    return 행들


def 수치_변환(원값):
    """문자열 수치를 분 단위 정수로 바꾼다. 변환할 수 없으면 ValueError 를 낸다."""
    텍스트 = 원값.strip()
    if 텍스트.endswith("시간"):
        시간_값 = float(텍스트[:-2].strip())
        return round(시간_값 * 60)
    if 텍스트.endswith("분"):
        분_값 = 텍스트[:-1].strip()
        return int(분_값)
    return int(텍스트)


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]].strip()
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = 수치_변환(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]].strip(), 분류, 값))

    return 남김, 버림


def 분류별_집계(남김):
    """(날짜, 분류, 수치) 목록에서 분류별 합계 · 건수 · 최댓값을 계산한다."""
    합계 = {}
    건수 = {}
    최대 = {}

    for _, 분류, 값 in 남김:
        합계[분류] = 합계.get(분류, 0) + 값
        건수[분류] = 건수.get(분류, 0) + 1
        if 분류 not in 최대 or 값 > 최대[분류]:
            최대[분류] = 값

    return 합계, 건수, 최대


def 기록_찾기(남김, 검색어):
    """날짜 또는 분류에 검색어가 포함된 기록만 추린다."""
    키워드 = 검색어.strip()
    return [
        (날짜, 분류, 값)
        for 날짜, 분류, 값 in 남김
        if 키워드 in 날짜 or 키워드 in 분류
    ]


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    합계, 건수, 최대 = 분류별_집계(남김)

    print()
    print("[분류별 합계]")
    for 분류 in sorted(합계, key=lambda k: -합계[k]):
        print("  %-12s %10s %s" % (분류, format(합계[분류], ","), 단위))

    print()
    print("[분류별 건수]")
    for 분류 in sorted(건수, key=lambda k: -건수[k]):
        print("  %-12s %10s 건" % (분류, format(건수[분류], ",")))

    print()
    print("[분류별 최댓값]")
    for 분류 in sorted(최대, key=lambda k: -최대[k]):
        print("  %-12s %10s %s" % (분류, format(최대[분류], ","), 단위))

    print()
    if len(남김) > 0:
        전체합 = sum(값 for _, _, 값 in 남김)
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 검색_결과_출력하기(검색어, 찾은_기록, 설정):
    """찾기 기능으로 추린 기록과 합계 · 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    print()
    print("[검색 결과: '%s' (%d건)]" % (검색어, len(찾은_기록)))
    if not 찾은_기록:
        print("  일치하는 기록이 없습니다.")
        return

    for 날짜, 분류, 값 in 찾은_기록:
        print("  %s  %-10s %6s %s" % (날짜, 분류, format(값, ","), 단위))

    총합 = sum(값 for _, _, 값 in 찾은_기록)
    print("  -> 검색 합계: %s %s (평균 %.1f %s)" % (
        format(총합, ","), 단위, 총합 / len(찾은_기록), 단위
    ))


def 인자_파싱(argv=None):
    """커맨드라인 인자를 읽는다."""
    parser = argparse.ArgumentParser(description="기록 CSV 분석 및 검색 프로그램")
    parser.add_argument(
        "--find", "-f",
        default=None,
        help="날짜(예: 2026-04) 또는 분류(예: 수영)로 기록 찾기",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = 인자_파싱(argv)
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

    if args.find:
        찾은_기록 = 기록_찾기(남김, args.find)
        검색_결과_출력하기(args.find, 찾은_기록, 설정)


if __name__ == "__main__":
    main()