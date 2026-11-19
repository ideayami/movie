# 修正内容（レビュー指摘への対応）

| # | 問題 | 対応 |
|---|---|---|
| 1 | OAuth同意画面が「テスト」だとリフレッシュトークンが7日で失効 | README手順4に「本番環境にする」を追加（コードでは対処できないため手順で対応） |
| 2 | `gemini-2.5-flash-lite` 固定＋他モデル禁止。公式に「新規プロジェクトは3.5 Flash-Lite / 3.8 Flash」とある | `gemini_models` のリストを順に試す方式に変更（400/403/404は次へ、429は停止）。`scripts/check_gemini.py` を追加 |
| 3 | 動画が常に24秒固定。ナレーションが長いと音声が途中で切れ、短いと無音。字幕も音声とずれる | `ffprobe` で音声の実長を測り、動画長・字幕タイミングに使用。57秒超はエラー停止 |
| 4 | 字幕が画面中央に巨大表示（SRTの基準解像度が縦288のため） | 字幕をASS形式（PlayRes=1080×1920）で生成。画面下部・72px。助詞の後で折り返し、元の文章は改変しない |
| 5 | AI生成の開示フラグ未設定 | `status.containsSyntheticMedia` を設定（`youtube_contains_synthetic_media`） |
| 6 | `.gitignore` に `.venv/`・`client_secret*.json` がない | 追加。`output/`・`*.ass` も除外 |

## その他
- 同じUTC日の再テストを可能に：workflow_dispatch の `force` 入力（`FORCE_RUN`）
- 仕上がり確認用に `output/short.mp4` を Artifacts に3日間保存（失敗時も）
- 未使用だった `max_video_generation_calls` を削除（1実行1リクエストはコードの構造で保証）
- Hugging Face の quota 系エラーを「無料枠不足」として明示（READMEの記載とコードの食い違いを解消）
- edge-tts を3回リトライ。結果の動画パス取得を、返り値の形が変わっても動くように
- 概要欄に `#Shorts` を付与。`gemini.py` の誤った正規表現を削除。`scripts/check_space.py` を追加

## 未検証
- 実際のGemini/HF/YouTubeを使った通しテスト（キー・アカウントが必要）
- HF Space `kaidjuric/cogvideox-5b-text-to-video` の存在・引数名（`check_space.py` で確認）
- `gemini-3.5-flash-lite` のモデルIDと無料枠の可否（`check_gemini.py` と AI Studio で確認）
- 未審査APIプロジェクトの投稿が非公開に制限されるか

## 実測済み（FFmpeg・字幕・Gemini分岐ロジック）
- 音声15秒/24秒/33秒で、動画長＝音声長＋0.6秒、音声は途切れず、字幕が音声に同期
- 70秒の音声は停止し、メッセージが出る
- 字幕が1080×1920の下部に1行で表示される
- Geminiのフォールバック（404で次へ、429で停止、全滅時にわかりやすいエラー）を疑似クライアントで確認

## 追加更新（最新化・Python 3.13対応）
- Python 3.13 に変更（3.13.18 + 最新依存で全テスト通過を確認。3.11でも通過）
- `runs-on` を `ubuntu-24.04` に固定（`ubuntu-latest` が Ubuntu 26.04 へ移行中で、ffmpeg/フォントの導入可否が未確認のため）
- Actions を checkout@v7 / setup-python@v7 / upload-artifact@v7 に更新（タグの存在のみ確認。GitHub上での実走行は未確認）
- requirements の下限を検証済みバージョンに引き上げ（google-genai 3.6.1 など）
