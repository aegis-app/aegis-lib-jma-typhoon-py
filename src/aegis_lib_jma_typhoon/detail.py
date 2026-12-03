"""台風ごとの詳細 JSON の変換 (Python 版)。

Node 版 aegis-lib-jma-typhoon の detail.ts の移植。台風の進路
予報・予報円・風域は targetTc.json には含まれず、台風ごとの
詳細 JSON にしか無い (判断記録 15 の既知の欠落)。配置は
https://www.jma.go.jp/bosai/typhoon/data/<tcId>/specifications.json
(tcId は targetTc.json の tropicalCyclone、例 "TC2632")。

⚠️ 台風が消滅すると台風ごとのファイルは気象庁側で削除される
ため、取得失敗は異常ではない (呼び出し側で詳細なしに倒す)。
"""

from __future__ import annotations

from aegis_lib_core import num_or_null

from .convert import _as_record
from .types import TyphoonForecastPoint, TyphoonWindArea

# 🌐 台風ごとの詳細 JSON の配置ベース (targetTc.json と同階層)
TYPHOON_DETAIL_BASE = "https://www.jma.go.jp/bosai/typhoon/data"


def build_typhoon_specifications_url(tc_id: str) -> str:
    """台風ごとの詳細 JSON (specifications.json) の URL を作る。"""
    from urllib.parse import quote

    # 📌 JavaScript の encodeURIComponent と同じく、英数字と
    # -_.!~*'() 以外をエスケープする (tcId は通常英数字のみ)
    return f"{TYPHOON_DETAIL_BASE}/{quote(tc_id, safe="-_.!~*'()")}/specifications.json"


def _wind_area_label(v: object) -> str | None:
    """風域の方位表記を読む。文字列ならそのまま、{ jp, en } なら
    jp を優先する。どちらでもなければ None。"""
    if isinstance(v, str) and v.strip():
        return v.strip()
    record = _as_record(v)
    if record is not None:
        jp = record.get("jp")
        if isinstance(jp, str) and jp.strip():
            return jp.strip()
        en = record.get("en")
        if isinstance(en, str) and en.strip():
            return en.strip()
    return None


def _parse_wind_areas(v: object) -> list[TyphoonWindArea]:
    """風域 (stormWarning / galeWarning) の配列を読む。半径 (km)
    が正数で読める要素だけを残す。"""
    if not isinstance(v, list):
        return []
    out: list[TyphoonWindArea] = []
    for el in v:
        record = _as_record(el)
        if record is None:
            continue
        area = _wind_area_label(record.get("area"))
        range_rec = _as_record(record.get("range")) or {}
        range_km = num_or_null(range_rec.get("km"))
        if area is None or range_km is None or range_km <= 0:
            continue
        out.append(TyphoonWindArea(area=area, range_km=range_km))
    return out


def _parse_spec_point(el: object) -> TyphoonForecastPoint | None:
    """詳細 JSON の1要素 (実況・予報点) を予報点へ変換する。
    中心位置が読めなければ None。"""
    record = _as_record(el)
    if record is None:
        return None
    pos = _as_record(record.get("position")) or {}
    deg = pos.get("deg")
    deg = deg if isinstance(deg, list) else []
    lat = num_or_null(deg[0] if len(deg) > 0 else None)
    lon = num_or_null(deg[1] if len(deg) > 1 else None)
    if lat is None or lon is None or lat < -90 or lat > 90 or lon < -180 or lon > 180:
        return None
    advanced_hours = num_or_null(record.get("advancedHours"))
    if advanced_hours is None or advanced_hours < 0:
        return None
    circle = _as_record(record.get("probabilityCircleRadius")) or {}
    circle_radius_km = num_or_null(circle.get("km"))
    wind = _as_record(record.get("maximumWind")) or {}
    sustained = _as_record(wind.get("sustained")) or {}
    valid = _as_record(record.get("validtime")) or {}
    valid_time = valid.get("JST")
    return TyphoonForecastPoint(
        valid_time=valid_time if isinstance(valid_time, str) else "",
        advanced_hours=advanced_hours,
        lat=lat,
        lon=lon,
        circle_radius_km=circle_radius_km if circle_radius_km is not None and circle_radius_km > 0 else None,
        pressure_hpa=num_or_null(record.get("pressure")),
        max_wind_ms=num_or_null(sustained.get("m/s")),
        storm_warning=_parse_wind_areas(record.get("stormWarning")),
        gale_warning=_parse_wind_areas(record.get("galeWarning")),
    )


def parse_typhoon_specifications(data: object) -> list[TyphoonForecastPoint] | None:
    """台風ごとの詳細 JSON (specifications.json) を実況+予報点列
    へ変換する。見出し要素 (part: "title") は除き、対象時刻順に
    並べる。点が1件も読めなければ None (詳細なしとして扱う)。"""
    if not isinstance(data, list):
        return None
    points: list[TyphoonForecastPoint] = []
    for el in data:
        record = _as_record(el)
        if record is not None and record.get("part") == "title":
            continue
        point = _parse_spec_point(el)
        if point is not None:
            points.append(point)
    if not points:
        return None
    # 📌 JavaScript の Array.sort は安定ソートのため、Python の
    # sorted (安定) と同順になる
    points.sort(key=lambda p: p.advanced_hours)
    return points
