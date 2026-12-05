/**
 * Telegram bot + Google Sheets points tracker (Google Apps Script).
 *
 * Commands in the Telegram group:
 *   /add @user 10 reason     (admins only) give points
 *   /remove @user 5 reason   (admins only) take points
 *   /points                  your own balance
 *   /points @user            someone's balance
 *   /top                     leaderboard (top 10)
 *   /history                 your last 10 changes
 *
 * Sheets created automatically:
 *   Balances: Username | User ID | Points | Updated
 *   Log:      Time | Admin | Username | Change | Reason | New balance
 *   Settings: Admins (one Telegram username per row)
 *
 * Setup (5 minutes):
 *   1. Create a bot with @BotFather and copy the token.
 *   2. Extensions > Apps Script in your Google Sheet, paste this file.
 *   3. Project Settings > Script properties: add BOT_TOKEN = <your token>.
 *   4. Deploy > New deployment > Web app, execute as Me, access Anyone. Copy the URL.
 *   5. Run setWebhook() once from the editor (it uses the deployed URL you paste into WEBAPP_URL property).
 *   6. Add your Telegram username to the Settings sheet as an admin.
 */

const PROPS = PropertiesService.getScriptProperties();
const TOKEN = () => PROPS.getProperty('BOT_TOKEN');

function doPost(e) {
  try {
    const update = JSON.parse(e.postData.contents);
    const msg = update.message || update.edited_message;
    if (!msg || !msg.text) return ok_();
    const reply = handleCommand_(msg);
    if (reply) sendMessage_(msg.chat.id, reply, msg.message_id);
  } catch (err) {
    console.error(err);
  }
  return ok_();
}

function handleCommand_(msg) {
  const text = msg.text.trim();
  const from = (msg.from.username || String(msg.from.id)).toLowerCase();
  const parts = text.split(/\s+/);
  const cmd = parts[0].split('@')[0].toLowerCase();

  if (cmd === '/add' || cmd === '/remove') {
    if (!isAdmin_(from)) return 'Only admins can change points.';
    const target = (parts[1] || '').replace('@', '').toLowerCase();
    const amount = parseInt(parts[2], 10);
    if (!target || !amount || amount < 0) return 'Usage: ' + cmd + ' @user 10 reason';
    const reason = parts.slice(3).join(' ') || '-';
    const change = cmd === '/add' ? amount : -amount;
    const balance = changePoints_(from, target, change, reason);
    return '@' + target + ' ' + (change > 0 ? '+' : '') + change + ' points (' + reason + '). New balance: ' + balance;
  }
  if (cmd === '/points') {
    const target = (parts[1] || from).replace('@', '').toLowerCase();
    return '@' + target + ' has ' + getBalance_(target) + ' points.';
  }
  if (cmd === '/top') {
    const rows = balancesSheet_().getDataRange().getValues().slice(1)
      .filter(r => r[0]).sort((a, b) => b[2] - a[2]).slice(0, 10);
    if (!rows.length) return 'No points yet.';
    return 'Leaderboard\n' + rows.map((r, i) => (i + 1) + '. @' + r[0] + ': ' + r[2]).join('\n');
  }
  if (cmd === '/history') {
    const rows = logSheet_().getDataRange().getValues().slice(1)
      .filter(r => String(r[2]).toLowerCase() === from).slice(-10).reverse();
    if (!rows.length) return 'No history yet.';
    return rows.map(r => Utilities.formatDate(new Date(r[0]), Session.getScriptTimeZone(), 'MMM d') +
      ': ' + (r[3] > 0 ? '+' : '') + r[3] + ' (' + r[4] + ')').join('\n');
  }
  return null;
}

function changePoints_(admin, user, change, reason) {
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const sh = balancesSheet_();
    const data = sh.getDataRange().getValues();
    let row = data.findIndex((r, i) => i > 0 && String(r[0]).toLowerCase() === user);
    let balance;
    if (row === -1) {
      balance = change;
      sh.appendRow([user, '', balance, new Date()]);
    } else {
      balance = Number(data[row][2] || 0) + change;
      sh.getRange(row + 1, 3, 1, 2).setValues([[balance, new Date()]]);
    }
    logSheet_().appendRow([new Date(), admin, user, change, reason, balance]);
    return balance;
  } finally {
    lock.releaseLock();
  }
}

function getBalance_(user) {
  const row = balancesSheet_().getDataRange().getValues().find((r, i) => i > 0 && String(r[0]).toLowerCase() === user);
  return row ? Number(row[2]) : 0;
}

function isAdmin_(user) {
  return settingsSheet_().getRange('A2:A').getValues().flat()
    .map(v => String(v).replace('@', '').toLowerCase()).filter(String).includes(user);
}

function sheet_(name, header) {
  const ss = SpreadsheetApp.getActive();
  let sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    sh.appendRow(header);
    sh.getRange(1, 1, 1, header.length).setFontWeight('bold').setBackground('#1f4e79').setFontColor('#ffffff');
    sh.setFrozenRows(1);
  }
  return sh;
}
const balancesSheet_ = () => sheet_('Balances', ['Username', 'User ID', 'Points', 'Updated']);
const logSheet_ = () => sheet_('Log', ['Time', 'Admin', 'Username', 'Change', 'Reason', 'New balance']);
const settingsSheet_ = () => sheet_('Settings', ['Admins (Telegram usernames)']);

function sendMessage_(chatId, text, replyTo) {
  UrlFetchApp.fetch('https://api.telegram.org/bot' + TOKEN() + '/sendMessage', {
    method: 'post',
    contentType: 'application/json',
    payload: JSON.stringify({ chat_id: chatId, text: text, reply_to_message_id: replyTo }),
    muteHttpExceptions: true,
  });
}

function ok_() {
  return ContentService.createTextOutput('ok');
}

/** Run once after deploying. Put the web app URL in script property WEBAPP_URL first. */
function setWebhook() {
  const url = PROPS.getProperty('WEBAPP_URL');
  const res = UrlFetchApp.fetch('https://api.telegram.org/bot' + TOKEN() + '/setWebhook?url=' + encodeURIComponent(url));
  console.log(res.getContentText());
  balancesSheet_(); logSheet_(); settingsSheet_();
}

// Exported for local tests (ignored by Apps Script).
if (typeof module !== 'undefined') module.exports = { handleCommand_ };
