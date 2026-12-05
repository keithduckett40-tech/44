var SHEET = getSheet();
function report() {
  var rows = SpreadsheetApp.getActive().getDataRange().getValues();
  for (var r of rows) {
    Logger.log(r[0]);
  }
  try {
    risky();
  } catch (e if e instanceof TypeError) {
    Logger.log('type');
  }
  var y = new Date().getFullYear();
  var d = new Date('12/05/2026');
  return d.toLocaleDateString();
}
