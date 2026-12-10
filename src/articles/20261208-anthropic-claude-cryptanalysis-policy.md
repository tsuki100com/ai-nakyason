---
title: Anthropic、暗号を破る手法の開発にClaude使用を禁止　規約改定
slug: anthropic-claude-cryptanalysis-policy
published: 2026-12-10T12:56:00+09:00
announced: 2026年12月8日（米国時間）
company: Anthropic
tags: Claude, Claude Code, 利用規約
category: 安全・規約
source_url: https://claude.com/changelog/cyber-safeguards-cryptanalysis
source_title: Updates to our Usage Policy and cyber safeguards for cryptanalysis（Claudeの更新履歴・2026年12月8日）
checked: 2026年12月10日 12:56
description: Anthropicは2026年12月8日（米国時間）、Claudeの利用規約を改定しました。広く使われている暗号を破る新しい方法の開発にClaudeを使うことを禁じ、依頼を止める安全対策も始めています。対象と影響をまとめます。
x_text: Claudeの利用規約が改定され、暗号を破る新しい方法の開発に使うことが禁止に。ふつうの暗号化の作業は対象外です
---
Anthropicは2026年12月8日（米国時間）、Claudeの利用規約（Usage Policy）を改定しました。広く使われている暗号を破る新しい方法の開発に、Claudeを使うことを禁じる内容です。この種の依頼を止める安全対策も、Claude Opus 5.5など3つのモデルで動き始めました。

## 要点

- 暗号を破る新しい方法や改良した方法の開発にClaudeを使うことを禁止
- 安全対策はClaude Opus 5.5・Fable 5.2・Mythos 5.2で稼働
- Opusで影響を受ける会話は全体の0.006%未満の見込み
- アプリに暗号化を入れる作業や暗号のコードのバグ探しは対象外

## 日本の利用者に何が変わるか

- **日本で使えるか**：規約と安全対策はすべての利用者が対象。国や地域の限定は発表にない
- **日本語対応**：発表に記載なし
- **料金**：発表に記載なし
- **対象のプラン**：プランの記載はない。安全対策はすべての利用者が対象。発表のページではClaude・Claude Platform・Claude Codeが対象の製品とされている
- **いつから**：規約は2026年12月8日（米国時間）から適用。止めた依頼を「暗号解読」の区分で示す表示は近く始まる予定で、時期は記載なし

## ふつうの使い方への影響

Anthropicは改定の理由として、高度なAIモデルの数学の力が急速に伸びていることを挙げています。根拠として、12月5日にOpenAIと出した[共同声明](https://www.anthropic.com/news/joint-statement-cryptography)へのリンクを置いています。

発表によると、アプリに暗号化を組み込む作業は制限の対象外です。古い暗号の設定や弱い乱数を直す作業もこれまでどおり使えるとしています。

一方で整数論や計算量理論など暗号と重なる数学の研究は、止められる場合があると書かれています。誤って止められたときはClaude Codeの「/feedback」から報告できます。Anthropicは誤検知を減らす調整を続ける方針です。新しい規約の全文は[Anthropicの利用規約のページ](https://www.anthropic.com/legal/aup)で読めます。
