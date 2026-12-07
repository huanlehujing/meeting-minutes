const $ = (sel) => document.querySelector(sel);

let mediaRecorder = null;
let chunks = [];
let pollTimer = null;

async function api(path, options) {
  const res = await fetch(path, options);
  if (res.status === 401) {
    showLogin();
    throw new Error("unauthorized");
  }
  if (!res.ok) {
    throw new Error((await res.text()) || res.statusText);
  }
  return res.status === 204 ? null : res.json();
}

function showLogin() {
  $("#login").classList.remove("hidden");
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

function formatTime(seconds) {
  const total = Math.floor(seconds);
  const mm = String(Math.floor(total / 60)).padStart(2, "0");
  const ss = String(total % 60).padStart(2, "0");
  return `${mm}:${ss}`;
}

function formatDate(epoch) {
  return new Date(epoch * 1000).toLocaleString("zh-CN", { hour12: false });
}

async function login() {
  const code = $("#code").value.trim();
  try {
    await api("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code }),
    });
    $("#login").classList.add("hidden");
    $("#login-err").textContent = "";
    loadJobs();
  } catch (err) {
    $("#login-err").textContent = "口令错误，请重试";
  }
}

async function loadJobs() {
  let jobs;
  try {
    jobs = await api("/api/jobs");
  } catch (err) {
    if (err.message !== "unauthorized") $("#net").textContent = "连接失败";
    return;
  }
  $("#net").textContent = "";
  const list = $("#job-list");
  if (jobs.length === 0) {
    list.innerHTML = '<p class="muted">还没有记录，先录一段或上传音频。</p>';
    return;
  }
  list.innerHTML = jobs
    .map(
      (job) => `
      <li data-id="${job.id}">
        <span class="name">${escapeHtml(job.audio_name)}</span>
        <span class="pill ${job.status}">${statusText(job.status)}</span>
        <span class="time">${formatDate(job.created_at)}</span>
      </li>`
    )
    .join("");
  list.querySelectorAll("li").forEach((li) => {
    li.onclick = () => openDetail(li.dataset.id);
  });
}

function statusText(status) {
  return { pending: "排队中", processing: "处理中", done: "已完成", failed: "失败" }[status] || status;
}

async function upload(blob, name) {
  const form = new FormData();
  form.append("file", blob, name);
  $("#rec-status").textContent = "上传中…";
  try {
    const { id } = await api("/api/jobs", { method: "POST", body: form });
    $("#rec-status").textContent = "";
    await loadJobs();
    openDetail(id);
  } catch (err) {
    $("#rec-status").textContent = "上传失败：" + err.message;
  }
}

async function toggleRecord() {
  const btn = $("#record");
  if (mediaRecorder && mediaRecorder.state === "recording") {
    mediaRecorder.stop();
    return;
  }
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (err) {
    $("#rec-status").textContent = "无法访问麦克风：" + err.message;
    return;
  }
  chunks = [];
  mediaRecorder = new MediaRecorder(stream);
  mediaRecorder.ondataavailable = (e) => chunks.push(e.data);
  mediaRecorder.onstop = async () => {
    stream.getTracks().forEach((t) => t.stop());
    btn.textContent = "开始录音";
    const blob = new Blob(chunks, { type: mediaRecorder.mimeType || "audio/webm" });
    await upload(blob, "recording.webm");
  };
  mediaRecorder.start();
  btn.textContent = "停止并上传";
  $("#rec-status").textContent = "录音中…";
}

async function openDetail(id) {
  $("#jobs").classList.add("hidden");
  $("#new").classList.add("hidden");
  $("#detail").classList.remove("hidden");
  clearTimeout(pollTimer);
  const tick = async () => {
    let job;
    try {
      job = await api("/api/jobs/" + id);
    } catch (err) {
      return;
    }
    renderDetail(job);
    if (job.status === "pending" || job.status === "processing") {
      pollTimer = setTimeout(tick, 2500);
    }
  };
  tick();
}

function renderDetail(job) {
  const body = $("#detail-body");
  const parts = [`<h2>${escapeHtml(job.audio_name)}</h2>`];
  parts.push(`<p><span class="pill ${job.status}">${statusText(job.status)}</span></p>`);
  if (job.status === "failed") {
    parts.push(`<p class="err">处理失败：${escapeHtml(job.error || "未知错误")}</p>`);
  }
  if (job.status === "pending" || job.status === "processing") {
    parts.push('<p class="muted">正在转写与区分说话人，稍候…长音频需要几分钟。</p>');
  }
  if (job.minutes) {
    parts.push(renderMinutes(job.minutes));
  }
  if (job.transcript) {
    parts.push(renderTranscript(job.transcript));
  }
  body.innerHTML = parts.join("");
}

function renderMinutes(m) {
  const parts = ['<div class="minutes">'];
  if (m.summary) parts.push(`<p>${escapeHtml(m.summary)}</p>`);
  (m.topics || []).forEach((topic) => {
    parts.push('<div class="topic">');
    parts.push(`<h3>${escapeHtml(topic.name)}</h3>`);
    if (topic.points?.length) {
      parts.push("<ul>" + topic.points.map((p) => `<li>${escapeHtml(p)}</li>`).join("") + "</ul>");
    }
    (topic.decisions || []).forEach((d) => parts.push(`<p class="dec">决议：${escapeHtml(d)}</p>`));
    parts.push("</div>");
  });
  if (m.action_items?.length) {
    parts.push('<div class="todo"><h3>待办</h3><ul>');
    m.action_items.forEach((item) => {
      const owner = item.owner ? ` <span class="owner">@${escapeHtml(item.owner)}</span>` : "";
      parts.push(`<li>${escapeHtml(item.task)}${owner}</li>`);
    });
    parts.push("</ul></div>");
  }
  if (m.keywords?.length) {
    parts.push(
      '<div class="keywords">' + m.keywords.map((k) => `<span>${escapeHtml(k)}</span>`).join("") + "</div>"
    );
  }
  parts.push("</div>");
  return parts.join("");
}

function renderTranscript(t) {
  const segs = (t.segments || [])
    .map((seg) => {
      const cls = "spk-" + ((parseInt(seg.speaker.replace(/\D/g, ""), 10) - 1) % 6 + 1);
      return `<div class="seg"><span class="who ${cls}">${escapeHtml(seg.speaker)} ${formatTime(seg.start / 1000)}</span><span class="txt">${escapeHtml(seg.text)}</span></div>`;
    })
    .join("");
  return `<div class="transcript"><h3>转写文本</h3>${segs}</div>`;
}

function goBack() {
  clearTimeout(pollTimer);
  $("#detail").classList.add("hidden");
  $("#jobs").classList.remove("hidden");
  $("#new").classList.remove("hidden");
  loadJobs();
}

$("#login-btn").onclick = login;
$("#code").addEventListener("keydown", (e) => {
  if (e.key === "Enter") login();
});
$("#record").onclick = toggleRecord;
$("#file").onchange = (e) => {
  const f = e.target.files[0];
  if (f) upload(f, f.name);
};
$("#back").onclick = goBack;

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js");
}

loadJobs();
