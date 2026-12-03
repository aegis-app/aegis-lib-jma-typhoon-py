"""気象庁 (台風) の取り込み (Python 版)。

Node 版 aegis-lib-jma-typhoon の source.ts の移植。気象庁 bosai
の台風 JSON を取得し、変換器 (convert) で共通フォーマットの
下書きへ変換する。
  台風: https://www.jma.go.jp/bosai/typhoon/data/targetTc.json
  台風ごとの詳細: https://www.jma.go.jp/bosai/typhoon/data/<tcId>/specifications.json
"""

from __future__ import annotations

from typing import Callable

from aegis_lib_core import fetch_json as _core_fetch_json

from .convert import TYPHOON_URL, parse_typhoons
from .detail import build_typhoon_specifications_url, parse_typhoon_specifications
from .types import TyphoonDraft

FetchJson = Callable[[str], object]


def _fetch_json_default(url: str) -> object:
    """共有基盤 (aegis-lib-core) の fetch_json を使う。

    User-Agent + 15秒タイムアウト。エラーメッセージの名乗りは
    「気象庁」で Node 版と従来どおり。
    """
    return _core_fetch_json(url, label="気象庁")


def fetch_typhoons(fetch_json: FetchJson | None = None) -> list[TyphoonDraft]:
    """台風情報を取得する。進路予報・予報円・風域は targetTc.json
    には無く台風ごとの詳細 JSON にしか無いため、熱帯低気圧番号
    (tropicalCyclone) を持つ台風については詳細も取得して下書き
    へ付ける (判断記録 23)。詳細の取得に失敗しても台風自体の
    取り込みは継続する (詳細なし = forecast: None)。台風が消滅
    すると詳細ファイルは気象庁側で削除されるため、404 は通常起こる。
    """
    fetch = fetch_json if fetch_json is not None else _fetch_json_default
    drafts = parse_typhoons(fetch(TYPHOON_URL))
    for draft in drafts:
        if not draft.tc_id:
            continue
        try:
            draft.forecast = parse_typhoon_specifications(
                fetch(build_typhoon_specifications_url(draft.tc_id))
            )
        except Exception:  # noqa: BLE001 (Node 版も詳細取得の失敗は握り潰す)
            draft.forecast = None
    return drafts
