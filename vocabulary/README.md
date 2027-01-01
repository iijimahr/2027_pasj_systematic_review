# 機構の一覧（node・arrow）

根元の注入の機構を、エネルギーの形（form）× 層（layer）の node と、node から node への過程（arrow）で表す一覧。選別で残した論文の機構の札を振り分ける土台で、後で名前の付いたシナリオを arrow の連なりとして定義する（`../scenario_taxonomy.md`）。イシュー 0039。

## ファイル

- `categories.toml`: **正本**。layer・form・node・arrow の定義。
- `terms.toml`: **正本**。用語の逆引き（札や論文の表現 → form・arrow の候補、層、文脈の手がかり、数えるための正規表現）。
- `tables.md`: 上の 2 つから `../../tools/build_mech_tables.py` で作る表（生成物。手で直さない）。

作った過程（札だけからの下書き `list_draft.md`、指示、メモと残る迷い `notes.md`）は `../../work/2026-11-24_mechanism_list/`。札の振り分けの記録は `../../work/2026-11-26_assign_mech/`。

## 決めたこと

- node は form × layer の組で、id は `<form>@<layer>`。座標は幾何学的な高さでなく層（プラズマの状態）。prominence・spicule・coronal rain のような低温プラズマは、高さによらず chromosphere（または transition_region）に置く。
- `categories.toml` の `[[node]]` は例で、**form と layer がどちらもあれば、どの組も node として認める**（近い層に寄せない。著者 2026-11-26）。形 × 層の表は原稿の図か表の候補。
- 空間の輸送は層をまたぐ arrow、形の変換はふつう同じ層の中の arrow。
- 質量の輸送は bulk flow（`bulk_flow_ke`・`solar_wind_bulk_ke`・`gravitational_energy` と、`mass_energy_advection` などの arrow）で表す（著者 2026-11-26）。
- **診断量は node にも arrow にもしない**（著者 2026-11-26）。FIP bias・FIP 分別・組成・同位体、charge state（O7+/O6+ など）、Alfvénicity、非熱的線幅、Doppler shift、T_i/T_e・温度の非等方など、機構を見分けるために測る量。札の振り分けでは `diagnostics` 欄に札の言葉のまま書いた（やり直しの 92 件だけ）。`terms.toml` では「観測で付いた名前（診断の量）」の term として、現れとして書かれる機構の候補に引く。
  - 診断量の一覧（どの量がどの機構を見分けるか）はまだ無い。カードの段階で抄録から集め、ここに `diagnostics.toml` として分ける予定（`../spec/card.md`）。
- 振り分けで、札に途中の過程が書かれていないときに補った arrow には「推定」の印を付けて残す。ただし、一覧の不足（形 × 層の組、診断量）が原因の補いはやり直した（著者 2026-11-26）。
- 名前の付いたシナリオは、後で別の文書で arrow の連なりとして定義する。

- **抄録の段階では node だけを使い、arrow は数えない**（著者 2026-11-27、イシュー 0025）。理由: 札が途中の過程を書いていないとき、振り分け役が最も近い arrow を補って「推定」と書くが、その数が多く（0.7 版の 3018 件で note に「推定」A 1107 件・B 715 件）、補い方が体ごとに揃っていない（散逸を turbulent / ohmic / shock のどれにするか、光球の運動 → 加熱を footpoint_stressing でつなぐか並びを分けるか、続く矢印の間に magnetic_free_energy を補うか、など）。arrow の from / to が典型と合わない数も多い（A 1558・B 1219）。node は札に書いてある形と層なので、補いの影響が小さい（A・B の node の一致 Jaccard 0.77）。
  - node は A・B の両方が置いたもの（積集合）で数えるのを主とし、和集合を感度分析にする。
  - arrow はカードの段階で、全文に書いてあるものだけを拾う。抄録の段階の推定の arrow は消さずに「候補」として残す（`../../work/2026-11-27_assign_v07/out/`）。

## 残る迷い

`../../work/2026-11-24_mechanism_list/notes.md` の「残る迷い」（corona と solar_wind の境、transition_region を独立の層にするか、form の切り方、語の一致の限界など）。
