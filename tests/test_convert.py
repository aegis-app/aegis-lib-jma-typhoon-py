"""テスト: 台風 (targetTc.json) の変換。

Node 版 aegis-lib-jma-typhoon の tests/convert.test.ts の鏡像。
"""

import json
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from aegis_lib_jma_typhoon import (
    drop_contained_parts,
    parse_typhoon_position,
    parse_typhoons,
    typhoon_lines,
)

FIXTURES = Path(__file__).parent / "fixtures" / "typhoon"


def fixture(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class TyphoonConversionTest(unittest.TestCase):
    def test_台風ごとに下書きが作られ番号と名称がキーになる(self):
        drafts = parse_typhoons(fixture("jma-typhoon.json"))
        self.assertEqual(len(drafts), 2)
        t10 = drafts[0]
        self.assertEqual(t10.kind, "typhoon")
        self.assertEqual(t10.number, "10")
        self.assertEqual(t10.name, "台風第10号")
        self.assertEqual(t10.english_name, "SANBA")
        self.assertEqual(t10.key, "typhoon:10")
        # 📌 号数 "10" は台風名に含まれるため表示行では重複排除される
        self.assertEqual(t10.lines, ["・台風第10号"])
        # 📦 スカラー値は fields として落とさず保持する
        self.assertEqual(t10.fields["pressure"], 985)
        self.assertEqual(t10.fields["maxWindSpeed"], 35)
        self.assertEqual(t10.fields["position"], "北緯20.5度 東経130.0度付近")
        self.assertEqual(t10.fields["englishName"], "SANBA")

        td = drafts[1]
        self.assertIsNone(td.number)  # 番号が取れない場合は名称ベースのキー
        self.assertEqual(td.key, "typhoon:熱帯低気圧a")
        self.assertEqual(td.fields["centerPressure"], 1002)

    def test_位置と気圧と風速が型付きで取り出せる(self):
        drafts = parse_typhoons(fixture("jma-typhoon.json"))
        t10 = drafts[0]
        # 📍 位置表記 "北緯20.5度 東経130.0度付近" を数値化したもの
        self.assertEqual(t10.lat, 20.5)
        self.assertEqual(t10.lon, 130.0)
        self.assertEqual(t10.pressure_hpa, 985)  # pressure
        self.assertEqual(t10.max_wind_ms, 35)  # maxWindSpeed
        td = drafts[1]
        # 📍 位置表記が無い要素は座標なし。気圧は centerPressure 側から取る
        self.assertIsNone(td.lat)
        self.assertIsNone(td.lon)
        self.assertEqual(td.pressure_hpa, 1002)
        self.assertIsNone(td.max_wind_ms)

    def test_位置パーサは半球と度分形式と読めない値に対応する(self):
        self.assertEqual(
            parse_typhoon_position("北緯20.5度 東経130.0度付近").to_dict(),
            {"lat": 20.5, "lon": 130},
        )
        self.assertEqual(
            parse_typhoon_position("南緯15.2度 西経175.8度").to_dict(),
            {"lat": -15.2, "lon": -175.8},
        )
        self.assertEqual(
            parse_typhoon_position("北緯20度30分 東経130度15分付近").to_dict(),
            {"lat": 20.5, "lon": 130.25},
        )
        self.assertIsNone(parse_typhoon_position("日本の南の海上"))
        self.assertIsNone(parse_typhoon_position(""))
        self.assertIsNone(parse_typhoon_position("北緯95.0度 東経130.0度"))  # 範囲外

    def test_熱帯低気圧番号が詳細の取得キーとして保持される(self):
        drafts = parse_typhoons(
            [
                {
                    "tropicalCyclone": "TC2632",
                    "typhoonNumber": "2626",
                    "name": "台風第26号",
                    "position": "北緯23.2度 東経126.9度付近",
                    "pressure": 990,
                }
            ]
        )
        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].tc_id, "TC2632")
        # 📌 点列そのものは取得層が tcId で別途取得する (ここでは None)
        self.assertIsNone(drafts[0].forecast)
        # 📌 既存フィクスチャ (tropicalCyclone 無し) では None
        self.assertIsNone(parse_typhoons(fixture("jma-typhoon.json"))[0].tc_id)

    def test_台風なしは空リスト_配列でない応答は例外(self):
        self.assertEqual(parse_typhoons([]), [])
        self.assertEqual(parse_typhoons([{}]), [])  # lines が作れなければ台風なし
        # 🛡️ 最上位が配列でない応答は形式変更として例外にする (判断記録 37)
        with self.assertRaises(ValueError):
            parse_typhoons(None)
        with self.assertRaises(ValueError):
            parse_typhoons({})
        self.assertEqual(typhoon_lines([]), [])
        self.assertEqual(
            drop_contained_parts(["台風第10号", "10", "SANBA"]),
            ["台風第10号", "SANBA"],
        )


if __name__ == "__main__":
    unittest.main()
