/* Tiny template runtime for the PrimeWay Global Express site: no build step, no dependencies. */
(function () {
  class DCLogic {
    constructor(props) { this.props = props || {}; this.state = {}; this._q = false; }
    setState(p, cb) {
      this.state = Object.assign({}, this.state, typeof p === 'function' ? p(this.state) : p);
      if (cb) cb();
      this.forceUpdate();
    }
    forceUpdate() {
      if (this._q || !this._render) return;
      this._q = true;
      queueMicrotask(() => { this._q = false; this._render(); });
    }
  }
  window.DCLogic = DCLogic;

  const EV = { onclick: 'click', oninput: 'input', onchange: 'change' };
  const HOLE = /\{\{\s*([^}]*?)\s*\}\}/g;
  const WHOLE = /^\{\{\s*([^}]*?)\s*\}\}$/;

  function look(path, scope) {
    if (path === 'true') return true;
    if (path === 'false') return false;
    if (path !== '' && !isNaN(Number(path))) return Number(path);
    let v = scope;
    for (const k of path.split('.')) { if (v == null) return undefined; v = v[k]; }
    return v;
  }
  const str = (v) => (v == null ? '' : String(v));
  const interp = (s, scope) => s.replace(HOLE, (_, p) => str(look(p, scope)));

  function setHandler(el, type, fn) {
    if (!el._h) el._h = {};
    if (!el._h[type]) el.addEventListener(type, (e) => { const f = el._h[type]; if (f) f(e); });
    el._h[type] = fn;
  }

  function build(node, scope, out, doc) {
    if (node.nodeType === 3) { out.appendChild(doc.createTextNode(interp(node.nodeValue, scope))); return; }
    if (node.nodeType !== 1) return;
    const ln = node.localName;
    if (ln === 'template' && node.getAttribute('data-sc')) {
      const kind = node.getAttribute('data-sc');
      const kids = node.content || node;
      if (kind === 'if') {
        const m = WHOLE.exec(node.getAttribute('value') || '');
        const val = m ? look(m[1], scope) : false;
        if (val) for (const c of Array.from(kids.childNodes)) build(c, scope, out, doc);
      } else {
        const m = WHOLE.exec(node.getAttribute('list') || '');
        const list = (m && look(m[1], scope)) || [];
        const as = node.getAttribute('as') || 'item';
        list.forEach((item, i) => {
          const sc = Object.create(scope); sc[as] = item; sc.$index = i;
          for (const c of Array.from(kids.childNodes)) build(c, sc, out, doc);
        });
      }
      return;
    }
    const el = node.namespaceURI && node.namespaceURI !== 'http://www.w3.org/1999/xhtml'
      ? doc.createElementNS(node.namespaceURI, ln) : doc.createElement(ln);
    for (const a of Array.from(node.attributes)) {
      const name = a.name, v = a.value;
      if (name.startsWith('hint-')) continue;
      const lower = name.toLowerCase();
      if (EV[lower]) { const m = WHOLE.exec(v); if (m) { const fn = look(m[1], scope); if (typeof fn === 'function') setHandler(el, EV[lower], fn); } continue; }
      const whole = WHOLE.exec(v);
      const val = whole ? look(whole[1], scope) : interp(v, scope);
      if (name === 'value' && /^(input|textarea|select)$/.test(ln)) { el._val = str(val); continue; }
      if (val == null) continue;
      el.setAttribute(name, str(val));
    }
    const kids = node.content || node;
    for (const c of Array.from(kids.childNodes)) build(c, scope, el, doc);
    if (el._val !== undefined) el.value = el._val;
    out.appendChild(el);
  }

  function sync(old, nw) {
    // attributes
    for (const a of Array.from(old.attributes)) if (!nw.hasAttribute(a.name)) old.removeAttribute(a.name);
    for (const a of Array.from(nw.attributes)) if (old.getAttribute(a.name) !== a.value) old.setAttribute(a.name, a.value);
    if (nw._h) for (const t in nw._h) setHandler(old, t, nw._h[t]);
    if (old._h) for (const t in old._h) if (!nw._h || !nw._h[t]) old._h[t] = null;
    morph(old, nw);
    if (nw._val !== undefined && old.value !== nw._val) old.value = nw._val;
  }
  function same(a, b) {
    return a.nodeType === b.nodeType && (a.nodeType !== 1 || (a.localName === b.localName && a.namespaceURI === b.namespaceURI));
  }
  function morph(op, np) {
    const oc = Array.from(op.childNodes), nc = Array.from(np.childNodes);
    const n = Math.max(oc.length, nc.length);
    for (let i = 0; i < n; i++) {
      const o = oc[i], w = nc[i];
      if (!w) { op.removeChild(o); continue; }
      if (!o) { op.appendChild(w); continue; }
      if (!same(o, w)) { op.replaceChild(w, o); continue; }
      if (o.nodeType === 3) { if (o.nodeValue !== w.nodeValue) o.nodeValue = w.nodeValue; }
      else sync(o, w);
    }
  }

  window.DCMount = function (Cls, tplId, rootId) {
    const tpl = document.getElementById(tplId);
    const root = document.getElementById(rootId);
    const comp = new Cls({});
    comp._render = () => {
      const vals = comp.renderVals();
      const frag = document.createElement('div');
      for (const c of Array.from(tpl.content.childNodes)) build(c, vals, frag, document);
      morph(root, frag);
    };
    comp._render();
    if (comp.componentDidMount) comp.componentDidMount();
  };
})();
