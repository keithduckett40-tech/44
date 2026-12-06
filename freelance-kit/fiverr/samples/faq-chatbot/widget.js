(function () {
  var HOST = '__HOST__';
  var css = '#fbot-btn{position:fixed;right:20px;bottom:20px;width:58px;height:58px;border-radius:50%;background:#2563eb;color:#fff;border:0;font-size:26px;cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.25);z-index:99999}' +
    '#fbot{position:fixed;right:20px;bottom:90px;width:340px;max-width:calc(100vw - 40px);height:460px;background:#fff;border-radius:16px;box-shadow:0 10px 40px rgba(0,0,0,.25);display:none;flex-direction:column;overflow:hidden;font:14px system-ui,sans-serif;z-index:99999}' +
    '#fbot header{background:#2563eb;color:#fff;padding:14px 16px;font-weight:600}#fbot .log{flex:1;overflow:auto;padding:12px;background:#f8fafc}' +
    '#fbot .m{margin:6px 0;padding:9px 12px;border-radius:12px;max-width:85%;line-height:1.4;white-space:pre-wrap}#fbot .b{background:#e2e8f0;color:#0f172a}#fbot .u{background:#2563eb;color:#fff;margin-left:auto}' +
    '#fbot form{display:flex;border-top:1px solid #e2e8f0}#fbot input{flex:1;border:0;padding:12px;font:inherit;outline:none}#fbot button.s{border:0;background:#fff;color:#2563eb;font-weight:700;padding:0 14px;cursor:pointer}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  var btn = document.createElement('button'); btn.id = 'fbot-btn'; btn.setAttribute('aria-label', 'Chat with us'); btn.textContent = '💬';
  var box = document.createElement('div'); box.id = 'fbot';
  box.innerHTML = '<header>Ask us anything</header><div class="log"></div><form><input placeholder="Type your question…" aria-label="Message"><button class="s">Send</button></form>';
  document.body.appendChild(btn); document.body.appendChild(box);
  var log = box.querySelector('.log'), form = box.querySelector('form'), input = box.querySelector('input');
  var wantEmail = false, lastQ = '';
  function add(text, who) { var d = document.createElement('div'); d.className = 'm ' + who; d.textContent = text; log.appendChild(d); log.scrollTop = log.scrollHeight; }
  btn.onclick = function () { var open = box.style.display === 'flex'; box.style.display = open ? 'none' : 'flex'; if (!open && !log.children.length) add('Hi! How can I help?', 'b'); input.focus(); };
  form.onsubmit = function (e) {
    e.preventDefault(); var t = input.value.trim(); if (!t) return; add(t, 'u'); input.value = '';
    var body = wantEmail && /@/.test(t) ? { email: t, question: lastQ } : { message: t };
    if (!body.email) lastQ = t;
    fetch(HOST + '/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      .then(function (r) { return r.json(); })
      .then(function (d) { add(d.reply, 'b'); wantEmail = !!d.ask_email; })
      .catch(function () { add('Sorry, I could not connect. Please try again.', 'b'); });
  };
})();
