/**
 * javascript.js — Chicken Revolt helpers
 * Mirrors the professor's sample: O(), S(), C() utility functions
 */

/**
 * O(id) — shorthand for document.getElementById()
 */
function O(id) {
  return document.getElementById(id);
}

/**
 * S(id, value) — set the display style of an element
 * e.g. S("myDiv", "none")  →  hide it
 *      S("myDiv", "block") →  show it
 */
function S(id, value) {
  var el = O(id);
  if (el) el.style.display = value;
}

/**
 * C(id, className) — remove a CSS class from an element
 * Useful for clearing validation state before applying a new one.
 */
function C(id, className) {
  var el = O(id);
  if (el) el.classList.remove(className);
}
