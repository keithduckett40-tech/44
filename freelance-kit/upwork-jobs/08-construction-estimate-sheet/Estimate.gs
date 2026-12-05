/**
 * Construction estimate automation for Google Sheets.
 * Adds an "Estimating" menu:
 *   - New estimate:      clears quantities, keeps the cost database and settings
 *   - Duplicate as revision: copies the Estimate tab as "Estimate R2", "R3"...
 *   - Email PDF quote:   exports the Quote tab as a PDF and emails it to the client
 *   - Save PDF to Drive: same PDF, saved in a "Quotes" folder
 *   - Check estimate:    flags codes missing from the Cost DB and zero quantities
 */

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Estimating')
    .addItem('New estimate', 'newEstimate')
    .addItem('Duplicate as revision', 'duplicateRevision')
    .addSeparator()
    .addItem('Check estimate', 'checkEstimate')
    .addItem('Save PDF quote to Drive', 'savePdf')
    .addItem('Email PDF quote to client', 'emailPdf')
    .addToUi();
}

function newEstimate() {
  const ui = SpreadsheetApp.getUi();
  if (ui.alert('Clear all codes and quantities on the Estimate tab?', ui.ButtonSet.YES_NO) !== ui.Button.YES) return;
  const sh = SpreadsheetApp.getActive().getSheetByName('Estimate');
  sh.getRange('A2:A41').clearContent();
  sh.getRange('D2:D41').clearContent();
}

function duplicateRevision() {
  const ss = SpreadsheetApp.getActive();
  let n = 2;
  while (ss.getSheetByName('Estimate R' + n)) n++;
  ss.getSheetByName('Estimate').copyTo(ss).setName('Estimate R' + n);
  ss.toast('Saved as Estimate R' + n);
}

function checkEstimate() {
  const ss = SpreadsheetApp.getActive();
  const codes = ss.getSheetByName('Cost DB').getRange('A2:A200').getValues().flat().filter(String);
  const rows = ss.getSheetByName('Estimate').getRange('A2:D41').getValues();
  const problems = [];
  rows.forEach((r, i) => {
    if (!r[0]) return;
    if (!codes.includes(r[0])) problems.push('Row ' + (i + 2) + ': code ' + r[0] + ' is not in the Cost DB');
    if (!(Number(r[3]) > 0)) problems.push('Row ' + (i + 2) + ': quantity is missing or zero');
  });
  SpreadsheetApp.getUi().alert(problems.length ? problems.join('\n') : 'Estimate looks complete.');
}

function quotePdf_() {
  const ss = SpreadsheetApp.getActive();
  const quote = ss.getSheetByName('Quote');
  const url = ss.getUrl().replace(/edit.*$/, '') + 'export?format=pdf&size=letter&portrait=true&fitw=true' +
    '&gridlines=false&printtitle=false&sheetnames=false&gid=' + quote.getSheetId();
  const blob = UrlFetchApp.fetch(url, { headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() } }).getBlob();
  const settings = ss.getSheetByName('Settings');
  const name = 'Quote - ' + settings.getRange('B8').getValue() + ' - ' +
    Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd') + '.pdf';
  return blob.setName(name);
}

function savePdf() {
  const it = DriveApp.getFoldersByName('Quotes');
  const folder = it.hasNext() ? it.next() : DriveApp.createFolder('Quotes');
  const file = folder.createFile(quotePdf_());
  SpreadsheetApp.getUi().alert('Saved: ' + file.getUrl());
}

function emailPdf() {
  const ui = SpreadsheetApp.getUi();
  const r = ui.prompt('Client email address:', ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK || !r.getResponseText()) return;
  const s = SpreadsheetApp.getActive().getSheetByName('Settings');
  GmailApp.sendEmail(r.getResponseText().trim(), 'Your quote: ' + s.getRange('B8').getValue(),
    'Hi ' + s.getRange('B7').getValue() + ',\n\nPlease find your quote attached. It is valid for 30 days.\n\nThank you,\n' + s.getRange('B6').getValue(),
    { attachments: [quotePdf_()] });
  ui.alert('Quote emailed to ' + r.getResponseText().trim());
}
