---
name: weather
track: custom
kind: live_api
provider: openweathermap
requires_env: [WEATHER_API_KEY]
inputs: [location, timeframe]
outputs: [current, forecast, source]
side_effect: false
---
# weather

Tra thời tiết hiện tại hoặc dự báo (hôm nay/tuần này) cho một địa điểm cụ thể
đã được nêu tên (thành phố/quốc gia, vd. "Hanoi", "Ho Chi Minh City").

Gọi OpenWeatherMap:
- `timeframe="now"` → Current Weather API (`/data/2.5/weather`), trả nhiệt độ,
  cảm giác như, mô tả thời tiết, độ ẩm, tốc độ gió hiện tại.
- `timeframe="today"` hoặc `"week"` → 5 Day / 3 Hour Forecast API
  (`/data/2.5/forecast`), lấy 1 điểm dự báo mỗi ngày (mốc 12:00 trưa) cho
  1 ngày (`today`) hoặc tối đa 5 ngày (`week` — giới hạn của free tier).

Không dùng khi không nêu địa điểm cụ thể (khi đó dùng `clarify` để hỏi lại,
không tự đoán địa điểm). Không dùng cho tin tức/sự kiện thời sự nói chung
(đó là `lookup`).

Lỗi trả về dạng `{"tool": "get_weather", "error": ..., "message": ...}` khi
thiếu `location`, thiếu `WEATHER_API_KEY`, hoặc API lỗi (vd. sai tên địa
điểm → HTTP 404 từ OpenWeatherMap).
