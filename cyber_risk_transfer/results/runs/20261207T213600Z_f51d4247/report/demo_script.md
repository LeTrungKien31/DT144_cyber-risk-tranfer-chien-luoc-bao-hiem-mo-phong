# Demo 3–5 phút

1. Trình bày research question và paper framework.
2. Mở manifest: nguồn Kaggle, checksum, USD proxy và synthetic signatures.
3. Chạy run_windows.bat; giới thiệu tests và các stages trong pipeline log.
4. Chạy .\run_demo.bat --run "results/runs/20261207T213600Z_f51d4247" --section C; so sánh expected cost và CVaR. Không cần web.
   Đổi ví dụ: .\run_demo.bat --run "results/runs/20261207T213600Z_f51d4247" --scenario low --distribution gamma --section C; rồi thêm --scenario high --distribution lognormal.
5. Mở optimization: ngân sách, objective và evaluation seeds khác selection seeds.
6. Mở sensitivity/ablation và nêu giới hạn dữ liệu/Monte Carlo uncertainty.
7. Kết thúc bằng đường dẫn run ID và báo cáo; ghi hình demo sau khi nhóm rà soát.
