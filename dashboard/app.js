(function () {
  "use strict";
  var DASH = "\u2014";
  var MASK = "$\u2022\u2022\u2022";
  var TZ = "America/New_York";
  var CIRC = 2 * Math.PI * 46;
  var state = {
    cfg: null,
    usage: null,
    cash: null,
    dues: null,
    projects: null,
    health: null,
    weather: null,
    events: null,
    render: null,
    playing: null,
    hero: 0,
    privacy: false,
    nightLock: null,
    tick: 0,
    slide: 0
  };

  function el(id) { return document.getElementById(id); }

  function defaults() {
    return {
      city: "Your City",
      lat: 40.7128,
      lon: -74.0060,
      night_start: "23:00",
      night_end: "07:00",
      privacy: false,
      addons: ["render_watch", "gpu_health", "countdown_takeover", "holiday_skins", "now_playing", "moon"]
    };
  }

  function addon(name) {
    var list = (state.cfg && state.cfg.addons) || [];
    return list.indexOf(name) !== -1;
  }

  function parseConfig(text) {
    var cfg = defaults();
    if (!text) return cfg;
    text.split(/\n/).forEach(function (line) {
      var raw = line.split("#")[0].trim();
      if (!raw || raw.indexOf("=") < 0) return;
      var key = raw.slice(0, raw.indexOf("=")).trim();
      var val = raw.slice(raw.indexOf("=") + 1).trim();
      if (key === "addons") {
        var names = val.match(/[A-Za-z0-9_]+/g) || [];
        cfg.addons = names;
        return;
      }
      val = val.replace(/^"|"$/g, "");
      if (key === "lat" || key === "lon") {
        var n = parseFloat(val);
        if (!isNaN(n)) cfg[key] = n;
      } else if (key === "privacy") {
        cfg.privacy = val === "true";
      } else if (key === "city" || key === "night_start" || key === "night_end" || key === "tz") {
        cfg[key] = val;
      }
    });
    return cfg;
  }

  function loadJSON(url) {
    return fetch(url, { cache: "no-store" }).then(function (r) {
      if (!r.ok) return null;
      return r.json().catch(function () { return null; });
    }).catch(function () { return null; });
  }

  function loadText(url) {
    return fetch(url, { cache: "no-store" }).then(function (r) {
      if (!r.ok) return "";
      return r.text();
    }).catch(function () { return ""; });
  }

  function bag(date, opts) {
    var out = {};
    new Intl.DateTimeFormat("en-US", opts).formatToParts(date).forEach(function (p) {
      out[p.type] = p.value;
    });
    return out;
  }

  function ny(date) {
    return bag(date, {
      timeZone: TZ,
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
      weekday: "short",
      month: "short",
      day: "numeric"
    });
  }

  function nyMinutes(date) {
    var p = bag(date, { timeZone: TZ, hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
    return (+p.hour) * 60 + (+p.minute);
  }

  function nyYMD(date) {
    var p = bag(date, { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" });
    return p.year + "-" + p.month + "-" + p.day;
  }

  function nyMonthDay(date) {
    var p = bag(date, { timeZone: TZ, month: "numeric", day: "numeric" });
    return { month: +p.month, day: +p.day };
  }

  function toMins(hhmm) {
    var m = /^(\d{1,2}):(\d{2})$/.exec(hhmm || "");
    if (!m) return 0;
    return (+m[1]) * 60 + (+m[2]);
  }

  function inWindow(start, end, date) {
    var mins = nyMinutes(date);
    var a = toMins(start);
    var b = toMins(end);
    if (a === b) return false;
    if (a < b) return mins >= a && mins < b;
    return mins >= a || mins < b;
  }

  function clockText(date) {
    var p = ny(date);
    return p.hour + ":" + p.minute + " " + p.dayPeriod;
  }

  function dateText(date) {
    var p = ny(date);
    return (p.weekday + " " + p.month + " " + p.day).toUpperCase();
  }

  function dayOffset(due, now) {
    if (!due) return null;
    var a = Date.parse(nyYMD(now) + "T00:00:00Z");
    var b = Date.parse(String(due).slice(0, 10) + "T00:00:00Z");
    if (isNaN(a) || isNaN(b)) return null;
    return Math.round((b - a) / 86400000);
  }

  function relPhrase(days) {
    if (days === null || days === undefined) return DASH;
    if (days === 0) return "today";
    if (days === 1) return "tomorrow";
    if (days === -1) return "yesterday";
    if (days > 1) return "in " + days + " days";
    return Math.abs(days) + " days ago";
  }

  function dueLabel(iso) {
    if (!iso) return "";
    var d = new Date(String(iso).slice(0, 10) + "T12:00:00Z");
    if (isNaN(d.getTime())) return "";
    var p = bag(d, { timeZone: "UTC", weekday: "short", month: "short", day: "numeric" });
    return p.weekday + " " + p.month + " " + p.day;
  }

  function money(n) {
    if (state.privacy) return MASK;
    if (n === null || n === undefined || n === "") return DASH;
    var v = Number(n);
    if (!isFinite(v)) return DASH;
    var sign = v < 0 ? "-" : "";
    var parts = Math.abs(v).toFixed(2).split(".");
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    return sign + "$" + parts[0] + "." + parts[1];
  }

  function ageHours(iso) {
    if (!iso) return null;
    var t;
    if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) t = Date.parse(iso + "T00:00:00Z");
    else t = Date.parse(iso);
    if (isNaN(t)) return null;
    return (Date.now() - t) / 3600000;
  }

  function dotClass(hours) {
    if (hours === null || hours === undefined) return "grey";
    if (hours < 1) return "green";
    if (hours <= 12) return "amber";
    return "grey";
  }

  function ageText(hours) {
    if (hours === null || hours === undefined) return "";
    if (hours < 0) hours = 0;
    if (hours < 1) return Math.max(1, Math.round(hours * 60)) + "m";
    if (hours < 48) return Math.round(hours) + "h";
    return Math.round(hours / 24) + "d";
  }

  function fresh(hours) {
    return '<i class="pip ' + dotClass(hours) + '"></i><span class="age">' + ageText(hours) + "</span>";
  }

  function itemsOf(file) {
    if (!file || !file.items || !file.items.length) return [];
    return file.items;
  }

  function dues() {
    return itemsOf(state.dues).filter(function (item) { return item && item.due; }).slice().sort(function (a, b) {
      return String(a.due).localeCompare(String(b.due));
    });
  }

  // Bills still due, earliest first. If every bill is already past, keep only the most recent one.
  function upcomingDues(now) {
    var list = dues();
    if (!list.length) return [];
    var start = list.length - 1;
    for (var i = 0; i < list.length; i++) {
      var days = dayOffset(list[i].due, now);
      if (days !== null && days >= 0) {
        start = i;
        break;
      }
    }
    return list.slice(start);
  }

  function isNight(now) {
    if (state.nightLock === true) return true;
    if (state.nightLock === false) return false;
    var cfg = state.cfg || defaults();
    return inWindow(cfg.night_start, cfg.night_end, now);
  }

  function moonName(date) {
    var synodic = 29.53058867;
    var known = Date.UTC(2000, 0, 6, 18, 14, 0);
    var days = (date.getTime() - known) / 86400000;
    var phase = ((days % synodic) + synodic) % synodic;
    var names = ["New", "Waxing", "First", "Gibbous", "Full", "Waning", "Last", "Crescent"];
    return names[Math.round(phase / synodic * 8) % 8];
  }

  function dayOfYear(year, month, day) {
    var dt = Date.UTC(year, month - 1, day);
    var start = Date.UTC(year, 0, 1);
    return Math.floor((dt - start) / 86400000) + 1;
  }

  function applyZone(cfg) {
    var name = (cfg && cfg.tz) || "America/New_York";
    try {
      new Intl.DateTimeFormat("en-US", { timeZone: name }).format(0);
      TZ = name;
    } catch (err) {
      TZ = "America/New_York";
    }
  }

  function sunTimes(lat, lon, date) {
    if (typeof lat !== "number" || typeof lon !== "number") return null;
    if (!isFinite(lat) || !isFinite(lon)) return null;
    if (Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
    var ymd = nyYMD(date).split("-");
    var year = +ymd[0];
    var month = +ymd[1];
    var day = +ymd[2];
    var n = dayOfYear(year, month, day);
    var lngHour = lon / 15;
    function calc(rising) {
      var t = n + ((rising ? 6 : 18) - lngHour) / 24;
      var M = (0.9856 * t) - 3.289;
      var Mr = M * Math.PI / 180;
      var L = (M + (1.916 * Math.sin(Mr)) + (0.020 * Math.sin(2 * Mr)) + 282.634) % 360;
      if (L < 0) L += 360;
      var Lr = L * Math.PI / 180;
      var RA = Math.atan(0.91764 * Math.tan(Lr)) * 180 / Math.PI;
      RA = ((RA % 360) + 360) % 360;
      var Lq = Math.floor(L / 90) * 90;
      var RAq = Math.floor(RA / 90) * 90;
      RA = (RA + (Lq - RAq)) / 15;
      var sinDec = 0.39782 * Math.sin(Lr);
      var cosDec = Math.cos(Math.asin(sinDec));
      var cosH = (Math.cos(90.833 * Math.PI / 180) - (sinDec * Math.sin(lat * Math.PI / 180))) / (cosDec * Math.cos(lat * Math.PI / 180));
      if (cosH > 1 || cosH < -1 || !isFinite(cosH)) return null;
      var H = Math.acos(cosH) * 180 / Math.PI;
      if (rising) H = 360 - H;
      H = H / 15;
      var UT = (H + RA - (0.06571 * t) - 6.622 - lngHour) % 24;
      if (UT < 0) UT += 24;
      var hours = Math.floor(UT);
      var mins = Math.round((UT - hours) * 60);
      if (mins === 60) { hours += 1; mins = 0; }
      return new Date(Date.UTC(year, month - 1, day, hours, mins, 0));
    }
    var rise = calc(true);
    var set = calc(false);
    if (!rise || !set) return null;
    return { rise: rise, set: set };
  }

  function hm(date) {
    if (!date || isNaN(date.getTime())) return "";
    var p = ny(date);
    return p.hour + ":" + p.minute + " " + p.dayPeriod;
  }

  function shortHm(date) {
    if (!date || isNaN(date.getTime())) return "";
    var p = ny(date);
    var ap = String(p.dayPeriod || "").slice(0, 1).toLowerCase();
    return p.hour + ":" + p.minute + ap;
  }

  function weatherBits(now) {
    var w = state.weather || {};
    var parts = [];
    if (w.temp_f === 0 || w.temp_f) parts.push(Math.round(w.temp_f) + "\u00B0");
    if ((w.high_f === 0 || w.high_f) && (w.low_f === 0 || w.low_f)) {
      parts.push(Math.round(w.low_f) + "-" + Math.round(w.high_f));
    }
    if (addon("moon")) {
      parts.push(moonName(now));
      var cfg = state.cfg || defaults();
      var sun = sunTimes(cfg.lat, cfg.lon, now);
      if (sun) parts.push(shortHm(sun.rise) + " " + shortHm(sun.set));
    }
    return parts.length ? parts.join("  ") : DASH;
  }

  function weatherIcon(code) {
    if (code === null || code === undefined) return "";
    if (code === 0) {
      return '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4" fill="currentColor"/><path stroke="currentColor" stroke-width="1.6" d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/></svg>';
    }
    return '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M7 16h10a4 4 0 0 0 .4-8 6 6 0 0 0-11.5-1.6A4 4 0 0 0 7 16z"/></svg>';
  }

  function applyShift() {
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      el("app").style.transform = "none";
      return;
    }
    var spots = [[0, 0], [4, 2], [-4, 0], [2, -4], [-2, 4], [4, -2], [-4, 2], [0, 4]];
    var i = Math.floor(Date.now() / 600000) % spots.length;
    var s = spots[i];
    el("app").style.transform = "translate(" + s[0] + "px," + s[1] + "px)";
  }

  function paintClock(now) {
    var c = clockText(now);
    var p = ny(now);
    el("clock").textContent = c;
    el("date").textContent = dateText(now);
    el("nclock").textContent = c;
    el("ndate").textContent = p.weekday + " " + p.month + " " + p.day;
  }

  function paintHero(now) {
    var list = upcomingDues(now);
    var count = Math.min(3, list.length);
    if (!count) {
      el("due-name").textContent = DASH;
      el("due-when").textContent = DASH;
      el("due-when").className = "hero-num when";
      el("due-meta").textContent = DASH;
      el("due-then").textContent = DASH;
      el("nnext").textContent = DASH;
      return;
    }
    if (state.hero >= count) state.hero = 0;
    var item = list[state.hero];
    var days = dayOffset(item.due, now);
    var phrase = relPhrase(days);
    el("due-name").textContent = item.name || "Bill";
    el("due-when").textContent = phrase;
    el("due-when").className = "hero-num when" + (days !== null && days <= 1 ? " hot" : days !== null && days <= 3 ? " soon" : "");
    var meta = money(item.amount);
    var label = dueLabel(item.due);
    el("due-meta").textContent = label ? meta + "  " + label : meta;
    var nxt = list[state.hero + 1] || (count > 1 ? list[0] : null);
    if (state.hero + 1 >= list.length) nxt = null;
    if (!nxt) el("due-then").textContent = DASH;
    else el("due-then").textContent = "then: " + (nxt.name || "Bill") + " " + money(nxt.amount) + "  " + dueLabel(nxt.due);
    el("nnext").textContent = (item.name || "Bill") + "  " + phrase;
  }

  function paintUsage(now) {
    var u = state.usage;
    var hours = u ? ageHours(u.updated_at) : null;
    el("udot").innerHTML = fresh(hours);
    var pct = u && u.pct !== null && u.pct !== undefined ? Number(u.pct) : null;
    el("pct").textContent = pct === null || !isFinite(pct) ? DASH : (Math.round(pct * 10) / 10) + "%";
    var ring = el("ring");
    var shown = pct === null || !isFinite(pct) ? 0 : Math.max(0, Math.min(100, pct));
    ring.setAttribute("stroke-dasharray", String(CIRC));
    ring.setAttribute("stroke-dashoffset", String(CIRC * (1 - shown / 100)));
    if (!u || !u.resets_at) {
      el("reset").textContent = DASH;
      el("pace").textContent = DASH;
      return;
    }
    var reset = new Date(u.resets_at);
    el("reset").textContent = "resets " + dueLabel(nyYMD(reset)) + "  " + hm(reset);
    var start = u.cycle_start ? Date.parse(u.cycle_start) : NaN;
    var end = Date.parse(u.resets_at);
    if (!isFinite(start) || !isFinite(end) || end <= start || pct === null) {
      el("pace").textContent = DASH;
      return;
    }
    var elapsed = (now.getTime() - start) / (end - start) * 100;
    var diff = pct - elapsed;
    var pace = diff > 5 ? "burning" : diff < -5 ? "on track" : "even";
    el("pace").textContent = "pace: " + pace;
    el("pace").className = "body pace" + (pace === "burning" ? " hot" : "");
  }

  function paintCash(now) {
    var c = state.cash;
    var hours = c ? ageHours(c.as_of || c.updated_at) : null;
    el("cdot").innerHTML = fresh(hours);
    var bal = c ? c.balance : null;
    el("bal").textContent = money(bal);
    var old = hours !== null && hours > 12 && bal !== null && bal !== undefined;
    el("bal").className = "num" + (old ? " stale-num" : "");
    if (old && c.as_of) el("asof").textContent = "as of " + dueLabel(c.as_of);
    else el("asof").textContent = "";
    el("floor").textContent = "floor " + (c && c.floor !== null && c.floor !== undefined ? money(c.floor) : DASH);
    var payDays = c && c.payday ? dayOffset(c.payday, now) : null;
    el("payday").textContent = "payday " + (c && c.payday ? dueLabel(c.payday) : DASH);
    var run = el("run");
    if (state.privacy || bal === null || bal === undefined || !c || c.floor === null || c.floor === undefined) {
      run.style.width = "0%";
    } else {
      var cushion = Number(bal) - Number(c.floor);
      var scale = Math.max(Number(c.floor) || 1, 1);
      var pct = Math.max(0, Math.min(100, cushion / scale * 100));
      run.style.width = pct + "%";
    }
    el("run-cap").textContent = payDays === null ? "" : (payDays === 0 ? "payday today" : relPhrase(payDays));
  }

  function paintStrip(now) {
    var strip = el("strip");
    var html = "";
    var today = nyYMD(now);
    var list = dues();
    var events = itemsOf(state.events);
    var pay = state.cash && state.cash.payday ? String(state.cash.payday).slice(0, 10) : "";
    for (var i = 0; i < 14; i++) {
      var day = new Date(Date.parse(today + "T00:00:00Z") + i * 86400000);
      var iso = day.toISOString().slice(0, 10);
      var marks = "";
      list.forEach(function (item) {
        if (String(item.due).slice(0, 10) === iso) marks += '<i class="mark bill" role="img" aria-label="Bill due"></i>';
      });
      if (pay === iso) marks += '<i class="mark pay" role="img" aria-label="Payday"></i>';
      events.forEach(function (ev) {
        if (ev.at && String(ev.at).slice(0, 10) === iso) marks += '<i class="mark release" role="img" aria-label="Release"></i>';
      });
      html += '<div class="day' + (i === 0 ? " today" : "") + '" aria-label="' + iso + (i === 0 ? ", today" : "") + '"><div class="dots-col">' + marks + '</div><i class="tick" aria-hidden="true"></i><span class="daynum">' + iso.slice(8) + "</span></div>";
    }
    strip.innerHTML = html;
  }

  function paintReleases(now) {
    var box = el("rel-list");
    var events = itemsOf(state.events).filter(function (ev) { return ev && ev.at; }).slice().sort(function (a, b) {
      return String(a.at).localeCompare(String(b.at));
    });
    var html = "";
    var shown = 0;
    events.forEach(function (ev) {
      var days = dayOffset(ev.at, now);
      if (days === null || days < 0 || shown >= 4) return;
      shown += 1;
      var phrase = days === 0 ? "today" : days === 1 ? "1 day" : days + " days";
      html += '<p class="rel"><span>' + escapeHtml(ev.name || "Event") + '</span><span class="num">' + phrase + "</span></p>";
    });
    box.innerHTML = html || '<p class="body">' + DASH + "</p>";
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"]/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch];
    });
  }

  function renderActive(now) {
    if (!addon("render_watch") || !state.render || !state.render.job) return false;
    var hours = ageHours(state.render.updated_at);
    if (hours === null || hours > (10 / 60)) return false;
    return true;
  }

  function paintRender() {
    var on = renderActive(new Date());
    el("mid").className = on ? "mid render-on" : "mid";
    if (!on) return;
    var r = state.render;
    el("rjob").textContent = r.job || "";
    var done = Number(r.done) || 0;
    var total = Number(r.total) || 0;
    el("rprog").textContent = total ? done + " / " + total : DASH;
    el("rbar").style.width = total ? Math.max(0, Math.min(100, done / total * 100)) + "%" : "0%";
    if (r.eta_s === 0 || r.eta_s) {
      var mins = Math.round(Number(r.eta_s) / 60);
      el("reta").textContent = mins < 1 ? "under a minute" : mins + " min";
    } else el("reta").textContent = DASH;
    var gpu = r.gpu || {};
    var bits = [];
    if (gpu.temp_c === 0 || gpu.temp_c) bits.push(Math.round(gpu.temp_c) + " C");
    if (gpu.util === 0 || gpu.util) bits.push(Math.round(gpu.util) + "%");
    if (gpu.vram_mb === 0 || gpu.vram_mb) bits.push(Math.round(gpu.vram_mb / 1024) + " GB");
    el("rgpu").textContent = bits.length ? bits.join("  ") : DASH;
    var img = el("rthumb");
    if (r.thumb) {
      img.hidden = false;
      img.style.display = "block";
      img.alt = r.job ? String(r.job) + " preview" : "Render preview";
      if (img.getAttribute("src") !== r.thumb) img.src = r.thumb;
      img.onerror = function () {
        img.style.display = "none";
        img.alt = "";
      };
    } else {
      img.style.display = "none";
      img.alt = "";
      img.removeAttribute("src");
    }
  }

  function phrases(now) {
    var rows = [];
    if (!state.privacy) {
      itemsOf(state.projects).forEach(function (item) {
        if (!item) return;
        var name = item.name || "Note";
        var status = item.status || "";
        rows.push({ text: status ? name + ": " + status : name, warn: false });
      });
    }
    if (addon("now_playing") && state.playing && (state.playing.title || state.playing.artist)) {
      var hours = ageHours(state.playing.updated_at);
      if (hours !== null && hours <= 0.25) {
        var who = [state.playing.artist, state.playing.title].filter(Boolean).join(" - ");
        rows.push({ text: "Playing: " + who, warn: false });
      }
    }
    if (addon("gpu_health") && state.health) {
      var h = state.health;
      var bits = [];
      if (h.gpu_temp_c === 0 || h.gpu_temp_c) bits.push("GPU " + Math.round(h.gpu_temp_c) + "C");
      if (h.gpu_util === 0 || h.gpu_util) bits.push(Math.round(h.gpu_util) + "%");
      if (h.vram_mb === 0 || h.vram_mb) bits.push(Math.round(h.vram_mb / 1024) + "GB");
      if (h.cpu_pct === 0 || h.cpu_pct) bits.push("CPU " + Math.round(h.cpu_pct) + "%");
      if (h.disk_free_gb === 0 || h.disk_free_gb) bits.push((h.disk || "Disk") + " " + h.disk_free_gb + "GB");
      var hot = (h.gpu_temp_c && h.gpu_temp_c > 80) || (h.disk_free_gb !== null && h.disk_free_gb < 50);
      if (!bits.length && (h.gpu_util === 0)) bits.push("GPU idle");
      if (bits.length) rows.push({ text: bits.join("  "), warn: !!hot });
    }
    if (!rows.length) rows.push({ text: DASH, warn: false });
    return rows;
  }

  function paintTicker(now) {
    var rows = phrases(now);
    var row = rows[state.tick % rows.length];
    var node = el("tick");
    node.textContent = row.text;
    node.className = "body" + (row.warn ? " warn" : "");
  }

  function paintTop(now) {
    var uH = state.usage ? ageHours(state.usage.updated_at) : null;
    var cH = state.cash ? ageHours(state.cash.as_of || state.cash.updated_at) : null;
    var pH = state.health ? ageHours(state.health.updated_at) : null;
    function dot(label, hours) {
      var age = ageText(hours);
      return '<span><i class="pip ' + dotClass(hours) + '" aria-hidden="true"></i>' +
        '<span class="sr">' + label + (age ? " " + age : " waiting") + "</span></span>";
    }
    el("topdots").innerHTML = dot("Usage", uH) + dot("Cash", cH) + dot("PC health", pH);
    var host = location.hostname;
    var local = !host || host === "127.0.0.1" || host === "localhost";
    el("chip").textContent = local ? "Local" : "Remote";
    var w = state.weather || {};
    var md = nyMonthDay(now);
    var holiday = addon("holiday_skins") && md.month === 10 && md.day >= 24;
    document.body.classList.toggle("holiday", holiday);
    document.body.classList.toggle("december", addon("holiday_skins") && md.month === 12);
    var motif = holiday
      ? '<svg class="motif" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2.2c.3 1 .2 1.8.1 2.2 1.5-.4 2.9.2 3.6 1.2 1.6-.4 3.3.6 3.3 2.6 0 4.2-3 8.2-7 9.4-4-1.2-7-5.2-7-9.4 0-2 1.7-3 3.3-2.6.7-1 2.1-1.6 3.6-1.2-.1-.4-.2-1.2.1-2.2z"/></svg>'
      : "";
    el("weather").innerHTML = escapeHtml(weatherBits(now)) + motif + weatherIcon(w.code);
    el("nweather").textContent = weatherBits(now);
  }

  function paintTakeover(now) {
    document.body.classList.remove("takeover");
    el("next").classList.remove("take-art");
    el("next").style.backgroundImage = "";
    if (!addon("countdown_takeover")) return;
    var hit = null;
    itemsOf(state.events).forEach(function (ev) {
      if (!ev || !ev.takeover || !ev.at) return;
      if (dayOffset(ev.at, now) === 0) hit = ev;
    });
    if (!hit) return;
    document.body.classList.add("takeover");
    el("take-name").textContent = hit.name || "Release";
    var end = Date.parse(hit.at);
    var left = Math.max(0, Math.floor((end - now.getTime()) / 1000));
    var h = Math.floor(left / 3600);
    var m = Math.floor((left % 3600) / 60);
    var s = left % 60;
    function pad(n) { return n < 10 ? "0" + n : "" + n; }
    el("take-clock").textContent = pad(h) + ":" + pad(m) + ":" + pad(s);
    if (hit.art) {
      el("next").classList.add("take-art");
      el("next").style.backgroundImage = 'url("' + String(hit.art).replace(/"/g, "") + '")';
    }
  }

  function paint() {
    var now = new Date();
    document.body.classList.toggle("night", isNight(now));
    document.body.classList.toggle("privacy", !!state.privacy);
    paintClock(now);
    paintTop(now);
    paintHero(now);
    paintUsage(now);
    paintCash(now);
    paintStrip(now);
    paintReleases(now);
    paintRender();
    paintTicker(now);
    paintTakeover(now);
    if (document.title !== "Desk") document.title = "Desk";
  }

  function safePaint() {
    try { paint(); }
    catch (err) { document.title = "Desk error"; }
  }

  function refresh() {
    return Promise.all([
      loadText("config.toml").then(function (text) {
        var cfg = parseConfig(text);
        applyZone(cfg);
        // Keep a privacy request already set from the page address.
        // Later refreshes leave the P key toggle alone.
        if (!state.cfg && !state.privacy) state.privacy = !!cfg.privacy;
        state.cfg = cfg;
      }),
      loadJSON("data/usage.json").then(function (v) { state.usage = v; }),
      loadJSON("data/cash.json").then(function (v) { state.cash = v; }),
      loadJSON("data/dues.json").then(function (v) { state.dues = v; }),
      loadJSON("data/projects.json").then(function (v) { state.projects = v; }),
      loadJSON("data/health.json").then(function (v) { state.health = v; }),
      loadJSON("data/weather.json").then(function (v) { state.weather = v; }),
      loadJSON("data/events.json").then(function (v) { state.events = v; }),
      loadJSON("data/render-status.json").then(function (v) { state.render = v; }),
      loadJSON("data/now-playing.json").then(function (v) { state.playing = v; })
    ]).then(safePaint, safePaint);
  }

  function wire() {
    var params = new URLSearchParams(location.search);
    var mode = params.get("mode");
    if (mode === "night") state.nightLock = true;
    if (mode === "day") state.nightLock = false;
    if (mode === "privacy") state.privacy = true;
    function toggleNight() {
      state.nightLock = !isNight(new Date());
      safePaint();
    }
    function cycleBill() {
      var count = Math.min(3, upcomingDues(new Date()).length);
      if (count < 2) return;
      state.hero = (state.hero + 1) % count;
      safePaint();
    }
    function onKey(fn) {
      return function (e) {
        if (e.key !== "Enter" && e.key !== " ") return;
        e.preventDefault();
        fn();
      };
    }
    el("clock").setAttribute("role", "button");
    el("clock").setAttribute("tabindex", "0");
    el("clock").setAttribute("aria-describedby", "clock-hint");
    el("clock").addEventListener("click", toggleNight);
    el("clock").addEventListener("keydown", onKey(toggleNight));
    el("next").setAttribute("tabindex", "0");
    el("next").setAttribute("aria-describedby", "next-hint");
    el("next").addEventListener("click", cycleBill);
    el("next").addEventListener("keydown", onKey(cycleBill));
    document.addEventListener("keydown", function (e) {
      if (e.key === "p" || e.key === "P") {
        state.privacy = !state.privacy;
        safePaint();
      }
    });
    applyShift();
    setInterval(applyShift, 60000);
    setInterval(function () { state.tick += 1; safePaint(); }, 8000);
    setInterval(safePaint, 1000);
    setInterval(refresh, 15000);
  }

  window.onerror = function () {
    document.title = "Desk error";
    return true;
  };

  wire();
  var strip = el("strip");
  if (strip && !strip.children.length) {
    paintStrip(new Date());
  }
  refresh();
})();
