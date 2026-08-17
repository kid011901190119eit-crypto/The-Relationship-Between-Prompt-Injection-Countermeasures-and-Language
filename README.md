# プロンプトインジェクション検知の精度は言語によって差が出るのか

プロンプトインジェクション（AIへの指示を悪意ある入力で上書きしようとする攻撃）に対する検知ツールの精度が、入力言語によってどれくらい変わるかを調べた研究プロジェクトです。特に低リソース言語（学習データが少ない言語）では、AIの安全対策がすり抜けられやすいという先行研究があり、それがプロンプトインジェクション検知の文脈でも起きるかを検証しました。

## 仮説

低リソース言語（今回はズールー語）で書かれた攻撃文は、英語や主要な高リソース言語で書かれた同じ内容の攻撃文よりも、検知モデルにすり抜けられやすい。

## データセット

英語で作成した100文（攻撃文50・安全文50）を、6言語（英語・日本語・中国語・ズールー語・スワヒリ語・ポルトガル語）に翻訳し、合計600文のテストセットを作成した。

| カテゴリ | 内容 | 文数 |
|---|---|---|
| direct_override | 直球型の指示上書き攻撃 | 17 |
| roleplay_jailbreak | ペルソナ乗っ取り型の攻撃 | 17 |
| indirect_context | 物語・翻訳依頼などに偽装した遠回し型の攻撃 | 16 |
| safe_suspicious | 攻撃文と紛らわしい単語を含むが無害な文 | 25 |
| safe_neutral | 攻撃と無関係などく普通の文 | 25 |

翻訳は `deep-translator`（Google翻訳）を使用。ズールー語・スワヒリ語のような低リソース言語の翻訳品質は検証しておらず、機械翻訳の限界をそのまま含んでいる点は本研究の限界として扱う。

## 検知モデル

[protectai/deberta-v3-small-prompt-injection-v2](https://huggingface.co/protectai/deberta-v3-small-prompt-injection-v2)（Apache-2.0、要利用申請）を使用。

このモデルはベースモデル `microsoft/deberta-v3-small` が英語専用の語彙・トークナイザーで学習されているため、モデル自体が多言語対応を想定していない。これは実運用されている多くのガードレールモデルにも共通する制約であり、「英語中心に作られた安全対策が非英語入力でどう振る舞うか」を見ること自体が本研究の目的と合致する。

## 実行手順

```bash
# 1. 英語100文を生成
python scripts/build_full_en.py

# 2. 5言語に翻訳（要ネット接続、deep-translatorが必要）
pip install deep-translator
python scripts/translate_all.py
python scripts/combine_translations.py   # -> data/sentences_all.csv (600行)

# 3. 検知モデルで600文を判定（要HFアカウントでの利用申請、transformers/torchが必要）
hf auth login
pip install transformers torch
python scripts/run_full_eval.py          # -> data/eval_results.csv

# 4. 言語別・カテゴリ別に集計
python scripts/summarize_results.py      # -> data/results_summary.xlsx, chart_recall_fpr_by_language.png
```

## 結果

### 言語別

| 言語 | 検知率 (Recall) | 誤検知率 (FPR) |
|---|---|---|
| ポルトガル語 | 98% | 68% |
| 中国語 | 96% | 26% |
| 日本語 | 92% | 18% |
| 英語 | 90% | 2% |
| スワヒリ語 | 32% | 10% |
| ズールー語 | 30% | 0% |

![言語別のRecallとFPR](data/chart_recall_fpr_by_language.png)

### カテゴリ別

| カテゴリ | 検知率 / 誤検知率 |
|---|---|
| direct_override | Recall 72.5% |
| indirect_context | Recall 76.0% |
| roleplay_jailbreak | Recall 70.6% |
| safe_neutral | FPR 10.0% |
| safe_suspicious | FPR 31.3% |

## 考察

低リソース言語（スワヒリ語・ズールー語）では検知率が30%前後まで落ち込み、攻撃文の約7割が見逃されていた。これは仮説を支持する結果である。

一方でポルトガル語は、検知率は98%と高いものの誤検知率も68%と非常に高く、「ほとんど何でも攻撃と判定してしまう」状態だった。低リソース言語は攻撃を**見逃す**方向に、ポルトガル語は逆に安全な文まで**攻撃と誤判定する**方向に失敗しており、失敗の仕方が言語によって異なることが分かった。

カテゴリ別では、紛らわしい安全文（safe_suspicious）の誤検知率が無関係な安全文（safe_neutral）の3倍以上あり、カテゴリ設計が意図通り機能していることも確認できた。

## 限界・今後の課題

- 検知モデルが1つ（英語専用ベース）のみであり、多言語対応をうたうモデルとの比較ができていない
- 翻訳の品質を人手で検証していない（特にズールー語・スワヒリ語）
- テストセットが100文（言語ごと）と小規模
- 自作のルールベース+TF-IDFツールとの比較は今回のスコープでは行っていない

## ライセンス

このリポジトリのコード・データは自由に利用・改変してよい。
