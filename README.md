# EPRVALCHNview：バリューチェーン・ブロックビューワー（v0.4）

企業の事業（IR セグメント）ごとのバリューチェーンを、結合相手が形で決まるブロック（Scratch のブロックのような凸凹）として描き、企業の戦略を見比べ、企業と企業の接続と、まだ無い有力な接続を見つけるためのビューワーです。半導体産業の技術開発に焦点を置き、semi-tech-dashboard-draft の 5 階層・大テーマ・アイコンを引き継ぎます。

- 公開ページ：https://tofu77.github.io/EPRVALCHNview/ （GitHub Pages、`main` の `docs/`）
- 姉妹ツール：[シーズ・アプリ俯瞰ダッシュボード](https://tofu77.github.io/semi-tech-dashboard-draft/)（左下のマスコットから開けます）

## 開き方

```
python tools/build.py          # 企業ファイルを組み立てて検査し、data/vc_data.json と docs/index.html を作る
python tools/build.py --check  # 検査だけ
python tools/new_company.py --list-semitech   # semi-tech のプレイヤーのうち未取り込みのもの
```

データの起こし方は [manual/データ収集手順.md](manual/データ収集手順.md)。

`docs/index.html` をブラウザで開きます（ファイルを直接開いても動きます）。外部ライブラリは使いません。

## 画面

| 場所 | できること |
|---|---|
| 上の帯 | 年代（1960s〜2020s）の切り替え。点の数はその年代の転換点の数。製造の工程展開・前年代との差分・接続線の全表示・候補の絞り込み |
| 左 | 企業の ON/OFF（semi-tech の左パネルに準じ、＊＊メーカーの種類で束ねる）。▶ で事業（セグメント）ごとの ON/OFF |
| 中央 | 行 = 1 企業の 1 事業、列 = 素材・製造・デバイス・システム・サービス。ブロックの凸凹 = やりとりされるものの種類、高さ = 付加価値、小さな文字 = 自社で持つ主活動、右下 = 要素技術グループのアイコン |
| ブロックを押す | 接続済みの相手が橙、形が合いテーマか工程も重なる未接続の候補が黄の破線で光る。ほかは暗くなる。横に出る「ハイライトだけに絞る」で関係する行だけにできる（3秒で薄くなり、載せると戻る。上の帯か Esc で元に戻す） |
| 右 | 選んだブロックの詳細、接続済み・候補の一覧、if レバー（外に切り出す・コスト・付加価値・入力/出力を増やす・候補を取り込む） |
| 下の帯 | その年代の転換点（六つの動き）。押すとそのブロックへ移る |

## フォルダ

```
data/companies/      企業 1 社 = 1 ファイル（書く側の単位。40 社＋下書き 19 社）
data/master/vc_master.json  共通の定義（階層・主活動・工程・形・動き・種類）
data/vc_data.json    組み立て結果（spec/schema.md の形。build.py が作る）
data/master/          大テーマ・グループ（semi-tech-dashboard-draft から写したもの）
assets/icons/         テーマグループのアイコン（semi-tech-dashboard-draft から写したもの）
assets/mascot.webp    マスコット（同上）
spec/schema.md        データ形式（産業史読解・IR読解の両エンジンが出す共通形式）
plan/構想.md          検討メモ（決めたこと・未決のこと）
src/                  画面のテンプレート・CSS・JS
tools/build.py        組み立てと検査
tools/new_company.py  企業ファイルの下書きづくり
manual/               データ収集手順
docs/                 公開用（GitHub Pages を想定）
```

## データについて

データは『牽引の系譜』『AI 21プレイヤー』と各社の IR をもとに起こしたもので、付加価値（va）は相対的な目安です。元資料（PDF）はリポジトリに入れません。

---

© 2026 福田徹  
企業名・製品名は各社の商標です。
