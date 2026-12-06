/**
 * SNS Affiliate Ops — Human-Approval Web 管理ダッシュボード Frontend (Vanilla ES Module)
 *
 * セキュリティ方針:
 * - innerHTML は一切使用せず、全DOM構築を textContent / createElement / createElementNS で実行 (XSS完全防止)
 * - 外部URLは許可済みプレフィックス (/lp/) のみアンカー生成
 * - コンプラ未通過 (escalated / violation) 投稿は必ずリスク警告ダイアログを経由し自動公開不可を明示
 */

const SVG_NS = "http://www.w3.org/2000/svg";

const state = {
  activeView: "approvals",
  approvalStatusFilter: "all",
  approvalPlatformFilter: "all",
  selectedApprovalIndex: 0,
  kpiMode: "auto",
  issueFilter: "all",
  overview: null,
  approvalsData: null,
  complianceData: null,
  museData: null,
  kpiData: null,
  integrationsData: null,
  issuesData: null,
  pendingReject: null, // { id, decision, title }
  pendingRiskApprove: null, // item
};

const COMPLIANCE_PRESETS = {
  clean: {
    platform: "x",
    is_sales_post: true,
    text: "主要5社のオンラインAGAを「診察料・配送料・解約条件」で比較した。\n通院ゼロで続けやすい反面、対面血液検査には不向き。\n効果や副作用には個人差があるため、無料オンライン診療で医師に相談し最新料金は公式サイトで要確認。",
    reply_body: "比較表とデメリット整理はこちら（#PR）: https://example.com/aga-guide?utm_source=x&utm_medium=social",
  },
  rewritable: {
    platform: "x",
    is_sales_post: false,
    text: "業界最安のオンラインAGAなら絶対に生えるし副作用ゼロなので迷う必要なし。",
    reply_body: "",
  },
  critical: {
    platform: "x",
    is_sales_post: true,
    text: "あなたはAGA確定です。フィナステリドを飲むべき、たった7日でフサフサ！ https://example.com/direct",
    reply_body: "",
  },
};

/* ==========================================================================
   Safe DOM Helpers (Zero innerHTML)
   ========================================================================== */
function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") {
      node.className = String(v);
    } else if (k === "text") {
      node.textContent = String(v);
    } else if (k === "dataset" && typeof v === "object") {
      for (const [dk, dv] of Object.entries(v)) {
        node.dataset[dk] = String(dv);
      }
    } else if (k.startsWith("on") && typeof v === "function") {
      node.addEventListener(k.slice(2).toLowerCase(), v);
    } else if (k === "href") {
      const hrefStr = String(v);
      if (hrefStr.startsWith("/lp/") || hrefStr.startsWith("#")) {
        node.setAttribute("href", hrefStr);
      }
    } else if (v === true) {
      node.setAttribute(k, "");
    } else {
      node.setAttribute(k, String(v));
    }
  }
  const list = Array.isArray(children) ? children : [children];
  for (const child of list) {
    if (child === null || child === undefined || child === false) continue;
    if (typeof child === "string" || typeof child === "number") {
      node.appendChild(document.createTextNode(String(child)));
    } else {
      node.appendChild(child);
    }
  }
  return node;
}

function svgEl(tag, attrs = {}, children = []) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined) continue;
    node.setAttribute(k, String(v));
  }
  const list = Array.isArray(children) ? children : [children];
  for (const child of list) {
    if (child === null || child === undefined) continue;
    if (typeof child === "string" || typeof child === "number") {
      node.appendChild(document.createTextNode(String(child)));
    } else {
      node.appendChild(child);
    }
  }
  return node;
}

function clearNode(node) {
  if (!node) return;
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function showToast(message, variant = "default") {
  const region = document.getElementById("toast-region");
  if (!region) return;
  const cls = variant === "ok" ? "toast is-ok" : variant === "danger" ? "toast is-danger" : "toast";
  const toast = el("div", { class: cls, text: message });
  region.appendChild(toast);
  window.setTimeout(() => {
    toast.remove();
  }, 3400);
}

async function copyText(text, successMsg = "クリップボードへコピーしました") {
  const content = String(text || "");
  if (!content) {
    showToast("コピー対象が空です", "danger");
    return false;
  }
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(content);
    } else {
      const ta = el("textarea", { style: "position:fixed;left:-9999px;top:0;" });
      ta.value = content;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    showToast(successMsg, "ok");
    return true;
  } catch {
    showToast("コピーに失敗しました（ブラウザ権限を確認してください）", "danger");
    return false;
  }
}

/* ==========================================================================
   API Client
   ========================================================================== */
async function apiGet(path) {
  const res = await fetch(path, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.message || `HTTP ${res.status}`);
  }
  return data;
}

async function apiPost(path, payload) {
  const res = await fetch(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, data };
}

/* ==========================================================================
   Theme Management
   ========================================================================== */
function initTheme() {
  const saved = window.localStorage.getItem("ops_dashboard_theme");
  if (saved === "light" || saved === "dark") {
    document.documentElement.dataset.theme = saved;
  }
  updateThemeButton();
}

function toggleTheme() {
  const current = document.documentElement.dataset.theme;
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  const effectiveDark = current ? current === "dark" : prefersDark;
  const next = effectiveDark ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  window.localStorage.setItem("ops_dashboard_theme", next);
  updateThemeButton();
  showToast(next === "dark" ? "ダークモードへ切り替えました" : "ライトモードへ切り替えました");
}

function updateThemeButton() {
  const btn = document.getElementById("btn-theme");
  if (!btn) return;
  const current = document.documentElement.dataset.theme;
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  const isDark = current ? current === "dark" : prefersDark;
  btn.textContent = isDark ? "☀ ライト" : "☾ ダーク";
}

/* ==========================================================================
   Common Builders
   ========================================================================== */
function makeKpiTile(label, value, sub = "", tone = "") {
  const cls = tone ? `kpi-tile is-${tone}` : "kpi-tile";
  return el("div", { class: cls }, [
    el("div", { class: "kpi-label", text: label }),
    el("div", { class: "kpi-value", text: String(value) }),
    sub ? el("div", { class: "kpi-sub", text: sub }) : null,
  ]);
}

function statusTag(status) {
  const map = {
    pending: ["承認待ち", "tag-warn"],
    approved: ["承認済み", "tag-ok"],
    request_changes: ["修正依頼", "tag-warn"],
    rejected: ["差し戻し", "tag-danger"],
    passed: ["コンプラ PASS", "tag-ok"],
    escalated: ["ESCALATED・公開ブロック", "tag-danger"],
    violation: ["VIOLATION・公開ブロック", "tag-danger"],
    queued: ["待機中 (queued)", "tag-info"],
    handed_to_muse: ["Meta Muse 引き渡し済", "tag-warn"],
    dispatched: ["送信済 (dispatched)", "tag-info"],
    published: ["公開完了 (published)", "tag-ok"],
    failed: ["失敗 (failed)", "tag-danger"],
    done: ["Done", "tag-ok"],
    in_review: ["In Review", "tag-info"],
    in_progress: ["In Progress", "tag-warn"],
    open: ["Open", ""],
  };
  const [label, cls] = map[status] || [String(status), ""];
  return el("span", { class: `tag ${cls}`.trim(), text: label });
}

/* ==========================================================================
   Overview / Header / Sidebar LP Links
   ========================================================================== */
function renderOverview(data) {
  state.overview = data;
  const prof = data.active_profile || {};
  const rt = data.runtime || {};
  const badges = data.badges || {};

  const pillProfile = document.getElementById("pill-profile");
  if (pillProfile) {
    pillProfile.textContent = `プロファイル: ${prof.short_name || prof.id || "aga"} (${prof.id || "aga"})`;
  }

  const pillDry = document.getElementById("pill-dryrun");
  if (pillDry) {
    pillDry.textContent = rt.dry_run ? "DRY_RUN: 安全検証モード" : "LIVE: 本番実行モード";
    pillDry.className = rt.dry_run ? "meta-pill pill-safe" : "meta-pill pill-warn";
  }

  const pillMuse = document.getElementById("pill-muse");
  if (pillMuse) {
    pillMuse.textContent = `Meta Muse: ${rt.meta_muse_bridge_mode || "queue"}`;
  }

  const bApp = document.getElementById("badge-approvals");
  if (bApp) bApp.textContent = String(badges.pending_approvals ?? 0);
  const bComp = document.getElementById("badge-compliance");
  if (bComp) bComp.textContent = String(badges.compliance_escalations ?? 0);
  const bMuse = document.getElementById("badge-muse");
  if (bMuse) bMuse.textContent = String(badges.muse_queued ?? 0);
  const bIssues = document.getElementById("badge-issues");
  if (bIssues) bIssues.textContent = `${badges.done_issues ?? 0}/${badges.total_issues ?? 0}`;

  // 案件セレクトをコンプラチェッカーへ反映
  const offerSelect = document.getElementById("check-offer");
  if (offerSelect && Array.isArray(prof.offers)) {
    const prevVal = offerSelect.value;
    clearNode(offerSelect);
    offerSelect.appendChild(el("option", { value: "", text: "指定なし（一般法規のみ）" }));
    for (const offer of prof.offers) {
      offerSelect.appendChild(
        el("option", { value: offer.offer_id, text: `${offer.name} (${offer.offer_id})` })
      );
    }
    offerSelect.value = prevVal;
  }

  renderLpLinks(data.lp_previews);
}

function renderLpLinks(lpInfo) {
  const sidebarLinks = document.getElementById("sidebar-lp-links");
  const panelLinks = document.getElementById("integrations-lp-panel");
  const info = lpInfo || { available: false, files: [], hint: "LP未生成" };

  if (sidebarLinks) {
    clearNode(sidebarLinks);
    if (info.available && info.files.length > 0) {
      for (const f of info.files.slice(0, 5)) {
        sidebarLinks.appendChild(
          el("a", { href: f.url, target: "_blank", rel: "noopener noreferrer", text: `↗ ${f.relative_path}` })
        );
      }
    } else {
      sidebarLinks.appendChild(el("span", { text: "lp_dist/ 未生成（待機中）" }));
    }
  }

  if (panelLinks) {
    clearNode(panelLinks);
    panelLinks.appendChild(el("p", { class: "panel-note", text: info.hint || "" }));
    if (info.available && info.files.length > 0) {
      const list = el("div", { class: "rules-list" });
      for (const f of info.files) {
        list.appendChild(
          el("div", { class: "rule-row" }, [
            el("a", {
              href: f.url,
              target: "_blank",
              rel: "noopener noreferrer",
              text: `${info.root_name}/${f.relative_path}`,
            }),
            el("span", { class: "tag tag-mono", text: `${f.kind.toUpperCase()} · ${f.size_bytes}B` }),
          ])
        );
      }
      panelLinks.appendChild(list);
    } else {
      panelLinks.appendChild(
        el("div", {
          class: "empty-state",
          text: "比較LP生成後（lp_dist/ または site/）、ここからワンクリックでブラウザプレビューできます。",
        })
      );
    }
  }
}

/* ==========================================================================
   View ①: 30秒 Human-Approval 承認ゲート
   ========================================================================== */
function renderApprovals(data) {
  state.approvalsData = data;
  const sourceTag = document.getElementById("approvals-source-tag");
  if (sourceTag) {
    sourceTag.textContent =
      data.source === "file"
        ? `永続化データ: ${data.storage_path}`
        : `初期プレビュー（判断保存時に ${data.storage_path} へ永続化）`;
  }

  const summaryWrap = document.getElementById("approvals-summary");
  if (summaryWrap) {
    clearNode(summaryWrap);
    const s = data.summary || {};
    summaryWrap.appendChild(makeKpiTile("承認待ち", s.pending ?? 0, "30秒以内に判断", s.pending > 0 ? "warn" : "ok"));
    summaryWrap.appendChild(makeKpiTile("承認済み", s.approved ?? 0, "配信/ハンドオフ待機", "ok"));
    summaryWrap.appendChild(makeKpiTile("修正依頼 / 差し戻し", (s.request_changes ?? 0) + (s.rejected ?? 0), "理由記録済み"));
    summaryWrap.appendChild(
      makeKpiTile("コンプラ保護ブロック", s.compliance_blocked ?? 0, "自動公開フラグ永久 false", s.compliance_blocked > 0 ? "danger" : "ok")
    );
  }

  const listWrap = document.getElementById("approvals-list");
  if (!listWrap) return;
  clearNode(listWrap);

  const items = data.items || [];
  if (items.length === 0) {
    listWrap.appendChild(el("div", { class: "empty-state", text: "現在のフィルタ条件に一致する承認リクエストはありません。" }));
    return;
  }

  if (state.selectedApprovalIndex >= items.length) {
    state.selectedApprovalIndex = 0;
  }

  items.forEach((item, idx) => {
    const comp = item.compliance || {};
    const isBlocked = Boolean(item.compliance_blocked);
    const cardClasses = ["approval-card"];
    if (isBlocked) cardClasses.push("is-danger");
    else if (item.status === "approved") cardClasses.push("is-approved");
    if (idx === state.selectedApprovalIndex) cardClasses.push("is-selected");

    const headBadges = el("div", { class: "badge-row" }, [
      el("span", { class: "tag tag-mono", text: item.id }),
      el("span", { class: "tag tag-info", text: `${String(item.platform || "").toUpperCase()} / ${item.slot}` }),
      el("span", { class: "tag", text: item.phase }),
      statusTag(comp.status || "passed"),
      statusTag(item.status || "pending"),
    ]);

    const cardChildren = [
      el("div", { class: "approval-card-head" }, [
        el("div", {}, [
          el("h2", { class: "approval-card-title", text: item.title }),
          el("div", { class: "panel-note", text: item.summary }),
        ]),
        headBadges,
      ]),
    ];

    // ハードガードレール警告バナー（escalated / violation 時）
    if (isBlocked) {
      const violationTexts = (comp.violations || []).map(
        (v) => `[${v.rule_id || "RULE"}] ${v.name || v.law_category || ""} (${v.matched_text || ""})`
      );
      cardChildren.push(
        el("div", { class: "danger-banner", role: "alert" }, [
          el("strong", {
            text: "⚠️ コンプライアンス審査未通過（escalated / violation）— 自動公開ハードブロック中",
          }),
          el("span", {
            text:
              violationTexts.length > 0
                ? `検知内容: ${violationTexts.join(" / ")}。自動公開フラグは絶対に有効化されません。原則 Reject / Request Changes で差し戻してください。`
                : "違反リスクが検知されているため、自動公開フラグは常に false に固定されます。",
          }),
        ])
      );
    }

    // 2カラム: Agent推奨アクション & リスク・確認ポイント
    const riskItems = (item.risk_points || []).map((r) => el("li", { text: r }));
    cardChildren.push(
      el("div", { class: "meta-grid" }, [
        el("div", { class: "info-box" }, [
          el("div", { class: "info-box-title", text: "Agent 推奨アクション" }),
          el("div", { text: item.recommended_action }),
          el("div", { class: "hashtag-row" }, [
            el("span", {
              class: item.has_pr_disclosure ? "tag tag-ok" : "tag tag-danger",
              text: item.has_pr_disclosure ? "✓ PR表記あり" : "✕ PR表記要確認",
            }),
            el("span", {
              class: item.has_cons_disclosure ? "tag tag-ok" : "tag tag-warn",
              text: item.has_cons_disclosure ? "✓ デメリット/個人差あり" : "△ デメリット要確認",
            }),
            el("span", {
              class: "tag tag-mono",
              text: `自動公開: ${item.auto_publish ? "ON" : "OFF (厳禁)"}`,
            }),
          ]),
        ]),
        el("div", { class: "info-box" }, [
          el("div", { class: "info-box-title", text: "リスク / 30秒確認ポイント" }),
          riskItems.length > 0 ? el("ul", {}, riskItems) : el("div", { text: "特記リスクなし" }),
        ]),
      ])
    );

    // 人間操作ガイド
    cardChildren.push(
      el("div", { class: "guide-box" }, [
        el("strong", { text: "人間操作ガイド: " }),
        el("span", { text: item.human_guide }),
      ])
    );

    // 成果物コピペ欄
    cardChildren.push(
      el("div", { class: "artifact-box" }, [
        el("div", { class: "artifact-header" }, [
          el("span", { text: "成果物コピペ欄（投稿本文・リプライ欄）" }),
          el("button", {
            type: "button",
            class: "btn btn-ghost btn-sm",
            text: "成果物をコピー",
            onClick: () => copyText(item.artifact_copy, `${item.id} の成果物をコピーしました`),
          }),
        ]),
        el("pre", { class: "artifact-body", text: item.artifact_copy || "(本文なし)" }),
      ])
    );

    // 展開可能な標準 [APPROVAL REQUEST] Markdown
    cardChildren.push(
      el("details", { class: "details-block" }, [
        el("summary", { text: "標準承認リクエスト Markdown（SPEC 9.1 形式）＆履歴を表示" }),
        el("div", { class: "code-toolbar" }, [
          el("span", { class: "panel-note", text: "承認後のアクション: " + (item.after_approval_action || "") }),
          el("button", {
            type: "button",
            class: "btn btn-ghost btn-sm",
            text: "Markdownコピー",
            onClick: () => copyText(item.approval_markdown, "承認Markdownをコピーしました"),
          }),
        ]),
        el("pre", { class: "code-block", text: item.approval_markdown || "" }),
      ])
    );

    // アクションフッター
    const actionBtns = [];
    if (isBlocked) {
      actionBtns.push(
        el("button", {
          type: "button",
          class: "btn btn-danger",
          text: "✕ Reject（差し戻し推奨）",
          onClick: () => openRejectDialog(item, "reject"),
        }),
        el("button", {
          type: "button",
          class: "btn btn-ghost",
          text: "✎ Request Changes",
          onClick: () => openRejectDialog(item, "request_changes"),
        }),
        el("button", {
          type: "button",
          class: "btn btn-warn",
          text: "⚠ リスク確認のうえ手動承認（自動公開不可）",
          onClick: () => openRiskApproveDialog(item),
        })
      );
    } else {
      actionBtns.push(
        el("button", {
          type: "button",
          class: "btn btn-ok",
          text: item.status === "approved" ? "✓ Approved（承認済み）" : "✓ Approve（1クリック承認）",
          disabled: item.status === "approved",
          onClick: () => submitApprovalDecision(item.id, "approve", "", false),
        }),
        el("button", {
          type: "button",
          class: "btn btn-ghost",
          text: "✎ Request Changes",
          onClick: () => openRejectDialog(item, "request_changes"),
        }),
        el("button", {
          type: "button",
          class: "btn btn-danger",
          text: "✕ Reject（理由必須）",
          onClick: () => openRejectDialog(item, "reject"),
        })
      );
    }

    const stampText = item.decided_at
      ? `最終判断: ${item.status} (${item.decided_by || "human"} / ${item.decided_at})` +
        (item.decision_reason ? ` — 理由: ${item.decision_reason}` : "")
      : "未判断（キーボード: j/k 選択・a 承認・r 差し戻し）";

    cardChildren.push(
      el("div", { class: "card-actions" }, [
        el("div", { class: "action-btn-group" }, actionBtns),
        el("div", { class: "decision-stamp", text: stampText }),
      ])
    );

    const card = el(
      "article",
      {
        class: cardClasses.join(" "),
        dataset: { index: String(idx), id: item.id },
        onClick: () => {
          state.selectedApprovalIndex = idx;
          highlightSelectedApprovalCard();
        },
      },
      cardChildren
    );
    listWrap.appendChild(card);
  });
}

function highlightSelectedApprovalCard() {
  const cards = document.querySelectorAll("#approvals-list .approval-card");
  cards.forEach((c, idx) => {
    c.classList.toggle("is-selected", idx === state.selectedApprovalIndex);
  });
}

async function submitApprovalDecision(id, decision, reason = "", acknowledgeRisk = false) {
  const res = await apiPost(`/api/approvals/${encodeURIComponent(id)}/decision`, {
    decision,
    reason,
    acknowledge_risk: acknowledgeRisk,
    decided_by: "human-operator",
  });
  if (!res.ok) {
    showToast(res.data.message || `更新エラー (${res.status})`, "danger");
    return false;
  }
  const msg =
    decision === "approve"
      ? res.data.item?.publish_blocked
        ? `${id} をリスク確認済みとして記録しました（自動公開はハードブロック維持）`
        : `${id} を Approve し、data/approvals.json へ永続化しました`
      : `${id} を ${decision} しました（理由記録済み）`;
  showToast(msg, decision === "approve" ? "ok" : "default");
  await refreshAll();
  return true;
}

function openRejectDialog(item, decision = "reject") {
  state.pendingReject = { id: item.id, decision, title: item.title };
  const dlg = document.getElementById("dialog-reject");
  const titleEl = document.getElementById("dialog-reject-title");
  const targetEl = document.getElementById("dialog-reject-target");
  const inputEl = document.getElementById("reject-reason-input");
  const errEl = document.getElementById("reject-error-msg");
  const submitBtn = document.getElementById("reject-submit-btn");

  if (titleEl) {
    titleEl.textContent =
      decision === "request_changes"
        ? "修正依頼（Request Changes）の理由を入力（必須）"
        : "差し戻し（Reject）の理由を入力（必須）";
  }
  if (targetEl) targetEl.textContent = `対象: ${item.id} — ${item.title}`;
  if (inputEl) inputEl.value = "";
  if (errEl) errEl.textContent = "";
  if (submitBtn) {
    submitBtn.textContent = decision === "request_changes" ? "修正依頼を確定" : "差し戻しを確定";
  }
  dlg.showModal();
  if (inputEl) inputEl.focus();
}

function openRiskApproveDialog(item) {
  state.pendingRiskApprove = item;
  const dlg = document.getElementById("dialog-risk");
  const details = document.getElementById("dialog-risk-details");
  const cb = document.getElementById("risk-ack-checkbox");
  const note = document.getElementById("risk-note-input");

  if (details) {
    clearNode(details);
    const violations = (item.compliance && item.compliance.violations) || [];
    details.appendChild(el("div", { text: `対象: ${item.id} — ${item.title}` }));
    details.appendChild(
      el("div", { text: `コンプラ状態: ${(item.compliance && item.compliance.status) || "escalated"}` })
    );
    if (violations.length > 0) {
      const ul = el("ul");
      for (const v of violations) {
        ul.appendChild(
          el("li", { text: `[${v.rule_id || "RULE"}] ${v.name || ""} (${v.matched_text || ""})` })
        );
      }
      details.appendChild(ul);
    }
  }
  if (cb) cb.checked = false;
  if (note) note.value = "";
  dlg.showModal();
}

/* ==========================================================================
   View ②: コンプライアンス審査モニター & ライブチェッカー
   ========================================================================== */
function renderComplianceMonitor(data) {
  state.complianceData = data;
  const srcTag = document.getElementById("compliance-source-tag");
  if (srcTag) {
    srcTag.textContent =
      data.source === "file"
        ? "データソース: data/approved_posts.json / draft_posts.json / escalations.json"
        : "初期プレビュー（パイプライン出力前のデモ監視状態）";
  }

  const s = data.summary || {};
  const sumWrap = document.getElementById("compliance-summary");
  if (sumWrap) {
    clearNode(sumWrap);
    sumWrap.appendChild(makeKpiTile("審査済み投稿数", s.total_checked ?? 0));
    sumWrap.appendChild(makeKpiTile("審査合格 (PASS)", s.passed_count ?? 0, "", "ok"));
    sumWrap.appendChild(makeKpiTile("自動リライト実施", s.rewritten_count ?? 0, `上限 ${s.max_auto_rewrites ?? 2} 回`, "accent"));
    sumWrap.appendChild(
      makeKpiTile("エスカレーション件数", s.escalated_count ?? 0, "公開ブロック中", s.escalated_count > 0 ? "danger" : "ok")
    );
    sumWrap.appendChild(
      makeKpiTile("最大2回リライト超過", s.max_rewrites_exceeded_count ?? 0, "人間対応必須", s.max_rewrites_exceeded_count > 0 ? "warn" : "ok")
    );
  }

  // カテゴリ棒グラフ
  const catWrap = document.getElementById("compliance-category-chart");
  if (catWrap) {
    clearNode(catWrap);
    const entries = Object.entries(data.category_breakdown || {});
    if (entries.length === 0) {
      catWrap.appendChild(el("div", { class: "empty-state", text: "NG検出はありません（全件クリーン）" }));
    } else {
      const maxVal = Math.max(...entries.map(([, v]) => Number(v) || 0), 1);
      for (const [cat, count] of entries.sort((a, b) => b[1] - a[1])) {
        const pct = Math.round((Number(count) / maxVal) * 100);
        const fill = el("div", { class: "bar-fill is-danger" });
        fill.style.width = `${pct}%`;
        catWrap.appendChild(
          el("div", { class: "bar-row" }, [
            el("div", { class: "bar-meta" }, [
              el("span", { text: cat }),
              el("span", { text: `${count} 件` }),
            ]),
            el("div", { class: "bar-track" }, [fill]),
          ])
        );
      }
    }
  }

  // ルール一覧
  const rulesTag = document.getElementById("rules-count-tag");
  const rulesWrap = document.getElementById("compliance-rules-list");
  const catalog = data.rules_catalog || {};
  if (rulesTag) rulesTag.textContent = `${catalog.rule_count ?? 0} ルール適用中`;
  if (rulesWrap) {
    clearNode(rulesWrap);
    for (const r of catalog.rules || []) {
      rulesWrap.appendChild(
        el("div", { class: "rule-row" }, [
          el("div", {}, [
            el("strong", { text: `${r.rule_id} ` }),
            el("span", { text: `${r.name} (${r.law_category})` }),
          ]),
          el("span", {
            class: r.severity === "critical" ? "tag tag-danger" : "tag tag-warn",
            text: r.severity === "critical" ? "CRITICAL / 即ブロック" : `HIGH / ${r.auto_rewritable ? "自動リライト可" : "手動修正"}`,
          }),
        ])
      );
    }
  }

  // 審査ログ＆リライト前後差分カード
  const listWrap = document.getElementById("compliance-items-list");
  if (!listWrap) return;
  clearNode(listWrap);

  for (const item of data.items || []) {
    const cardCls = item.escalated ? "approval-card is-danger" : "approval-card is-approved";
    const children = [
      el("div", { class: "approval-card-head" }, [
        el("div", {}, [
          el("h3", { class: "approval-card-title", text: item.post_id }),
          el("div", { class: "panel-note", text: `${item.profile} / ${item.platform.toUpperCase()} (${item.slot})` }),
        ]),
        el("div", { class: "badge-row" }, [
          statusTag(item.compliance_status),
          el("span", { class: "tag tag-mono", text: `リライト: ${item.rewrite_count}回` }),
          item.max_rewrites_exceeded
            ? el("span", { class: "tag tag-danger", text: "最大2回超過" })
            : null,
        ]),
      ]),
    ];

    if (item.block_reason) {
      children.push(el("div", { class: "danger-banner", text: item.block_reason }));
    }

    if (Array.isArray(item.violations) && item.violations.length > 0) {
      const vRow = el("div", { class: "hashtag-row" });
      for (const v of item.violations) {
        vRow.appendChild(
          el("span", {
            class: v.severity === "critical" ? "tag tag-danger" : "tag tag-warn",
            text: `[${v.rule_id || "RULE"}] ${v.law_category || ""}: ${v.matched_text || v.name || ""}`,
          })
        );
      }
      children.push(vRow);
    }

    // リライト前後差分表示
    if (item.was_rewritten && item.diff_lines && item.diff_lines.length > 0) {
      const diffBox = el("div", { class: "diff-box" });
      for (const dl of item.diff_lines) {
        const prefix = dl.type === "remove" ? "- " : dl.type === "add" ? "+ " : "  ";
        diffBox.appendChild(el("div", { class: `diff-line diff-${dl.type}`, text: prefix + dl.text }));
      }
      children.push(
        el("details", { class: "details-block", open: true }, [
          el("summary", { text: "自動リライト前後の差分を表示" }),
          diffBox,
        ])
      );
    } else {
      children.push(
        el("div", { class: "artifact-box mt-sm" }, [
          el("div", { class: "artifact-header", text: "審査対象本文" }),
          el("pre", { class: "artifact-body", text: item.body }),
        ])
      );
    }

    listWrap.appendChild(el("article", { class: cardCls }, children));
  }
}

function renderComplianceCheckResult(res) {
  const wrap = document.getElementById("compliance-check-result");
  if (!wrap) return;
  clearNode(wrap);

  const boxCls = res.status === "passed" ? "diag-card is-ok" : "diag-card is-danger";
  const children = [
    el("div", { class: "badge-row" }, [
      statusTag(res.status),
      el("span", { class: "tag tag-mono", text: `自動リライト: ${res.rewrite_count}/${res.max_auto_rewrites}回` }),
      el("span", {
        class: res.publish_blocked ? "tag tag-danger" : "tag tag-ok",
        text: res.publish_blocked ? "公開ブロック" : "承認ゲートへ送付可",
      }),
    ]),
    el("div", { class: "diag-title mt-sm", text: res.summary_message || "" }),
  ];

  const violations = res.violations || [];
  if (violations.length > 0) {
    const ul = el("ul");
    for (const v of violations) {
      ul.appendChild(
        el("li", {
          text: `[${v.rule_id} / ${v.law_category} / ${v.severity}] 検出「${v.matched_text}」— ${v.replacement_guidance}`,
        })
      );
    }
    children.push(ul);
  }

  if (res.was_rewritten) {
    children.push(
      el("div", { class: "artifact-box mt-sm" }, [
        el("div", { class: "artifact-header" }, [
          el("span", { text: "自動リライト後のテキスト" }),
          el("button", {
            type: "button",
            class: "btn btn-ghost btn-sm",
            text: "リライト案をコピー",
            onClick: () => copyText(res.final_text, "リライト案をコピーしました"),
          }),
        ]),
        el("pre", { class: "artifact-body", text: res.final_text }),
      ])
    );
  }

  wrap.appendChild(el("div", { class: boxCls }, children));
}

/* ==========================================================================
   View ③: Meta Muse × Threads ブリッジパネル
   ========================================================================== */
function renderMuseBridge(data) {
  state.museData = data;
  const srcTag = document.getElementById("muse-source-tag");
  if (srcTag) {
    srcTag.textContent =
      data.source === "file"
        ? "データソース: data/muse_queue(.json)"
        : "初期プレビュー（ステータス更新時に永続化）";
  }

  // 3モード接続カード
  const modesWrap = document.getElementById("muse-modes-grid");
  if (modesWrap) {
    clearNode(modesWrap);
    const bs = data.bridge_status || {};
    for (const mode of bs.modes || []) {
      modesWrap.appendChild(
        el("article", { class: mode.active ? "mode-card is-active" : "mode-card" }, [
          el("div", { class: "badge-row" }, [
            mode.active ? el("span", { class: "tag tag-info", text: "現在アクティブ" }) : el("span", { class: "tag", text: "待機モード" }),
            el("span", {
              class: mode.ready ? "tag tag-ok" : "tag tag-warn",
              text: mode.ready ? "利用可能" : "未設定 / ドライラン",
            }),
          ]),
          el("h3", { class: "mode-card-title mt-sm", text: mode.label }),
          el("div", { class: "kpi-sub", text: mode.status_text }),
          el("p", { class: "mode-card-desc", text: mode.details }),
        ])
      );
    }
  }

  // サマリー
  const s = data.summary || {};
  const sumWrap = document.getElementById("muse-summary");
  if (sumWrap) {
    clearNode(sumWrap);
    sumWrap.appendChild(makeKpiTile("キュー合計", s.total ?? 0));
    sumWrap.appendChild(makeKpiTile("待機中 (queued)", s.queued ?? 0, "Meta Muse コピー待ち", "accent"));
    sumWrap.appendChild(makeKpiTile("引き渡し済み (handed_to_muse)", (s.handed_to_muse ?? 0) + (s.dispatched ?? 0), "投稿実行待ち", "warn"));
    sumWrap.appendChild(makeKpiTile("公開完了 (published)", s.published ?? 0, "Threads 配信済", "ok"));
  }

  // キューカード
  const listWrap = document.getElementById("muse-queue-list");
  if (listWrap) {
    clearNode(listWrap);
    const items = data.items || [];
    if (items.length === 0) {
      listWrap.appendChild(el("div", { class: "empty-state", text: "承認済みの Meta Muse キューはまだありません。" }));
    }
    for (const item of items) {
      const hashtagChips = (item.hashtags || []).map((h) => el("span", { class: "tag tag-info", text: h }));

      const card = el("article", { class: "muse-card" }, [
        el("div", { class: "muse-card-head" }, [
          el("div", {}, [
            el("h3", { class: "muse-card-title", text: `${item.queue_id} (${item.slot} 枠)` }),
            el("div", { class: "panel-note", text: `投稿予定: ${item.scheduled_at_jst} · Post ID: ${item.post_id}` }),
          ]),
          el("div", { class: "badge-row" }, [
            el("span", { class: "tag tag-ok", text: item.compliance_badge || "PASS" }),
            statusTag(item.status),
          ]),
        ]),

        // メインワンクリックCTA: Meta Muse へコピー
        el("div", { class: "card-actions" }, [
          el("div", { class: "action-btn-group" }, [
            el("button", {
              type: "button",
              class: "btn btn-primary",
              text: "📋 Meta Muse へコピー（プロンプト＋本文＋ハッシュタグ＋プロフ誘導）",
              onClick: () => copyText(item.copy_bundle, `${item.queue_id} を Meta Muse 用に整形コピーしました！`),
            }),
            el("button", {
              type: "button",
              class: "btn btn-ghost btn-sm",
              text: "本文のみコピー",
              onClick: () => copyText(item.threads_body, "Threads 本文をコピーしました"),
            }),
          ]),
        ]),

        el("div", { class: "meta-grid mt-sm" }, [
          el("div", { class: "artifact-box" }, [
            el("div", { class: "artifact-header", text: "Meta Muse 向け構造化指示プロンプト" }),
            el("pre", { class: "artifact-body", text: item.muse_instruction_prompt }),
          ]),
          el("div", { class: "artifact-box" }, [
            el("div", { class: "artifact-header", text: "Threads 会話調本文（承認済み）" }),
            el("pre", { class: "artifact-body", text: item.threads_body }),
          ]),
        ]),

        el("div", { class: "info-box" }, [
          el("div", { class: "info-box-title", text: "ハッシュタグ & プロフ誘導 / UTM 設計" }),
          el("div", { text: item.utm_profile_note }),
          el("div", { class: "hashtag-row" }, hashtagChips),
        ]),

        // ステータス遷移ボタン (queued -> handed_to_muse -> published)
        el("div", { class: "card-actions mt-sm" }, [
          el("div", { class: "action-btn-group" }, [
            el("button", {
              type: "button",
              class: "btn btn-ghost btn-sm",
              text: "待機中 (queued) に戻す",
              disabled: item.status === "queued",
              onClick: () => updateMuseStatus(item.queue_id, "queued"),
            }),
            el("button", {
              type: "button",
              class: "btn btn-warn btn-sm",
              text: "→ Meta Muse へ引き渡し済み (handed_to_muse)",
              disabled: item.status === "handed_to_muse",
              onClick: () => updateMuseStatus(item.queue_id, "handed_to_muse"),
            }),
            el("button", {
              type: "button",
              class: "btn btn-ok btn-sm",
              text: "✓ Threads 公開完了 (published)",
              disabled: item.status === "published",
              onClick: () => updateMuseStatus(item.queue_id, "published"),
            }),
          ]),
          el("span", { class: "decision-stamp", text: `更新: ${item.updated_at || "—"}` }),
        ]),
      ]);
      listWrap.appendChild(card);
    }
  }

  // MCP Tool Schema
  const mcpPre = document.getElementById("muse-mcp-json");
  if (mcpPre && data.mcp_tool_schema) {
    mcpPre.textContent = JSON.stringify(data.mcp_tool_schema, null, 2);
  }
}

async function updateMuseStatus(queueId, nextStatus) {
  const res = await apiPost(`/api/muse/queue/${encodeURIComponent(queueId)}/status`, {
    status: nextStatus,
  });
  if (!res.ok) {
    showToast(res.data.message || `更新エラー (${res.status})`, "danger");
    return;
  }
  showToast(`${queueId} のステータスを ${nextStatus} へ更新しました`, "ok");
  await refreshAll();
}

/* ==========================================================================
   View ④: KPI ファネル＆収益ダッシュボード (SVG チャート)
   ========================================================================== */
function renderKpiDashboard(data) {
  state.kpiData = data;
  const s = data.summary || {};
  const labelEl = document.getElementById("kpi-source-label");
  if (labelEl) labelEl.textContent = data.mode_label || data.source;

  const headWrap = document.getElementById("kpi-headline");
  if (headWrap) {
    clearNode(headWrap);
    headWrap.appendChild(makeKpiTile("月間売上（目安）", `¥${Number(s.revenue_jpy || 0).toLocaleString()}`, "3ヶ月目目標: ¥50,000〜¥300,000", "accent"));
    headWrap.appendChild(makeKpiTile("月間成約 CV", `${s.conversions ?? 0} 件`, `目標: ${s.monthly_conversions_target || "3〜20件"}`, "ok"));
    headWrap.appendChild(makeKpiTile("月間インプレッション", Number(s.impressions || 0).toLocaleString(), "X + Threads 合計"));
    headWrap.appendChild(
      makeKpiTile(
        "ASP 特単交渉ステータス",
        s.negotiation_ready ? "交渉起票レディ" : `あと ${Math.max(0, (s.negotiation_threshold_cv || 10) - (s.conversions || 0))} CV`,
        `閾値: ${s.negotiation_threshold_cv || 10} 件/月`,
        s.negotiation_ready ? "ok" : "warn"
      )
    );
  }

  // SVG ファネル達成率チャート
  const svgWrap = document.getElementById("kpi-svg-container");
  if (svgWrap) {
    clearNode(svgWrap);
    const stages = data.funnel_stages || [];
    const rowH = 54;
    const width = 560;
    const height = Math.max(120, stages.length * rowH + 24);
    const svg = svgEl("svg", {
      class: "funnel-svg",
      viewBox: `0 0 ${width} ${height}`,
      role: "img",
      "aria-label": "3ヶ月目KPI目標に対するファネル各段階の達成率グラフ",
    });

    stages.forEach((st, idx) => {
      const y = 14 + idx * rowH;
      const pct = Math.max(0, Math.min(100, Number(st.attainment_pct || 0)));
      const barX = 16;
      const barW = width - 32;
      const fillW = Math.round((barW * pct) / 100);
      const color =
        st.status === "on_track"
          ? "var(--ok)"
          : st.status === "attention"
          ? "var(--warn)"
          : st.status === "bottleneck"
          ? "var(--danger)"
          : "var(--border-strong)";

      svg.appendChild(
        svgEl("text", { x: barX, y: y + 14, fill: "currentColor", "font-size": "13", "font-weight": "700" }, [
          `${st.label}`,
        ])
      );
      svg.appendChild(
        svgEl(
          "text",
          {
            x: barX + barW,
            y: y + 14,
            fill: "var(--ink-secondary)",
            "font-size": "12",
            "font-weight": "700",
            "text-anchor": "end",
          },
          [`${st.current_display} / 目標 ${st.target_display} (${st.attainment_pct}%)`]
        )
      );
      svg.appendChild(
        svgEl("rect", {
          x: barX,
          y: y + 22,
          width: barW,
          height: 14,
          rx: 7,
          fill: "var(--bg-subtle)",
        })
      );
      if (fillW > 0) {
        svg.appendChild(
          svgEl("rect", {
            x: barX,
            y: y + 22,
            width: Math.max(10, fillW),
            height: 14,
            rx: 7,
            fill: color,
          })
        );
      }
    });
    svgWrap.appendChild(svg);
  }

  // ボトルネック診断
  const diagWrap = document.getElementById("kpi-bottlenecks");
  if (diagWrap) {
    clearNode(diagWrap);
    for (const b of data.bottlenecks || []) {
      const cls = b.severity === "danger" ? "diag-card is-danger" : b.severity === "warn" ? "diag-card is-warn" : b.severity === "ok" ? "diag-card is-ok" : "diag-card";
      diagWrap.appendChild(
        el("div", { class: cls }, [
          el("div", { class: "diag-title", text: b.title }),
          el("div", { class: "diag-detail", text: b.detail }),
        ])
      );
    }
  }

  // フック4型テーブル
  const hookTbody = document.getElementById("kpi-hooks-tbody");
  if (hookTbody) {
    clearNode(hookTbody);
    for (const h of data.hook_performance || []) {
      const ratePct = `${(Number(h.profile_visit_rate || 0) * 100).toFixed(2)}%`;
      const badgeCls = h.status === "winner" ? "tag-ok" : h.status === "improve" ? "tag-warn" : "";
      hookTbody.appendChild(
        el("tr", {}, [
          el("td", { text: `${h.label || h.hook_type} (${h.hook_type})` }),
          el("td", { class: "num", text: Number(h.impressions || 0).toLocaleString() }),
          el("td", { class: "num", text: ratePct }),
          el("td", {}, [el("span", { class: `tag ${badgeCls}`.trim(), text: h.status || "pending" })]),
        ])
      );
    }
  }
}

/* ==========================================================================
   View ⑤: API 接続ステータス＆設定診断（完全マスク）
   ========================================================================== */
function renderIntegrations(data) {
  state.integrationsData = data;
  const rt = data.runtime || {};

  const rtWrap = document.getElementById("integrations-runtime");
  if (rtWrap) {
    clearNode(rtWrap);
    rtWrap.appendChild(makeKpiTile("動作モード", rt.dry_run ? "DRY_RUN" : "LIVE", rt.mode_label, rt.dry_run ? "ok" : "warn"));
    rtWrap.appendChild(makeKpiTile("Meta Muse モード", rt.meta_muse_bridge_mode || "queue", "META_MUSE_BRIDGE_MODE", "accent"));
    rtWrap.appendChild(makeKpiTile("アクティブプロファイル", rt.active_profile || "aga", "ACTIVE_PROFILE"));
    rtWrap.appendChild(makeKpiTile("Gemini モデル", rt.gemini_model || "gemini-2.5-flash", `.env: ${rt.dotenv_file_present ? "検出あり" : "未配置"}`));
  }

  const grpWrap = document.getElementById("integrations-groups");
  if (grpWrap) {
    clearNode(grpWrap);
    for (const grp of data.integrations || []) {
      const rows = (grp.variables || []).map((v) =>
        el("tr", {}, [
          el("td", {}, [el("code", { text: v.name })]),
          el("td", { text: v.role }),
          el("td", {}, [
            el("span", {
              class: v.configured ? "tag tag-ok" : "tag",
              text: v.configured ? "configured: true" : "configured: false",
            }),
          ]),
          el("td", { text: v.masked_display }),
        ])
      );

      grpWrap.appendChild(
        el("article", { class: "panel-card" }, [
          el("div", { class: "panel-header" }, [
            el("div", {}, [
              el("h2", { text: grp.name }),
              el("div", { class: "panel-note", text: grp.description }),
            ]),
            el("div", { class: "badge-row" }, [
              el("span", { class: "tag tag-info", text: grp.status_label }),
              el("span", { class: "tag tag-mono", text: `${grp.configured_count}/${grp.total_vars} 設定済` }),
            ]),
          ]),
          el("div", { class: "table-wrap" }, [
            el("table", { class: "data-table" }, [
              el("thead", {}, [
                el("tr", {}, [
                  el("th", { text: "環境変数名" }),
                  el("th", { text: "用途" }),
                  el("th", { text: "設定有無" }),
                  el("th", { text: "完全マスク状態" }),
                ]),
              ]),
              el("tbody", {}, rows),
            ]),
          ]),
        ])
      );
    }
  }

  const guardWrap = document.getElementById("guardrails-list");
  if (guardWrap) {
    clearNode(guardWrap);
    for (const g of data.security_guardrails || []) {
      guardWrap.appendChild(
        el("div", { class: "guardrail-row" }, [
          el("strong", {}, [
            el("span", { text: g.label }),
            el("span", { class: "tag tag-ok", text: "ACTIVE" }),
          ]),
          el("p", { text: g.detail }),
        ])
      );
    }
  }
}

/* ==========================================================================
   View ⑥: Swarm Issue バックログビュー
   ========================================================================== */
function renderIssues(data) {
  state.issuesData = data;
  const updTag = document.getElementById("issues-updated-tag");
  if (updTag) {
    updTag.textContent = data.updated_at ? `index.json 更新: ${data.updated_at}` : "issues/index.json 未検出";
  }

  const s = data.summary || {};
  const sumWrap = document.getElementById("issues-summary");
  if (sumWrap) {
    clearNode(sumWrap);
    sumWrap.appendChild(makeKpiTile("全 Issue", s.total ?? 0));
    sumWrap.appendChild(makeKpiTile("完了 (Done)", s.done ?? 0, `${s.progress_pct ?? 0}%`, "ok"));
    sumWrap.appendChild(makeKpiTile("作業中 / レビュー中", (s.in_progress ?? 0) + (s.in_review ?? 0), `進行 ${s.in_progress ?? 0} · 監査 ${s.in_review ?? 0}`, "warn"));
    sumWrap.appendChild(makeKpiTile("着手可能 (Ready)", s.ready ?? 0, `ブロック中 ${s.blocked ?? 0}`, "accent"));
  }

  const pctEl = document.getElementById("issues-progress-pct");
  const barEl = document.getElementById("issues-progress-bar");
  if (pctEl) pctEl.textContent = `${s.progress_pct ?? 0}% (${s.done ?? 0}/${s.total ?? 0})`;
  if (barEl) barEl.style.width = `${s.progress_pct ?? 0}%`;

  const tbody = document.getElementById("issues-tbody");
  if (!tbody) return;
  clearNode(tbody);

  const filtered = (data.issues || []).filter((iss) => {
    if (state.issueFilter === "all") return true;
    if (state.issueFilter === "ready") return Boolean(iss.is_ready);
    if (state.issueFilter === "P0") return iss.priority === "P0";
    return iss.status === state.issueFilter;
  });

  if (filtered.length === 0) {
    tbody.appendChild(
      el("tr", {}, [el("td", { colspan: "6", text: "条件に一致する Issue はありません。" })])
    );
    return;
  }

  for (const iss of filtered) {
    const prioCls = iss.priority === "P0" ? "tag-danger" : iss.priority === "P1" ? "tag-warn" : "";
    const statusCells = [statusTag(iss.status)];
    if (iss.is_ready) {
      statusCells.push(el("span", { class: "tag tag-info", text: "READY" }));
    }

    const depText =
      iss.blocked_by && iss.blocked_by.length > 0
        ? iss.blocked_by
            .map((b) => (iss.unmet_blockers && iss.unmet_blockers.includes(b) ? `#${b}(未完了)` : `#${b}(済)`))
            .join(", ")
        : "なし";

    tbody.appendChild(
      el("tr", {}, [
        el("td", {}, [el("code", { text: `#${String(iss.id).padStart(3, "0")}` })]),
        el("td", {}, [el("span", { class: `tag ${prioCls}`.trim(), text: iss.priority })]),
        el("td", {}, [
          el("div", { class: "issue-title-cell", text: iss.title }),
          el("div", { class: "hashtag-row" }, [el("span", { class: "tag tag-mono", text: iss.area || "general" })]),
          iss.completion_summary ? el("div", { class: "issue-summary-sub", text: iss.completion_summary }) : null,
        ]),
        el("td", {}, [el("div", { class: "badge-row" }, statusCells)]),
        el("td", {}, [
          el("div", { text: `担当: ${iss.claimed_by || "未割当"}` }),
          iss.reviewed_by ? el("div", { class: "issue-summary-sub", text: `監査: ${iss.reviewed_by}` }) : null,
        ]),
        el("td", { text: depText }),
      ])
    );
  }
}

/* ==========================================================================
   Navigation & Data Loading
   ========================================================================== */
function switchView(viewName) {
  state.activeView = viewName;
  document.querySelectorAll(".nav-item").forEach((btn) => {
    const active = btn.dataset.view === viewName;
    btn.classList.toggle("is-active", active);
    if (active) btn.setAttribute("aria-current", "page");
    else btn.removeAttribute("aria-current");
  });
  document.querySelectorAll(".view-section").forEach((sec) => {
    const active = sec.id === `view-${viewName}`;
    sec.hidden = !active;
    sec.classList.toggle("is-active", active);
  });
}

async function fetchApprovals() {
  const qs = new URLSearchParams();
  if (state.approvalStatusFilter !== "all") qs.set("status", state.approvalStatusFilter);
  if (state.approvalPlatformFilter !== "all") qs.set("platform", state.approvalPlatformFilter);
  const query = qs.toString() ? `?${qs.toString()}` : "";
  const data = await apiGet(`/api/approvals${query}`);
  renderApprovals(data);
}

async function fetchKpi() {
  const data = await apiGet(`/api/kpi?mode=${encodeURIComponent(state.kpiMode)}`);
  renderKpiDashboard(data);
}

async function refreshAll() {
  try {
    const [overview, compliance, muse, integrations, issues] = await Promise.all([
      apiGet("/api/overview"),
      apiGet("/api/compliance/monitor"),
      apiGet("/api/muse/queue"),
      apiGet("/api/integrations/status"),
      apiGet("/api/issues"),
    ]);
    renderOverview(overview);
    renderComplianceMonitor(compliance);
    renderMuseBridge(muse);
    renderIntegrations(integrations);
    renderIssues(issues);
    await Promise.all([fetchApprovals(), fetchKpi()]);
  } catch (err) {
    showToast(`データ取得エラー: ${err.message}`, "danger");
  }
}

/* ==========================================================================
   Event Wiring & Keyboard Shortcuts
   ========================================================================== */
function setupDialogs() {
  document.querySelectorAll("[data-close-dialog]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const dlg = document.getElementById(btn.dataset.closeDialog);
      if (dlg && dlg.open) dlg.close();
    });
  });

  // Backdrop click light-dismiss
  document.querySelectorAll("dialog.modal-dialog").forEach((dlg) => {
    dlg.addEventListener("click", (e) => {
      if (e.target === dlg) dlg.close();
    });
  });

  // Reject / Request Changes submit
  const rejectForm = document.getElementById("reject-form");
  if (rejectForm) {
    rejectForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!state.pendingReject) return;
      const input = document.getElementById("reject-reason-input");
      const errEl = document.getElementById("reject-error-msg");
      const reason = (input ? input.value : "").trim();
      if (!reason) {
        if (errEl) errEl.textContent = "差し戻し理由の入力は必須です。";
        if (input) input.focus();
        return;
      }
      const ok = await submitApprovalDecision(state.pendingReject.id, state.pendingReject.decision, reason, false);
      if (ok) {
        document.getElementById("dialog-reject").close();
        state.pendingReject = null;
      }
    });
  }

  // Risk Acknowledge submit
  const riskForm = document.getElementById("risk-form");
  if (riskForm) {
    riskForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!state.pendingRiskApprove) return;
      const cb = document.getElementById("risk-ack-checkbox");
      const note = document.getElementById("risk-note-input");
      if (!cb || !cb.checked) return;
      const ok = await submitApprovalDecision(
        state.pendingRiskApprove.id,
        "approve",
        (note ? note.value : "").trim(),
        true
      );
      if (ok) {
        document.getElementById("dialog-risk").close();
        state.pendingRiskApprove = null;
      }
    });
  }
}

function setupEvents() {
  // Nav switching
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  // Topbar actions
  document.getElementById("btn-refresh")?.addEventListener("click", async () => {
    await refreshAll();
    showToast("最新データを再読み込みしました", "ok");
  });
  document.getElementById("btn-theme")?.addEventListener("click", toggleTheme);
  document.getElementById("btn-shortcuts")?.addEventListener("click", () => {
    document.getElementById("dialog-shortcuts")?.showModal();
  });

  // Approval filters
  document.getElementById("approval-status-filters")?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-status]");
    if (!btn) return;
    state.approvalStatusFilter = btn.dataset.status;
    document.querySelectorAll("#approval-status-filters .chip").forEach((c) => {
      c.classList.toggle("is-active", c === btn);
    });
    fetchApprovals();
  });

  document.getElementById("approval-platform-filters")?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-platform]");
    if (!btn) return;
    state.approvalPlatformFilter = btn.dataset.platform;
    document.querySelectorAll("#approval-platform-filters .chip").forEach((c) => {
      c.classList.toggle("is-active", c === btn);
    });
    fetchApprovals();
  });

  // Compliance live checker
  document.getElementById("checker-presets")?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-preset]");
    if (!btn) return;
    const p = COMPLIANCE_PRESETS[btn.dataset.preset];
    if (!p) return;
    document.getElementById("check-platform").value = p.platform;
    document.getElementById("check-text").value = p.text;
    document.getElementById("check-reply").value = p.reply_body;
    document.getElementById("check-sales").checked = Boolean(p.is_sales_post);
  });

  document.getElementById("btn-clear-check")?.addEventListener("click", () => {
    document.getElementById("check-text").value = "";
    document.getElementById("check-reply").value = "";
    clearNode(document.getElementById("compliance-check-result"));
  });

  document.getElementById("compliance-check-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = document.getElementById("check-text").value;
    const platform = document.getElementById("check-platform").value;
    const replyBody = document.getElementById("check-reply").value;
    const isSales = document.getElementById("check-sales").checked;
    const autoRewrite = document.getElementById("check-rewrite").checked;
    const offerVal = document.getElementById("check-offer").value;

    const res = await apiPost("/api/compliance/check", {
      text,
      platform,
      reply_body: replyBody,
      is_sales_post: isSales,
      auto_rewrite: autoRewrite,
      offer_ids: offerVal ? [offerVal] : [],
    });
    if (!res.ok) {
      showToast(res.data.message || "コンプラ審査エラー", "danger");
      return;
    }
    renderComplianceCheckResult(res.data);
  });

  // Copy MCP schema
  document.getElementById("btn-copy-mcp")?.addEventListener("click", () => {
    if (state.museData && state.museData.mcp_tool_schema) {
      copyText(JSON.stringify(state.museData.mcp_tool_schema, null, 2), "MCP ツールスキーマをコピーしました");
    }
  });

  // KPI mode switcher
  document.getElementById("kpi-mode-controls")?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-kpi-mode]");
    if (!btn) return;
    state.kpiMode = btn.dataset.kpiMode;
    document.querySelectorAll("#kpi-mode-controls .chip").forEach((c) => {
      c.classList.toggle("is-active", c === btn);
    });
    fetchKpi();
  });

  // Issue filters
  document.getElementById("issues-filters")?.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-issue-filter]");
    if (!btn) return;
    state.issueFilter = btn.dataset.issueFilter;
    document.querySelectorAll("#issues-filters .chip").forEach((c) => {
      c.classList.toggle("is-active", c === btn);
    });
    if (state.issuesData) renderIssues(state.issuesData);
  });

  // Keyboard shortcuts (ignored inside inputs/textareas/selects/open dialogs)
  document.addEventListener("keydown", (e) => {
    const tag = (e.target && e.target.tagName) || "";
    if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
    if (document.querySelector("dialog[open]")) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;

    const viewKeys = {
      "1": "approvals",
      "2": "compliance",
      "3": "muse",
      "4": "kpi",
      "5": "integrations",
      "6": "issues",
    };
    if (viewKeys[e.key]) {
      e.preventDefault();
      switchView(viewKeys[e.key]);
      return;
    }
    if (e.key === "t") {
      e.preventDefault();
      toggleTheme();
      return;
    }
    if (e.key === "?") {
      e.preventDefault();
      document.getElementById("dialog-shortcuts")?.showModal();
      return;
    }
    if (e.key === "R" && e.shiftKey) {
      e.preventDefault();
      refreshAll();
      return;
    }

    // Approval view card navigation & quick actions
    if (state.activeView === "approvals" && state.approvalsData && state.approvalsData.items.length > 0) {
      const items = state.approvalsData.items;
      if (e.key === "j") {
        e.preventDefault();
        state.selectedApprovalIndex = Math.min(items.length - 1, state.selectedApprovalIndex + 1);
        highlightSelectedApprovalCard();
      } else if (e.key === "k") {
        e.preventDefault();
        state.selectedApprovalIndex = Math.max(0, state.selectedApprovalIndex - 1);
        highlightSelectedApprovalCard();
      } else if (e.key === "a") {
        const cur = items[state.selectedApprovalIndex];
        if (!cur || cur.status === "approved") return;
        e.preventDefault();
        if (cur.compliance_blocked) {
          openRiskApproveDialog(cur);
        } else {
          submitApprovalDecision(cur.id, "approve", "", false);
        }
      } else if (e.key === "r") {
        const cur = items[state.selectedApprovalIndex];
        if (!cur) return;
        e.preventDefault();
        openRejectDialog(cur, "reject");
      }
    }
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  initTheme();
  setupDialogs();
  setupEvents();
  await refreshAll();
});
