/* Structured data for search engines and AI answers (schema.org JSON-LD).
   Everything here is worked out from data/site.js — hours, closures, address, phone, events —
   so what search engines are told can't differ from what the pages show.
   Volunteers never edit this file. Each page that carries structured data also keeps a copy
   in its <head> for readers without JavaScript: tools/apply_schema.py writes that copy with
   this same code, and tools/check.py fails when it is out of date. */
(function () {
  var BASE = "https://harmonymuseum.org/";
  var DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

  /* "1–4 p.m." -> ["13:00", "16:00"];  "10 a.m. – 6 p.m." -> ["10:00", "18:00"].
     A start with no a.m./p.m. takes the end's. Anything else -> null (check.py reports it). */
  function clock(range) {
    var m = /^\s*(\d{1,2})(?::(\d\d))?\s*(a\.m\.|p\.m\.)?\s*[–-]\s*(\d{1,2})(?::(\d\d))?\s*(a\.m\.|p\.m\.)\s*$/.exec(range || "");
    if (!m) return null;
    function t(h, min, mer) {
      h = (+h % 12) + (mer === "p.m." ? 12 : 0);
      return (h < 10 ? "0" : "") + h + ":" + (min || "00");
    }
    return [t(m[1], m[2], m[3] || m[6]), t(m[4], m[5], m[6])];
  }

  /* Harmony is on Eastern time: daylight time runs from the second Sunday of March
     to the first Sunday of November. */
  function offset(date) {
    var y = +date.slice(0, 4);
    function sunday(month, nth) {
      var d = 1 + (7 - new Date(Date.UTC(y, month, 1)).getUTCDay()) % 7 + 7 * (nth - 1);
      return y + "-" + (month < 9 ? "0" : "") + (month + 1) + "-" + (d < 10 ? "0" : "") + d;
    }
    return date >= sunday(2, 2) && date < sunday(10, 1) ? "-04:00" : "-05:00";
  }

  function address(S) {
    var m = /^(.+?),\s*([^,]+),\s*([A-Z]{2})\s+(\d{5})$/.exec(S.contact.address || "");
    if (!m) return null;
    return { "@type": "PostalAddress", streetAddress: m[1], addressLocality: m[2],
             addressRegion: m[3], postalCode: m[4], addressCountry: "US" };
  }

  function museum(S) {
    var H = S.hours, C = S.contact, hrs = clock(H.hoursShort), out = {
      "@context": "https://schema.org",
      "@type": "Museum",
      "@id": BASE + "#museum",
      name: "Harmony Museum",
      url: BASE,
      description: H.note,
      telephone: C.phoneHref.replace(/^tel:/, ""),
      email: C.email,
      address: address(S)
    };
    var same = [];
    if (C.instagram) same.push("https://www.instagram.com/" + C.instagram + "/");
    if (C.facebook) same.push(C.facebook);
    if (same.length) out.sameAs = same;
    if (hrs) {
      out.openingHoursSpecification = [{
        "@type": "OpeningHoursSpecification",
        dayOfWeek: DAYS.filter(function (d, i) { return H.closedDays.indexOf(i) < 0; }),
        opens: hrs[0], closes: hrs[1]
      }];
    }
    /* Dated closures. A record with a `label` (e.g. "No tours") is not a full closure, so it is left out. */
    var shut = (S.closures || []).filter(function (c) { return !c.label; }).map(function (c) {
      return { "@type": "OpeningHoursSpecification", validFrom: c.start, validThrough: c.end,
               opens: "00:00", closes: "00:00" };
    });
    if (shut.length) out.specialOpeningHoursSpecification = shut;
    return out;
  }

  function events(S) {
    /* Undated ("TBD") events are left out: search engines need a real date. */
    var a = address(S), list = (S.events || []).filter(function (e) { return e.date !== "TBD"; }).map(function (e) {
      var t = clock(e.time), z = offset(e.date), ev = {
        "@type": "Event",
        name: e.title,
        startDate: t ? e.date + "T" + t[0] + ":00" + z : e.date,
        eventStatus: "https://schema.org/EventScheduled",
        eventAttendanceMode: "https://schema.org/OfflineEventAttendanceMode",
        location: {
          "@type": "Place", name: e.where || "Harmony Museum",
          address: a && { "@type": "PostalAddress", addressLocality: a.addressLocality,
                          addressRegion: a.addressRegion, postalCode: a.postalCode, addressCountry: "US" }
        },
        organizer: { "@type": "Organization", name: "Harmony Museum", url: BASE }
      };
      if (t) ev.endDate = e.date + "T" + t[1] + ":00" + z;
      if (e.note) ev.description = e.note;
      if (e.link) ev.url = BASE + e.link;
      if (e.tickets) ev.offers = { "@type": "Offer", url: e.tickets };
      return ev;
    });
    return list.length ? { "@context": "https://schema.org", "@graph": list } : null;
  }

  /* Which page carries what. */
  var PAGES = { "index.html": museum, "news.html": events };
  function build(S, page) { return PAGES[page] ? PAGES[page](S) : null; }
  /* "<" is escaped so the text can never close its own <script> tag. */
  function text(data) { return JSON.stringify(data, null, 1).replace(/</g, "\\u003c"); }

  if (typeof module !== "undefined" && module.exports) {       /* tools/apply_schema.py, via node */
    module.exports = { build: build, text: text, pages: Object.keys(PAGES), clock: clock };
    return;
  }
  var S = window.SITE, el = document.getElementById("schema");
  if (!S || !el) return;
  var page = location.pathname.split("/").pop() || "index.html";
  if (page.indexOf(".") < 0) page += ".html";
  var data = build(S, page);
  if (data) el.textContent = text(data);
})();
