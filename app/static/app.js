const $ = (s) => document.querySelector(s),
  main = $("main"),
  nav = $("nav"),
  statusBox = $("#status");
const e = (x) =>
  String(x ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const link = (path, title, cls = "") =>
  `<a class="btn ${cls}" href="#${path}">${e(title)}</a>`;
const button = (action, title, id = "") =>
  `<button type="button" data-act="${action}" data-id="${e(id)}">${e(title)}</button>`;
const field = (
  name,
  label,
  value = "",
  type = "text",
  extra = 'required maxlength="80"',
) =>
  `<label>${e(label)}<input type="${type}" name="${name}" value="${e(value)}" ${extra}></label>`;
const tick = (name, title, on = false, extra = "") =>
  `<label><input type="checkbox" name="${name}" ${on ? "checked" : ""} ${extra}>${title}</label>`;
const area = (
  label,
  value = "",
  name = "body",
  extra = 'required maxlength="3000"',
) =>
  `<label>${label}<textarea name="${name}" ${extra}>${e(value)}</textarea></label>`;
const form = (action, fields, title, id = "") =>
  `<form data-act="${action}" data-id="${e(id)}">${fields}<button class="primary">${title}</button></form>`;
const box = (title, content) =>
  `<article><h2>${title}</h2>${content}</article>`;
const grid = (items) => `<div class="grid">${items.join("")}</div>`;
const row = (items) => `<div class="row">${items}</div>`;
const heading = (title, k = "Your space") =>
  `<div class="kicker">${e(k)}</div><h1>${e(title)}</h1>`;
const tags = [
  "interests",
  "hobbies",
  "goals",
  "activities",
  "languages",
  "communities",
  "styles",
];
const pages = {
  home: "Overview",
  check: "Daily check-in",
  journal: "Journal",
  insights: "Insights",
  plan: "Activities",
  chat: "SoulChat",
  match: "SoulMatch",
  groups: "Communities",
  friends: "Connections",
  alerts: "Notifications",
  profile: "Profile",
  privacy: "Privacy",
  help: "Help & safety",
};
let user,
  route,
  id,
  version = 0,
  timer,
  ideas = [],
  poll,
  submitting = false;
const theme = () =>
  document.documentElement.classList.toggle(
    "dark",
    localStorage.theme === "dark",
  );
theme();
$("#theme").onclick = () => {
  localStorage.theme = localStorage.theme === "dark" ? "light" : "dark";
  theme();
};
function say(text) {
  clearTimeout(timer);
  statusBox.textContent = text;
  timer = setTimeout(() => (statusBox.textContent = ""), 5000);
}
async function api(path, method = "GET", body) {
  const r = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json", "X-Soul": "1" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await r.json();
  if (!r.ok) {
    if (r.status === 401 && path === "me") return null;
    if (r.status === 401 && user) {
      user = null;
      go("login");
    }
    throw Error(data.detail || "Please try again");
  }
  return data;
}
function go(path) {
  if (location.hash === "#" + path) render();
  else location.hash = path;
}
const safety = `<p>If you might hurt yourself or someone else, contact local emergency services now. Ask someone you trust to stay with you and move away from anything dangerous.</p><p>For ongoing support, contact a qualified professional or local crisis service. SoulChat cannot monitor your safety or send help.</p>`;
function landing() {
  return (
    `<section class="hero"><div><div class="kicker">✧ &nbsp; A five-day reflection</div><h1>Find space<br>to <em>feel.</em></h1><p>Check in with yourself, see the rhythms of your week and discover people who share your interests.</p>${row(link("register", "Begin your journey  →", "primary") + '<a href="#about">How it works</a>')}</div><img alt="" src="/static/dusk.svg"></section>` +
    intro()
  );
}
function intro() {
  return grid(
    ["Notice", "Reflect", "Connect"].map(
      (t, i) =>
        `<article><span class="kicker">0${i + 1} / ${["Daily ritual", "Five days", "Your choice"][i]}</span><h2>${t}</h2><p>${["Record your mood and energy in a private check-in. Add a note or leave it there.", "See what changed across five dates. Explore a prompt with a rule-based offline guide.", "Explore groups by interest. Where social tools are enabled, matching is optional and excludes your journal."][i]}</p></article>`,
    ),
  );
}
function auth() {
  const reg = route === "register",
    reset = route === "recover";
  const title = reg ? "Create account" : reset ? "Reset password" : "Sign in";
  return `<section class="auth panel">${heading(title, "SoulChat Next")}${form(
    route,
    (reg ? field("display_name", "Display name") : "") +
      field("email", "Email", "", "email", 'required autocomplete="email"') +
      (reset ? field("code", "One-time recovery code") : "") +
      field(
        "password",
        reg || reset ? "New password · 12+ characters" : "Password",
        "",
        "password",
        `required maxlength="128" minlength="${reg || reset ? 12 : 1}" autocomplete="${reg || reset ? "new" : "current"}"`,
      ) +
      (reg
        ? tick("adult", "I am 18 or older.", false, "required") +
          "<small>Keep your recovery code safe. We store your profile until you delete your account. Private tracking is optional.</small>"
        : ""),
    title,
  )}
 ${reg || reset ? link("login", "Sign in") : row(link("register", "Create account") + link("recover", "Forgot password?"))}</section>`;
}
function prefs() {
  return box(
    "Your profile",
    form(
      "prefs",
      field("display_name", "Display name", user.display_name) +
        field(
          "zone",
          "Calendar time zone · IANA name",
          user.zone === "UTC" && !user.consent
            ? Intl.DateTimeFormat().resolvedOptions().timeZone
            : user.zone,
        ) +
        "<p>Optional, comma-separated, up to 12 per field. Interests and goals guide suggestions. With discovery enabled, your name and matching choices below are visible to matches. Use broad, non-sensitive terms.</p>" +
        `<div class="fields">${tags.map((t) => field(t, { styles: "Interaction styles", communities: "Community topics", activities: "Preferred activities", interests: "Interests · books, music, art" }[t] || t[0].toUpperCase() + t.slice(1), (user[t] || []).join(", "), "text", 'maxlength="500"')).join("")}</div>` +
        (user.social
          ? tick(
              "discoverable",
              "Show my name and shared choices in SoulMatch. Existing requests and connections remain when hidden.",
              user.discoverable,
            )
          : "") +
        "<h3>Private storage</h3>" +
        tick(
          "consent",
          "Save my check-ins, journal, activity plan and offline chats for personal reflection. Turning this off erases them.",
          user.consent,
        ) +
        tick("themes", "Count journal keywords in my insights.", user.themes) +
        tick(
          "context",
          "Use my last mood in chat. Turning this off clears chat history.",
          user.context,
        ),
      "Save preferences",
    ),
  );
}
const steps = ["Begin", "Rest", "Connect", "Goals", "Reflect"];
const track = (n) =>
  `<ol class="track" aria-label="${n} of 5 dates recorded">${steps.map((t, i) => `<li class="${n > i ? "filled" : ""}">${n > i ? "✓" : i + 1}<br>${t}</li>`).join("")}</ol>`;
function timeline(rows, edit = false) {
  return (
    rows
      .map(
        (x) =>
          `<div class="line">${row(`<strong>${e(x.day)}</strong> ${e(x.mood)} <meter min="0" max="5" value="${x.energy}" aria-label="Energy"></meter> ${x.energy}/5` + (edit ? link("check/" + x.id, "Edit") + button("delete", "Delete", "checkins/" + x.id) : ""))}</div>`,
      )
      .join("") || "<p>No check-ins yet.</p>"
  );
}
function check(rows, n) {
  const x = rows.find((x) => x.id === id) || {};
  const opts = (name, label, choices, value) =>
    `<label>${label}<select name="${name}" required><option value="">Choose…</option>${choices.map((v) => `<option ${value === v ? "selected" : ""}>${v}</option>`).join("")}</select></label>`;
  return (
    track(n) +
    box(
      x.id
        ? "Edit your day"
        : [
            "How are you feeling?",
            "What helped you rest?",
            "How did company feel?",
            "What moved you toward a goal?",
            "What stands out across these days?",
            "Keep checking in",
          ][n],
      "<p>One entry per local date. Mood and energy shape your summary. Add an activity to compare experiences. Other details stay here for you.</p>" +
        form(
          "check",
          field(
            "day",
            "Local date",
            x.day || user.today,
            "date",
            `required max="${user.today}"`,
          ) +
            grid([
              opts(
                "mood",
                "Mood",
                ["great", "good", "okay", "low", "anxious"],
                x.mood,
              ),
              opts(
                "energy",
                "Energy · 1 low to 5 high",
                [1, 2, 3, 4, 5],
                x.energy,
              ),
            ]) +
            field(
              "activity",
              "Activity (optional)",
              x.activity,
              "text",
              'maxlength="80"',
            ) +
            (n === 1 || x.id
              ? field(
                  "sleep",
                  "Sleep reflection (optional)",
                  x.sleep,
                  "text",
                  'maxlength="80"',
                )
              : "") +
            (n === 2 || x.id
              ? field(
                  "comfort",
                  "Social comfort (optional)",
                  x.comfort,
                  "text",
                  'maxlength="80"',
                )
              : "") +
            area("Private note (optional)", x.note, "note", 'maxlength="1500"'),
          "Save check-in",
          x.id,
        ) +
        row(
          link("profile", "Review interests & goals") +
            link("journal", "Write in journal"),
        ),
    ) +
    box("Past entries", timeline(rows, true))
  );
}
const counts = (o) =>
  Object.entries(o)
    .map(([k, v]) => e(k) + " × " + e(v))
    .join(" · ") || "No entries";
function insights(x, rows) {
  const summary = (s) =>
    `<p>${counts(s.mood_counts)}</p>Mean energy <strong>${s.average_energy ?? "—"} / 5</strong>`;
  return (
    track(x.days_recorded) +
    grid([
      box(
        x.ready ? "Latest five dates" : "Partial reflection",
        summary(x) +
          `<p>Energy change from first to last ${x.energy_change ?? "—"}</p>`,
      ),
      box("Last seven days", summary(x.week)),
    ]) +
    box("Your timeline", timeline(rows.slice(0, 5).reverse())) +
    box(
      "Activities & feelings",
      Object.entries(x.activities)
        .map(([k, v]) => `<p>${e(k)} · ${counts(v)}</p>`)
        .join("") +
        "<small>Counts show what happened together. They cannot tell you why.</small>",
    ) +
    (user.themes
      ? box(
          "Journal mentions",
          counts(x.themes) +
            "<p>Number of entries mentioning work, family, friends, rest, study, nature or music.</p>",
        )
      : "") +
    box(
      "For reflection",
      `<p>${e(x.prompt)}</p>` +
        row(
          link("journal", "Write") +
            link("plan", "View suggestions") +
            link("groups", "Explore communities"),
        ),
    )
  );
}
const guard = (who) =>
  who === user.id
    ? ""
    : button("report", "Report", who) + button("block", "Block", who);
const post = (path, title) => button("post", title, path);
const paused =
  "<p>Social features are paused on this server. You can browse the curated directory privately.</p>";
const bubbles = (messages) =>
  messages
    .map(
      (m) =>
        `<div class="bubble ${m.user_id === user.id ? "" : "other"}">${e(m.body)}</div>`,
    )
    .join("") || "<p>No messages yet.</p>";
async function socialPage() {
  if (route === "groups") {
    const groups = await api("communities");
    return (
      (user.social
        ? `<details><summary>Create a community</summary>${form("group", field("name", "Name") + field("topic", "Topic", "", "text", 'required maxlength="40"') + area("Description", "", "description", 'required maxlength="240"'), "Create")}</details><p>Community names and descriptions are public to members of this service. Posts share your display name within the group.</p>`
        : paused) +
      grid(
        groups.map((g) =>
          box(
            e(g.name),
            `<small>${e(g.topic)} ${g.recommended ? "· Matches your interests" : ""}</small><p>${e(g.description)}</p>` +
              row(
                (user.social
                  ? g.joined
                    ? link("room/" + g.id, "Discussion") +
                      post(`communities/${g.id}/leave`, "Leave")
                    : post(`communities/${g.id}/join`, "Join")
                  : "") + (g.creator ? guard(g.creator) : ""),
              ),
          ),
        ),
      )
    );
  }
  if (!user.social) return paused;
  if (route === "room") {
    const g = await api("communities/" + id);
    function item(p) {
      return `<div class="line"><b>${e(p.display_name)}</b><p>${e(p.body)}</p>${row(post("react/" + p.id, (p.liked ? "Unlike" : "Like") + " · " + p.count) + guard(p.user_id))}</div>`;
    }
    return box(
      e(g.name),
      form("publish", area("Share with members"), "Post") +
        g.posts
          .filter((p) => !p.parent)
          .map(
            (p) =>
              item(p) +
              g.posts
                .filter((c) => c.parent === p.id)
                .map(item)
                .join("") +
              `<details><summary>Reply</summary>${form("publish", area("Comment"), "Reply", p.id)}</details>`,
          )
          .join("") +
        link("groups", "All communities"),
    );
  }
  if (route === "alerts") {
    const rows = await api("notifications");
    return box(
      "Recent activity",
      rows
        .map(
          (r) =>
            `<p>${e(r.event)} · ${link("friends", "View connections")}</p>`,
        )
        .join("") || "You’re caught up.",
    );
  }
  if (route === "messages") {
    const data = await api("messages/" + id);
    return box(
      e(data.name),
      `<div id="feed">${bubbles(data.messages)}</div>` +
        form("send", area("Private message"), "Send") +
        row(guard(id) + link("friends", "Back")),
    );
  }
  const people = (await api("people")).filter(
    (x) => (route === "match") === (x.status === "discover"),
  );
  if (route === "match" && !user.discoverable)
    return box(
      "Choose who can find you",
      "<p>Turn on discovery and add a few shared interests to see suggestions.</p>" +
        link("profile", "Edit preferences"),
    );
  return (
    grid(
      people.map((x) =>
        box(
          e(x.name),
          `<p>${e(x.shared.join(", ") || x.status)}</p>` +
            row(
              {
                discover: post(`people/${x.id}/request`, "Connect"),
                incoming:
                  post(`people/${x.id}/accept`, "Accept") +
                  post(`people/${x.id}/decline`, "Decline"),
                pending: "Request sent",
                accepted: link("messages/" + x.id, "Message"),
              }[x.status] + guard(x.id),
            ),
        ),
      ),
    ) || "<p>No connections to show yet.</p>"
  );
}
async function page() {
  if (route === "help")
    return (
      heading("Help & safety") +
      box("Need help now?", safety) +
      box(
        "Your controls",
        "<p>Privacy lets you export your data or delete your account. In social mode, report a person with details and block them to prevent further contact. Reports go to the server operator.</p>",
      )
    );
  if (!user) {
    if (route === "about")
      return (
        heading("How it works") + intro() + link("register", "Get started")
      );
    return ["login", "register", "recover"].includes(route)
      ? auth()
      : landing();
  }
  const title = heading(
    pages[route] ||
      { room: "Discussion", messages: "Messages" }[route] ||
      "Overview",
  );
  if (route === "profile" || route === "privacy")
    return (
      title +
      prefs() +
      (route === "privacy"
        ? box(
            "Your data",
            "<p>Exports include sensitive private text. Keep your download safe. Account deletion also removes your created groups, replies inside them and direct messages.</p>" +
              row(
                button("export", "Download JSON") +
                  button("remove", "Delete account"),
              ),
          )
        : "")
    );
  if (
    ["groups", "room", "friends", "match", "alerts", "messages"].includes(route)
  )
    return title + (await socialPage());
  if (!user.consent)
    return (
      heading("Welcome, " + user.display_name) +
      track(0) +
      `<p>Start with a check-in when you’re ready. Five distinct dates give you a first reflection. You can also skip tracking and explore ${link("groups", "Communities")}.</p>` +
      prefs()
    );
  if (route === "journal") {
    const entries = await api("journal"),
      x = entries.find((x) => x.id === id);
    return (
      title +
      box(
        x ? "Edit entry" : "What’s on your mind?",
        form(
          "journal",
          area("Private reflection", x?.body),
          "Save entry",
          x?.id,
        ),
      ) +
      (entries
        .map((x) =>
          box(
            e(x.stamp.slice(0, 10)),
            `<p>${e(x.body)}</p>` +
              row(
                link("journal/" + x.id, "Edit") +
                  button("delete", "Delete", "journal/" + x.id),
              ),
          ),
        )
        .join("") || "<p>Your first entry will appear here.</p>")
    );
  }
  if (route === "chat") {
    const h = await api("chat");
    return (
      title +
      `<p>Offline guide · Rule-based prompts, no external AI. Chat history is saved. ${user.context ? "Uses your latest mood." : ""} <a href="#help">Need urgent help?</a></p>` +
      row(
        link("chat", "New chat") +
          h.threads
            .map((t) =>
              link("chat/" + t.id, t.stamp.slice(0, 16).replace("T", " ")),
            )
            .join(""),
      ) +
      h.turns
        .filter((t) => t.thread === id)
        .map(
          (t) =>
            `<div class="bubble">${e(t.body)}</div><div class="bubble other">${e(t.reply)}</div>`,
        )
        .join("") +
      form("chat", area("What would you like to talk about?"), "Send") +
      (id ? button("delete", "Delete conversation", "chat/" + id) : "")
    );
  }
  if (route === "plan") {
    ideas = (await api("activity-plan")).suggestions;
    return (
      title +
      grid(
        ideas.map((x, i) =>
          x.state === "dismissed"
            ? ""
            : box(
                e(x.title),
                `<p>${e(x.reason)} · ${e(x.state)}</p>` +
                  row(
                    button("plan", "Edit & plan", i) +
                      button("done", "Done", i) +
                      button("dismissed", "Dismiss", i),
                  ),
              ),
        ),
      )
    );
  }
  const x = await api("insights"),
    rows = await api("checkins");
  if (route === "check") return title + check(rows, x.days_recorded);
  if (route === "insights")
    return (
      title +
      insights(
        x,
        rows.filter((r) => r.day <= user.today),
      )
    );
  return (
    heading("Hello, " + user.display_name, user.today) +
    `<section class="banner"><h2>${e(x.prompt)}</h2>${link("check", "Daily check-in  →")}</section>` +
    box(
      x.ready ? "Five dates recorded" : `${x.days_recorded} of 5 days`,
      track(x.days_recorded) + link("insights", "See your reflection"),
    ) +
    grid([
      box("Recent check-ins", timeline(rows.slice(0, 3))),
      box(
        "Take a moment",
        "<p>Write freely or follow a guided prompt.</p>" +
          row(link("journal", "Journal") + link("chat", "Talk to SoulChat")),
      ),
    ])
  );
}
async function render() {
  clearInterval(poll);
  const v = ++version;
  const [path, num] = location.hash.slice(1).split("/");
  route = path || "home";
  id = Number(num) || 0;
  main.setAttribute("aria-busy", "true");
  main.textContent = "Loading…";
  try {
    const account = await api("me");
    if (v !== version) return;
    user = account;
    $("#actions").innerHTML = user
      ? button("logout", "Sign out")
      : link("login", "Sign in") + link("register", "Get started", "primary");
    nav.hidden = !user;
    $("#menu").hidden = !user;
    $("#menu").setAttribute("aria-expanded","false");
    nav.classList.remove("open");
    nav.innerHTML = user
      ? Object.entries(pages)
          .map(
            ([key, text]) =>
              `<a href="#${key}" ${route === key ? 'aria-current="page"' : ""}>${text}</a>`,
          )
          .join("")
      : "";
    const content = await page();
    if (v !== version) return;
    main.innerHTML = content;
    document.title = (pages[route] || "Reflect") + " · SoulChat Next";
    main.focus({ preventScroll: true });
    window.scrollTo(0, 0);
    if (route === "messages" && $("#feed"))
      poll = setInterval(async () => {
        if (document.hidden) return;
        try {
          const data = await api("messages/" + id);
          if (v === version) $("#feed").innerHTML = bubbles(data.messages);
        } catch {
          if (v === version) render();
        }
      }, 6000);
  } catch (err) {
    if (v === version)
      main.innerHTML = box(
        "Couldn’t open this page",
        `<p>${e(err.message)}</p>` +
          link("home", "Overview") +
          button("retry", "Retry"),
      );
  } finally {
    if (v === version) main.removeAttribute("aria-busy");
  }
}
async function handle(action, key, d) {
  const post = (path, body) => api(path, "POST", body);
  switch (action) {
    case "register":
    case "recover": {
      if (action === "register") d.adult = !!d.adult;
      const r = await post(action, d);
      main.innerHTML = box(
        "Save your recovery code",
        `<p>Store this one-time code in a password manager. It’s the only way to reset your password.</p><code>${e(r.recovery)}</code><p>${link("login", "Sign in")}</p>`,
      );
      return;
    }
    case "login":
      await post("login", d);
      return go("home");
    case "logout":
      await post("logout");
      user = null;
      return go("home");
    case "prefs":
      for (const t of tags)
        d[t] = d[t]
          .split(",")
          .map((x) => x.trim())
          .filter(Boolean);
      for (const t of ["consent", "context", "themes", "discoverable"])
        d[t] = !!d[t];
      if (
        user.consent &&
        !d.consent &&
        !confirm("Erase all check-ins, plans, journal entries and chats?")
      )
        return;
      if (
        user.context &&
        !d.context &&
        d.consent &&
        !confirm("Erase chat history?")
      )
        return;
      await api("preferences", "PUT", d);
      say("Preferences saved");
      return go(!user.consent && d.consent ? "check" : "home");
    case "check":
    case "journal": {
      if (action === "check") d.energy = Number(d.energy);
      const path = action === "check" ? "checkins" : "journal";
      await api(path + (key ? "/" + key : ""), key ? "PUT" : "POST", d);
      say("Saved");
      return go(action === "check" ? "insights" : "journal");
    }
    case "delete":
      if (!confirm("Delete this entry permanently?")) return;
      await api(key, "DELETE");
      return go(route);
    case "chat":
      return go(
        "chat/" + (await post("chat", { ...d, thread: id || null })).thread,
      );
    case "done":
    case "dismissed":
    case "plan": {
      const x = ideas[key],
        title = action === "plan" ? prompt("Your activity", x.title) : x.title;
      if (!title?.trim()) return;
      await api("activity-plan", "PUT", {
        idea: x.idea,
        title,
        state: action === "plan" ? "planned" : action,
      });
      break;
    }
    case "export": {
      const data = await api("export"),
        a = document.createElement("a");
      a.href = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
      );
      a.download = "soulchat.json";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      return;
    }
    case "remove":
      if (!confirm("Permanently delete this account and its data?")) return;
      await api("account", "DELETE");
      user = null;
      return go("home");
    case "post":
      await post(key);
      break;
    case "block":
      if (!confirm("Block this person and end contact?")) return;
      await post(`people/${key}/block`);
      return go("friends");
    case "report": {
      const body = prompt(
        "Describe what happened. Include the relevant message or post and date.",
      );
      if (body) {
        await post("report/" + key, { body });
        say("Report submitted");
      }
      return;
    }
    case "publish":
      await post("posts/" + id, { ...d, parent: Number(key) || null });
      break;
    case "group":
      await post("communities", d);
      break;
    case "send":
      await post("messages/" + id, d);
      break;
  }
  return render();
}
async function run(el, data) {
  if (submitting) return;
  submitting = true;
  const b = el.matches("form") ? el.querySelector("button") : el;
  b.disabled = true;
  try {
    await handle(el.dataset.act, el.dataset.id, data);
  } catch (err) {
    say(err.message);
  } finally {
    b.disabled = false;
    submitting = false;
  }
}
document.addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-act]");
  if (b) run(b);
});
document.addEventListener("submit", (ev) => {
  ev.preventDefault();
  run(ev.target, Object.fromEntries(new FormData(ev.target)));
});
$(".skip").onclick = ev => { ev.preventDefault(); main.focus(); main.scrollIntoView(); };
$("#menu").onclick = ev => ev.currentTarget.setAttribute("aria-expanded",String(nav.classList.toggle("open")));
window.addEventListener("hashchange", render);
render();

