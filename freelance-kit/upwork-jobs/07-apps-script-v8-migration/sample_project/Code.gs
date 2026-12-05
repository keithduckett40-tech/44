var SHEET = getSheet();
function report() {
  var rows = SpreadsheetApp.getActive().getDataRange().getValues();
  for each (var r in rows) {
    Logger.log(r[0]);
  }
  try {
    risky();
  } catch (e if e instanceof TypeError) {
    Logger.log('type');
  }
  var y = new Date().getYear();
  var d = new Date('12/05/2026');
  return d.toLocaleDateString();
}
