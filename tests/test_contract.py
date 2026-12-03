"""契約テスト: Node 版 aegis-lib-jma-typhoon との出力一致 (言語間契約)。

tests/fixtures/expected/ は Node 版 (dist ビルド) の変換器・取得
関数を実フィクスチャへ通して得た出力そのもの。Python 版の出力
(to_dict() の辞書) がこれと完全一致することを固定する。
期待値の再生成は Node 版リポジトリで変換器をビルドし、
parseTyphoons / parseTyphoonSpecifications / fetchTyphoons
(取得差し替え) の戻り値を JSON 化する (手順は README 参照)。

📌 表現差の扱い:
- フィールド名は Node 版と同じ camelCase (to_dict が変換する)
- 数値は IEEE 754 倍精度で両言語とも同一に往復する。Node 版が
  整数で出す値 (例: 気圧 985) は Python では float (985.0) に
  なることがあるが、== では一致する
- fields のキー並びは JavaScript の Object.entries 規則
  (整数様キーが数値昇順で先行) まで再現しているが、辞書の
  比較は順序不問のため、ここでは値の一致を固定する
"""

import json
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from aegis_lib_jma_typhoon import (
    TYPHOON_URL,
    fetch_typhoons,
    parse_typhoon_specifications,
    parse_typhoons,
)

FIXTURES = Path(__file__).parent / "fixtures"
TYPHOON = FIXTURES / "typhoon"
EXPECTED = FIXTURES / "expected"


def load(base: Path, name: str):
    return json.loads((base / name).read_text(encoding="utf-8"))


TARGET_TC = [
    {
        "tropicalCyclone": "TC2632",
        "typhoonNumber": "2626",
        "name": "台風第26号",
        "englishName": "Surigae",
        "position": "北緯23.2度 東経126.9度付近",
        "pressure": 990,
        "maxWindSpeed": 30,
    }
]


class NodeContractTest(unittest.TestCase):
    def test_targetTcの下書きが_node版と完全一致する(self):
        drafts = parse_typhoons(load(TYPHOON, "jma-typhoon.json"))
        actual = [d.to_dict() for d in drafts]
        self.assertEqual(actual, load(EXPECTED, "drafts.json"))

    def test_詳細JSONの予報点列が_node版と完全一致する(self):
        points = parse_typhoon_specifications(load(TYPHOON, "jma-typhoon-specifications-tc2632.json"))
        self.assertIsNotNone(points)
        actual = [p.to_dict() for p in points]
        self.assertEqual(actual, load(EXPECTED, "specifications.json"))

    def test_詳細付き取得の下書きが_node版と完全一致する(self):
        def fetch(url: str):
            if url == TYPHOON_URL:
                return TARGET_TC
            if url.endswith("/TC2632/specifications.json"):
                return load(TYPHOON, "jma-typhoon-specifications-tc2632.json")
            raise AssertionError(f"unexpected url: {url}")

        drafts = fetch_typhoons(fetch)
        actual = [d.to_dict() for d in drafts]
        self.assertEqual(actual, load(EXPECTED, "fetched.json"))


if __name__ == "__main__":
    unittest.main()
