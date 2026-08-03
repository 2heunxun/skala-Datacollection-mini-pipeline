# Day 1 종합 실습 — 비동기 수집 파이프라인

공개 API 3개(Open-Meteo 날씨 / countries.dev 국가 정보 / ip-api.com IP 정보)를
`asyncio`로 동시 수집하고, Pydantic v2로 검증한 뒤 CSV/Parquet으로 저장하며
두 포맷의 저장 성능을 비교하는 파이프라인입니다.

## 실행 방법

```bash
# 1. 가상환경 생성 및 활성화
python -m venv .venv
source .venv/bin/activate

# 2. 의존성 설치
pip install -r requirements.txt

# 3. 전체 파이프라인 실행 (수집 → 검증 → 저장/성능비교)
python main.py

# 4. 테스트 / 린트
pytest -v
ruff check .
```

## 폴더 구조

```
.
├── requirements.txt
├── README.md
├── main.py               # 파이프라인 실행 진입점
├── src/
│   ├── __init__.py
│   ├── collector.py       # 비동기 수집 (asyncio.gather / 순차 비교)
│   ├── models.py          # Pydantic v2 스키마 및 검증
│   └── storage.py         # CSV/Parquet 저장 + 성능 벤치마크
├── tests/
│   └── test_models.py
└── data/                  # 산출물 (csv/parquet)
```

## 결과 요약

**1. 비동기 수집** — 3개 API를 `asyncio.gather()`로 동시 호출한 결과, 순차 호출
대비 약 **40% 빠른 처리 시간**을 보였습니다 (실측 예시: 동시 1.069s vs 순차 1.761s,
네트워크 상황에 따라 값은 달라질 수 있음).

**2. 스키마 검증** — Pydantic v2 모델(`WeatherHourly`, `CountryInfo`, `IpInfo`)로
검증했으며, 정상 실행 시 72건(weather) + 1건(country) + 1건(ip) 모두 통과합니다.
고의로 기온을 999도로 넣는 테스트에서는 해당 1건만 정확히 걸러지고 나머지는
정상 통과하는 것을 확인했습니다.

**3. CSV vs Parquet** — 소량 데이터 기준으로는 CSV가 쓰기/읽기 모두 더 빠르고
용량도 더 작았습니다 (Parquet은 포맷 오버헤드 때문에 소량 데이터에서는 불리).
데이터 양이 커질수록 Parquet의 압축·컬럼형 저장 이점이 부각될 것으로 예상됩니다.

| 데이터 | 포맷 | 쓰기(s) | 읽기(s) | 용량(KB) |
|---|---|---|---|---|
| weather | CSV | 0.00134 | 0.00084 | 1.96 |
| weather | Parquet | 0.00891 | 0.00908 | 3.53 |
| country | CSV | 0.00021 | 0.00022 | 0.08 |
| country | Parquet | 0.00048 | 0.00046 | 3.26 |
| ip | CSV | 0.00017 | 0.00026 | 0.08 |
| ip | Parquet | 0.00031 | 0.00039 | 3.66 |