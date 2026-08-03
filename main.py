"""Day 1 비동기 수집 파이프라인 실행 진입점.

실행 순서:
    1) collector — 3개 API를 asyncio.gather()로 동시 수집 (비교용 순차 수집도 실행)
    2) models    — Pydantic v2 모델로 검증, 성공/실패 건수 집계
    3) storage   — 검증된 데이터를 CSV/Parquet으로 저장하고 성능(쓰기/읽기/용량) 비교
"""

import asyncio

from src.collector import fetch_all_concurrent, fetch_all_sequential
from src.models import parse_country, parse_ip, parse_weather
from src.storage import benchmark_save, print_benchmark_table, records_to_dataframe


async def run_pipeline() -> None:
    """수집 → 검증 → 저장/성능비교 순서로 전체 파이프라인을 실행한다."""
    # 1) 비동기 수집: 동시 수집과 순차 수집을 각각 실행해 소요 시간을 비교한다.
    print("=== 1. 비동기 수집 ===")
    weather_raw, country_raw, ip_raw, concurrent_s = await fetch_all_concurrent()
    *_, sequential_s = await fetch_all_sequential()
    print(f"동시 수집: {concurrent_s:.3f}s / 순차 수집: {sequential_s:.3f}s\n")

    # 2) 스키마 검증: Pydantic v2 모델로 검증하고 성공/실패 건수를 집계한다.
    print("=== 2. 스키마 검증 ===")
    weather_records, w_ok, w_fail = parse_weather(weather_raw)
    country_records, c_ok, c_fail = parse_country(country_raw)
    ip_records, i_ok, i_fail = parse_ip(ip_raw)
    print(f"weather: 성공 {w_ok} / 실패 {w_fail}")
    print(f"country: 성공 {c_ok} / 실패 {c_fail}")
    print(f"ip: 성공 {i_ok} / 실패 {i_fail}\n")

    # 3) 저장 + 성능 비교: CSV/Parquet 저장 후 쓰기/읽기 시간과 용량을 비교한다.
    print("=== 3. 저장 + 성능 비교 ===")
    for name, records in (
        ("weather", weather_records),
        ("country", country_records),
        ("ip", ip_records),
    ):
        df = records_to_dataframe(records)
        results = benchmark_save(df, name)
        print_benchmark_table(name, results)


if __name__ == "__main__":
    asyncio.run(run_pipeline())
