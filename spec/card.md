# 論証カードの仕様（第 0 版）

- 版: 0.2（2026-11-27、草案。0.1 は 2026-11-16）。0.2 で主張を node・arrow で書く形にし、抽出を 1 モデル + 一部 2 モデルにし、診断量の欄を足した。パイロット（`doc/plan.md` D1）で試して直し、第 1 版を確定する。
- 背景: `doc/idea.md`「客観指標」。論文を決まった形の箇条書き（論証カード）に直し、文体・文章量・引用の本数・著者の知名度の影響を落としてから、別の判定役が目隠しで評価する。
- 未確定の点は「未決」、選ばなかった候補は「採らなかった候補」に残す（最終版を作るときの選択肢）。

## 1. 全体の流れ

```
論文の取得 ─→ 抽出（1 モデル。1〜2 割は 2 モデル）─→ 突き合わせ ─→ 完全版カード
                                                         │ 検証スクリプト
                                                         ↓
                              目隠し版カード ←─ 目隠しスクリプト（鍵）
                                    │
                                    ↓
                    判定（隔離した判定役）─→ 判定の記録
```

1. **取得**: 層別の入れ子の標本（`fetch.md` 5.1 節）の PDF を `paper/bulk/` に置き、ハッシュと取得の情報を台帳 `search/fetch_ledger.tsv` に記録する。
2. **抽出**: 抽出役（Opus）が完全版カードの下書きを作る。標本の 1〜2 割では、もう一つの抽出役（Sonnet）も別々に作る（選別・振り分けの A・B と同じ組）。
3. **突き合わせ**: 2 モデルで作った分は、統括（Claude）が差分を取り、原文で確かめて 1 枚にする。食い違いと決め方を残す（一致度は結果の材料）。1 モデルの分は検証だけする。
4. **検証**: スクリプトでスキーマ・参照・原文の位置・名前の漏れを確かめる。
5. **目隠し**: スクリプトで完全版から目隠し版を機械的に作る。
6. **判定**: 判定役は目隠し版だけを見る。抽出役とは別のモデル・別のセッションにする。

## 2. 形式

- **YAML**（人も読める）。JSON Schema で検証する。人が読むための Markdown 表示はスクリプトで作る。
- **言語は英語**（論文・原稿が英語、モデルの精度も安定する）。
- 管理語彙（シナリオ分類・根拠の種類・留保の段階など）は別ファイルの語彙表から選ぶ。自由記述で分類しない。
- スキーマに版を付け、カードにも `schema_version` を記録する。
- **長さの上限**（文章量の影響を抑える）:
  - 各 `statement` は 2 文・約 50 語まで
  - 項目数は、主張 10、根拠 8、前提 8、仮定 6、予言 4 まで（主張は 2026-11-27 に 5 から 10 へ、U2）
  - 上限で落とした項目があれば `overflow` にその数と種類を記録する（黙って落とさない）

### 置き場（案）

| パス | 中身 | 追跡 |
|---|---|---|
| `cards/full/<card_id>.yaml` | 完全版カード | する |
| `cards/drafts/<card_id>/` | 抽出役ごとの下書き・差分・突き合わせの記録 | する |
| `cards/blind/` | 目隠し版（スクリプトで再生成できる） | しない |
| `cards/verdicts/<blind_id>.yaml` | 判定の記録 | する |
| `schema/card.schema.json`、`schema/vocab/*.yaml` | スキーマと語彙表 | する |
| `tools/card_validate.py`、`tools/card_blind.py` | 検証・目隠しのスクリプト | する |
| 目隠しの鍵・対応表 | 判定役から隔離する | しない（置き場は未決） |

## 3. ID とハッシュ

ハッシュを鎖のようにつないで、何を読んで何を判定したかを追えるようにする。

```
pdf_sha256 → text_sha256 → card_sha256 → 判定の記録（card_sha256 を参照）
```

- `card_id`: SciX（旧 ADS）の bibcode（人が読める。完全版でだけ使う）。
- `blind_id`: `HMAC-SHA256(鍵, card_id)` の先頭 12 桁。判定役にはこれだけを見せる。
  素の DOI・bibcode のハッシュは、DOI を総当たりすれば元に戻せるので使わない。
- `pdf_sha256`: 読んだ PDF そのもの（arXiv の版や出版社版の違いも区別できる）。
- `text_sha256`: 抽出テキスト（PDF のバイト列が違っても中身が同じことがあるため別に持つ）。使った道具と版も記録する。
- `card_sha256`: `card_sha256` 自身を除いたカードを正規化（キーの並びを固定）して求める。カードを直せば変わるので、古い判定が無効だと機械的に分かる。
- `prompt_sha256`: 抽出・判定に使ったプロンプトファイルのハッシュ。
- カードは判定の後に書き換えない。直すときは `card_version` を上げ、理由を `changelog` に書く。
- git のコミットが時刻の記録になる（事前登録 `doc/plan.md` A6 と同じ考え）。

## 4. 完全版カードの項目

```yaml
schema_version: "0.1"
card_id: "2020ApJ...900..105X"
card_version: 1
card_sha256: "..."
changelog: []

provenance:
  source:
    doi: "10.3847/..."
    arxiv_id: "2007.01234"
    version: "arXiv v2"          # arXiv vN / publisher
    url: "https://arxiv.org/pdf/2007.01234v2"
    retrieved: "2026-11-25"
    pdf_sha256: "..."            # 台帳 search/fetch_ledger.tsv の sha256 と同じ値（取得の情報は台帳が正本）
    text_sha256: "..."
    text_tool: "pdftotext -layout (poppler 24.x)"
  extraction:
    extractors:                  # 抽出役（ふつう 1 つ。2 モデルの標本では 2 つ）
      - {model: "...", run_id: "...", prompt_sha256: "...", date: "..."}
    input: full_text             # full_text / sections（要る節だけ渡したとき）
    reconciled_by: {model: "...", run_id: "...", date: "..."}   # 2 モデルのときだけ
    agreement: {claims: 0.8, evidence: 0.7}   # 2 モデルのときだけ。突き合わせ前の一致度

bibliographic:                   # 目隠し版では落とす（era だけ残す）
  authors: ["..."]
  year: 2020
  journal: "ApJ"
  title: "..."
  counts: {pages: 18, figures: 12, references: 85}   # 評価に使わない。E5 の変数。スクリプトで PDF から作る

paper_type: [simulation]         # observation / simulation / theory / analysis / review
origin_type: [large_computation] # new_instrument / large_computation / new_idea / review / none
aim: propose                     # 論文の主な目的: propose（自説の提案）/ test（1 つの説の検証）/ discriminate（複数の説の分別）/ measure（測定・診断）/ review（総説）/ other（U13）
weighs_alternatives: true        # 主な目的でなくても、競い合う説を比べて重みを付けているか

independence:                    # 独立な系統にまとめるため。目隠し版では落とす
  group_id: "G0012"              # 著者の重なりからスクリプトで決める（抽出役は書かない）
  datasets:
    - {id: "DS-0031", class: "EUV imaging", instrument: "SDO/AIA", period: "2011-03"}
  codes:
    - {id: "CD-0004", class: "3D MHD"}

claims:
  - id: C1
    process:                     # 主張する過程。node・arrow の語彙は doc/mechanism/categories.toml
      - {from: "alfven_wave@chromosphere", arrow: "wave_propagation", to: "alfven_wave@corona"}
    stated: explicit             # explicit（本文に書いてある）/ inferred（一段の補い。select.md 3.1 の幅）
    direction: support           # support / refute / compare / neutral（process に対して）
    scope: {height: ["2"], region: "coronal hole", parameters: "..."}   # height は ①〜④（select.md 3.1.1）を "1" "2" "3a" "3b" "4" で。必須
    quantitative: true
    hedge: suggest               # assert / suggest / possible / speculate
    statement: "..."
    loc: {sec: "4.2", fig: "7", page: 11}
    quote: "..."                 # 原文の短い引用。照合用、目隠し版では落とす
    alternatives:                # direction が compare・refute のとき、比べた候補とその判定（U13）
      - {arrow: "wave_pressure", verdict: disfavored}   # verdict: favored / disfavored / undecided

evidence:
  - id: E1
    kind: simulation             # observation / simulation / theory / analysis
    statement: "..."             # 図に示されたものも、何が・どれだけ示されたかを文で
    uncertainty: "..."           # 誤差・統計・分解能の限界
    loc: {fig: "7", page: 11}
    quote: "..."

premises:                        # 引用は中身だけ残す。出典と本数は書かない
  - id: P1
    statement: "..."
    source: in_corpus            # in_corpus / external / general
    card_ref: "2015ApJ...800...12Y"   # in_corpus のときだけ（依存関係のグラフ、D8）
    loc: {sec: "1", page: 2}
    quote: "..."

assumptions:
  - {id: A1, statement: "...", loc: {...}, quote: "..."}

reasoning:                       # 推論の筋道
  - {from: [P1, E1, A1], to: C1, note: "..."}

predictions:                     # 予言・反証条件（分別容易性の評価に使う）
  - id: F1
    statement: "..."
    discriminates: [wave_propagation, footpoint_stressing]   # どの arrow どうしを区別できるか
    observable: "..."

diagnostics:                     # 診断量（node・arrow にしない。doc/mechanism/README.md）
  - id: D1
    quantity: "nonthermal line width"   # 一覧ができたら doc/mechanism/diagnostics.toml の語彙から
    result: "..."                # 示された値・傾向
    discriminates: [wave_propagation]   # どの arrow を支持・否定・区別するのに使ったか
    loc: {fig: "5", page: 8}
    quote: "..."

limitations:
  - {by: author, statement: "..."}       # author / extractor
  - {by: extractor, statement: "..."}

missing:                         # 「記載なし」と「抽出できず」を区別する
  - {field: datasets, reason: not_stated}   # not_stated / not_extracted

overflow: []                     # 上限で落とした項目の数と種類

extractor_notes:                 # 自信の低い箇所。目隠し版では落とす
  - "..."
```

### 図表の扱い（第 0 版）

- 判定役には図を見せない。図に示された根拠は、抽出役が「何が・どれだけ示されたか・誤差」を `evidence` の文に直す。
- 図表の数は `bibliographic.counts` に記録するだけで、評価に使わない（E5 で判定との相関を見る）。
- 図の数そのものは制限しない。制限するのは根拠の項目数（8）。
- 理由: 図の見せ方の巧拙は文体と同じく落としたい。図は見覚えのある論文を言い当てる手がかりにもなる。
- ただし、図にしか無い情報（分布の形、時間変化の様子など）が文に直すと落ちる恐れがある。パイロットで確かめる（未決 U3）。

## 5. 目隠し版

完全版から `tools/card_blind.py` で機械的に作る。目隠しの手順自体を監査できるようにするため、手で作らない。

| 項目 | 目隠し版での扱い |
|---|---|
| `card_id` | `blind_id` に置き換える |
| `provenance`・`extractor_notes`・`changelog` | 落とす（`card_sha256` だけ残す） |
| `bibliographic` | 落とす。年は年代の幅 `era: 2010s` に丸めて残す |
| `independence` | 落とす（系統へのまとめは判定の後に集計側で行う） |
| `loc`・`quote` | 落とす |
| 装置名 | 一般名に落とす（`SDO/AIA` → `EUV imager`）。語彙表で対応を決める |
| コード名 | 一般名に落とす（`3D MHD code`） |
| `premises[].card_ref` | 相手の `blind_id` に置き換える |
| 本文中の固有名 | 著者名・グループ名・装置名・コード名の一覧と照らして、残っていればエラー |

- 漏れの検査: 目隠し版を判定役とは別のモデルに渡し、論文を言い当てられるかを試す（`doc/plan.md` D3）。
- **判定役の隔離**: 判定役がリポジトリを読めると、完全版や対応表を見てしまう。判定役には目隠し版の中身をプロンプトに直接入れ、ファイルを読む道具を与えない。道具が要るなら、目隠し版だけを写したディレクトリで動かす（未決 U5）。

## 6. 判定の記録（概略）

詳しくは判定の手順を決めるとき（`doc/plan.md` D3）に別に書く。

```yaml
blind_id: "3f9a0c1b2d4e"
card_sha256: "..."               # 判定したカード。変わったらこの判定は無効
judge: {model: "...", run_id: "...", prompt_sha256: "...", date: "..."}
claims:
  - {id: C1, support_strength: moderate, logic_valid: true, notes: "..."}
identified_as: null              # 漏れの検査で論文を言い当てたか
```

## 7. 検証スクリプトが確かめること

- スキーマに合っている。語彙表に無い値が無い。
- すべての `claims`・`evidence`・`premises`・`assumptions`・`diagnostics` に `loc` がある。
- `process` の node・arrow が `doc/mechanism/categories.toml` にある（node は form と layer がどちらもあればよい）。`scope.height` がある。
- `reasoning` と `card_ref` が参照する ID が実在する。
- 長さの上限を守っている。落とした項目は `overflow` にある。
- `card_sha256` が中身と合っている。
- 目隠し版に、著者名・グループ名・装置名・コード名が残っていない。

## 8. 未決

- **U1**・**U4**・**U5** は判定の段階（`doc/plan.md` D3）まで後回しにする（著者 2026-11-27）。完全版カードがあれば目隠し版はスクリプトで後から作れる。
- **U1** 目隠しの鍵と対応表の置き場（候補: 元の checkout の追跡しない `private/` を `paper/` と同じく worktree にリンク）。
- **U2** 長さと項目数の上限の値。いまの値でパイロットを行い、`overflow` に入った数を見る（著者 2026-11-27）。複雑な論文が不利にならないか。
  - **決定（著者 2026-11-27）**: 主張の上限を 5 から 10 に上げる。パイロットと案A の試しの 11 枚のうち 9 枚が主張ちょうど 5 個で、上限で主張をまとめて詰めていたおそれがある。arrow はカードからだけ拾うので、落とした主張の arrow は数えられなくなる。シミュレーションは主張が細かく分かれやすい。長い論文の重みが増える心配は、集計で論文 1 本の主張の数の逆数で重みを付ける、または論文 1 本の 1 つの arrow を 1 回と数えることで抑える（`aggregate.md`）。ほかの上限は変えない。
- **U3** 図表の扱い。図を文に直して落ちる情報がどれほどか。図の数を制限すべきか（下の「採らなかった候補」R12・R13）。
- **U4** 年の扱い。年代の幅に丸めるか、完全に伏せるか（年代の推移 E3 は集計側で年を使えばよい）。
- **U5** 判定役の隔離の方法。Claude のサブエージェントと Codex で、それぞれどう隔離するか。
- **U6** （決定 2026-11-27）突き合わせは統括（Claude）が原文で確かめて行う。抽出は Opus、2 本目は Sonnet。
  - 結果（2026-11-28、`work/2026-11-28_card_reconcile/`）: 片方だけの arrow 152 件を、モデルを伏せて原文で確かめた（Opus の作業役）。本当の主張は Opus だけの件 66%・Sonnet だけの件 46%。両方に出る件を正しいとすると、拾えた割合は Opus 93%・Sonnet 81%、正しい割合はどちらも約 90%。主な誤りは触れているだけの過程を拾うこと（各 17 件）。1 本目を Opus にした決定を支える。
- **U11** （決定 著者 2026-11-27）1 本の論文に観測とシミュレーションが混ざることがある。主張ごとの拠り所は欄を足さず、`reasoning` でつながる根拠の `kind` からスクリプトで出す。
- **U12** （決定 著者 2026-11-27）arrow を定義の意図と違う node どうしに当てはめるのは、ある程度許す（ベストエフォート）。1 つの arrow を細かく見ると複数に分かれることがあり、シミュレーションでは観測より細かく分かれて見えやすい。当てはめの迷いは `extractor_notes` に書く。集計の表で、傾向や arrow どうしの包含関係が見えるかもしれない。
- **U13** （決定 著者 2026-11-27）分別を目的とする論文を取り出せるようにする。いまの形では、`direction: compare` に同じ arrow の中の比較（モードどうし、乱流の型どうし）が混ざり、「A と B を比べて A が有利」と、論文の目的を書く欄が無い（`../../work/2026-11-27_card_discrim/README.md`）。論文の目的 `aim`・競い合う説を比べているか `weighs_alternatives`・主張ごとの `alternatives`（arrow と判定）を足す。本番の 438 枚には、カードと抄録から別の作業で足し、カードの脇のファイルに置く（カードは書き換えない）。抄録の段階（3018 本）でも目的を分類する。
  - 結果（2026-11-27、`../../work/2026-11-27_card_discrim/README.md`）: 抄録で discriminate は 3018 本中 98（3.2%）、競い合う説を比べるのは 14.7%。カード（全文）では discriminate 27 / 438（6.2%）、比べているのは 53.2%、between の比較を持つ論文は 43.2%。Opus と Sonnet の目的の一致 80.5%。
  - **カードを増やすとき（決定 著者 2026-11-27）**: このプロジェクトの中では揃える。いまの形（0.2）でカードを作り、後から同じ指示（`../../work/2026-11-27_card_discrim/prompt_card.md`、カードと抄録から）で脇のファイルを足す。テンプレートに最初から入れるのは次の版（0.3）で作り直すときにし、そのときは 20 本ほどを両方のやり方で作って差を測る（目的の一致が Opus と Sonnet の 80.5%・抄録とカードの 85.6% より十分小さい食い違いなら混ぜてよい）。
- **U7** （0.2 で解消）主張は `process`（node・arrow）で書く。名前の付いたシナリオは後で arrow の連なりとして定義する（`../scenario_taxonomy.md`）。
- **U8** 診断量（FIP bias・組成・charge state・Alfvénicity・非熱的線幅など）は node・arrow と別の項目にする（著者 2026-11-26、`../mechanism/README.md`）。一覧はカードの段階で抄録から集め、どの量がどの機構を見分けるかと一緒に `doc/mechanism/diagnostics.toml` に置く（案）。
- **U9** 消費を抑える方針（著者 2026-11-27、イシュー 0025）: カードは node と arrow（A・B が一致したもの）で層別に取った標本だけに作る（層ごとに上限 k 本、直接で両方 include を優先、`fetch.md` 5.1 節）。2 モデルでの抽出は 1〜2 割の標本で一致を測り、残りは 1 モデル。arrow はカードで全文から書いてあるものだけを拾う（抄録の段階の推定の arrow は数えない）。k と標本の割合はパイロットで決める。
- **U10** カードの軽さ（著者 2026-11-27）。重いのは `quote`・`loc`・`premises`・`reasoning`。パイロットで重い版と軽い版（例: `premises` の `card_ref` を省く、`quote` を主張と根拠だけにする）の消費と、落ちる情報を測り、本数を稼げる利点と比べて決める。比べるときは、すべての arrow を覆うのに要る本数（最低限と望ましい数。層ごとの k と arrow の数で決まる）を見積もって合わせて考える。
  - パイロットの結果（`../../work/2026-11-27_card_pilot/README.md`）: 1 枚 約 8 万トークン（総説は 11 万）。軽い版の節約は 2〜6%、要る節だけは 5〜9% で、消費の大半はサブエージェントの起動の固定分と本文。arrow の集合は版・入力・モデルによらずほぼ同じ。overflow は総説に集中。
  - **決定（著者 2026-11-27）**: 重い版・全文のまま、1 つのサブエージェントに 3 本ずつ渡して固定分を割り勘にする（案A）。軽い版・要る節だけは採らない。本数は案A の後に決める。
  - 案A の試し（`../../work/2026-11-27_card_batch/README.md`）: 6 本を 3 本ずつで作り、1 本あたり約 8 万 → 4〜5 万トークン（約 4 割減）。quote は他の論文の本文に入り込まず（混ざり無し）、arrow は 1 本ずつとほぼ同じ。
  - **本番（2026-11-27、`../../work/2026-11-27_card_run/README.md`）**: 標本 438 本を Opus で、66 本（15%）を Sonnet でも作った。2482 万トークン（週の約 15.5%）、1 本 約 4.9 万。YAML・語彙・height の誤り 0、組の中の quote の混ざり 0。主張は平均 6.1 個（上限 5 なら 62% のカードで落ちていた）。Opus と Sonnet の arrow の集合の Jaccard は平均 0.63。語彙の 45 の arrow はすべて出た。
  - **本数による収束と誤差**: 標本は入れ子なので、k = 10 のカードから k = 3・5・7 の部分標本を取り、node・arrow ごとの結論の動き（収束）と、層の中の再抽出（ブートストラップ）による誤差を出す。k = 10 より大きい側はカードを足さないと分からない。
    - 結果（2026-11-27、`../../work/2026-11-27_card_convergence/README.md`）: 論文が 10 本以上ある 62 層で、k = 3 は 1 割の層で 0.2〜0.4 ずれる。k = 5〜7 で、ずれは再抽出の SE（約 0.1）と同じ程度。arrow の確認率は中央 0.90、立場は中央 0.93（ほとんど支持）。主張の数の逆数の重みは結論をほとんど変えない。
- **パイロット**（`doc/plan.md` D1）: 標本から 5 本。層・年代・種類（観測・計算・理論・総説）が散るように選び、著者が読んだことのある論文を 2〜3 本入れて人の読みと比べる。全文を渡す版と要る節だけ渡す版を 2〜3 本で比べる（`provenance.extraction.input`）。2026-11-27 に行った（上の U10）。

## 9. 採らなかった候補（最終版での選択肢）

| # | 候補 | 採らなかった理由 | 見直す条件 |
|---|---|---|---|
| R1 | 目隠し ID に DOI・bibcode の素のハッシュ | DOI を総当たりすれば元に戻せる | なし（鍵付きハッシュか乱数にする） |
| R2 | 目隠し ID を乱数にする | 鍵付きハッシュと同等だが、対応表をなくすと戻せない | 鍵の管理が難しいとき |
| R3 | 原文（PDF・全文）のまま判定させる | 文体・文章量・引用の本数・身元が判定に入る | E5 の比較用としてだけ使う |
| R4 | 自由記述のカード（項目を決めない） | 書きぶりの差が戻ってくる。機械で検証できない | なし |
| R5 | 日本語のカード | 論文・原稿が英語。モデルの精度・語彙の統一 | 著者が読む表示用は日本語でもよい |
| R6 | 引用を全部削る | 何を前提にしているかが消え、論理の筋道が切れる | なし |
| R7 | 引用の個数を固定する | 閾値が恣意的。多ければ良いものでもない | なし |
| R8 | 原文の引用（quote）を判定役に見せる | 文体と身元が漏れる | 照合役にだけ見せる（採用済み） |
| R9 | 抽出と判定を同じモデル・同じセッション | 抽出役の解釈がそのまま判定になる | なし |
| R10 | 抽出役を全件 2 つにする | 消費が倍になる（U9） | 1〜2 割の標本で一致が低いとき |
| R11 | 項目数を無制限にする | 長い論文ほど項目が増え、文章量の影響が戻る | 上限で落ちる項目が多すぎるとき |
| R12 | 判定役に図を見せる（マルチモーダル） | 見せ方の巧拙が入る。図から論文を言い当てやすい | 文に直すと落ちる情報が大きいと分かったとき。図を描き直して統一する案もある |
| R13 | 図の数を固定・制限する | 図の数は評価に使わないので制限の意味が薄い。根拠の項目数で抑える | R12 を採るとき |
| R14 | 年をそのまま残す | 論文を言い当てる手がかりになる | 言い当ての試験で漏れが小さいと分かったとき |
| R15 | 装置名・コード名をそのまま残す | 身元が漏れる | 一般名に落とすと根拠の質の判定が難しいと分かったとき（伏せ方 2 段階で比べる） |
| R16 | 留保を自由記述にする | 書きぶりの差が戻る。比べられない | なし |
| R17 | カードを直接書き換える（版を持たない） | どのカードを判定したか追えなくなる | なし |
| R18 | 鍵・対応表をリポジトリで追跡する | 判定役がリポジトリを読めると漏れる | なし |
| R19 | JSON だけで書く | 人が読みにくい | YAML で困ることがあれば |
| R20 | 論文 1 本に 1 枚でなく、主張 1 つに 1 枚 | 前提や根拠を主張ごとに重複して書くことになる | 主張ごとに判定する方が安定すると分かったとき |
