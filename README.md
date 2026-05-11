# NASA-TLX Docker Container

Tkinter版のNASA-TLX + 信頼性アンケートアプリをDockerコンテナとして動かす構成です．
Ubuntuホスト上のX11をコンテナへ渡してGUIを表示します．

## ディレクトリ構成

```text
nasa-tlx_container
|- Dockerfile
|- docker-compose.yml
|- setup_host.sh
|- .env.example
|- README.md
|- scripts
|  |- nasa_tlx_tkinter_app.py
|- results
   |- TaroYamada
      |- with_system
      |  |- step01_nasa_tlx_YYYYMMDD_HHMMSS.csv
      |  |- step02_trust_survey_YYYYMMDD_HHMMSS.csv
      |- without_system
         |- step01_nasa_tlx_YYYYMMDD_HHMMSS.csv
```

`scripts`と`results`は`docker-compose.yml`でvolumeとしてbind mountされます．
そのため，Pythonソースをホスト側で編集するとコンテナ実行時にも反映され，CSV結果もホスト側の`results`に残ります．

## 初回セットアップ

```bash
cd nasa-tlx_container
./setup_host.sh
docker compose build
```

`setup_host.sh`は現在のユーザーID・グループIDを`.env`に保存し，コンテナからX11 GUIを表示できるように`xhost`を設定します．

## 起動

```bash
docker compose run --rm nasa-tlx --proband TaroYamada
```

被験者名をGUIで入力する場合は，次のように起動できます．

```bash
docker compose run --rm nasa-tlx
```

## 保存先

アプリ内の条件選択に応じて，CSVは以下に自動保存されます．

```text
results/<被験者名>/without_system/step01_nasa_tlx_YYYYMMDD_HHMMSS.csv
results/<被験者名>/with_system/step01_nasa_tlx_YYYYMMDD_HHMMSS.csv
results/<被験者名>/with_system/step02_trust_survey_YYYYMMDD_HHMMSS.csv
```

被験者名やファイル名に使えない文字は`_`に置き換えます．

## GUIが表示されない場合

ホストがX11セッションであることを確認してください．

```bash
echo $DISPLAY
```

空でなければ，次を実行してから再度起動してください．

```bash
xhost +local:docker
docker compose run --rm nasa-tlx --proband TaroYamada
```

WaylandセッションでもXWaylandが有効なら動く場合があります．うまく表示できない場合は，ログイン画面で「Ubuntu on Xorg」を選んでから試してください．

## 日本語入力について

信頼性アンケートはラジオボタン式なので，日本語入力は通常不要です．被験者名を日本語で入力したい場合は，ホスト側でMozcなどのIMEを有効にしてください．

IBus + Mozcの例：

```bash
sudo apt update
sudo apt install ibus-mozc fonts-noto-cjk
ibus restart
```

その後，Ubuntuの「設定 → キーボード → 入力ソース」で`Japanese (Mozc)`を追加してください．

## X11許可を戻す

実験後にX11の許可を戻す場合は，次を実行します．

```bash
xhost -local:
```
