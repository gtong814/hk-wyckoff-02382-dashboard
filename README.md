# hk-wyckoff-02382-dashboard

舜宇光學科技（02382.HK）威科夫（Wyckoff）結構 × CCASS / 北水資金流缺口警示儀表板。

- **Live Dashboard**: `https://gtong814.github.io/hk-wyckoff-02382-dashboard/`
- **配色規範**：港股綠升（`#10b981`）／紅跌（`#ef4444`），缺 20D/50D 歷史或缺籌碼時自動降級為中性警示。
- **資料來源**：自動同步 `gtong814/hk-fundflow-5-20-50-dashboard` 的 `fundflow_5_20_50.json`，並經 `scripts/build_fundflow.py` 拆開 `數據不足` 與 `僅5D參考`。
