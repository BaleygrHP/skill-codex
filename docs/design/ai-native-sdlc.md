# Thiết kế: chuyển bộ skill Codex sang AI-Native SDLC

Trạng thái: **đã duyệt bước 0** · Ngày: 2026-12-24 · Bước 0 đã làm; các bước sau chưa bắt đầu.

> **Cập nhật:** với Claude Code, bước 1–3 được thay bằng một skill duy nhất, `skills/ai-native-sdlc`. Skill này tạo quy trình trong dự án đích và không dùng `ticket_tool.py`, Flow hay plugin. Phần dưới được giữ làm lịch sử quyết định.

## 1. Tóm tắt

Xây một plugin Claude Code tên `ai-native-sdlc`, dùng lại `skill-ticket-manage`, `dispatching-parallel-agents` và `pragmatic-testing`. Ticket vẫn là đơn vị công việc. Mỗi ticket đi qua chuỗi `intent.md → spec.md → plan.md → PR`, và con người duyệt ở từng điểm chuyển.

Nguyên tắc xuyên suốt: **skill hướng dẫn, hook nhắc và chặn sớm, CI cùng branch protection mới là chốt chặn thật.**

Trước khi chuyển đổi phải vá gate của `ticket_tool.py`, vì hiện tại một review ghi `NOT APPROVED` vẫn đóng được ticket.

**Không làm trong thiết kế này:** 5 skill thiết kế giao diện, `find-skills`, triển khai production, giám sát tự động, managed settings cấp doanh nghiệp.

## 2. Các quyết định cần bạn duyệt

| # | Câu hỏi | Đề xuất | Hệ quả nếu chọn khác |
|---|---|---|---|
| D1 | Bản Codex còn dùng không? | Giữ `skills/` cho Codex, thêm plugin riêng cho Claude | Bỏ Codex thì chỉ còn một bản, đỡ phải đồng bộ |
| D2 | Tài liệu feature nằm ở đâu? | Giữ `Issue/TDxxxxxx/`, thêm `intent.md` và `plan.md` | Dùng `docs/features/F001/` như PDF thì phải chuyển ticket cũ hoặc nuôi hai hệ thống |
| D3 | Commit lúc nào? | Commit theo giai đoạn trên branch, người duyệt ở PR | Giữ quy tắc "chưa commit đến khi duyệt" thì không có lịch sử phê duyệt trong Git và không dùng được PR review |
| D4 | Ai duyệt khi chỉ có một người? | Người merge PR là người duyệt; agent bị chặn merge | Muốn bắt buộc một lượt approve thì agent cần danh tính GitHub riêng |
| D5 | Dự án thí điểm? | **Bạn cần chỉ định** | Thiếu dự án thật thì chỉ dừng được ở mức template |

D4 cần chú ý: GitHub không cho tác giả tự approve PR của mình. Nếu agent mở PR bằng tài khoản của bạn thì bạn chính là tác giả, nên quy tắc "cần 1 approval" sẽ tự khóa bạn.

## 3. Quy trình đích

| Giai đoạn | Đầu vào | Đầu ra | Ai duyệt | Trạng thái ticket |
|---|---|---|---|---|
| Plan | Ý tưởng, bug, sự cố | `intent.md` | Product owner | `OPEN → INTENT-READY` |
| Design | Intent đã duyệt | `spec.md` | Product owner | `→ SPEC-READY` |
| Build: kế hoạch | Spec đã duyệt | `plan.md` | Kỹ sư phụ trách | `→ PLAN-READY` |
| Build: code | Plan đã duyệt | Diff và test | – | `→ IN-PROGRESS` |
| Test | Diff | Kết quả lệnh kiểm chứng | CI | `→ IN-REVIEW` |
| Deploy: review | PR | Findings, sửa lỗi | Người merge | Đã merge = `DONE` |
| Maintain | Sự cố | `intent.md` mới | Chủ dịch vụ | Ticket mới |

Ticket lùi trạng thái được bằng `status --back --reason "..."`. Hiện tài liệu cho phép lùi nhưng CLI từ chối.

**`DONE` được suy ra, không ghi tay.** Ticket ở `IN-REVIEW` mà có mặt trên nhánh chính nghĩa là PR đã qua CI và được người merge. Cách này tránh commit thêm sau khi duyệt. Bằng chứng triển khai và soak, nếu có, thuộc gate của Flow.

### Mức quy trình theo rủi ro

Không phải thay đổi nào cũng cần đủ ba lượt duyệt.

| Mức | Ví dụ | Yêu cầu |
|---|---|---|
| Nhẹ | Sửa chữ, đổi cấu hình nhỏ | PR ghi rõ mục đích và cách kiểm chứng; không cần ticket |
| Thường | Feature hoặc bug thông thường | Đủ intent, spec, plan trong một PR; duyệt từng tài liệu trong phiên |
| Cao | Auth, thanh toán, migration, dữ liệu cá nhân | PR riêng cho intent và spec, merge xong mới viết code |

Người dùng chọn mức. Agent được đề xuất nâng mức, không được tự hạ.

Với mức nhẹ, người dùng xác nhận qua lệnh `ticket_tool.py light`, cũng nằm trong `permissions.ask`, để hook cho phép sửa code trên branch đó. PR mang nhãn `sdlc:light` do người gắn; CI bỏ qua kiểm tra ticket nhưng vẫn chạy test, lint và build. PR không có ticket và không có nhãn thì bị từ chối.

## 4. Tài liệu của mỗi ticket

| Hiện tại | Sau chuyển đổi |
|---|---|
| `README.md` | Giữ: metadata, liên kết Flow, trạng thái |
| – | **`intent.md`**: vấn đề, kết quả mong muốn, đối tượng, ràng buộc, câu hỏi mở |
| `spec.md` | Giữ, thêm mục "Điểm cần quyết định" và "Quyết định đã chốt" |
| `discuss.md` | Gộp vào "Quyết định đã chốt" của spec |
| – | **`plan.md`**: file thay đổi, thứ tự, rủi ro, bằng chứng cho từng acceptance criterion |
| `diff-note.md` | Chuyển thành template mô tả PR |
| `review.md` | Chuyển thành review trên PR; chính sách chung nằm ở `REVIEW.md` |
| `outscope.md` | Phát hiện ngoài phạm vi trở thành intent mới |
| – | **`approvals.json`**: ai duyệt, lúc nào, SHA-256 của tài liệu được duyệt |

Ticket mới ghi `**Workflow version:** 2`. Ticket không có dòng này được kiểm tra theo luật cũ, không tự động chuyển đổi.

Flow, milestone và đồ thị phụ thuộc giữ nguyên. Flow quản lý kết quả nhiều ticket, còn chuỗi intent → PR nằm bên trong từng ticket.

## 5. Phê duyệt

Lệnh mới: `ticket_tool.py approve --ticket TD000001 --artifact spec`.

1. Lệnh này nằm trong `permissions.ask`, nên người dùng thấy hộp xác nhận kể cả ở auto mode.
2. Lệnh ghi hash của tài liệu vào `approvals.json`. Tài liệu đổi thì phê duyệt hết hiệu lực.
3. `permissions.deny` chặn sửa trực tiếp `approvals.json`.
4. CI kiểm tra lại hash và thứ tự duyệt.

**Giới hạn:** rule của Claude Code so khớp theo dạng lệnh, không phải ranh giới bảo mật. Agent cố tình vẫn có thể ghi file bằng một script khác. Vì vậy `approvals.json` là lịch sử làm việc; phê duyệt có giá trị cuối cùng là hành động merge của con người.

## 6. Cấu trúc

### Trong repo này

```text
skills/                          # Bản Codex, giữ nguyên vị trí
plugins/ai-native-sdlc/
  .claude-plugin/plugin.json
  skills/
    sdlc-intent/SKILL.md         # Plan
    sdlc-spec/SKILL.md           # Design
    sdlc-plan/SKILL.md           # Build: lập kế hoạch
    sdlc-build/SKILL.md          # Build: code, kiểm chứng, mở PR
    sdlc-flow/SKILL.md           # Ticket, Flow, phụ thuộc
    pragmatic-testing/SKILL.md
  agents/{reviewer,verifier}.md
  hooks/hooks.json
  scripts/{ticket_tool,guard}.py
  assets/project-starter/        # File được copy vào dự án đích
```

Plugin phải tự chứa đủ file, nên `ticket_tool.py` có hai bản nếu giữ Codex. Một test sẽ báo lỗi khi hai bản khác nhau.

### Trong dự án đích, do lệnh `init` tạo

```text
CLAUDE.md                        # Dưới một trang, có lệnh build/test/lint
REVIEW.md                        # Tiêu chí review và mức nghiêm trọng
.claude/settings.json            # permissions ask/deny
.github/workflows/sdlc-gate.yml
.github/pull_request_template.md
Issue/  FLOW/
```

`init` không ghi đè file có sẵn. Nếu dự án đã có `CLAUDE.md` hoặc `settings.json`, lệnh in ra phần cần bổ sung để bạn tự ghép.

## 7. Phân vai agent

| Vai hiện tại | Trên Claude Code |
|---|---|
| coordinator | Phiên chính |
| explorer | Agent `Explore` có sẵn |
| executor | Phiên chính; chỉ tách subagent khi các phần không đụng file nhau |
| reviewer | `agents/reviewer.md`, chỉ có `Read, Grep, Glob`; nhận diff do script xuất ra file |
| architect | Bỏ; quyết định khó được nêu trong spec hoặc plan để người duyệt chốt |
| – | **`agents/verifier.md`**: chạy ứng dụng, đối chiếu với plan, chỉ báo cáo |

- Bỏ bảng Luna/Sol/Astra trong bản Claude. Agent mặc định dùng model của phiên chính. Chỉ đổi model khi bạn yêu cầu.
- Bỏ hệ thống tính điểm, ngân sách architect và mục tiêu 70%/20%.
- Giữ lại kiểm tra phụ thuộc, một chủ sở hữu cho mỗi file và tối đa ba worker.
- `verifier` cần Bash nên về kỹ thuật vẫn ghi được file. Script so sánh working tree trước và sau khi nó chạy.

## 8. Hook và CI

| Kiểm soát | Hook trong phiên | Chốt chặn ở CI/GitHub |
|---|---|---|
| Không code khi plan chưa duyệt | Chặn `Edit/Write` ngoài thư mục ticket | Kiểm tra `approvals.json` |
| Không làm yếu test khi sửa bug | Chặn sửa test đã khóa | So test với commit tái hiện lỗi |
| Không tự merge, không push nhánh chính | Chặn `git push` tới nhánh chính và `gh pr merge` | Branch protection |
| Test, lint, build phải pass | Hướng dẫn trong `CLAUDE.md` | Required status checks |

- Hook viết bằng Python để chạy được trên Windows và không cần `jq`. Hook áp dụng cả trong subagent.
- Hook đặt `"onFailure": "block"`, nên script lỗi thì hành động bị chặn. Tính năng này cần Claude Code từ v2.1.295.
- Hook nằm trong plugin; `permissions` nằm trong `settings.json` của dự án đích.
- Branch protection phụ thuộc gói GitHub và chế độ public/private của repo đích, cần kiểm tra khi chọn dự án thí điểm.

## 9. Vá gate trước khi chuyển đổi

Áp dụng cho `ticket_tool.py` hiện tại, nên bản Codex cũng được sửa. Lệnh `review-freeze` và `close` chỉ còn dùng cho workflow cũ; ticket v2 dùng `approve` và PR.

| Lỗi đã tái hiện | Cách sửa |
|---|---|
| `NOT APPROVED` hoặc chữ `PASS` bất kỳ được tính là duyệt | Chỉ đọc một trường `**Verdict:** APPROVED`; thiếu hoặc trùng thì từ chối |
| "HIGH … not fixed" được tính là đã xử lý | Findings có cột `Severity` và `State`; chỉ chấp nhận `RESOLVED` |
| Freeze lại sau khi sửa code mà không review mới | Verdict gắn với hash đã review; hash đổi thì bắt buộc review mới |
| File mới thêm sau freeze không bị phát hiện | Lúc đóng, so danh sách file thay đổi với manifest |
| File có tên tiếng Việt bị ghi "absent" | Dùng `git ls-files -z`; đường dẫn được yêu cầu mà không tồn tại và không phải file bị xóa thì báo lỗi |
| `audit` báo PASS khi review đã cũ | `audit` gọi cùng hàm kiểm tra với `close` |
| Bỏ qua trạng thái, spec còn template | `close` chỉ nhận `IN-REVIEW`; mỗi bước kiểm tra nội dung tài liệu |
| Flow rỗng vẫn đóng được | Yêu cầu ít nhất một ticket bắt buộc và quyết định có cấu trúc |
| Ticket chờ review bị ẩn | Mọi ticket `IN-REVIEW` đều hiện trong hàng chờ |

Khác biệt khi làm thực tế:

- Verdict nhận cả mục `## Verdict` có sẵn trong template, không chỉ trường `**Verdict:**`.
- Verdict gắn với nội dung `review.md` tại lúc freeze. Công cụ phát hiện việc dùng lại review cũ, nhưng không xác minh được ai viết review mới.
- `audit` chấp nhận file đã đổi nếu một ticket khác đã review nội dung hiện tại; nếu không, mọi ticket cũ sẽ lỗi khi file chung được sửa tiếp.
- Sửa thêm lỗi dự án nằm trong thư mục con của repo bị ghi sai đường dẫn.

Siết luật có thể khiến ticket cũ đang `DONE` bị `audit` báo lỗi. Bản vá sẽ có `audit --report-only` để xem trước, không tự sửa ticket cũ.

## 10. Lộ trình

| Bước | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| 0 | Vá gate | Mỗi lỗi ở mục 9 có test fail trước, pass sau; 18 test cũ pass hoặc thay đổi có giải thích |
| 1 | Workflow v2: template, `approve`, trạng thái mới | Một ticket mẫu đi hết vòng; ticket cũ vẫn đọc được |
| 2 | Plugin: skills, agents, hooks | `claude plugin validate` pass; mỗi hook có test chặn và cho qua, chạy trên Windows |
| 3 | `init` và CI cho dự án đích | PR thiếu phê duyệt hoặc test fail thì không merge được |
| 4 | Thí điểm một feature nhỏ | Đủ chuỗi intent → PR; ghi lại chỗ vướng rồi chỉnh |
| 5 | Evals và Maintain | Lập thiết kế riêng sau thí điểm |

Bước 0 có giá trị độc lập, kể cả khi bạn không làm các bước sau. Bước 4 cần D5.

Bước 5 để sau vì evals cần khoảng 20–50 tác vụ thật và Maintain cần một dịch vụ đang chạy có số liệu.

## 11. Rủi ro

| Rủi ro | Giảm thiểu |
|---|---|
| Quy trình nặng hơn lợi ích | Ba mức rủi ro; đo thời gian từ intent đến merge khi thí điểm |
| Duyệt theo phản xạ | Mỗi lần duyệt chỉ hiện quyết định và điểm rủi ro cần xem |
| Hook chặn nhầm | Thông báo nêu lý do và cách đi tiếp; tắt được trong cấu hình dự án |
| Hai bản Codex và Claude lệch nhau | Test so sánh `ticket_tool.py` |

**Hoàn tác:** gỡ plugin và các file do `init` thêm. Ticket v2 vẫn là Markdown đọc được. Bản Codex không phụ thuộc plugin.

## 12. Đối chiếu với checklist PDF

| Mục PDF | Xử lý |
|---|---|
| 01 | Việc của dự án đích |
| 02–08 | Bước 1–3 |
| 09–15 | Quy trình ở mục 3 |
| 16 | Bước 3 làm CI và gate merge; triển khai staging/production ngoài phạm vi |
| 17–18 | Bước 5 |

## Nguồn

- [The AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook)
- Claude Code: [Hooks](https://code.claude.com/docs/en/hooks), [Subagents](https://code.claude.com/docs/en/sub-agents), [Permissions](https://code.claude.com/docs/en/permissions), [Plugins](https://code.claude.com/docs/en/plugins-reference)
- Checklist trong repo: `AI_Native_SDLC_Checklist.pdf`

Ba mức rủi ro, `approvals.json`, cách suy ra `DONE` và mô hình ticket/Flow là đề xuất của thiết kế này, không phải yêu cầu của Anthropic.
