/**
 * javascript.js — Chicken Revolt helpers (vanilla JS)
 */

/* O(id) — shorthand for document.getElementById() */
function O(id) {
  return document.getElementById(id);
}

/* S(id, value) — set an element's display style (e.g. "none" / "block") */
function S(id, value) {
  var el = O(id);
  if (el) el.style.display = value;
}

/* C(id, className) — remove a CSS class from an element */
function C(id, className) {
  var el = O(id);
  if (el) el.classList.remove(className);
}

/* crEscape(text) — escape a string for safe insertion as HTML text */
function crEscape(text) {
  var d = document.createElement("div");
  d.textContent = text == null ? "" : String(text);
  return d.innerHTML;
}

/* crFadeRemove(el) — fade an element out, then remove it from the DOM */
function crFadeRemove(el) {
  if (!el) return;
  el.style.transition = "opacity .15s";
  el.style.opacity = "0";
  setTimeout(function () { el.remove(); }, 160);
}

/* crCsrfToken() — read the CSRF token rendered into the page <meta> tag */
function crCsrfToken() {
  var m = document.querySelector('meta[name="csrf-token"]');
  return m ? m.getAttribute("content") : "";
}

/**
 * crRequest(url, method) — fetch JSON from an endpoint, tagging the request
 * as AJAX so the Flask backend returns JSON (wants_json()).
 */
function crRequest(url, method) {
  return fetch(url, {
    method: method || "GET",
    headers: {
      "X-Requested-With": "XMLHttpRequest",
      "X-CSRFToken": crCsrfToken()
    }
  }).then(function (r) { return r.json(); });
}

/**
 * crPostForm(url, formEl) — POST a form's fields (url-encoded) via AJAX and
 * return the parsed JSON response.
 */
function crPostForm(url, formEl) {
  return fetch(url, {
    method: "POST",
    headers: {
      "X-Requested-With": "XMLHttpRequest",
      "X-CSRFToken": crCsrfToken()
    },
    body: new URLSearchParams(new FormData(formEl))
  }).then(function (r) { return r.json(); });
}

/**
 * crRelativeTime(epochSeconds) — friendly relative time string.
 */
function crRelativeTime(epochSeconds) {
  var diff = Math.floor(Date.now() / 1000) - epochSeconds;
  if (diff < 0)       diff = 0;
  if (diff < 60)      return "just now";
  if (diff < 3600)    return Math.floor(diff / 60) + "m ago";
  if (diff < 86400)   return Math.floor(diff / 3600) + "h ago";
  if (diff < 604800)  return Math.floor(diff / 86400) + "d ago";
  var d = new Date(epochSeconds * 1000);
  var opts = { month: "short", day: "numeric" };
  if (d.getFullYear() !== new Date().getFullYear()) opts.year = "numeric";
  return d.toLocaleDateString(undefined, opts);
}

/* Enhance every [data-ts] element into relative time, full date in tooltip. */
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("[data-ts]").forEach(function (el) {
    var ts = parseInt(el.getAttribute("data-ts"), 10);
    if (!isNaN(ts)) {
      el.textContent = crRelativeTime(ts);
      el.title = new Date(ts * 1000).toLocaleString();
    }
  });
});
