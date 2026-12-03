"""aegis-lib-jma-typhoon (Python 版): 台風情報 (気象庁 bosai) の取り込みライブラリ。

Node 版 aegis-lib-jma-typhoon の Python 移植。公開 API は Node 版の
index.ts (types / convert / detail / source の全公開) と揃え、同一
フィクスチャに対する出力の一致を契約テストで固定している。
"""

from .convert import (
    TYPHOON_URL,
    build_typhoon_draft,
    drop_contained_parts,
    parse_typhoon_position,
    parse_typhoons,
    typhoon_lines,
)
from .detail import (
    TYPHOON_DETAIL_BASE,
    build_typhoon_specifications_url,
    parse_typhoon_specifications,
)
from .source import fetch_typhoons
from .types import (
    TyphoonDraft,
    TyphoonEvent,
    TyphoonForecastPoint,
    TyphoonPosition,
    TyphoonWindArea,
)

__all__ = [
    "TYPHOON_DETAIL_BASE",
    "TYPHOON_URL",
    "TyphoonDraft",
    "TyphoonEvent",
    "TyphoonForecastPoint",
    "TyphoonPosition",
    "TyphoonWindArea",
    "build_typhoon_draft",
    "build_typhoon_specifications_url",
    "drop_contained_parts",
    "fetch_typhoons",
    "parse_typhoon_position",
    "parse_typhoon_specifications",
    "parse_typhoons",
    "typhoon_lines",
]

__version__ = "0.1.1"
