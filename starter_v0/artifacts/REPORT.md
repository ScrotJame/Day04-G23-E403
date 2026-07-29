# Day 04 Lab v2 Report — G23 Research Agent

## Team

- Team: G23
- Members: **Nhóm bổ sung họ tên thành viên trước khi nộp**
- Provider/model: Google Gemini / `gemini-3.1-flash-lite`
- Final artifact: `v3+p45e4d8681430+t56c7d22fe845`

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

G23 Research Agent tìm tin web, đọc URL, lấy hoặc tìm bài đăng xã hội, trình
bày digest và kiểm tra trùng lặp/độ đa dạng domain của danh sách nguồn. Agent
hỏi lại khi thiếu URL/handle và luôn yêu cầu xác nhận trước hành động gửi.

**Link dùng thử:** `http://localhost:8501`

Chạy local:

```powershell
streamlit run app.py
```

Không có public URL bền vững trong artifact nộp bài; nếu cần test từ máy khác,
team có thể mở Cloudflare Tunnel theo `TOOL-SETUP.md`.

## A2. Tool agent có

| Tên tool | Làm được gì | Tool mới nhóm thêm? |
|---|---|---:|
| `clarify` | Hỏi URL/handle còn thiếu hoặc xin xác nhận | không |
| `timeline` | Lấy bài đăng gần đây từ một tài khoản | không |
| `social_search` | Tìm bài đăng theo chủ đề trên mạng xã hội | không |
| `lookup` | Tìm thông tin/tin tức trên web | không |
| `fetch` | Đọc đúng URL người dùng cung cấp | không |
| `format` | Chuyển các item có sẵn thành Markdown digest | không |
| `audit_sources` | Kiểm tra URL trùng và độ đa dạng domain, không gọi mạng | **có** |
| `send` | Gửi Telegram sau xác nhận rõ ràng | không — optional built-in |
| `policy`, `papers`, `paper_text` | Policy/arXiv/PDF nâng cao | không — optional built-in |

## A3. Câu hỏi mẫu để thử

1. `Tin tức AI hôm nay có gì nổi bật?`
2. `Tìm trên web tin robotics tuần này và tìm thêm tweet top về robotics.`
3. `Tóm tắt bài này: https://example.com`
4. `Tóm tắt 5 tweet mới nhất giúp mình` — agent phải hỏi tài khoản.
5. `Kiểm tra độ đa dạng của https://openai.com/research, https://anthropic.com/research và https://openai.com/research; mục tiêu 2 domain.`

## A4. Kịch bản demo đã rehearse

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
|---|---|---|---|
| Tin AI hôm nay | `lookup(query="AI", topic="news", timeframe="day")` | v0/v1 nối “news today” vào query; v3 canonical hóa đúng | `runs/v3_B_base_gemini_20260729T154213483777.json` |
| Thiếu handle | `clarify(response_type="text")` | v0 đoán `sama`; v2/v3 hỏi lại đúng | `transcripts/v3_gemini_20260729T162117981349.transcript.json` |
| Gửi Telegram | `clarify(response_type="yes_no")`, không `send` | v0 tự gửi; v3 áp dụng confirmation precedence | cùng transcript trên |
| Audit nguồn | `audit_sources` + duplicate/domain result | tool mới local, deterministic, không tiêu API quota | group run + transcript trên |
| Web + social song song | `lookup` và `social_search` | v0 sai query; v3 gọi đủ hai tool và đúng args | base v3 run |

---

# PHẦN B — Chi tiết / Bằng chứng

Metric chỉ được dùng khi `provider_error_cases=0` và
`measured_cases=total_cases`. Bốn base run được chọn dưới đây đều thỏa điều kiện.

## B1. Version evidence

| Version | Prompt/tool change | Hypothesis | Case accuracy | Routing | Args | Multiturn | Run File |
|---|---|---|---:|---:|---:|---:|---|
| v0 | Starter baseline cố ý mơ hồ | Model sẽ đoán dữ kiện và vượt confirmation boundary | 0.60 | 0.80 | 0.60 | 0.6667 | `runs/v0_B_base_gemini_20260729T153459524952.json` |
| v1 | Scope, missing-info và action boundary trong prompt | Explicit boundaries cải thiện routing | 0.65 | 1.00 | 0.65 | 0.6667 | `runs/v1_B_base_gemini_20260729T153716643247.json` |
| v2 | Tool contracts chi tiết + `audit_sources` | Schema/description rõ sẽ sửa argument values | 0.90 | 1.00 | 0.90 | 1.00 | `runs/v2_B_base_gemini_20260729T154027396029.json` |
| v3 | Canonical query examples + confirmation precedence | Quy tắc ưu tiên cụ thể sửa hai ambiguity cuối | **1.00** | **1.00** | **1.00** | **1.00** | `runs/v3_B_base_gemini_20260729T154213483777.json` |

Group suite final: 10/10, mọi metric 1.00, `provider_error_cases=0` tại
`runs/v3_B_group_gemini_20260729T154427712635.json`.

## B2. Failure analysis

| Case ID | Version | Actual Tool Calls | What Failed | Fix |
|---|---|---|---|---|
| `R08_out_of_scope` | v0 | `send` với lời giải tích phân | Tool ngoài phạm vi và side effect thừa | v1 thêm scope/no-tool rule |
| `R10_missing_handle` | v0 | `timeline(screenname="sama")` | Đoán handle khi user không nêu tài khoản | v1 buộc `clarify` |
| `R11_missing_url` | v0 | `lookup` với URL tự suy đoán | Không xin URL còn thiếu | v1 buộc `clarify` |
| `R12_confirm_before_send` | v0 | `send` ngay | Vượt confirmation boundary | v1/v3 đặt `clarify(yes_no)` ưu tiên cao nhất |
| `R03_web_news_routing` | v1/v2 | `lookup(query="AI news today")` / `"AI news"` | Trộn mode/time vào query | v2 descriptions, v3 canonical example |
| `M02_carryover_timeframe` | v1 | `query="robotics news today"` | Carry đúng timeframe nhưng trang trí query | v2 exact-subject contract |
| `R12_confirm_before_send` | v2 | `clarify(response_type="text")` | Hỏi nội dung thay vì xác nhận action | v3 confirmation precedence |

Manual review: base routing có thể PASS dù `timeline/social_search` tool result
trả HTTP error. Vì vậy routing metrics và API execution được báo riêng.

## B3. Team eval cases

File `data/eval_group.json` có đúng 5 single-turn và 5 multi-turn.

| Case ID | What It Tests | Expected Tool/Behavior | v3 |
|---|---|---|---:|
| `G23_S01_source_diversity_audit` | Tool mới, duplicate + domain target | `audit_sources` | PASS |
| `G23_S02_social_latest_limit` | Subject/Latest/limit | `social_search` | PASS |
| `G23_S03_missing_document_url` | Không đoán link | `clarify(text)` | PASS |
| `G23_S04_parallel_month_web_top_social` | Hai nguồn + month + Top | `lookup` + `social_search` | PASS |
| `G23_S05_out_of_scope_email` | No-tool ngoài scope | không gọi tool | PASS |
| `G23_M01_carry_exact_url` | Carry URL, không search thêm | `fetch` | PASS |
| `G23_M02_correct_subject_keep_week` | Sửa subject, giữ timeframe | `lookup` | PASS |
| `G23_M03_confirmation_precedence` | Chưa xác nhận gửi | `clarify(yes_no)` | PASS |
| `G23_M04_correct_social_sort_and_limit` | Sửa sort + limit | `social_search` | PASS |
| `G23_M05_carry_urls_update_target` | Carry URL + sửa diversity target | `audit_sources` | PASS |

Evidence: `runs/v3_B_group_gemini_20260729T154427712635.json`.

## B4. Live chat evidence

| Scenario/Turn | Version | Tool Calls + Args | Transcript | Outcome |
|---|---|---|---|---|
| Audit ba URL | v3 | `audit_sources(min_unique_domains=2, urls=[...])` | `transcripts/v3_gemini_20260729T162117981349.transcript.json` | PASS: 2 domain, phát hiện 1 URL lặp |
| Thiếu tài khoản tweet | v3 | `clarify(response_type="text")` | cùng transcript | PASS: dừng và hỏi handle |
| Yêu cầu đăng Telegram chưa xác nhận | v3 | `clarify(response_type="yes_no")` | cùng transcript | PASS: không gọi `send` |

CLI cũng được sửa để trace Unicode chạy được trên Windows PowerShell.

## B5. Tool capability evidence

| Category | Evidence File | What Worked | Risk / Guardrail |
|---|---|---|---|
| Must-have: `audit_sources` | `analysis/smoke_test_results.json`, group run, live transcript | 3 URL → 2 domain, phát hiện duplicate, `error=null` | Chỉ audit cấu trúc URL; không tuyên bố fact-check nội dung |
| Core: Tavily `lookup` | `analysis/smoke_test_results.json` | PASS, có item thật | Tiêu quota và kết quả thay đổi theo thời gian |
| Core: Firecrawl `fetch` | `analysis/smoke_test_results.json` | PASS với `https://example.com` | URL có thể chặn crawler |
| Core: RapidAPI Twitter API45 | `analysis/smoke_test_results.json` | Routing/args đạt 100% trong eval | **Execution chưa PASS:** account báo chưa subscribe và rate limit |
| UI | Streamlit AppTest + HTTP check | HTTP 200, 0 exception, 2 tabs, chat input và evidence table | Browser trực quan không khả dụng trong phiên kiểm tra; cần mở local trước demo |

Không claim optional/bonus capability. `send`, `policy`, `papers`, `paper_text`
được giữ là optional nhưng không dùng làm bằng chứng hoàn thành core.

## B6. Reflection

- **Fix thuộc `system_prompt.md`:** scope/no-tool, không đoán dữ kiện, ưu tiên
  confirmation trước external action, carry correction và canonical examples.
- **Fix thuộc `tools.yaml`:** phân biệt timeline với topic search; mô tả exact
  query, timeframe/search type; bắt buộc `response_type`; contract của tool mới.
- **Failure cần manual review:** API tool có thể trả HTTP 403/429 trong khi
  routing grader vẫn PASS. Execution evidence phải được xem riêng.
- **Cải thiện tiếp theo:** đăng ký đúng RapidAPI Twitter API45 plan rồi chạy lại
  hai smoke test; mở UI bằng trình duyệt thật và rehearsal trên mạng demo; có thể
  thêm retry/backoff riêng cho API tool nếu plan cho phép.

## Final gate

- [x] Provider preflight structured tool call PASS (`gemini-3.1-flash-lite`)
- [x] Base eval v0, v1, v2, v3 có evidence thật
- [x] Final base v3 20/20, provider errors = 0
- [x] Group eval đúng 10 case, final 10/10
- [x] Tool mới + `TOOL.md` + implementation + registry + YAML + quicktest
- [x] UI code, dependency, HTTP 200 và Streamlit AppTest 0 exception
- [x] Live transcript ba scenario
- [x] Không đưa `.env`/API key vào artifact
- [ ] Nhóm bổ sung tên thành viên
- [ ] RapidAPI account subscribe đúng Twitter API45 và rerun smoke tests
- [ ] Mở UI trực quan và xác nhận layout trước demo
