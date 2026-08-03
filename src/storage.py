"""검증된 데이터 저장 및 CSV/Parquet 성능 비교 모듈.

Pydantic 모델 리스트를 DataFrame으로 변환해 CSV/Parquet 두 포맷으로 저장하고,
쓰기/읽기 시간과 파일 용량을 여러 번 반복 측정해 평균을 낸 뒤 표 형태로 출력한다.
"""

import os
import time
from pathlib import Path

import pandas as pd
from pydantic import BaseModel

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
REPEAT = 5  # 쓰기/읽기 반복 측정 횟수 (평균을 내기 위함)


def records_to_dataframe(records: list[BaseModel]) -> pd.DataFrame:
    """Pydantic 모델 리스트를 pandas DataFrame으로 변환한다."""
    return pd.DataFrame([r.model_dump() for r in records])


def benchmark_save(df: pd.DataFrame, name: str, repeat: int = REPEAT) -> list[dict]:
    """DataFrame을 CSV/Parquet으로 저장하고 쓰기/읽기 시간·용량을 반복 측정한다.

    각 포맷마다 repeat회 쓰기+읽기를 반복해 perf_counter로 측정한 시간의 평균을
    내고, 최종 파일 용량은 os.path.getsize로 구한다.

    Returns:
        [{"format": "CSV", "write_s": ..., "read_s": ..., "size_kb": ...}, {"format": "Parquet", ...}]
    """
    DATA_DIR.mkdir(exist_ok=True)
    csv_path = DATA_DIR / f"{name}.csv"
    parquet_path = DATA_DIR / f"{name}.parquet"

    results = []
    for fmt, path, writer, reader in (
        ("CSV", csv_path, lambda p: df.to_csv(p, index=False), pd.read_csv),
        (
            "Parquet",
            parquet_path,
            lambda p: df.to_parquet(p, index=False),
            pd.read_parquet,
        ),
    ):
        write_times = []
        read_times = []
        for _ in range(repeat):
            # 쓰기/읽기 각각 perf_counter로 측정 후 나중에 평균을 낸다
            start = time.perf_counter()
            writer(path)
            write_times.append(time.perf_counter() - start)

            start = time.perf_counter()
            reader(path)
            read_times.append(time.perf_counter() - start)

        size_kb = os.path.getsize(path) / 1024
        results.append(
            {
                "format": fmt,
                "write_s": sum(write_times) / repeat,
                "read_s": sum(read_times) / repeat,
                "size_kb": size_kb,
            }
        )
    return results


def print_benchmark_table(name: str, results: list[dict]) -> None:
    """벤치마크 결과를 포맷명/쓰기(s)/읽기(s)/용량(KB) 표 형태로 콘솔에 출력한다."""
    print(f"\n[{name}] 저장 성능 비교 (쓰기/읽기 {REPEAT}회 평균)")
    print(f"{'포맷':<10}{'쓰기(s)':>12}{'읽기(s)':>12}{'용량(KB)':>12}")
    for r in results:
        print(
            f"{r['format']:<10}{r['write_s']:>12.5f}{r['read_s']:>12.5f}{r['size_kb']:>12.2f}"
        )


async def _demo() -> None:
    """API 수집·검증 결과를 weather/country/ip 각각 저장하고 성능을 비교 출력한다."""
    from src.collector import fetch_all_concurrent
    from src.models import parse_country, parse_ip, parse_weather

    weather_raw, country_raw, ip_raw, _ = await fetch_all_concurrent()

    weather_records, *_ = parse_weather(weather_raw)
    country_records, *_ = parse_country(country_raw)
    ip_records, *_ = parse_ip(ip_raw)

    for name, records in (
        ("weather", weather_records),
        ("country", country_records),
        ("ip", ip_records),
    ):
        df = records_to_dataframe(records)
        results = benchmark_save(df, name)
        print_benchmark_table(name, results)


if __name__ == "__main__":
    import asyncio

    asyncio.run(_demo())
