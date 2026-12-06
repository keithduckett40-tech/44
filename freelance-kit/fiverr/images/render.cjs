const { chromium } = require('playwright');
const gigs = [
  { file: 'gig-1-python-automation.png', tag: 'PYTHON AUTOMATION', title: 'Your repetitive task,<br>done by a script', bullets: ['Website change alerts', 'CSV & Excel processing', 'APIs → spreadsheets', 'Email / Telegram bots'], color: '#2b6cb0', code: 'monitor.py --url … --alert telegram\n✔ change detected: "Appointments available"' },
  { file: 'gig-2-sheets-excel.png', tag: 'GOOGLE SHEETS · EXCEL', title: 'Spreadsheets that<br>do the work for you', bullets: ['Apps Script automation', 'One-click PDF quotes', 'Formulas & dashboards', 'Rhino → V8 migration'], color: '#1e8e3e', code: '=WORKDAY(A2, B2, Holidays!A:A)\nEstimating ▸ Email PDF quote to client' },
  { file: 'gig-3-data-cleanup.png', tag: 'DATA CLEANUP', title: 'Messy data in,<br>clean Excel out', bullets: ['Remove duplicates', 'Fix names, phones, dates', 'Merge many files', 'Issues report included'], color: '#b7791f', code: '8 rows → 7 clean rows\n1 duplicate removed · 1 outlier flagged' },
  { file: 'gig-4-ai-chatbot.png', tag: 'AI CHATBOT', title: 'A website chatbot<br>trained on your FAQ', bullets: ['Answers from your content', 'Captures leads 24/7', 'One-line embed, any site', 'No monthly platform fee'], color: '#7c3aed', code: 'Visitor: Are you open Saturday?\nBot: Yes, 9am-1pm on Saturdays.\nVisitor: Do you fix pools?\nBot: Not sure. Leave your email\nand we will reply today.' },
];
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 769 } });
  for (const g of gigs) {
    await p.setContent(`<html><body style="margin:0;width:1280px;height:769px;font-family:'DejaVu Sans',Arial,sans-serif;background:linear-gradient(135deg,#0f172a,#1e293b);color:#fff;display:flex;overflow:hidden">
      <div style="flex:1;padding:70px 60px">
        <div style="display:inline-block;background:${g.color};padding:8px 16px;border-radius:8px;font-weight:700;letter-spacing:2px;font-size:20px">${g.tag}</div>
        <h1 style="font-size:52px;line-height:1.1;margin:34px 0 30px">${g.title}</h1>
        ${g.bullets.map(x => `<div style="font-size:30px;margin:14px 0;color:#e2e8f0"><span style="color:${g.color};font-weight:900;margin-right:14px">✔</span>${x}</div>`).join('')}
      </div>
      <div style="width:470px;display:flex;align-items:center;padding-right:60px">
        <div style="background:#020617;border:1px solid #334155;border-radius:16px;padding:28px;width:100%;box-shadow:0 20px 60px rgba(0,0,0,.5)">
          <div style="display:flex;gap:8px;margin-bottom:22px"><span style="width:14px;height:14px;border-radius:50%;background:#ef4444"></span><span style="width:14px;height:14px;border-radius:50%;background:#f59e0b"></span><span style="width:14px;height:14px;border-radius:50%;background:#22c55e"></span></div>
          <pre style="margin:0;font-family:'DejaVu Sans Mono',monospace;font-size:20px;line-height:1.6;color:#a7f3d0;white-space:pre-wrap">${g.code}</pre>
          <div style="margin-top:26px;font-size:22px;color:#94a3b8">Tested before delivery</div>
        </div>
      </div></body></html>`);
    await p.screenshot({ path: '/home/user/44/freelance-kit/fiverr/images/' + g.file });
  }
  await b.close();
})();
