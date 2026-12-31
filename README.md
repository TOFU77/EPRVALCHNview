# EPRVALCHNview：バリューチェーン・ブロックビューワー（v2.0.17）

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

独立の読み物：[企業と半導体産業の通史](https://tofu77.github.io/EPRVALCHNview/novelize/)（転換点204件・全44頁）。転換点ランチャーと転換点から移ったブロックの補助ボタンから別タブで開けます。原稿と章の対応は [novelize/README.md](novelize/README.md)。

はじめての人への案内：[半導体業界の歴史と広がりの巡り方](https://tofu77.github.io/EPRVALCHNview/guide/)。就職活動中の理系の大学院生・大学生が検索から来ることを想定した頁です。文章は `src/guide.html`、組み立ては `tools/guide.py`（社数・件数・会社名はデータから入る）。

## 画面

| 場所 | できること |
|---|---|
| 上の帯 | 年代（1960s〜2020s）の切り替え。点の数はその年代の転換点の数。コンパクト表示（行を低くして名前だけ）・製造の工程展開・前年代との差分・接続線の全表示・候補の絞り込み |
| 左 | 検索、「代表的な企業」などの一括切り替え、「事業から絞り込んで探す」（押した種類の事業だけを表示する。描画面の下の「絞り込みを解除」で元に戻る）、企業の ON/OFF（semi-tech の左パネルに準じ、＊＊メーカーの種類で束ねる）。▶ で事業（セグメント）ごとの ON/OFF |
| 中央 | 行 = 1 企業の 1 事業、列 = 素材・製造・デバイス・システム・サービス。ブロックの凸凹 = やりとりされるものの種類、高さ = 付加価値、小さな文字 = 自社で持つ主活動、右下 = 要素技術グループのアイコン |
| ブロックを押す | 接続先と候補の事業は、左で OFF にしていても、選んでいる間だけ表示する。接続済みの相手が橙、形が合いテーマか工程も重なる未接続の候補が黄の破線で光る。ほかは暗くなる。年代や絞り込みを変えても、選んだブロックの行（企業）と列（産業階層）は画面の同じ位置に残る。その年代にブロックが無くても同じ。横に出る「ハイライトだけに絞る」で関係する行だけにできる（3秒で薄くなり、載せると戻る。上の帯か Esc で元に戻す） |
| 5つの力で見る | ブロック横のボタンか右パネルから。選んだ事業のチェーンを中央に縦に、左にサプライヤ、右にカスタマー、上に競合、下に新規参入と代替（顧客の内製）を並べ、力の強さを相手の数から目安で示す（物質・装置は何の物質・装置かで分け、1 社しかないものは「独占」） |
| 右 | 選んだブロックの詳細、接続済み・候補の一覧、if レバー（外に切り出す・コスト・付加価値・入力/出力を増やす・候補を取り込む）。説明の下には、この年代の動きにつながる[技術創出事例分析](https://tofu77.github.io/semi-innov-triangle/)の図（対応表と図は先方の `embed/valuechain.json` を読む） |
| 下の帯 | その年代の転換点（六つの動き）。押すとそのブロックへ移る 。見出しの「産業の転換点」を押すと、全年代を縦に並べたランチャーが開き、押した出来事の年代・ブロックへ移る（「図」の印は、右に開発の図が出る出来事） |

## 研究・分析用データ

https://tofu77.github.io/EPRVALCHNview/data/ で、転換点・企業と事業・年代別のブロック・企業間の接続・符号の一覧を JSON と CSV で配布します。`python tools/build.py` が `docs/data/` と `docs/sitemap.xml` を作り、`python -m unittest discover tests` で台帳と照合します。

- 公開する列は `tools/open_data.py` の `tables()` に挙げた分だけです。企業ファイルの `memo`、保留中の接続、画面が計算する候補は出しません。
- 接続は `basis` で、資料のURLがあるもの、資料を記録していないもの、未確認のものを区別します。
- I番号・C番号との対応表は、[技術創出事例分析のデータ](https://tofu77.github.io/semi-innov-triangle/data/)にあります。
- `tools/open_data_core.py` は三つのリポジトリで同じ内容です。直すときは三つとも直します。

## フォルダ

```
data/companies/      企業 1 社 = 1 ファイル（書く側の単位。68 社）
data/master/vc_master.json  共通の定義（階層・主活動・工程・形・動き・種類）
data/vc_data.json    組み立て結果（spec/schema.md の形。build.py が作る）
data/master/          大テーマ・グループ（semi-tech-dashboard-draft から写したもの）
assets/icons/         テーマグループのアイコン（semi-tech-dashboard-draft から写したもの）
assets/mascot.webp    マスコット（同上）
spec/schema.md        データ形式（産業史読解・IR読解の両エンジンが出す共通形式）
plan/構想.md          検討メモ（決めたこと・未決のこと）
src/                  画面のテンプレート・CSS・JS
tools/build.py        組み立てと検査
tools/guide.py        はじめての人への案内（docs/guide/）
tools/open_data.py    配布用データの公開する列と説明（open_data_core.py は共通部品）
tests/                配布用データの検査
tools/new_company.py  企業ファイルの下書きづくり
manual/               データ収集手順
docs/                 公開用（GitHub Pages を想定）
```

## データについて

データは『牽引の系譜』『AI 21プレイヤー』と各社の IR をもとに起こしたもので、付加価値（va）は相対的な目安です。元資料（PDF）はリポジトリに入れません。

---

© 2026 福田徹 · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.ja)（[LICENSE](LICENSE)）
オリジナルの解説・図表・データに適用（第三者の権利を除く）。プログラム（`src/`・`tools/`・`novelize/` のスクリプト）は対象外。
企業名・製品名は各社の商標です。
