"""비동기 API 수집 모듈.

Open-Meteo(날씨), countries.dev(국가 정보), ip-api.com(IP 정보) 3개의 공개 API를
httpx.AsyncClient 하나를 공유해 동시에 호출한다. asyncio.gather()로 동시 실행하는
버전과, 비교를 위해 순차로 await 하는 버전을 함께 제공한다.
"""

import asyncio
import time

import httpx

WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=37.5665&longitude=126.9780"
    "&hourly=temperature_2m,precipitation_probability"
    "&forecast_days=3&timezone=Asia/Seoul"
)
COUNTRY_URL = "https://countries.dev/alpha/KOR"
IP_URL = "http://ip-api.com/json/8.8.8.8"  # http api (https 아님) + 분당 45회 제한

TIMEOUT = httpx.Timeout(10.0)


async def fetch_weather(client: httpx.AsyncClient) -> dict:
    """Open-Meteo에서 서울 3일치 시간별 기온/강수확률 예보를 가져온다."""
    response = await client.get(WEATHER_URL)
    response.raise_for_status()
    return response.json()


async def fetch_country(client: httpx.AsyncClient) -> dict:
    """countries.dev에서 대한민국(KOR) 국가 정보를 가져온다."""
    response = await client.get(COUNTRY_URL)
    response.raise_for_status()
    return response.json()


async def fetch_ip(client: httpx.AsyncClient) -> dict:
    """ip-api.com에서 지정 IP(8.8.8.8)의 위치/ISP 정보를 가져온다."""
    response = await client.get(IP_URL)
    response.raise_for_status()
    return response.json()


async def fetch_all_concurrent() -> tuple[object, object, object, float]:
    """3개 API를 asyncio.gather()로 동시 호출하고 (결과 3개, 소요시간)을 반환한다.

    return_exceptions=True를 사용해 개별 API가 실패해도 나머지 결과는 정상적으로
    받을 수 있도록 한다 (실패한 항목은 결과 자리에 예외 객체가 들어온다).
    """
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        start = time.perf_counter()
        # 3개 코루틴을 순차 await 없이 동시에 실행 (핵심 요구사항)
        weather, country, ip = await asyncio.gather(
            fetch_weather(client),
            fetch_country(client),
            fetch_ip(client),
            return_exceptions=True,
        )
        elapsed = time.perf_counter() - start

    for name, result in (("weather", weather), ("country", country), ("ip", ip)):
        if isinstance(result, Exception):
            print(f"[동시 수집] {name} 호출 실패: {result!r}")
        else:
            print(f"[동시 수집] {name} 호출 성공")

    return weather, country, ip, elapsed


async def fetch_all_sequential() -> tuple[object, object, object, float]:
    """3개 API를 순차적으로 await하여 호출하고 (결과 3개, 소요시간)을 반환한다.

    동시 수집(asyncio.gather)과의 소요 시간 비교를 위한 버전이다. 실패한 API는
    try/except로 개별 처리하여 다음 API 호출에 영향을 주지 않는다.
    """
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        start = time.perf_counter()
        results: list[object] = []
        for name, fetcher in (
            ("weather", fetch_weather),
            ("country", fetch_country),
            ("ip", fetch_ip),
        ):
            try:
                results.append(await fetcher(client))
                print(f"[순차 수집] {name} 호출 성공")
            except httpx.HTTPError as exc:
                results.append(exc)
                print(f"[순차 수집] {name} 호출 실패: {exc!r}")
        elapsed = time.perf_counter() - start

    weather, country, ip = results
    return weather, country, ip, elapsed


async def _demo() -> None:
    """동시 수집과 순차 수집을 각각 실행해 소요 시간 차이를 비교 출력한다."""
    print("=== 동시 수집 (asyncio.gather) ===")
    *_, concurrent_elapsed = await fetch_all_concurrent()
    print(f"동시 수집 소요 시간: {concurrent_elapsed:.3f}s\n")

    print("=== 순차 수집 (순차 await) ===")
    *_, sequential_elapsed = await fetch_all_sequential()
    print(f"순차 수집 소요 시간: {sequential_elapsed:.3f}s\n")

    diff = sequential_elapsed - concurrent_elapsed
    print(f"차이: 동시 수집이 순차 수집보다 {diff:.3f}s 더 빠름")


if __name__ == "__main__":
    asyncio.run(_demo())
