# 再現手順

## 入力・環境

- Python 3.11 以降、lxml、Lean 4.19.0。別のフォルダーに作業用出力を作る。
- e-Gov法令検索「全法令 XML」: https://laws.e-gov.go.jp/bulkdownload?file_section=1&only_xml_flag=true
- 本サイトの基準日は `20261208`。使用した ZIP の SHA-256 は
  `4f8bcec405f4fe9611eeefcc91a6884d4f442a0172f6d435fdb4aae603c28d15`。
  配布ファイルが更新された場合は同じ結果にならないことがある。
- 別の抽出方式との比較のみ、条文くん（司法書士法人そうぞう）加工、CC BY 4.0、2026-12-07版（元データ2026-11-29）の
  https://huggingface.co/datasets/souzou-office/joubun-kun-law-data/resolve/main/data/refs.jsonl.gz を使用。
  SHA-256: `b1a63a9144dc5d7d1149e5f3e894714831572e2f6f395b462b6b41068a08cddf`。
- 原文や変更版の取得元は e-Gov API v2 `https://laws.e-gov.go.jp/api/2/law_data/<law_revision_id>`。
  過去版が未提供の場合は、当該版を確認したとは扱わない。

## コーパス全体の検査

以下は law-audit ディレクトリをカレントとする例。ZIP・比較元は絶対パスで指定する。
`output` などの生成物は再生成可。サイト内の手動原文確認記録を別の結果で上書きしない。

```sh
ZIP=/absolute/path/laws.zip
REFS=/absolute/path/refs.jsonl.gz
DAY=20261208
mkdir -p output
python audit.py "$ZIP" "$DAY"
python tools/structure.py "$ZIP" "$DAY" output
python tools/resolve.py "$ZIP" "$DAY" output
python tools/norms.py "$ZIP" "$DAY" output
python tools/provisos.py "$ZIP" "$DAY" output
python tools/norm-v2.py "$ZIP" "$DAY" output
python tools/dates.py "$ZIP" "$DAY" output
python tools/displayed-labels.py "$ZIP" "$DAY" output
python tools/term-corpus.py "$ZIP" "$DAY" output
python tools/table-law-check.py "$ZIP" "$DAY" output
python tools/relative-refs.py "$ZIP" "$DAY" output
python tools/annex-refs.py "$ZIP" "$DAY" output
python tools/range-refs.py "$ZIP" "$DAY" output
python tools/compare-joubun.py output "$ZIP" "$REFS" "$DAY"
python tools/compare-parser-overlap.py output
python tools/joubun-scope.py output
python tools/compare-joubun-local.py output "$ZIP" "$REFS" "$DAY"
python tools/local-ref-review.py "$ZIP" "$DAY" output
```

各 JSONL は検査の全出現、summary は集計と原文例を書く。数は意味の解決済み件数とは区別する。
`audit.py` の初期記事集計と参照候補は、後の独立した構造・参照照合で補完している。

## Lean の再生成と実行

```sh
python tools/proofgen.py output proof-main
python tools/relative-proofgen.py output proof-relative
python tools/relative-adjacency.py output proof-adjacency
python tools/annex-proofgen.py "$ZIP" output proof-annex
python tools/range-proofgen.py output proof-range
python tools/joubun-proofgen.py output proof-comparison
python tools/joubun-proofgen.py output proof-local joubun-local-verified.jsonl.gz
python tools/joubun-supp-proofgen.py output proof-supplementary
python tools/structure-label-proofgen.py "$ZIP" "$DAY" proof-numbered
for p in proof-main proof-relative proof-adjacency proof-annex proof-range proof-comparison proof-local proof-supplementary proof-numbered; do
  python tools/check-lean.py "$p" --jobs 4 || exit 1
done
python tools/check-lean.py proofs --jobs 4
```

番号・順序・存在集合の検査を日本語の意味解釈の証明とは区別する。
`proofs/CivilCapacity.lean`、`proofs/HistoricalRegressions.lean` は原文に基づく手動モデルであり、個別の事実認定や一般適用を証明するものではない。

## 数値・引用・定義の初期検査と公開データ

```sh
python tools/semantic-scan.py "$ZIP"
python tools/citation-scan.py "$ZIP"
python tools/semantic-pack.py
python tools/normpack.py output
python tools/typed-pack.py output law-audit.json output
python tools/cycles.py . output
```

`semantic-pack.py` は通常は証明結果を未実行として書く。2026-12-08の入力が一致し、同梱の
`proofs/Proofs.lean` の実行と引用番号3件の原文レビューを実施した場合に限り
`--verified-snapshot` を付ける。
データの分割ファイル数が変わった場合は dashboard.js の読み込み数を調整する。
初期集計の法令ID・条番号、確認済み原文の版・個別判定の情報は既存の公開 JSON を参照する。
全ての JSONL や生成 Lean は大きいため Git に置かず、上記の手順で再生成する。

## 改正の実例、回帰試験

- `historical-regressions.json` の版IDを API v2 から取得し、次の名前で作業フォルダーに保存する。
  - election-pre2018.json = before
  - election-broken.json = introduced
  - election-pre2021.json = preCorrection
  - election-fixed.json = corrected
  - jas-pre2022.json = before
  - jas-fixed.json = corrected
- `python tools/test-historical-regressions.py /path/to/fixtures` を実行。
- `python tools/revision-diff.py before.json after.json output/diff.json output/joubun-verified-refs.jsonl.gz`。
  参照元は後日時点の抽出仮説であって当時の参照集合ではない。
- `python tools/bill-lint.py bill-example.json` と `python tools/bill-lint.py radio-bill-example.json`。
  期待される異常を検出した場合は終了コード1になる。
- 新旧対照・沿革は `sailors-trace.json`、`teacher-trace.json`、`local-grant-trace.json`、`radio-trace.json`、
  `displayed-label-review.json` と各資料内の公式原文URLを参照。

## 公開の確認

GitHub Pages は index.html の単一ダッシュボード。
原文確認済み、機械候補、未解決は別の表示分類にする。改版時は ROADMAP.md と集計を更新し、
現在の法文・過去の修正済み記録・XML統合上の異常を混同しない。

## 委任関係の種別照合

条文くん同版の `data/delegations.jsonl.gz` を取得し、SHA-256 を `delegation-summary.json` と照合。
```sh
python tools/delegation-check.py "$ZIP" /absolute/path/delegations.jsonl.gz "$DAY" output
python tools/delegation-proofgen.py "$ZIP" output proof-delegation
python tools/check-lean.py proof-delegation
```
の順に各コマンドを実行する。出力は委任仮説の存在・種別に限る。

## 改め文の自動適用

```sh
python tools/amendment-text.py election-pre2021.json election-fixed.json election-correction-commands.json output/election-amendment-text.json
```
参議院法制局の令和3年法律第51号のPDFから取得した本則2命令を使用。附則1パスは未適用。

## 複合改正と文脈参照

```sh
python tools/amendment-compound.py jas-post2022.json jas-fixed.json jas-amendment-commands.json output/jas-amendment-compound.json
python tools/context-refs.py "$ZIP" "$DAY" output
python tools/relative-proofgen.py output proof-context context-refs.jsonl.gz
python tools/check-lean.py proof-context
```
JAS法の直前版は `325AC0000000175_20220525_504AC0000000049`（2022-05-25施行版）を取得する。第69条のみの適用比較。

## 法令名・略称の照合

```sh
python tools/alias-reference-check.py "$ZIP" "$REFS" "$DAY" law-audit.json output
python tools/alias-proofgen.py "$ZIP" output/alias-refs-verified.jsonl.gz proof-alias
python tools/check-lean.py proof-alias
```

## 有理数の数量条件

```sh
python tools/numeric-intervals.py "$ZIP" "$DAY" output
python tools/numeric-proofgen.py output/numeric-interval-forms.json proof-numeric
python tools/check-lean.py proof-numeric
```

## 列挙条件

```sh
python tools/condition-lists.py "$ZIP" "$DAY" output
python tools/condition-list-proofgen.py output proof-conditions
python tools/check-lean.py proof-conditions
```

## 明示罰則参照と効果モデル

```sh
python tools/penalty-links.py output
python tools/penalty-list-links.py "$ZIP" "$DAY" output
python tools/penalty-proofpack.py output
python tools/relative-proofgen.py output proof-penalty penalty-targets.jsonl.gz
python tools/check-lean.py proof-penalty
lean proofs/CivilEffects.lean
```

## 明示外部参照の原文レビュー

```sh
python tools/absent-explicit-review.py output "$ZIP" law-audit.json
```
`absent-reference-review.json` の源条・対象版IDをe-Gov APIから取得する。現在の源条と旧版だけが取得できた源条を区別する。

## 統合改め文・実体移動・削除参照・複合指示語

```sh
# 参議院法制局原文 https://houseikyoku.sangiin.go.jp/bill/pdf/R03-051.pdf
pdftotext -layout election-correction.pdf election-correction.txt
python tools/amendment-unified.py --single-document election-pre2021.json election-fixed.json election-correction.txt '令和三年六月二日法律第五一号' '公職選挙法' output/election-full-amendment.json
python tools/context-compound-refs.py "$ZIP" "$DAY" output
python tools/context-compound-proof.py output proof-compound-context
python tools/check-lean.py proof-compound-context
python tools/deleted-provisions.py "$ZIP" "$DAY" output
python tools/deleted-reference-review.py "$ZIP" output law-audit.json
lean proofs/DeletedReference.lean
lean proofs/RuleUncertainty.lean
(cd tools && python test-deleted-provisions.py && python test-deleted-reference-review.py && python test-context-compound.py && python test-amendment-renumber.py && python test-amendment-impact.py && python test-rule-model.py)
```
統合改め文の回帰試験は、上記の公職選挙法・JAS法の取得版と公式改め文をテスト実行時の作業ディレクトリに配置して `test-amendment-unified.py` を実行する。版情報は `election-full-amendment.json` と `jas-amendment-compound.json` を参照。投資税制の沿革は `python tools/trace-investment.py` で取得。最終版への取得不能は明記する。

## 複数相対参照
```sh
python tools/relative-group-refs.py "$ZIP" "$DAY" output
python tools/relative-proofgen.py output proof-relative-group relative-group-refs.jsonl.gz
python tools/relative-group-proof.py output proof-relative-span
python tools/check-lean.py proof-relative-group
python tools/check-lean.py proof-relative-span
(cd tools && python test-relative-group.py)
```

## 準用・適用の循環検査
```sh
python tools/application-cycles.py "$ZIP" "$DAY" output
python tools/application-cycle-proof.py output proof-application
python tools/check-lean.py proof-application
(cd tools && python test-application-cycles.py)
```
自己参照候補の独立読解は `application-cycles.json` の日本法令索引・改正番号を参照。機械上の循環と意味上の循環を区別する。

## 規則型と適用範囲の比較
```sh
python tools/norm-v2.py "$ZIP" "$DAY" output
python tools/norm-modal-pairs.py output
lean proofs/ModalScope.lean
(cd tools && python test-norm-modal-pairs.py)
```
18組の原文レビューの判定根拠・版は公開 `norm-modal-pairs.json` に保存した。手動判断と抽出結果は別工程。

## 明示個数・表合計・換算表記
```sh
python tools/enumerated-counts.py "$ZIP" "$DAY" output
python tools/table-totals.py "$ZIP" "$DAY" output
python tools/quantity-equivalence.py "$ZIP" "$DAY" output
python tools/numerical-claims-proof.py output NumericalClaims.lean
lean NumericalClaims.lean
(cd tools && python test-enumerated-counts.py && python test-table-totals.py && python test-quantity-equivalence.py)
```

### 一項建て条文への第一項引用
`python tools/single-paragraph-refs.py laws.zip 20261208 single-paragraph-refs.json`。回帰試験は e-Gov API v2 law_data の `342AC0000000149_20240524_506AC0000000037` と `342AC0000000149_20240626_506AC0000000067` を同名JSONとして一時ディレクトリへ保存し `python tools/test-single-paragraph-refs.py <directory>`。35出現は候補であり、法的解釈済みの誤り件数ではない。

一項建て候補の原文読解結果は `single-paragraph-review.json`。実体不一致2件の再試験は e-Gov API v2 `law_data` から `351M50000008031_20071001_419M60000008126`、`420M60000440001_20250401_507M60000440001`、`420M60000440001_20250613_507M60000440002` を取得して同名JSONとして保存し、`python tools/test-single-paragraph-discrepancies.py <directory>`。書面の下位項目が旧4条に存在し新4条に存在しないこと、新2条に存在することを独立した条項一覧で確認する。

施行順序・調整規定：`python tools/test-amendment-schedule.py`、`lean proofs/AmendmentOrder.lean`。実例の対象部分の手動転記と両方の仮想施行順序の結果は `amendment-schedule.json`。全法文適用ではない。


## 統合台帳と段階実行（2026-12-09）

固定入力を保存し、生成先は入力・サイト公開ディレクトリとは別の空ディレクトリにする。段階別入口は次の2本。途中で停止した場合は基礎・統合段階の `--resume` で成功済み同一コマンドを再利用し、失敗した工程から再実行する。入力を変更した場合は新しい出力先を使う。

```sh
# law-audit をカレントにする
python tools/reproduce-baseline.py "$ZIP" "$REFS" "$PWD" /absolute/path/generated-baseline
python tools/reproduce-integrated.py "$ZIP" /absolute/path/generated-baseline "$PWD" /absolute/path/fixtures /absolute/path/generated-integrated --lean /absolute/path/lean
```

- `records`（上例では公開ディレクトリを指すが、読解記録再構成後の別作業ディレクトリが必要）には pension-typed-ir.json、reading-pilot-manifest.json、reading-pilot-result.json、reading-batch-NNNN.json と reading-batch-review-NNNN.json、reading-context-review-NNNN.json が必要。局所読解と文脈確認は手動記録として入力する。公開バッチは原文を含まないため、固定XMLから `restore-reading-batches.py` で再生成する。未実施部分を生成処理で読解済みにしない。
- `fixtures` には historical-regressions.json に示す公職選挙法の before/introduced/preCorrection/corrected 版を上記の4ファイル名へ取得し、公式訂正原文 election-correction.txt と公開の election-correction-commands.json、finance-stage-expanded-manifest.json を配置。後者は改正命令の手動構造化記録で、同名の実行結果と区別する。
- `--stages citations proofs types mechanical amendment reading` から必要な工程だけ選択可能。選択外の依存は baseline ディレクトリ内に既に生成されているものを使用する。（全段階を初めから実行する場合は指定不要。）
- `--plan-only` はコマンドを表示するだけで検査を実行しない。実行結果は baseline-execution.json / execution.json、エラー及び各Lean実行結果は対応するログ。終了コードが0でも、集計・個別証拠との一致は別途比較する。
- `verify-reading-records.py` は読解記録の版、位置、文ハッシュ、範囲、二次読解との連結を検査する。判断の正しさを自動的に証明するものではない。
- C6は全4段階の実行検証を完了（下記）。読解記録は実行時点のスナップショットで再現し、B4の更新後に再計算できる。

### 全機械検査の一括入口

条文くん同一スナップショットの委任データ `delegations.jsonl.gz`（SHA-256 `751263756ea72ab80e349d097dcb75746f2e009e256d362ce92f547802366bc2`、[加工データセット](https://huggingface.co/datasets/souzou-office/joubun-kun-law-data) CC BY 4.0）も入力する。

```sh
RECORDS=/absolute/path/reading-records
mkdir -p "$RECORDS"
cp pension-typed-ir.json reading-pilot-*.json reading-batch-review-*.json reading-context-review-*.json reading-batch-*-chunk-*.json reading-batch-*-context-review.json "$RECORDS"/
python tools/restore-reading-batches.py "$ZIP" "$PWD" "$RECORDS"
python tools/reproduce-all.py "$ZIP" "$REFS" /absolute/path/delegations.jsonl.gz "$RECORDS" /absolute/path/fixtures /absolute/path/generated-all --lean /absolute/path/lean
```

基礎生成、統合台帳・改正例・実読記録の検証、残りの機械検査、参照形式別証明・変異試験の4段階を実行する。各段階の実行記録は別フォルダに保持。中断時は同じ引数で `--resume` を付ける。変更した入力を混在させない。公開用バッチのメタデータから元XMLの照合により20バッチ711源群の原文を再構成し、既存作業用JSONとの完全一致を確認した。C6の実行検証は全4段階105工程成功し完了。[実行報告](reproduce-all-final-report.json)に比較結果と訂正した差分を収録。12万字を超える条では文単位の連続区間を用いる。画像数式はXML単体から復元できず、範囲保留を記録する。

### 結果比較

`tools/compare-reproduction.py` に既存作業用結果ディレクトリ・再生成先・比較出力JSONを順に指定し、段階別に実行する。元ファイルが公開用に縮約・手動注釈された場合は全ファイル一致とせず、比較可能な機械項目と差分理由を示す。追加検査の比較例は [reproduce-extra-final-comparison.json](reproduce-extra-final-comparison.json)。B4記録の更新後は読解段階だけ再実行し、その時点の集計との比較を行う。
