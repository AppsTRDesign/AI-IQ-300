import tomllib

with open("settings.toml", "rb") as f:
    cfg = tomllib.load(f)

print(f"{cfg['server']['host']}:{cfg['server']['port']}")
