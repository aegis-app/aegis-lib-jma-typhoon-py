"""テスト: 台風ごとの詳細 JSON の変換。

Node 版 aegis-lib-jma-typhoon の tests/detail.test.ts の鏡像。
フィクスチャは 2026-09-26 発表の TC2632 (台風第26号 Surigae)
の実ファイル。
"""

import json
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from aegis_lib_jma_typhoon import (
    build_typhoon_specifications_url,
    parse_typhoon_specifications,
)

FIXTURES = Path(__file__).parent / "fixtures" / "typhoon"


def fixture(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class TyphoonSpecificationsTest(unittest.TestCase):
    def test_熱帯低気圧番号から詳細URLを作る(self):
        self.assertEqual(
            build_typhoon_specifications_url("TC2632"),
            "https://www.jma.go.jp/bosai/typhoon/data/TC2632/specifications.json",
        )

    def test_実キャプチャを実況と予報点列へ変換する(self):
        points = parse_typhoon_specifications(fixture("jma-typhoon-specifications-tc2632.json"))
        self.assertIsNotNone(points)
        self.assertEqual(len(points), 7)
        self.assertEqual([p.advanced_hours for p in points], [0, 12, 24, 45, 69, 93, 117])

        # 📍 実況 (18:00 実況、沖縄の南)
        now = points[0]
        self.assertEqual(now.valid_time, "2026-09-26T18:00:00+09:00")
        self.assertEqual(now.lat, 23.2)
        self.assertEqual(now.lon, 126.9)
        self.assertIsNone(now.circle_radius_km)  # 予報円は実況には無い
        self.assertEqual(now.pressure_hpa, 990)  # 文字列 "990" を数値化
        self.assertEqual(now.max_wind_ms, 30)
        self.assertEqual([w.to_dict() for w in now.storm_warning], [{"area": "全域", "rangeKm": 55}])
        # 💨 強風域は方位別 (文字列の area はそのまま保持する)
        self.assertEqual(
            [w.to_dict() for w in now.gale_warning],
            [
                {"area": "南西", "rangeKm": 280},
                {"area": "北東", "rangeKm": 220},
            ],
        )

        # ⭕ 12時間後: 予報円 65km、暴風警戒域 120km (予報円を含む発表値)
        h12 = points[1]
        self.assertEqual(h12.valid_time, "2026-09-27T06:00:00+09:00")
        self.assertEqual(h12.lat, 24.0)
        self.assertEqual(h12.lon, 127.3)
        self.assertEqual(h12.circle_radius_km, 65)
        self.assertEqual(h12.pressure_hpa, 985)
        self.assertEqual([w.to_dict() for w in h12.storm_warning], [{"area": "全域", "rangeKm": 120}])
        self.assertEqual(h12.gale_warning, [])  # 予報側に強風域の発表は無い

        # ⭕ 117時間後: 予報円 460km、暴風警戒域 560km
        h117 = points[6]
        self.assertEqual(h117.lat, 31.9)
        self.assertEqual(h117.lon, 138.5)
        self.assertEqual(h117.circle_radius_km, 460)
        self.assertEqual([w.to_dict() for w in h117.storm_warning], [{"area": "全域", "rangeKm": 560}])

    def test_経過時間順に並べ使えない要素を落とす(self):
        points = parse_typhoon_specifications(
            [
                {"part": "title", "typhoonNumber": "2626"},
                {
                    "advancedHours": 24,
                    "position": {"deg": [25.1, 128.2]},
                    "validtime": {"JST": "2026-09-27T18:00:00+09:00"},
                },
                {"advancedHours": 0, "position": {"deg": [23.2, 126.9]}},
                {"advancedHours": 12, "position": {"deg": [95, 127.3]}},  # 範囲外は落とす
                {"advancedHours": 48},  # 位置が無ければ落とす
                "junk",
            ]
        )
        self.assertIsNotNone(points)
        self.assertEqual([p.advanced_hours for p in points], [0, 24])

    def test_点が読めなければNone(self):
        self.assertIsNone(parse_typhoon_specifications(None))
        self.assertIsNone(parse_typhoon_specifications({}))
        self.assertIsNone(parse_typhoon_specifications([]))
        self.assertIsNone(parse_typhoon_specifications([{"part": "title"}]))


if __name__ == "__main__":
    unittest.main()
