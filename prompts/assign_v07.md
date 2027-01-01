# 機構の札を node と arrow の並びに直す

あなたは文献レビューの分類の担当です。論文の正しさや機構の有力さは判断しません。

## 背景

太陽のコロナ加熱・太陽風加速の文献を選別し、残した論文に、2 人の選別役（A・B、別々の AI）が抄録から機構の札（自由記述のつながり。例:「浮上磁場 → リコネクション → コロナで Alfvén 波」）を付けた。これを、決めてある分類（node と arrow）の並びに直す。

## 分類

`doc/mechanism/categories.toml` を最後まで読む。

- layer（層）: プラズマの状態で決める（幾何学的な高さではない）。低温プラズマは高さによらず chromosphere、など定義に従う。
- node: `<form>@<layer>`（エネルギーの形 × 層）。**form と layer がどちらもファイルにあれば、どの組でも node として使ってよい**（[[node]] に並んでいない組でも可。近い層に寄せない）。
- arrow: node から node へ移す過程。ファイルにある arrow の id だけを使う。
- **arrow の `from` / `to` は典型の例であって制限ではない**。札の過程に合う arrow があれば、from / to に無い node の組でもその arrow を使う（例: Alfvén wave の resonant absorption、subsurface の対流が波を励起する）。合う arrow を探すために、意味の違う arrow で代用しない。
- 現象名・言い回しから node・arrow の候補を引くには `doc/mechanism/terms.toml`（用語の逆引き）も読む。例: nanoflare・campfire・jetlet は magnetic_reconnection などの候補、switchback は候補の node・arrow で書く（現象名そのものを unmapped にしない）。
- 種類の書かれていない波・MHD 波は `wave_unspecified@<layer>` を使う。

## 入力

指定の束（TSV、列: `id`、`height`、`mech_A`、`mech_B`）。`height` は選別役が付けた論文の高さの札（1 = 光球、2 = 光球〜コロナ底部、3a = コロナ底部〜Alfvén 半径、3b = Alfvén 半径〜数十太陽半径、4 = 惑星間）で、層を決める手がかりにだけ使う（層は札の言葉を優先する）。`-` は札なし、「機構不明」は抄録から読めなかったもの。最後まで読む（長ければ offset/limit で分けて全部）。

## やること

論文ごとに、mech_A と mech_B の両方を読み、書かれているつながりを **node と arrow の交互の並び**（node で始まり node で終わる）に直す。

- A と B が同じつながりを書いていれば 1 本にまとめる。違うつながりなら両方を残す（どちらにしか無いものも残す）。
- 札に書いてある範囲だけを直す。書いていない形の node を補わない（例: 札が「光球の運動 → 加熱」なら、その間の波を足さない）。途中の過程が書かれていないときは、書かれた 2 つの node をつなぐ最も近い arrow を 1 本置き、`note` に「推定」と書く。
- 同じ形のまま層が変わるだけ（例: 彩層の Alfvén 波がコロナで散逸）なら、層をまたぐ輸送の arrow（upward_propagation など）を置いてよい（札が層の移りを言っているため）。
- node 1 つだけの並び（つながりの書かれていない札）も可。
- 札の要素が分類に無いとき（node・arrow のどれにも合わない）は、並びに入れず `unmapped` に札の言葉のまま書く。無理に近いものへ当てない。
- 札が「機構不明」だけ、または `-` だけなら `chains` は空にする。
- **診断量**（FIP bias・FIP 分別・abundance・組成、charge state ratio（O7+/O6+ など）、Alfvénicity、非熱的な線幅、Doppler shift、T_i/T_e など、機構を見分けるために測る量）は node・arrow にも unmapped にも入れず、`diagnostics` に札の言葉のまま書く（2026-11-27 追加）。
- 因果の向きは札の矢印のとおり（結果 → 原因のように逆に読める札は、物理的に自然な向きに直してよいが、その旨を `note` に書く）。

## 出力

指定の出力ファイルに JSON Lines で 1 論文 1 行、入力と同じ順・同じ行数:

`{"id": "S0002", "chains": [["convective_ke@photosphere", "wave_excitation", "acoustic_wave@photosphere", "upward_propagation", "acoustic_wave@chromosphere", "shock_dissipation", "thermal_energy@chromosphere"]], "unmapped": [], "diagnostics": [], "note": ""}`

- `note` は迷った点を短く（無ければ空）。
- 書き終えたら、行数と id の並びが入力と一致することを確かめる。
- 指示ファイル・categories.toml・入力以外は読まない。書くのは指定の出力だけ。一時ファイルが要るならスクラッチパッドに自分専用のディレクトリを作る（名前に束の名前とモデル A/B を含める）。他の作業者のファイルは読まない・実行しない・上書きしない。消すときは rm でなく `find <path> -delete`。
- 報告: 件数、chains が空の件数、unmapped の多い言葉の上位、全行を最後まで読んだか。
