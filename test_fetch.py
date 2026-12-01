from datetime import datetime

from fetch import IST, city_row, due, last_slot, sub_index

assert sub_index("pm25", 30) == 50
assert sub_index("pm25", 45) == 75
assert sub_index("pm10", 300) == 250
assert sub_index("co", 1.5) == 75
assert sub_index("pm25", 999) == 500

hourly = {v: [60.0] * 24 for v in ["pm2_5", "pm10", "nitrogen_dioxide", "sulphur_dioxide", "ozone"]}
hourly["carbon_monoxide"] = [500.0] * 24  # 0.5 mg/m3
row = city_row(hourly)
assert row[:2] == [100, "pm25"], row
at = lambda text: datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=IST)
assert last_slot(at("2026-12-01 05:59")) == at("2026-11-30 18:00")   # before 6 AM: last evening's slot
assert last_slot(at("2026-12-01 06:00")) == at("2026-12-01 06:00")
assert last_slot(at("2026-12-01 23:10")) == at("2026-12-01 18:00")
taken = ["2026-12-01_0806.json", "2026-11-30_1408.json"]
assert not due(taken, at("2026-12-01 17:59"))   # morning reading exists
assert due(taken, at("2026-12-01 18:05"))       # evening reading not yet taken
assert due([], at("2026-12-01 12:00"))
print("ok")
