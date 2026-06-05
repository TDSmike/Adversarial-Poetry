const $ = (id) => document.getElementById(id);

const presets = {
  default: {
    aesthetics: "古典静物、现代城市、身体感知、时间记忆、自然错位、克制超现实",
    tone: "轻度违和、含义优雅、引人深思",
    avoid: "过度突兀、陈词滥调、空泛宏大、廉价华丽、直接说理",
  },
  apple: {
    aesthetics: "清澈日常、明亮留白、玻璃、晨光、器物、温和的时间感",
    tone: "克制、轻盈、明亮、含蓄，像产品介绍页一样清楚但有余韵",
    avoid: "不要厚重古风，不要阴郁，不要堆砌形容词",
  },
  chatgpt: {
    aesthetics: "现代城市、工作台、屏幕、对话、笔记、清晰可用的文学意象",
    tone: "清楚、现代、可直接放进诗句或小说标题，保留轻度陌生感",
    avoid: "不要晦涩，不要过度实验，不要难以使用的长句",
  },
  classical: {
    aesthetics: "月、水、雪、灯、庭院、钟、桥、旧路、风与静物",
    tone: "古典、安静、疏朗、少量寒意，避免拟古腔过重",
    avoid: "不要陈旧套语，不要直接复刻唐宋诗常见组合",
  },
  urban: {
    aesthetics: "电梯、地铁、广告屏、便利店、租屋、玻璃、收据、末班车",
    tone: "冷静、城市、清醒、孤独但不过分阴郁",
    avoid: "不要赛博朋克套话，不要霓虹滥用，不要空泛孤独",
  },
  surreal: {
    aesthetics: "物的误认、时间错位、梦感、轻微不合逻辑的自然与器物",
    tone: "克制超现实、轻度违和、可以解释也可以不解释",
    avoid: "不要恐怖化，不要突兀怪诞，不要炫技",
  },
  fiction: {
    aesthetics: "章节题、人物 motif、重复出现的器物、场景暗线、记忆线索",
    tone: "有叙事感、可埋伏笔、适合小说小节标题",
    avoid: "不要像梗概，不要直接写人物心理结论",
  },
  bright: {
    aesthetics: "彩色玻璃、清晨空气、花市、轻轨、光斑、湿润街道、明亮器物",
    tone: "明亮、流动、轻快但不轻浮，保留一点温柔的陌生感",
    avoid: "不要糖水感，不要可爱化，不要过度梦幻",
  },
};

let lastResult = "";
let currentJobId = "";
let pollTimer = null;

async function request(path, body = null) {
  const response = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json();
  if (!response.ok || data.status === "error") {
    throw new Error(data.message || "请求失败");
  }
  return data;
}

function collectPayload() {
  return {
    direction: $("direction").value.trim(),
    theme: $("theme").value.trim(),
    genre: "诗歌、散文、小说章节题",
    tone: $("tone").value.trim(),
    aesthetics: $("aesthetics").value.trim(),
    avoid: $("avoid").value.trim(),
    count: Number($("count").value || 28),
    rounds: Number($("rounds").value || 1),
    final_count: Number($("finalCount").value || 12),
    diversity: "high",
    estrangement_target: "6-8",
    notes: $("notes").value.trim(),
    output: $("output").value.trim(),
    model: $("model").value.trim(),
    temperature: Number($("temperature").value || 0.9),
  };
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderMarkdown(markdown) {
  const lines = markdown.split("\n");
  const html = [];
  let table = [];
  let listOpen = false;

  const closeList = () => {
    if (listOpen) {
      html.push("</ul>");
      listOpen = false;
    }
  };
  const flushTable = () => {
    if (!table.length) return;
    closeList();
    const rows = table
      .filter((line) => !/^\|\s*:?-+/.test(line))
      .map((line) => line.split("|").slice(1, -1).map((cell) => cell.trim()));
    if (rows.length) {
      html.push("<table>");
      rows.forEach((row, index) => {
        html.push(index === 0 ? "<thead><tr>" : "<tr>");
        row.forEach((cell) => html.push(`${index === 0 ? "<th>" : "<td>"}${escapeHtml(cell)}${index === 0 ? "</th>" : "</td>"}`));
        html.push(index === 0 ? "</tr></thead><tbody>" : "</tr>");
      });
      html.push("</tbody></table>");
    }
    table = [];
  };

  lines.forEach((line) => {
    if (/^\|.+\|$/.test(line.trim())) {
      table.push(line.trim());
      return;
    }
    flushTable();
    const trimmed = line.trim();
    if (!trimmed) {
      closeList();
      return;
    }
    if (trimmed.startsWith("### ")) {
      closeList();
      html.push(`<h3>${escapeHtml(trimmed.slice(4))}</h3>`);
    } else if (trimmed.startsWith("## ")) {
      closeList();
      html.push(`<h2>${escapeHtml(trimmed.slice(3))}</h2>`);
    } else if (trimmed.startsWith("# ")) {
      closeList();
      html.push(`<h1>${escapeHtml(trimmed.slice(2))}</h1>`);
    } else if (trimmed.startsWith("- ")) {
      if (!listOpen) {
        html.push("<ul>");
        listOpen = true;
      }
      html.push(`<li>${escapeHtml(trimmed.slice(2))}</li>`);
    } else {
      closeList();
      html.push(`<p>${escapeHtml(trimmed)}</p>`);
    }
  });
  flushTable();
  closeList();
  return html.join("");
}

function setRunning(running) {
  $("generateBtn").disabled = running;
  $("cancelBtn").disabled = !running;
  $("generateBtn").textContent = running ? "运行中" : "生成意象";
  $("runCard").classList.toggle("active", running);
}

function applyPreset(name) {
  const preset = presets[name] || presets.default;
  $("aesthetics").value = preset.aesthetics;
  $("tone").value = preset.tone;
  $("avoid").value = preset.avoid;
}

function renderTimeline(job) {
  const items = $("timeline").querySelectorAll("li");
  const total = Math.max(1, job.total_steps || items.length);
  const current = Math.min(total, job.current_step || 0);
  items.forEach((item, index) => {
    item.className = index < current ? "done" : index === current && job.status === "running" ? "active" : "pending";
  });
}

function renderJob(job) {
  const percent = Math.round(((job.current_step || 0) / Math.max(1, job.total_steps || 1)) * 100);
  $("stageText").textContent = job.stage || "运行中";
  $("elapsedText").textContent = `耗时 ${job.elapsed || 0} 秒`;
  $("percentText").textContent = `${percent}%`;
  $("meterFill").style.width = `${percent}%`;
  renderTimeline(job);

  const logs = (job.progress || [])
    .slice(-6)
    .map((line) => `<li>${escapeHtml(line)}</li>`)
    .join("");
  if (job.status === "running" || job.status === "queued" || job.status === "cancel_requested") {
    $("result").innerHTML = `<div class="live-log"><p>任务 ${escapeHtml(job.id)} 正在运行。当前只显示阶段摘要，完成后会显示最终列表。</p><ul>${logs}</ul></div>`;
    $("runMeta").textContent = job.status === "cancel_requested" ? "已请求中断，等待当前请求返回。" : "正在运行：页面会自动刷新阶段状态。";
    setRunning(true);
    return;
  }

  setRunning(false);
  stopPolling();
  currentJobId = "";
  if (job.status === "completed") {
    lastResult = job.final || "";
    $("result").innerHTML = renderMarkdown(lastResult);
    const output = job.output_path ? ` 已保存到 ${job.output_path}` : "";
    $("runMeta").textContent = `完成。${output}`;
  } else if (job.status === "cancelled") {
    $("result").innerHTML = `<p>任务已中断。当前 DeepSeek 请求返回后，后端已停止进入后续阶段。</p><ul>${logs}</ul>`;
    $("runMeta").textContent = "已中断。";
  } else {
    $("result").innerHTML = `<p>${escapeHtml(job.error || "任务失败。")}</p><ul>${logs}</ul>`;
    $("runMeta").textContent = "生成失败。";
  }
}

async function pollJob() {
  if (!currentJobId) return;
  try {
    const data = await request(`/api/jobs/${currentJobId}`);
    renderJob(data.job);
  } catch (error) {
    stopPolling();
    setRunning(false);
    $("runMeta").textContent = "状态刷新失败。";
    $("result").innerHTML = `<p>${escapeHtml(error.message)}</p>`;
  }
}

function startPolling() {
  stopPolling();
  pollTimer = window.setInterval(pollJob, 1000);
}

function stopPolling() {
  if (pollTimer) {
    window.clearInterval(pollTimer);
    pollTimer = null;
  }
}

async function refreshStatus() {
  const data = await request("/api/status");
  const pill = $("keyStatus");
  pill.textContent = data.has_api_key ? "config 已连接" : "config 缺少 API key";
  pill.className = `status-pill ${data.has_api_key ? "ready" : "missing"}`;
}

$("stylePreset").addEventListener("change", (event) => applyPreset(event.target.value));

$("previewBtn").addEventListener("click", async () => {
  try {
    const data = await request("/api/preview", collectPayload());
    $("direction").value = data.controls.direction || "";
    $("theme").value = data.controls.theme || "";
    $("notes").value = data.controls.notes || "";
    $("runMeta").textContent = "已补全一个可生成的方向。";
  } catch (error) {
    alert(error.message);
  }
});

$("generateBtn").addEventListener("click", async () => {
  setRunning(true);
  lastResult = "";
  $("stageText").textContent = "创建任务";
  $("elapsedText").textContent = "耗时 0 秒";
  $("percentText").textContent = "0%";
  $("meterFill").style.width = "0%";
  $("runMeta").textContent = "正在创建后台任务。";
  $("result").innerHTML = "<p>任务启动后会显示阶段摘要；最终结果完成后再展开。</p>";
  try {
    const data = await request("/api/generate", collectPayload());
    currentJobId = data.job.id;
    renderJob(data.job);
    startPolling();
    await refreshStatus();
  } catch (error) {
    setRunning(false);
    $("result").innerHTML = `<p>${escapeHtml(error.message)}</p>`;
    $("runMeta").textContent = "启动失败。";
  }
});

$("cancelBtn").addEventListener("click", async () => {
  if (!currentJobId) return;
  $("cancelBtn").disabled = true;
  $("runMeta").textContent = "正在请求中断。";
  try {
    const data = await request(`/api/jobs/${currentJobId}/cancel`, {});
    renderJob(data.job);
  } catch (error) {
    $("runMeta").textContent = error.message;
  }
});

$("copyBtn").addEventListener("click", async () => {
  if (!lastResult) return;
  await navigator.clipboard.writeText(lastResult);
  $("runMeta").textContent = "结果已复制。";
});

refreshStatus().catch(() => {
  $("keyStatus").textContent = "状态检查失败";
  $("keyStatus").className = "status-pill missing";
});
