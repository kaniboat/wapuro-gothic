# ワープロゴシックをビルドする

[使い方とダウンロード](../README.md)　｜　[字形の設計と検査結果](design.md)

## 環境を用意する

作成時の環境は Windows x64、CPython 3.14.3、FreeType 2.13.2 です。並列処理で Python 3.14 の機能を使います。依存パッケージは [requirements.txt](../requirements.txt) に固定しています。

リポジトリのルートで実行します。以下は PowerShell の例です。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build.py
```

macOS などでは Python の実行ファイルを `.venv/bin/python` に読み替えてください。FreeType の版やビルド条件が異なる場合はドットの配置が変わることがあります。

初回は [Noto Sans CJK JP 2.004](https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004) の3ウェイトとライセンス、比較用の [ワープロ明朝 v2.1](https://github.com/irori/wapuro-mincho/releases/tag/v2.1) を取得します。入力ファイルは [ハッシュ一覧](../inputs.lock.json) と照合します。すべて揃えば以後はオフラインでもビルドできます。再実行すると同名の生成物と検査結果が更新されます。

## 処理を分けて実行する

`python build.py` で下表の工程を順に実行します。個別にやり直す場合は、仮想環境の Python で `python build.py trace` のように工程名を指定します。前の工程の生成物が必要です。

| 工程 | 処理 | 主な出力 |
|---|---|---|
| `fetch` | 原版の取得と照合、ライセンスと利用案内の複写 | `inputs/`、`release/` |
| `raster` | 日本語字形の選択、1ビット化 | `work/bitmap.json`、`work/bitmap.jsonl.gz` |
| `trace` | 斜め補間、輪郭の整理 | `work/bitmap.paths.gz` |
| `font` | 通常版、縦倍角、横倍角を両形式で生成 | `release/*.otf`、`release/*.ttf` |
| `proof` | 3ウェイトの試作と比較画像 | `prototypes/`、`proofs/` |
| `verify` | 全グリフの読み戻し、JIS照合、輪郭とメトリクスの検査 | `reports/` |
| `windows` | GDI でのメモリ内読み込みと描画（Windows のみ） | `reports/windows.json` |

配布用ZIPに入れるのは `release/` の完成版です。`prototypes/` は各586グリフに絞った試作です。自動検査の一部には Python の assert を使うため、最適化オプション `-O` は指定しないでください。

## 組版見本を作る

組版見本はOTF版3書体から作成します。フォントの生成後、追加パッケージと Poppler の `pdftoppm` を用意します。`pdftoppm` にパスが通った状態で次を実行してください。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-specimen.txt
.\.venv\Scripts\python.exe src/specimen.py
```

HarfBuzz で組版し、FreeType で読み出した各字の輪郭を PDF のパスとして描きます。回覧・印刷用で、文字の検索やコピーには対応しません。出力は [A4判のPDF](../output/pdf/WapuroGothic-1.200.pdf) と、`proofs/` の `styles.png`、`timetable.png`、`story.png` です。通常のフォントビルドには PDF 用のライブラリは不要です。

## パッケージを作る

配布用ZIPの作成には 7-Zip を使用します（v1.200 の高圧縮版は Windows 版 26.02 で作成）。`7z` または `7zz` にパスを通してください。Windows では標準のインストール先 `C:\Program Files\7-Zip\7z.exe` も検索します。

```powershell
.\.venv\Scripts\python.exe package_fonts.py
```

圧縮設定は `-tzip -mx=9 -mm=Deflate -mtc=off -mcu=on` です。作業用コピーの更新日時を固定し、圧縮後に全ファイルを読み戻して元のデータと照合します。通常のZIP形式なので、利用者は7-Zipをインストールせずに展開できます。

検査済みの6ファイルの SHA-256 を確認し、`dist/` に [TTF版](../dist/WapuroGothic-1.200-TTF.zip) と [OTF版](../dist/WapuroGothic-1.200-OTF.zip) を分けて出力します。各ZIPには同じ形式の3書体と利用案内、ライセンスを収録します。[フォントのLICENSE](../LICENSE) は原版のOFL全文を保持していることを確認し、ZIP内では `OFL.txt` として収録します。[ワープロ明朝の補間コードのライセンス](../vendor/LICENSE) は `MIT-irori.txt` です。

ルートの開発用ZIPは原版、試作、ソース、[生成スクリプトのライセンス](../LICENSE-CODE)、中間ファイルを含むローカル用です。Gitには含めません。別の版を作成するときは、フォント内部のバージョン、配布ファイル名、READMEのリンク、検査結果を合わせて更新してください。

## 生成条件と中間データ

[settings.json](../settings.json) をコピーして `python build.py --config my-settings.json` で指定できます。工程を分ける場合も同じ設定を渡してください。

| キー | 内容 |
|---|---|
| `input`、`weight` | 静的 OTF・TTF のパスとウェイト名。パスの `{weight}` を置換 |
| `size` | 全角のドット数。半角に分けられる偶数 |
| `hint` | ヒンティングの有無 |
| `mode`、`threshold` | `mono` は直接白黒化。灰色から二値化する場合は `gray` と閾値を指定 |
| `supplement` | Jiskan24 などによる補完の有無 |
| `workers` | 補間処理の並列数 |

別の原版で実験する場合は `raster`、`trace`、`font` を個別に実行してください。入力取得・比較・検査・配布は Noto Sans CJK JP 24ドット版を想定しています。別の原版には名前、ライセンス、縦組みの置換規則や検査条件の見直しが必要です。

`work/bitmap.jsonl.gz` は1行1グリフの gzip 圧縮 JSON Lines です。`bits` は走査行を上から順に並べ、行ごとに8ビット境界まで詰めた MSB ファーストの Base64 です。`w`、`h` は保存範囲、`x`、`y` はセル左上からのオフセット、`advance` は横送りのドット数です。[prepare.py](../src/prepare.py) の `decode` で展開できます。原版の版・ハッシュ・FreeType 版は `work/bitmap.json` に、補間後の座標は `work/bitmap.paths.gz` に保存します。
