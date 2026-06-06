import bcrypt

print("=== 密碼加密工具 ===")
print("產生的雜湊密碼請複製到 config.yaml 的 password 欄位\n")

password = input("請輸入要設定的密碼：")
hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

print(f"\n加密後的密碼（複製到 config.yaml）：\n{hashed}\n")
