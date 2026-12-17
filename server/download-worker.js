// ShutUp download + update server (a separate, small Cloudflare Worker).
// Your code repo stays PRIVATE. This worker reads the newest GitHub release
// with your token (secret GH_TOKEN) and gives people:
//   /            -> a nice download page with one "Download ShutUp" button
//   /apk         -> the newest APK file (always the latest build)
//   /version     -> the newest build number (the app checks this for updates)
//   /key         -> your Gemini key for the app's live voice call, so users don't need
//                   their own key (secret GEMINI_KEY). Turn it off: set secret KEY_OFF = 1
//   /owner?pass= -> checks the owner password (secret ADMIN_PASS, same as your admin password)
// Optional: block updates for some phones -> secret HOLD = "id1,id2"
// Optional: block the voice key for some phones -> secret BLOCK = "id1,id2"
const REPO = "hness028-blip/affi";
const APK_NAME = "AFFI.apk";

async function gh(env, path, accept) {
  return fetch("https://api.github.com" + path, {
    headers: {
      "Authorization": "Bearer " + env.GH_TOKEN,
      "Accept": accept || "application/vnd.github+json",
      "User-Agent": "shutup-download",
      "X-GitHub-Api-Version": "2022-11-28",
    },
    redirect: "manual",
  });
}

async function latest(env) {
  const r = await gh(env, "/repos/" + REPO + "/releases/latest");
  if (!r.ok) throw new Error("GitHub " + r.status);
  return r.json();
}

async function asset(env, rel, name) {
  const a = (rel.assets || []).find(x => x.name === name);
  if (!a) throw new Error(name + " not found");
  const r = await gh(env, "/repos/" + REPO + "/releases/assets/" + a.id, "application/octet-stream");
  const loc = r.headers.get("location");
  return loc ? fetch(loc) : r;          // GitHub sends us to the file; fetch it without the token
}

function page(build, date) {
  return `<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ShutUp - AI Assistant</title>
<style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
 background:radial-gradient(circle at 50% 30%,#3a0f2e,#0b0610 70%);font-family:system-ui,sans-serif;color:#fff}
.c{text-align:center;padding:32px 24px;max-width:420px}
.ring{width:170px;height:170px;margin:0 auto 22px;border-radius:50%;display:flex;align-items:center;
 justify-content:center;border:3px solid #ff4fa3;box-shadow:0 0 40px #ff4fa388,inset 0 0 30px #ff4fa344}
.ring b{font:800 30px monospace;letter-spacing:2px;background:linear-gradient(90deg,#ff5fae,#9b7bff,#5fd0ff);
 -webkit-background-clip:text;color:transparent}
h1{margin:0 0 6px;font-size:26px}p{color:#c9b8c9;margin:4px 0 22px}
a.btn{display:inline-block;padding:16px 34px;border-radius:30px;background:linear-gradient(90deg,#ff3d8e,#a14dff);
 color:#fff;font-weight:800;font-size:18px;text-decoration:none;box-shadow:0 8px 24px #ff3d8e66}
small{display:block;margin-top:22px;color:#8f7f90;line-height:1.6}
</style></head><body><div class="c">
<div class="ring"><b>SHUTUP</b></div>
<h1>ShutUp AI Assistant</h1>
<p>Build ${build}${date ? " &middot; " + date : ""}</p>
<a class="btn" href="/apk">Download ShutUp</a>
<small>Download finishes &rarr; open the file &rarr; Install.<br>
If Android asks, allow "Install unknown apps" for your browser.<br>
Already installed? It updates on top, your settings stay.</small>
</div></body></html>`;
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    try {
      if (url.pathname === "/owner") {          // owner check for the app's hidden owner mode
        const p = url.searchParams.get("pass") || "";
        const ok = !!env.ADMIN_PASS && p === env.ADMIN_PASS;
        return new Response(ok ? "ok" : "no", { status: ok ? 200 : 403 });
      }
      if (url.pathname === "/key") {
        const id = url.searchParams.get("id") || "";
        const block = (env.BLOCK || "").split(",").map(s => s.trim()).filter(Boolean);
        if (env.KEY_OFF || !env.GEMINI_KEY || (id && block.includes(id)))
          return new Response("", { status: 403 });
        return new Response(env.GEMINI_KEY, { headers: { "cache-control": "no-store" } });
      }
      if (!env.GH_TOKEN) return new Response("GH_TOKEN secret missing", { status: 500 });
      const rel = await latest(env);
      const build = (rel.tag_name || "").replace(/\D/g, "") || "0";
      if (url.pathname === "/version") {
        const uid = url.searchParams.get("uid") || "";
        const hold = (env.HOLD || "").split(",").map(s => s.trim()).filter(Boolean);
        if (uid && hold.includes(uid)) return new Response("0");
        return new Response(build, { headers: { "cache-control": "no-store" } });
      }
      if (url.pathname === "/apk" || url.pathname === "/" + APK_NAME) {
        const r = await asset(env, rel, APK_NAME);
        return new Response(r.body, {
          headers: {
            "content-type": "application/vnd.android.package-archive",
            "content-disposition": 'attachment; filename="ShutUp-build-' + build + '.apk"',
            "cache-control": "no-store",
          },
        });
      }
      const date = (rel.published_at || "").slice(0, 10);
      return new Response(page(build, date), { headers: { "content-type": "text/html; charset=utf-8" } });
    } catch (e) {
      return new Response("Download server error: " + e.message, { status: 502 });
    }
  },
};
