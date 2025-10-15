# PostgreSQL Backup and Restore Tool

PostgreSQLデータベースのバックアップとリストアを行うPythonツールです。

## 機能

- PostgreSQLデータベースのバックアップ（pg_dump使用）
- バックアップファイルからのリストア（pg_restore/psql使用）
- カスタム形式とSQL形式の両方に対応
- バイナリデータ（BYTEA型）の適切な処理
- 設定ファイルによる柔軟な設定
- ログ出力機能

## 必要な環境

- Python 3.7以上
- PostgreSQL クライアントツール（pg_dump, pg_restore, psql）
- Windows環境

## インストール

1. このリポジトリをクローンまたはダウンロード
2. PostgreSQLクライアントツールがインストールされていることを確認

## 設定ファイル

### データベース設定（db_config.json）

```json
{
  "host": "localhost",
  "port": 5432,
  "database": "your_database",
  "username": "your_username",
  "password": "your_password",
  "postgresql_tools_path": "C:\\Program Files\\PostgreSQL\\15\\bin\\",
  "pg_dump_path": "pg_dump.exe",
  "pg_restore_path": "pg_restore.exe",
  "psql_path": "psql.exe"
}
```

#### データベース設定項目の説明

- `host`: データベースサーバーのホスト名またはIPアドレス
- `port`: データベースサーバーのポート番号（デフォルト: 5432）
- `database`: データベース名
- `username`: 接続ユーザー名
- `password`: 接続パスワード
- `postgresql_tools_path`: PostgreSQLツールのディレクトリパス（空の場合はPATHから検索）
- `pg_dump_path`: pg_dumpのファイル名（デフォルト: "pg_dump.exe"）
- `pg_restore_path`: pg_restoreのファイル名（デフォルト: "pg_restore.exe"）
- `psql_path`: psqlのファイル名（デフォルト: "psql.exe"）

### バックアップ設定（backup_config.json）

```json
{
  "backup_format": "custom",
  "tables": [
    "users",
    "orders",
    "products"
  ],
  "sequences": [
    "users_id_seq",
    "orders_id_seq"
  ],
  "backup_folder": "./backups",
  "include_schema": true,
  "include_data": true,
  "compress": true,
  "separate_files": true,
  "file_naming": "table_sequence"
}
```

#### 設定項目の説明

- `backup_format`: "custom"（推奨）または "sql"
- `tables`: バックアップ対象のテーブル名のリスト（空の場合は全テーブル）
- `sequences`: バックアップ対象のシーケンス名のリスト（空の場合は全シーケンス）
- `backup_folder`: バックアップファイルの保存先フォルダ
- `include_schema`: スキーマ情報を含めるかどうか
- `include_data`: データを含めるかどうか
- `compress`: SQL形式の場合の圧縮設定
- `separate_files`: テーブル・シーケンス毎に個別ファイルを作成するかどうか
- `file_naming`: ファイル名の命名規則（"table_sequence" または "backup_table_sequence"）

## 使用方法

### バックアップ

```bash
python psqlback.py backup -d db_config.json -b backup_config.json
```

### リストア

**単一ファイルのリストア**:
```bash
python psqlback.py restore -d db_config.json -f backups/backup_20241201_120000.dump
```

**フォルダ内の全ファイルのリストア**:
```bash
python psqlback.py restore -d db_config.json -f backups/
```

**個別ファイルのリストア**:
```bash
python psqlback.py restore -d db_config.json -f backups/users_20241201_120000.dump
```

## バックアップ形式

### カスタム形式（推奨）
- ファイル拡張子: `.dump`
- 内蔵圧縮機能
- バイナリデータの効率的な保存
- リストア時のパフォーマンスが良い

### SQL形式
- ファイル拡張子: `.sql`（圧縮時は `.sql.gz`）
- 人間が読める形式
- バイナリデータは16進数文字列で保存

## ファイル名規則

### 個別ファイル作成時（separate_files: true）
- カスタム形式: `{テーブル名}_{YYYYMMDD_HHMMSS}.dump`
- SQL形式: `{テーブル名}_{YYYYMMDD_HHMMSS}.sql`（圧縮時は `.gz`付き）

例：
- `users_20241201_120000.dump`
- `orders_20241201_120000.dump`
- `products_20241201_120000.sql.gz`

**注意**: すべてのファイルで同じタイムスタンプ（コマンド実行時）が使用されます。

### 単一ファイル作成時（separate_files: false）
- カスタム形式: `backup_YYYYMMDD_HHMMSS.dump`
- SQL形式: `backup_YYYYMMDD_HHMMSS.sql`（圧縮時は `.gz`付き）

## ログ

- コンソール出力とファイル出力（`psqlback.log`）の両方に対応
- バックアップ・リストアの進行状況とエラー情報を記録

## エラーハンドリング

- データベース接続エラー
- ファイルアクセスエラー
- バックアップ・リストアコマンドの実行エラー
- 設定ファイルの形式エラー

## 注意事項

1. パスワードは設定ファイルに平文で保存されます。セキュリティに注意してください。
2. リストア時は既存のデータが削除される可能性があります。
3. 大きなデータベースの場合、バックアップ・リストアに時間がかかる場合があります。
4. PostgreSQLクライアントツールがPATHに設定されている必要があります。

## トラブルシューティング

### よくあるエラー

1. **pg_dump: command not found**
   - PostgreSQLクライアントツールがインストールされていないか、PATHに設定されていません。
   - `db_config.json`の`postgresql_tools_path`にPostgreSQLツールのディレクトリパスを指定してください。

2. **connection to server failed**
   - データベース設定を確認してください（ホスト、ポート、認証情報）。

3. **permission denied**
   - バックアップフォルダの書き込み権限を確認してください。

4. **PostgreSQLツールのパス設定例**

   **フルパス指定の場合**:
   ```json
   {
     "postgresql_tools_path": "C:\\Program Files\\PostgreSQL\\15\\bin\\",
     "pg_dump_path": "pg_dump.exe",
     "pg_restore_path": "pg_restore.exe",
     "psql_path": "psql.exe"
   }
   ```

   **PATHに設定されている場合**:
   ```json
   {
     "postgresql_tools_path": "",
     "pg_dump_path": "pg_dump",
     "pg_restore_path": "pg_restore",
     "psql_path": "psql"
   }
   ```

## ライセンス

このツールはMITライセンスの下で提供されています。
