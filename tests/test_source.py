"""テスト: 台風の取り込み (targetTc + 台風ごとの詳細)。

Node 版 aegis-lib-jma-typhoon の tests/source.test.ts の鏡像。
取得は注入した fetch_json で差し替え、実ネットワークには出ない。
"""

import json
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from aegis_lib_jma_typhoon import TYPHOON_URL, fetch_typhoons

FIXTURES = Path(__file__).parent / "fixtures" / "typhoon"


def fixture(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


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


class FetchTyphoonsTest(unittest.TestCase):
    def test_熱帯低気圧番号のある台風へ詳細の予報を付ける(self):
        requested: list[str] = []

        def fetch(url: str):
            requested.append(url)
            if url == TYPHOON_URL:
                return TARGET_TC
            if url.endswith("/TC2632/specifications.json"):
                return fixture("jma-typhoon-specifications-tc2632.json")
            raise AssertionError(f"unexpected url: {url}")

        drafts = fetch_typhoons(fetch)
        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].tc_id, "TC2632")
        self.assertIsNotNone(drafts[0].forecast)
        self.assertEqual(len(drafts[0].forecast), 7)
        self.assertEqual(drafts[0].forecast[0].storm_warning[0].range_km, 55)
        self.assertEqual(
            requested,
            [
                TYPHOON_URL,
                "https://www.jma.go.jp/bosai/typhoon/data/TC2632/specifications.json",
            ],
        )

    def test_詳細の取得失敗でも台風自体は残る(self):
        def fetch(url: str):
            if url == TYPHOON_URL:
                return TARGET_TC
            raise Exception("404")

        drafts = fetch_typhoons(fetch)
        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].tc_id, "TC2632")
        self.assertIsNone(drafts[0].forecast)

    def test_熱帯低気圧番号が無ければ詳細を取得しない(self):
        requested: list[str] = []

        def fetch(url: str):
            requested.append(url)
            return [{"name": "熱帯低気圧a", "centerPressure": 1002}]

        drafts = fetch_typhoons(fetch)
        self.assertEqual(len(drafts), 1)
        self.assertIsNone(drafts[0].tc_id)
        self.assertIsNone(drafts[0].forecast)
        self.assertEqual(requested, [TYPHOON_URL])


if __name__ == "__main__":
    unittest.main()
