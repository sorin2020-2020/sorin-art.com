// Cookie consent for Google Analytics.
// Analytics only loads after the visitor clicks "Accept" (window.loadGA is defined in each page's <head>).
// The choice is kept in localStorage under "sa-consent": "granted" or "denied".
// Any element with data-consent-open (the footer's "Cookie settings") reopens the banner.
(function () {
  "use strict";
  var KEY = "sa-consent";

  function get() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function set(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }

  // Remove Google Analytics cookies (_ga, _ga_XXXX) on this host and on .sorin-art.com
  function clearGA() {
    var host = location.hostname, parts = host.split("."), domains = ["", host];
    if (parts.length > 1) domains.push("." + parts.slice(-2).join("."));
    document.cookie.split(";").forEach(function (c) {
      var name = c.split("=")[0].trim();
      if (!/^_ga/.test(name)) return;
      domains.forEach(function (d) {
        document.cookie = name + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/" + (d ? "; domain=" + d : "");
      });
    });
  }

  var css =
    ".consent{position:fixed;z-index:1000;left:var(--gutter,16px);right:var(--gutter,16px);bottom:var(--gutter,16px);" +
    "max-width:34rem;margin-left:auto;background:var(--paper,#ecedef);color:var(--ink,#000);border:1px solid var(--ink,#000);" +
    "padding:18px 20px;font:inherit;font-size:var(--step--1,0.875rem);line-height:1.45;box-shadow:0 6px 24px rgba(0,0,0,.12)}" +
    ".consent p{margin:0 0 14px}" +
    ".consent-actions{display:flex;gap:10px;flex-wrap:wrap}" +
    ".consent button{font:inherit;font-weight:600;padding:10px 16px;cursor:pointer;border:1px solid var(--ink,#000)}" +
    ".consent .c-yes{background:var(--ink,#000);color:var(--paper,#ecedef)}" +
    ".consent .c-no{background:transparent;color:var(--ink,#000)}" +
    ".consent button:hover{background:var(--signal,#1f2bff);border-color:var(--signal,#1f2bff);color:var(--on-signal,#fff)}" +
    ".consent button:focus-visible,[data-consent-open]:focus-visible{outline:2px solid var(--signal,#1f2bff);outline-offset:2px}" +
    "[data-consent-open]{background:none;border:0;padding:0;font:inherit;color:inherit;text-decoration:underline;cursor:pointer}";
  var st = document.createElement("style");
  st.textContent = css;
  document.head.appendChild(st);

  var box = null;
  function close() { if (box) { box.remove(); box = null; } }

  function show() {
    if (box) return;
    box = document.createElement("div");
    box.className = "consent";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", "Cookie settings");
    box.innerHTML =
      "<p>May I count your visit with Google Analytics? It uses cookies to tell me which works people look at. " +
      "Nothing is loaded unless you accept, and you can change this any time under \u201cCookie settings\u201d at the bottom of the page.</p>" +
      "<div class=\"consent-actions\"><button type=\"button\" class=\"c-yes\">Accept</button>" +
      "<button type=\"button\" class=\"c-no\">Decline</button></div>";
    document.body.appendChild(box);
    box.querySelector(".c-yes").addEventListener("click", function () {
      set("granted"); close();
      if (window.loadGA) window.loadGA();
    });
    box.querySelector(".c-no").addEventListener("click", function () {
      var was = get();
      set("denied"); close(); clearGA();
      if (was === "granted" && window.gaLoaded) location.reload(); // unload the running Analytics script
    });
  }

  document.addEventListener("click", function (ev) {
    var t = ev.target.closest && ev.target.closest("[data-consent-open]");
    if (t) { ev.preventDefault(); show(); }
  });

  if (!get()) show();
})();
