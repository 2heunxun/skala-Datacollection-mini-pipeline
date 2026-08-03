"""src.models의 Pydantic v2 스키마 검증 테스트."""

import pytest
from pydantic import ValidationError

from src.models import CountryInfo, IpInfo, WeatherHourly


def test_weather_hourly_valid():
    """정상 범위의 데이터로 WeatherHourly 모델이 정상 생성되는지 확인한다."""
    record = WeatherHourly(
        time="2026-08-03T00:00",
        temperature_2m=25.5,
        precipitation_probability=40,
    )
    assert record.temperature_2m == 25.5
    assert record.precipitation_probability == 40


def test_weather_hourly_temperature_out_of_range():
    """기온이 허용 범위(-50~60)를 벗어나면 ValidationError가 발생하는지 확인한다."""
    with pytest.raises(ValidationError):
        WeatherHourly(
            time="2026-08-03T00:00",
            temperature_2m=999.0,
            precipitation_probability=40,
        )


def test_weather_hourly_precipitation_out_of_range():
    """강수확률이 허용 범위(0~100)를 벗어나면 ValidationError가 발생하는지 확인한다."""
    with pytest.raises(ValidationError):
        WeatherHourly(
            time="2026-08-03T00:00",
            temperature_2m=20.0,
            precipitation_probability=150,
        )


def test_weather_hourly_type_mismatch():
    """temperature_2m에 숫자로 변환할 수 없는 문자열을 넣으면 ValidationError가 발생하는지 확인한다."""
    with pytest.raises(ValidationError):
        WeatherHourly(
            time="2026-08-03T00:00",
            temperature_2m="not-a-number",
            precipitation_probability=40,
        )


def test_country_info_valid():
    """정상 데이터로 CountryInfo 모델이 정상 생성되는지 확인한다."""
    record = CountryInfo(
        name="Korea (Republic of)",
        capital="Seoul",
        region="Asia",
        population=51780579,
        area=100210.0,
    )
    assert record.population > 0


def test_country_info_population_must_be_positive():
    """population이 0 이하이면 ValidationError가 발생하는지 확인한다."""
    with pytest.raises(ValidationError):
        CountryInfo(
            name="Korea (Republic of)",
            capital="Seoul",
            region="Asia",
            population=0,
            area=100210.0,
        )


def test_ip_info_valid():
    """정상 데이터로 IpInfo 모델이 정상 생성되는지 확인한다."""
    record = IpInfo(
        query="8.8.8.8",
        country="United States",
        city="Ashburn",
        lat=39.03,
        lon=-77.5,
        isp="Google LLC",
    )
    assert record.query == "8.8.8.8"


def test_ip_info_latitude_out_of_range():
    """위도가 허용 범위(-90~90)를 벗어나면 ValidationError가 발생하는지 확인한다."""
    with pytest.raises(ValidationError):
        IpInfo(
            query="8.8.8.8",
            country="United States",
            city="Ashburn",
            lat=999.0,
            lon=-77.5,
            isp="Google LLC",
        )
