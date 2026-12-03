"""台風 (targetTc.json) の変換 (Python 版)。

Node 版 aegis-lib-jma-typhoon の convert.ts の移植。気象庁 bosai
の台風 JSON (targetTc.json) を共通フォーマットへ変換する。

📌 JavaScript の癖の再現 (言語間契約。二言語方針 §7-2):
- Object.entries / Object.values の並びは、整数様キー (配列
  インデックス) が数値昇順で前に出る JavaScript の規則を
  `_js_entries` で再現する (fields の保持順と代表時刻の走査順、
  表示行フォールバックの連結順に効く)
- 数値の文字列化 (firstString の数値ケース) は JavaScript の
  String(number) に寄せる (`_js_number_to_string`)。極端な指数
  表記 (1e21 以上など) の細部は実データに現れないため近似に留める
- 文字列の長さは JavaScript では UTF-16 コード単位数だが、
  本モジュールの対象文字列 (台風名・方位表記など) は BMP 内の
  ため Python の len() と一致する
- 正規表現の \\d は JavaScript と同じく ASCII 数字のみに
  制限する (re.ASCII)
"""

from __future__ import annotations

import math
import re

from aegis_lib_core import num_or_null

from .types import TyphoonDraft, TyphoonPosition

# 🌐 台風情報 (targetTc.json) の URL
TYPHOON_URL = "https://www.jma.go.jp/bosai/typhoon/data/targetTc.json"

# 📌 表示行の組み立てで優先的に拾うキー
_TYPHOON_KNOWN_KEYS = ("name", "typhoonName", "title", "number", "typhoonNumber", "tcNumber")


def _array_index(key: str) -> int | None:
    """JavaScript の配列インデックス様キーなら数値を返す。

    条件は ToString(ToUint32(key)) == key かつ 2^32-1 でないこと
    (先行ゼロ・符号・小数点のある表記はインデックス様でない)。
    """
    if not key or not key.isascii() or not key.isdigit():
        return None
    if len(key) > 1 and key.startswith("0"):
        return None
    n = int(key)
    return n if n <= 4294967294 else None


def _js_entries(record: dict) -> list[tuple[str, object]]:
    """Object.entries と同じ並び (整数様キーが数値昇順で先行)。"""
    indexed: list[tuple[int, str, object]] = []
    rest: list[tuple[str, object]] = []
    for k, v in record.items():
        idx = _array_index(k)
        if idx is not None:
            indexed.append((idx, k, v))
        else:
            rest.append((k, v))
    indexed.sort(key=lambda t: t[0])
    return [(k, v) for _, k, v in indexed] + rest


def _as_record(el: object) -> dict | None:
    """JavaScript のオブジェクトとして読める要素を dict 化する。

    配列は添字キー ("0", "1", ...) のレコードとして読む
    (Object.entries の意味論)。それ以外は None。
    """
    if isinstance(el, dict):
        return el
    if isinstance(el, list):
        return {str(i): v for i, v in enumerate(el)}
    return None


def _js_number_to_string(v: object) -> str:
    """JavaScript の String(number) の近似 (整数は小数点なし)。"""
    if isinstance(v, int):
        return str(v)
    f = float(v)  # type: ignore[arg-type]
    if f == int(f) and abs(f) < 1e21:
        return str(int(f))
    s = repr(f)
    if "e" in s:
        mant, exp = s.split("e")
        sign = ""
        if exp.startswith(("+", "-")):
            sign, exp = exp[0], exp[1:]
        s = f"{mant}e{sign}{exp.lstrip('0') or '0'}"
    return s


def _first_string(record: dict, keys: tuple[str, ...]) -> str | None:
    """文字列として読める最初の値を返す (無ければ None)。"""
    for key in keys:
        v = record.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            return _js_number_to_string(v)
    return None


def _first_number(record: dict, keys: tuple[str, ...]) -> float | None:
    """数値として読める最初の値を返す (無ければ None)。"""
    for key in keys:
        n = num_or_null(record.get(key))
        if n is not None:
            return n
    return None


def drop_contained_parts(parts: list[str]) -> list[str]:
    """連結部品の重複排除 (完全一致に加え、他の部品に含まれる
    部品も落とす。例: 台風名「台風第10号」に対する号数「10」)。"""
    return [
        v
        for i, v in enumerate(parts)
        if not any(j != i and len(o) > len(v) and v in o for j, o in enumerate(parts))
    ]


def typhoon_lines(data: object) -> list[str]:
    """targetTc.json の内容を防御的に整形する。台風が無ければ []。

    フィールド構成が不明な要素は文字列フィールドを連結して表示する。
    """
    lines: list[str] = []
    if not isinstance(data, list):
        return lines
    for el in data:
        if isinstance(el, str):
            if el.strip():
                lines.append(el.strip())
            continue
        record = _as_record(el)
        if record is None:
            continue
        picked: list[str] = []
        for key in _TYPHOON_KNOWN_KEYS:
            v = record.get(key)
            if isinstance(v, str) and v.strip() and v.strip() not in picked:
                picked.append(v.strip())
        if picked:
            parts = drop_contained_parts(picked)
        else:
            parts = drop_contained_parts(
                [v.strip() for _, v in _js_entries(record) if isinstance(v, str) and v.strip()]
            )
        if parts:
            lines.append("・" + " ".join(parts))
    return lines


_POSITION_RE = re.compile(
    r"(北緯|南緯)\s*(\d+(?:\.\d+)?)\s*度(?:\s*(\d+(?:\.\d+)?)\s*分)?"
    r"\s*(東経|西経)\s*(\d+(?:\.\d+)?)\s*度(?:\s*(\d+(?:\.\d+)?)\s*分)?",
    re.ASCII,
)


def parse_typhoon_position(text: str | None) -> TyphoonPosition | None:
    """台風の位置表記 ("北緯20.5度 東経130.0度付近") を10進数の
    緯度経度へ変換する。度分形式と南緯・西経にも対応し、「付近」
    等の接尾は無視する。読めない値は None (判断記録 15)。"""
    m = _POSITION_RE.search(text or "")
    if m is None:
        return None

    def to_decimal(deg: str, minutes: str | None) -> float:
        return float(deg) + (float(minutes) / 60 if minutes is not None else 0.0)

    lat = to_decimal(m.group(2), m.group(3))
    lon = to_decimal(m.group(5), m.group(6))
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None
    if m.group(1) == "南緯":
        lat = -lat
    if m.group(4) == "西経":
        lon = -lon
    if lat < -90 or lat > 90 or lon < -180 or lon > 180:
        return None
    return TyphoonPosition(lat=lat, lon=lon)


def build_typhoon_draft(el: object) -> TyphoonDraft | None:
    """targetTc の1要素を台風イベントの下書きにする。表示行が
    作れなければ台風なしとして None を返す。"""
    lines = typhoon_lines([el])
    if not lines:
        return None
    record = _as_record(el)
    if record is None:
        # 📌 文字列要素は名称ベースのキーで最低限のイベントにする
        label = el.strip() if isinstance(el, str) else lines[0]
        return TyphoonDraft(
            kind="typhoon",
            key=f"typhoon:{label}",
            tc_id=None,
            number=None,
            name=label,
            english_name=None,
            lat=None,
            lon=None,
            pressure_hpa=None,
            max_wind_ms=None,
            lines=lines,
            fields={},
            forecast=None,
            time="",
        )
    # 📦 要素のスカラー値 (文字列・数値) は落とさず fields に保持する
    fields: dict = {}
    for k, v in _js_entries(record):
        if isinstance(v, str) and v.strip():
            fields[k] = v
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            fields[k] = v
    number = _first_string(record, ("typhoonNumber", "number", "tcNumber"))
    name = _first_string(record, ("name", "typhoonName", "title"))
    english_name = _first_string(record, ("englishName", "enName", "english"))
    # 🕐 日時らしいスカラーがあれば代表時刻にする (無ければ捏造せず "")
    time = ""
    for k, v in _js_entries(fields):
        if re.search(r"time|date", k, re.IGNORECASE) and isinstance(v, str):
            time = v
            break
    # 📍 型付きの地理・強度フィールド (判断記録 15)。予報点列は
    # 台風ごとの詳細 JSON 側にしか無いため、ここでは詳細の取得
    # キー (tropicalCyclone) だけを保持する (判断記録 23)
    position_text = _first_string(record, ("position",))
    coord = parse_typhoon_position(position_text) if position_text is not None else None
    pressure_hpa = _first_number(record, ("pressure", "centerPressure", "centralPressure"))
    max_wind_ms = _first_number(record, ("maxWindSpeed", "maxWind"))
    if number is not None:
        key_label = number
    elif name is not None:
        key_label = name
    elif english_name is not None:
        key_label = english_name
    else:
        key_label = re.sub(r"^・", "", lines[0])
    return TyphoonDraft(
        kind="typhoon",
        key=f"typhoon:{key_label}",
        tc_id=_first_string(record, ("tropicalCyclone",)),
        number=number,
        name=name,
        english_name=english_name,
        lat=coord.lat if coord is not None else None,
        lon=coord.lon if coord is not None else None,
        pressure_hpa=pressure_hpa,
        max_wind_ms=max_wind_ms,
        lines=lines,
        fields=fields,
        forecast=None,
        time=time,
    )


def parse_typhoons(data: object) -> list[TyphoonDraft]:
    """targetTc.json 全体を台風イベントの下書き一覧に変換する。
    台風が無ければ (実データの [] を含む) 空リストを返す。

    🛡️ 構造の番人 (判断記録 37): 最上位が配列でない応答は形式
    変更として例外 (ValueError) にする。台風の有無は件数では
    なく形で判定する (季節的に正当な0件と区別するため)。
    """
    if not isinstance(data, list):
        raise ValueError("気象庁 台風の応答が配列ではありません (形式変更の疑い)")
    out: list[TyphoonDraft] = []
    for el in data:
        draft = build_typhoon_draft(el)
        if draft is not None:
            out.append(draft)
    return out
