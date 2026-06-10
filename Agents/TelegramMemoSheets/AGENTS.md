# TelegramMemoSheets Agent Guide

- Think before coding: state the input path, date window, auth method, and storage scope before changing behavior. Self-check: are Telegram input, previous-day KST export, and Apps Script webhook auth still explicit?
- Simplicity first: implement Telegram capture, local ledger storage, and Google Sheets export only. Self-check: did this add unrequested summarization, categorization, or media storage?
- Surgical changes: touch only files required for this automation and do not mix KakaoTalk parsing into this project. Self-check: does every changed file directly support the export goal?
- Goal-driven execution: preserve dry-run, noon-to-noon KST boundary tests, and duplicate prevention before live writes. Self-check: can a rerun avoid duplicate rows?

Tradeoff: deterministic scripts are preferred over LLM judgment because this workflow handles private data and external API writes.

If this guide is working, unknown Telegram chats are rejected, the noon-to-noon KST window is testable, and Google Sheets reruns do not duplicate rows.
