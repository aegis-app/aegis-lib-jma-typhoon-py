"""台風情報のイベント型 (Node 版 aegis-lib-jma-typhoon の types の Python 版)。

📌 封筒 (A2sEventBase) を含むフィールド名・規則は Node 版と同一に
保ち、`to_dict()` は Node 版のオブジェクトと同じ camelCase の
フィールド名で辞書を返す (言語間契約。tests/test_contract.py で
Node 版の出力と一致することを固定している)。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class TyphoonWindArea:
    """風域の片側 (方向) ごとの半径。area は発表表記のまま
    ("全域" = 全周、その他は "北東" "南西" 等の方位ラベル)。"""

    # 🧭 対象方位の表記 (原文)
    area: str
    # 📏 半径 (km)
    range_km: float

    def to_dict(self) -> dict:
        return {"area": self.area, "rangeKm": self.range_km}


@dataclass
class TyphoonForecastPoint:
    """台風の実況・予報点1件 (台風ごとの詳細 JSON の title 以外の
    要素)。予報円・暴風警戒域・強風域はすべて気象庁の発表値
    そのまま (判断記録 23)。"""

    # 🕐 対象時刻 (ISO 8601、JST 表記)
    valid_time: str
    # 🕐 実況からの経過時間 (時間)。実況は 0
    advanced_hours: float
    # 📍 中心位置 (10進数)
    lat: float
    lon: float
    # ⭕ 予報円の半径 (km)。実況には無いため None
    circle_radius_km: float | None
    # 🌀 中心気圧 (hPa)。読めなければ None
    pressure_hpa: float | None
    # 💨 最大風速 (m/s、中心付近の持続風速)。読めなければ None
    max_wind_ms: float | None
    # 💨 暴風域 (実況) / 暴風警戒域 (予報) の方位別半径
    storm_warning: list[TyphoonWindArea] = field(default_factory=list)
    # 💨 強風域の方位別半径。予報側には発表が無いため通常は空
    gale_warning: list[TyphoonWindArea] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "validTime": self.valid_time,
            "advancedHours": self.advanced_hours,
            "lat": self.lat,
            "lon": self.lon,
            "circleRadiusKm": self.circle_radius_km,
            "pressureHpa": self.pressure_hpa,
            "maxWindMs": self.max_wind_ms,
            "stormWarning": [w.to_dict() for w in self.storm_warning],
            "galeWarning": [w.to_dict() for w in self.gale_warning],
        }


@dataclass
class TyphoonPosition:
    """位置表記を数値化した中心位置 (10進数)。"""

    lat: float
    lon: float

    def to_dict(self) -> dict:
        return {"lat": self.lat, "lon": self.lon}


@dataclass
class TyphoonDraft:
    """台風イベントの下書き (封筒の id / source / sources /
    received_at / updated_at を除いたもの。Node 版 TyphoonDraft 相当)。

    📌 同一視キーは "typhoon:<台風番号>"。番号が取れない場合は
    名称ベース ("typhoon:<名称>")。
    """

    kind: Literal["typhoon"]
    # 🌍 同一視キー
    key: str
    # 🌀 熱帯低気圧番号 (targetTc の tropicalCyclone、例 "TC2632")。
    # 台風ごとの詳細 JSON の取得キー。取れなければ None
    tc_id: str | None
    # 🌀 台風番号 (typhoonNumber / number / tcNumber)。取れなければ None
    number: str | None
    # 🌀 名称 (name / typhoonName / title)。取れなければ None
    name: str | None
    # 🌀 英語名 (englishName / enName / english)。取れなければ None
    english_name: str | None
    # 📍 中心位置 (10進数)。位置表記から数値化したもの。読めなければ
    # lat / lon ともに None (判断記録 15)
    lat: float | None
    lon: float | None
    # 🌀 中心気圧 (hPa)。無ければ None
    pressure_hpa: float | None
    # 💨 最大風速 (m/s)。無ければ None
    max_wind_ms: float | None
    # 📝 表示行 (台風1件につき1行)
    lines: list[str]
    # 📦 要素に含まれる全スカラー値 (文字列・数値)
    fields: dict
    # 🌀 実況+予報点列 (台風ごとの詳細 JSON から取得)。詳細が取得
    # できなかった場合は None
    forecast: list[TyphoonForecastPoint] | None
    # 🕐 代表時刻。要素内の日時らしいスカラー値があればそれ、無ければ ""
    time: str

    def to_dict(self) -> dict:
        """Node 版のオブジェクトと同一形状 (camelCase) の辞書。"""
        return {
            "kind": self.kind,
            "key": self.key,
            "tcId": self.tc_id,
            "number": self.number,
            "name": self.name,
            "englishName": self.english_name,
            "lat": self.lat,
            "lon": self.lon,
            "pressureHpa": self.pressure_hpa,
            "maxWindMs": self.max_wind_ms,
            "lines": list(self.lines),
            "fields": dict(self.fields),
            "forecast": (
                [p.to_dict() for p in self.forecast] if self.forecast is not None else None
            ),
            "time": self.time,
        }


@dataclass
class TyphoonEvent(TyphoonDraft):
    """台風情報イベント (封筒つき。Node 版 TyphoonEvent 相当)。

    封筒フィールド (id / source / sources / received_at /
    updated_at) はハブのストアが割り当てるため、下書き
    (TyphoonDraft) には含まれない。
    """

    id: str = ""
    source: str = ""
    sources: tuple[str, ...] = ()
    received_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict:
        base = super().to_dict()
        return {
            "kind": base["kind"],
            "id": self.id,
            "key": base["key"],
            "source": self.source,
            "sources": list(self.sources),
            **{k: v for k, v in base.items() if k not in ("kind", "key")},
            "receivedAt": self.received_at,
            "updatedAt": self.updated_at,
        }
