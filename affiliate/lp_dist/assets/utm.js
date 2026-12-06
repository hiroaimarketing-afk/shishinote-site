(function () {
  "use strict";

  var ALLOWED_UTM_KEYS = [
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_content",
    "utm_term"
  ];

  function sanitizeUtmValue(raw) {
    if (typeof raw !== "string") {
      return "";
    }
    return raw.trim().replace(/[^A-Za-z0-9._-]/g, "").slice(0, 120);
  }

  function collectIncomingUtm(searchString) {
    var collected = {};
    var params = new URLSearchParams(searchString || "");
    for (var i = 0; i < ALLOWED_UTM_KEYS.length; i++) {
      var key = ALLOWED_UTM_KEYS[i];
      if (params.has(key)) {
        var clean = sanitizeUtmValue(params.get(key) || "");
        if (clean) {
          collected[key] = clean;
        }
      }
    }
    return collected;
  }

  function applyUtmToUrl(rawHref, utmParams, baseHref) {
    if (!rawHref || typeof rawHref !== "string") {
      return rawHref;
    }
    var trimmed = rawHref.trim();
    if (!trimmed || trimmed.charAt(0) === "#") {
      return rawHref;
    }
    var url;
    try {
      url = new URL(trimmed, baseHref || window.location.href);
    } catch (_err) {
      return rawHref;
    }
    if (url.protocol !== "https:" && url.protocol !== "http:") {
      return rawHref;
    }
    for (var i = 0; i < ALLOWED_UTM_KEYS.length; i++) {
      var key = ALLOWED_UTM_KEYS[i];
      if (Object.prototype.hasOwnProperty.call(utmParams, key) && utmParams[key]) {
        url.searchParams.set(key, utmParams[key]);
      }
    }
    return url.toString();
  }

  function propagateUtmLinks() {
    var utmParams = collectIncomingUtm(window.location.search);
    var keys = Object.keys(utmParams);
    if (keys.length === 0) {
      return;
    }
    var selector = 'a[data-cta-link="true"], a[data-utm-passthrough="true"]';
    var links = document.querySelectorAll(selector);
    for (var i = 0; i < links.length; i++) {
      var anchor = links[i];
      var originalHref = anchor.getAttribute("href");
      var updatedHref = applyUtmToUrl(originalHref, utmParams, window.location.href);
      if (updatedHref && updatedHref !== originalHref) {
        anchor.setAttribute("href", updatedHref);
        anchor.setAttribute("data-utm-applied", "true");
      }
    }
  }

  window.LP_UTM = {
    ALLOWED_UTM_KEYS: ALLOWED_UTM_KEYS,
    sanitizeUtmValue: sanitizeUtmValue,
    collectIncomingUtm: collectIncomingUtm,
    applyUtmToUrl: applyUtmToUrl,
    propagateUtmLinks: propagateUtmLinks
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", propagateUtmLinks);
  } else {
    propagateUtmLinks();
  }
})();
