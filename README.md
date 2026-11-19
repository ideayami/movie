# YouTube Shorts AI 自動投稿（無料枠スターター・修正版）

GitHub Actions で 台本生成（Gemini）→ 動画素材生成（Hugging Face ZeroGPU の公開Space）→ 音声（edge-tts）→ 合成（FFmpeg）→ YouTube Shorts 投稿 を毎日自動実行します。

> 変更点は `CHANGES.md` を参照してください。実キー・実アカウントでの通しテストは未実施です。必ず非公開（private）で動作確認してください。

## 無料運用の前提

- 有料APIへの自動切り替え、クレジット購入、プラン変更は実装していません。無料枠を使い切ったら、その実行は停止します。
- **Google Cloud の課金アカウントをリンクしない**でください（Gemini・YouTubeとも）。Hugging Face の有料プラン・クレジットも購入しないでください。
- Gemini：`config/settings.yaml` の `gemini_models` を先頭から順に試します。キーで使えないモデル（400/403/404）は次へ、無料枠超過（429）は停止します。
- Hugging Face：無料アカウントのZeroGPU枠は日次約5分（公式ドキュメント）。24時間リセットは「最初のGPU使用から24時間後」です。1回の生成は約90〜150秒とされており、混雑次第で失敗します。
- Hailuo / Kling のWeb画面の自動操作は、利用規約上の理由で組み込んでいません。
- GitHub Actions の無料枠はリポジトリの公開/非公開・アカウント条件で異なります。課金上限と利用状況を確認してください。

## 仕様

| 項目 | 内容 |
|---|---|
| 実行 | 1日1回（`0 0 * * *` UTC = JST 09:00。GitHubの混雑で遅れることがあります） |
| 動画生成 | 1実行につき1リクエスト（約6秒のCogVideoX素材をループ） |
| 動画の長さ | **生成した音声の長さ＋0.6秒**（上限58秒。超えるとエラー停止） |
| 字幕 | 音声の長さに合わせて文字数比で割り当て（ASS形式、画面下部、1080×1920基準） |
| 出力 | 9:16 / 1080×1920 / MP4 |
| 投稿状態 | 初期値 `private` |
| AI開示 | `containsSyntheticMedia: true` を自動設定 |
| 履歴 | `data/history.json`（同じUTC日の2回目は停止。`force` で上書き可） |

## セットアップ

### 1. リポジトリ作成
ZIPを展開し、中身をGitHubの新規リポジトリへ登録します。`.gitignore` で `.venv/`・`client_secret*.json`・`output/` などは除外済みです。**秘密情報を含むファイルをコミットしないでください。**

### 2. Gemini APIキー
1. https://aistudio.google.com/apikey でキーを作成（課金アカウントはリンクしない）
2. GitHub Secrets に `GEMINI_API_KEY` を登録
3. **使えるモデルを確認**：
   ```powershell
   $env:GEMINI_API_KEY="取得したキー"
   python scripts/check_gemini.py
   ```
   公式ページには「2.5系は過去に使ったユーザーに限定。新規プロジェクトは3.5 Flash-Lite または 3.8 Flash を使用」とあります。`NG` になったモデルは `settings.yaml` の `gemini_models` から外し、`OK` になった新しいモデルIDを先頭に入れてください。無料枠で使えるかは AI Studio の Rate limits 画面で確認します。

### 3. Hugging Face
1. https://huggingface.co/join でアカウント作成
2. https://huggingface.co/settings/tokens で **Read** トークンを作成 → GitHub Secrets に `HF_TOKEN`
3. Spaceが生きているか・引数名が合っているか確認：
   ```powershell
   $env:HF_TOKEN="hf_..."
   python scripts/check_space.py
   ```
   `/generate` に `prompt, num_inference_steps, num_frames, guidance_scale, negative_prompt, seed` があることを確認してください（第三者のSpaceなので、停止・変更があり得ます）。利用規約とモデルライセンス（収益化を行う場合は特に）も確認してください。

### 4. YouTube Data API と OAuth
1. https://console.cloud.google.com/ でプロジェクトを作成し、**YouTube Data API v3** を有効化
2. OAuth同意画面を設定
3. OAuthクライアントID（種類：**デスクトップアプリ**）を作成し、JSONをダウンロード → `client_secret.json` にリネーム（コミット禁止）
4. **【重要】OAuth同意画面の公開ステータスを「テスト」から「本番環境」にする。**
   「テスト」のままだとリフレッシュトークンが**7日で失効**し、毎日の投稿が1週間後に止まります。個人利用の本番環境でも「未確認のアプリ」警告は出ますが、自分のアカウントで許可すれば使えます。
5. 一度だけ認証してリフレッシュトークンを取得（**手順4の後に実行**）：
   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   $env:GOOGLE_CLIENT_SECRET_FILE="client_secret.json"
   python scripts/get_youtube_token.py
   ```
6. 表示されたトークンを Secrets の `YOUTUBE_REFRESH_TOKEN` に登録

### 5. GitHub Secrets

| Secret | 内容 |
|---|---|
| `GEMINI_API_KEY` | Google AI Studio のAPIキー |
| `HF_TOKEN` | Hugging Face の Read トークン |
| `YOUTUBE_CLIENT_ID` | OAuthクライアントID |
| `YOUTUBE_CLIENT_SECRET` | OAuthクライアントシークレット |
| `YOUTUBE_REFRESH_TOKEN` | リフレッシュトークン |

### 6. 動作テスト（必ず private のまま）
Actions タブでワークフローを有効化 → `Daily YouTube Shorts` を **Run workflow**。
- 完成動画と字幕は、実行結果の Artifacts（`short-output`、3日で自動削除）から確認できます。
- 同じUTC日に再テストしたいときは、Run workflow の **force** にチェックを入れます。
- YouTube Studio で、動画が非公開で上がっていること、音声・字幕・内容を確認してください。

### 7. 公開に切り替える
`youtube_privacy_status` を `unlisted` → `public` の順に変更し、**YouTube Studio で実際の公開状態を確認**してください。未審査のAPIプロジェクトからの投稿が非公開に制限されるという情報があり、現行の公式ドキュメントでは確認できていません。制限される場合は、YouTube側の審査申請が必要です。

## 設定（`config/settings.yaml`）

- `topic`：ジャンル　　- `target_seconds`：Geminiに伝える尺の目安（実際の長さは音声で決まる）
- `gemini_models`：試すモデルの順番　　- `youtube_privacy_status`：`private` / `unlisted` / `public`
- `youtube_contains_synthetic_media`：AI生成の開示（AI動画では `true` のまま）
- `caption_max_chars`：字幕1行の目安文字数

## エラー時の挙動

- Gemini 429 → 停止（他モデルへは進まない）
- Hugging Face の quota / GPU 系エラー → 「無料枠不足」として停止
- ナレーションが長すぎる（約57秒超）→ 停止。`target_seconds` を下げる
- YouTube投稿に失敗 → エラー終了（履歴は更新されない）

## 注意

1. 6秒素材のループなので、同じ映像が繰り返されます。
2. AI生成コンテンツの開示、著作権、YouTubeのスパム/再利用コンテンツ方針を守ってください。
3. 外部サービス（Gemini・HF Space・YouTube）の無料枠や仕様は変わる可能性があります。
