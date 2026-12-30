# ワープロゴシック

1980年代から90年代初めのワープロ専用機で、文字を大きく印刷したときの表情を再現した日本語ゴシック体です。24ドットの階段状の輪郭を斜めの直線でつなぎました。「あ」のふところや「永」の払いに、角ばった折れが残ります。

**[TTF版をダウンロード](https://github.com/kaniboat/wapuro-gothic/releases/download/untagged-e2a39e61972dc5db8978/WapuroGothic-1.200-TTF.zip)**　｜　**[OTF版をダウンロード](https://github.com/kaniboat/wapuro-gothic/releases/download/untagged-e2a39e61972dc5db8978/WapuroGothic-1.200-OTF.zip)**　｜　[組版見本を見る（A4・3ページ）](output/pdf/WapuroGothic-1.200.pdf)　｜　[利用条件](#利用条件)

<!-- リリースを公開するときは、上の2つのリンクを公開後の v1.200 の各ZIPのURLに差し替えてください。 -->

どちらのZIPにも **v1.200 の通常版・縦倍角・横倍角** が入っています。TTF版は TrueType、OTF版は CFF 形式です。収録文字・字形・文字送りは共通です。アプリが対応する形式を選び、**同じ書体は片方の形式だけ** インストールしてください。

フォントは [SIL Open Font License 1.1（OFL）](LICENSE) で配布しています。商用・非商用を問わず利用できます。

![ワープロゴシックで組んだ「春の星空観察会」。横倍角の見出し、縦倍角の日時と会場、右側に縦書きの案内](proofs/specimen.png)

## 3つの書体

| アプリでの表示名 | 英語名 | 使いどころ |
|---|---|---|
| ワープロゴシック | Wapuro Gothic | 本文、表、縦書きの案内文 |
| ワープロゴシック 縦倍角 | Wapuro Gothic TateBaikaku | 高さを2倍にして、日付や短い項目名を強調 |
| ワープロゴシック 横倍角 | Wapuro Gothic YokoBaikaku | 幅を2倍にして、見出しや掲示の題字に |

3書体とも横書きと縦書きに対応しています。倍角の方向は、組む向きにかかわらず同じです。縦倍角を横組みに使うときは行の高さを、横倍角を縦組みに使うときは列の幅を、文字サイズの2倍以上にすると重なりを防げます。

## インストール

1. ページ上部のリンクからTTF版またはOTF版のZIPをダウンロードし、展開します。[GitHub Releases](https://github.com/kaniboat/wapuro-gothic/releases) の「Assets」からも各形式のZIPを選べます。
2. **Windows** では使いたいフォントファイル（.ttf または .otf）を右クリックして「インストール」を選びます。**macOS** ではダブルクリックし、Font Book でインストールします。
3. アプリを開き直し、フォント一覧で「ワープロゴシック」または「Wapuro Gothic」を検索します。

通常版だけでも使えます。形式を切り替える場合は、先にインストールした同名の書体を削除してください。縦組みには OpenType の縦書きに対応したアプリをお使いください。両形式とも Windows で読み込みと描画を確認済みです。macOS 実機での動作は未確認です。

## 組版見本

画像を選ぶと拡大できます。印刷には [A4判の見本帳](output/pdf/WapuroGothic-1.200.pdf) をご利用ください。

| 通常・縦倍角・横倍角 | 横組みの時刻表 | 縦組みの随筆 |
|:---:|:---:|:---:|
| [![同じ文字サイズで「春の臨時列車」を3書体で比較](proofs/styles.png)](proofs/styles.png) | [![花見線の列車時刻表](proofs/timetable.png)](proofs/timetable.png) | [![縦組みの「花見坂の切符」](proofs/story.png)](proofs/story.png) |

[縦書きの括弧・長音・句読点](proofs/vertical.png)　｜　[斜め補間の拡大見本](proofs/detail.png)　｜　[ワープロ明朝との比較](proofs/compare.png)

## 収録文字

JIS X 0213:2004 の全11,233区点を収録しています。第1〜第4水準の漢字10,050字に加え、ひらがな、カタカナ、半角カナ、全角・半角英数字、ギリシャ文字、キリル文字、記号などを使えます。

全角は24×24、半角は12×24ドットが基本です。各書体は45,369グリフで、縦書き用の置換370組と結合文字列25組を含みます。画数の多い漢字では、線が接したり一部の細かな形が省略されたりします。

[収録文字一覧](reports/glyphs.tsv)　｜　[JIS面区点との照合](reports/jis.tsv)　｜　[検査結果とフォントのSHA-256](reports/checks.json)

## 利用条件

通常版・縦倍角・横倍角のフォントと、生成したビットマップ・輪郭データに [OFL 1.1](LICENSE) が適用されます。

| 用途 | 条件 |
|---|---|
| 印刷物・ロゴ・画像・動画の制作 | 商用利用できます。作品へのクレジット表記は不要です。作品自体にOFLを適用する必要もありません。 |
| アプリやゲームへのフォントファイルの同梱 | 有料・無料を問わず可能です。フォントの著作権表示とOFL原文を一緒に配布してください。 |
| フォントの改変・再配布 | 改変の有無にかかわらず、フォントはOFL 1.1の下で配布し、著作権表示とライセンス原文を保持してください。 |
| フォント単体での販売 | 改変版を含めて禁止されています。 |

配布用ZIPには [著作権表示](NOTICE.txt) と [ライセンス原文](LICENSE) をそれぞれ `NOTICE.txt` と `OFL.txt` の名前で同梱しています。上の表は要約です。詳しくは原文と [OFL公式FAQ](https://openfontlicense.org/ofl-faq/) をご覧ください。

## 制作と生成コード

[Noto Sans CJK JP Regular 2.004](https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004) を FreeType で白黒のビットマップに変換し、[ワープロ明朝](https://github.com/irori/wapuro-mincho) の補間プログラムで直線だけのアウトラインを作りました。欧文や発音記号などの一部は、パブリックドメインの Jiskan24 で補っています。

MITライセンスの対象は生成コードです。

- 本プロジェクトの `build.py`、`package_fonts.py`、`src/` のスクリプトには [LICENSE-CODE](LICENSE-CODE) が適用されます。
- ワープロ明朝から取り込んだ `vendor/smoother.py` と `vendor/path.py` には [irori 氏のMITライセンス](vendor/LICENSE) が適用されます。

[字形の設計と検査結果](docs/design.md)　｜　[ソースからのビルド手順](docs/build.md)
