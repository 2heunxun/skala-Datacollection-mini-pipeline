"""Pydantic v2 스키마 및 API 원본 응답 검증 로직.

각 API의 원본 JSON 응답에서 필요한 필드만 추출해 모델로 검증한다. 레코드 단위로
try/except를 두어 개별 검증 실패가 전체 파싱을 멈추지 않게 하고, 실패 사유를
로그로 남기며 성공/실패 건수를 집계해 반환한다.
"""

from datetime import datetime

from pydantic import BaseModel, Field, ValidationError


class WeatherHourly(BaseModel):
    """Open-Meteo 시간별 날씨 한 시점의 검증된 레코드."""

    time: datetime
    temperature_2m: float = Field(ge=-50, le=60)  # 기온 검증 범위(°C)
    precipitation_probability: int = Field(ge=0, le=100)  # 강수확률 검증 범위(%)


class CountryInfo(BaseModel):
    """countries.dev 국가 정보 중 필요한 필드만 검증한 레코드."""

    name: str
    capital: str
    region: str
    population: int = Field(gt=0)
    area: float


class IpInfo(BaseModel):
    """ip-api.com IP 위치/ISP 정보 중 필요한 필드만 검증한 레코드."""

    query: str
    country: str
    city: str
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    isp: str


def parse_weather(raw: dict) -> tuple[list[WeatherHourly], int, int]:
    """Open-Meteo 응답의 hourly 배열들을 시각별로 묶어 WeatherHourly로 검증한다.

    return(검증 통과 레코드 리스트, 성공 건수, 실패 건수)
    """
    hourly = raw["hourly"]
    times = hourly["time"]
    temps = hourly["temperature_2m"]
    precs = hourly["precipitation_probability"]

    records: list[WeatherHourly] = []
    success = 0
    failure = 0
    for time_value, temp, prec in zip(times, temps, precs):
        try:
            records.append(
                WeatherHourly(
                    time=time_value,
                    temperature_2m=temp,
                    precipitation_probability=prec,
                )
            )
            success += 1
        except ValidationError as exc:
            failure += 1
            reason = exc.errors()[0]["msg"]
            print(f"[검증 실패] weather 레코드 스킵 (time={time_value}): {reason}")

    return records, success, failure


def parse_country(raw: dict) -> tuple[list[CountryInfo], int, int]:
    """countries.dev 응답(국가 1건)을 CountryInfo로 검증한다.

    return(검증 통과 레코드 리스트, 성공 건수, 실패 건수)
    """
    try:
        record = CountryInfo(
            name=raw["name"],
            capital=raw["capital"],
            region=raw["region"],
            population=raw["population"],
            area=raw["area"],
        )
        return [record], 1, 0
    except ValidationError as exc:
        reason = exc.errors()[0]["msg"]
        print(f"[검증 실패] country 레코드 스킵: {reason}")
        return [], 0, 1


def parse_ip(raw: dict) -> tuple[list[IpInfo], int, int]:
    """ip-api.com 응답(IP 1건)을 IpInfo로 검증한다.

    Returns:
        (검증 통과 레코드 리스트, 성공 건수, 실패 건수)
    """
    try:
        record = IpInfo(
            query=raw["query"],
            country=raw["country"],
            city=raw["city"],
            lat=raw["lat"],
            lon=raw["lon"],
            isp=raw["isp"],
        )
        return [record], 1, 0
    except ValidationError as exc:
        reason = exc.errors()[0]["msg"]
        print(f"[검증 실패] ip 레코드 스킵: {reason}")
        return [], 0, 1


async def _demo() -> None:
    """실제 API를 수집해 검증하고, 고의로 잘못된 값을 넣어 예외 처리 동작을 보여준다."""
    from src.collector import fetch_all_concurrent

    weather_raw, country_raw, ip_raw, _ = await fetch_all_concurrent()

    _, w_ok, w_fail = parse_weather(weather_raw)
    print(f"weather 검증 결과: 성공 {w_ok}건 / 실패 {w_fail}건")

    _, c_ok, c_fail = parse_country(country_raw)
    print(f"country 검증 결과: 성공 {c_ok}건 / 실패 {c_fail}건")

    _, i_ok, i_fail = parse_ip(ip_raw)
    print(f"ip 검증 결과: 성공 {i_ok}건 / 실패 {i_fail}건")

    # 고의로 잘못된 값(기온 999도)을 하나 넣어 ValidationError 처리 동작을 확인한다.
    print("\n=== 고의 오류 데이터 검증 테스트 ===")
    bad_hourly = dict(weather_raw["hourly"])
    bad_hourly["temperature_2m"] = [999.0, *bad_hourly["temperature_2m"][1:]]
    bad_weather = {**weather_raw, "hourly": bad_hourly}
    _, ok, fail = parse_weather(bad_weather)
    print(
        f"고의 오류 포함 weather 검증 결과: 성공 {ok}건 / 실패 {fail}건 (1건 실패 예상)"
    )


if __name__ == "__main__":
    import asyncio

    asyncio.run(_demo())
