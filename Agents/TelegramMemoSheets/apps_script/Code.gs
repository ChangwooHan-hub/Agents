const SHARED_SECRET = 'REPLACE_WITH_LONG_RANDOM_SECRET';
const DEFAULT_SHEET_NAME = 'TelegramMemos';
const HEADERS = [
  'record_id',
  'captured_date',
  'captured_time',
  'type',
  'title_or_summary',
  'url',
  'memo',
  'raw_message',
  'source',
  'telegram_chat_id',
  'telegram_message_id',
  'imported_at',
];

function doPost(e) {
  try {
    const payload = JSON.parse(e.postData.contents);
    if (payload.secret !== SHARED_SECRET) {
      return jsonResponse({ ok: false, error: 'unauthorized' });
    }

    const sheetName = payload.sheet_name || DEFAULT_SHEET_NAME;
    const rows = Array.isArray(payload.rows) ? payload.rows : [];
    const headers = Array.isArray(payload.headers) ? payload.headers : HEADERS;

    const sheet = getOrCreateSheet_(sheetName);
    ensureHeaders_(sheet, headers);

    const existingIds = readExistingIds_(sheet);
    const insertedIds = [];
    const skippedIds = [];

    rows.forEach(function(row) {
      const recordId = String(row[0] || '');
      if (!recordId) {
        return;
      }
      if (existingIds.has(recordId)) {
        skippedIds.push(recordId);
        return;
      }
      sheet.appendRow(row);
      existingIds.add(recordId);
      insertedIds.push(recordId);
    });

    return jsonResponse({
      ok: true,
      inserted_count: insertedIds.length,
      skipped_count: skippedIds.length,
      inserted_ids: insertedIds,
      skipped_ids: skippedIds,
    });
  } catch (error) {
    return jsonResponse({ ok: false, error: String(error) });
  }
}

function getOrCreateSheet_(sheetName) {
  const spreadsheet = SpreadsheetApp.getActiveSpreadsheet();
  return spreadsheet.getSheetByName(sheetName) || spreadsheet.insertSheet(sheetName);
}

function ensureHeaders_(sheet, headers) {
  const existing = sheet.getRange(1, 1, 1, headers.length).getValues()[0];
  const matches = headers.every(function(header, index) {
    return existing[index] === header;
  });
  if (!matches) {
    sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
  }
}

function readExistingIds_(sheet) {
  const lastRow = sheet.getLastRow();
  const ids = new Set();
  if (lastRow < 2) {
    return ids;
  }
  const values = sheet.getRange(2, 1, lastRow - 1, 1).getValues();
  values.forEach(function(row) {
    if (row[0]) {
      ids.add(String(row[0]));
    }
  });
  return ids;
}

function jsonResponse(value) {
  return ContentService
    .createTextOutput(JSON.stringify(value))
    .setMimeType(ContentService.MimeType.JSON);
}
