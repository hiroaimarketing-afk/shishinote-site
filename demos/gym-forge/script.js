document.addEventListener('DOMContentLoaded', () => {
  const menuToggle = document.querySelector('.menu-toggle');
  const mobileDrawer = document.getElementById('mobile-drawer');

  if (menuToggle && mobileDrawer) {
    menuToggle.addEventListener('click', () => {
      const expanded = menuToggle.getAttribute('aria-expanded') === 'true';
      menuToggle.setAttribute('aria-expanded', String(!expanded));
      mobileDrawer.hidden = expanded;
    });
    mobileDrawer.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => {
        menuToggle.setAttribute('aria-expanded', 'false');
        mobileDrawer.hidden = true;
      });
    });
  }

  const tabBtns = document.querySelectorAll('.tab-btn');
  const tabPanels = document.querySelectorAll('.tab-panel');
  tabBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.tab;
      tabBtns.forEach((b) => {
        b.classList.toggle('is-active', b === btn);
        b.setAttribute('aria-selected', String(b === btn));
      });
      tabPanels.forEach((panel) => {
        const match = panel.id === `tab-${target}`;
        panel.classList.toggle('is-active', match);
        panel.hidden = !match;
      });
    });
  });

  const planSelect = document.getElementById('tr-plan');
  document.querySelectorAll('.plan-select').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (planSelect && btn.dataset.plan) {
        planSelect.value = btn.dataset.plan;
      }
    });
  });

  document.querySelectorAll('.faq-trigger').forEach((trigger) => {
    trigger.addEventListener('click', () => {
      const expanded = trigger.getAttribute('aria-expanded') === 'true';
      const panel = trigger.nextElementSibling;
      trigger.setAttribute('aria-expanded', String(!expanded));
      if (panel) panel.hidden = expanded;
    });
  });

  const form = document.getElementById('trial-form');
  const errorEl = document.getElementById('form-error');
  const modal = document.getElementById('confirm-modal');
  const modalSummary = document.getElementById('modal-summary');
  const modalClose = document.getElementById('modal-close');

  const appendRow = (label, value) => {
    const dt = document.createElement('dt');
    dt.textContent = label;
    const dd = document.createElement('dd');
    dd.textContent = value || '未入力';
    modalSummary.appendChild(dt);
    modalSummary.appendChild(dd);
  };

  if (form && errorEl && modal && modalSummary) {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const name = form.elements.name.value.trim();
      const email = form.elements.email.value.trim();
      const plan = form.elements.plan.value;
      const date = form.elements.date.value;
      const note = form.elements.note.value.trim();

      if (!name || !email || !date) {
        errorEl.textContent = 'お名前・メールアドレス・ご希望日をご入力ください。';
        errorEl.hidden = false;
        return;
      }
      if (!email.includes('@')) {
        errorEl.textContent = 'メールアドレスの形式をご確認ください。';
        errorEl.hidden = false;
        return;
      }
      errorEl.hidden = true;
      modalSummary.textContent = '';
      appendRow('お名前', name);
      appendRow('メール', email);
      appendRow('希望プラン', plan);
      appendRow('ご希望日', date);
      appendRow('メモ', note);
      modal.hidden = false;
    });
  }

  if (modalClose && modal) {
    modalClose.addEventListener('click', () => { modal.hidden = true; });
    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.hidden = true;
    });
  }
});
