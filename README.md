# aegis-lib-jma-typhoon (Python 版)

台風情報 (気象庁 bosai) の取り込みライブラリの Python 版。
Node 版 `aegis-lib-jma-typhoon` の移植で、外部の開発者が自分の
プログラムへ解析処理を組み込めるよう、両言語で同じ挙動を提供
する (二言語方針は `../SPLIT-PLAN.md` 参照)。

- 変換 (`convert`): `targetTc.json` を台風イベントの下書き
  (TyphoonDraft) へ変換する。位置表記の数値化、表示行の組み
  立て、スカラー値の保持 (fields)。最上位が配列でない応答は
  形式変更として ValueError にする (構造の番人)
- 詳細 (`detail`): 台風ごとの詳細 JSON (specifications.json) を
  実況+予報点列 (TyphoonForecastPoint) へ変換する
- 取得 (`source`): `fetch_typhoons()` が targetTc を取得し、
  熱帯低気圧番号を持つ台風には詳細も取得して下書きへ付ける
- 型 (`types`): `TyphoonEvent` / `TyphoonDraft` /
  `TyphoonForecastPoint` / `TyphoonWindArea`
  (dataclass。属性は snake_case、`to_dict()` が Node 版と同一の
  camelCase 辞書を返す)

依存: `aegis-lib-core` (Python 版。JSON 取得・数値解釈)、
Python 標準ライブラリのみ (Python 3.11+)

## 使い方 (Python)

```python
from aegis_lib_jma_typhoon import fetch_typhoons

drafts = fetch_typhoons()
for draft in drafts:
    print(draft.name, draft.lat, draft.lon)
```

変換だけを使う場合 (取得は自前で行う組み込み):

```python
import json
from aegis_lib_jma_typhoon import parse_typhoons, parse_typhoon_specifications

drafts = parse_typhoons(json.load(open("targetTc.json")))
points = parse_typhoon_specifications(json.load(open("specifications.json")))
```

## 使い方 (Node 版・参考)

```ts
import { fetchTyphoons } from "aegis-lib-jma-typhoon";

const drafts = await fetchTyphoons();
for (const draft of drafts) {
  console.log(draft.name, draft.lat, draft.lon, draft.forecast?.length);
}
```

## Node 版との契約 (言語間契約テスト)

- フィクスチャ (気象庁の実 JSON) は Node 版と同一のものを同梱する
- `tests/fixtures/expected/` は Node 版の変換器・取得関数
  (dist ビルド) の出力そのもので、Python 版の出力が完全一致
  することを `tests/test_contract.py` で固定している。再生成
  手順: Node 版リポジトリで `npm run build` し、`dist/src/` の
  `parseTyphoons` / `parseTyphoonSpecifications` /
  `fetchTyphoons` (取得差し替え) を実フィクスチャへ通して
  戻り値を JSON 化し、本フォルダへ置く
- JavaScript の癖として再現しているもの: Object.entries の
  並び (整数様キーが数値昇順で先行)、数値の文字列化
  (String(number))、正規表現の `\d` は ASCII のみ
- 表現差として意図的に残しているもの: 数値の文字列化は
  1e21 以上の指数表記など実データに現れない範囲では近似に
  留める。文字列の長さは UTF-16 コード単位数ではなく
  コードポイント数で数える (対象文字列は BMP 内のため一致)

## テスト

```sh
python -m unittest discover -s tests   # 15件 (変換5 + 詳細4 + 取得3 + 契約3)
```

ローカル開発では未インストールでも回せるよう、テストが兄弟
リポジトリ `aegis-lib-core-py` の src を自動で参照する。配布時は
`pip install ../aegis-lib-core-py` のように依存を導入すること。
