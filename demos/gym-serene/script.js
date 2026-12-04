(() => {
  const menuToggle = document.getElementById('menuToggle');
  const mobileNav = document.getElementById('mobileNav');
  if (menuToggle && mobileNav) {
    menuToggle.addEventListener('click', () => {
      const open = mobileNav.classList.toggle('open');
      menuToggle.setAttribute('aria-expanded', String(open));
      mobileNav.setAttribute('aria-hidden', String(!open));
    });
    mobileNav.querySelectorAll('a').forEach((a) => {
      a.addEventListener('click', () => {
        mobileNav.classList.remove('open');
        menuToggle.setAttribute('aria-expanded', 'false');
        mobileNav.setAttribute('aria-hidden', 'true');
      });
    });
  }

  document.querySelectorAll('.faq-item').forEach((item) => {
    const btn = item.querySelector('.faq-q');
    const ans = item.querySelector('.faq-a');
    btn.addEventListener('click', () => {
      const open = item.classList.toggle('open');
      btn.setAttribute('aria-expanded', String(open));
      ans.style.maxHeight = open ? `${ans.scrollHeight}px` : '0px';
    });
  });

  const planSelect = document.getElementById('plan');
  document.querySelectorAll('[data-plan]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (planSelect) planSelect.value = btn.getAttribute('data-plan');
    });
  });

  const dateInput = document.getElementById('date');
  if (dateInput) {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    dateInput.min = d.toISOString().slice(0, 10);
  }

  const form = document.getElementById('trialForm');
  const errorEl = document.getElementById('formError');
  const modal = document.getElementById('confirmModal');
  const summaryEl = document.getElementById('modalSummary');
  const closeBtn = document.getElementById('modalClose');

  const closeModal = () => {
    modal.classList.remove('open');
    modal.setAttribute('aria-hidden', 'true');
  };
  if (closeBtn) closeBtn.addEventListener('click', closeModal);
  if (modal) modal.addEventListener('click', (e) => { if (e.target === modal) closeModal(); });

  if (form) {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      errorEl.textContent = '';

      const name = form.name.value.trim();
      const email = form.email.value.trim();
      const plan = form.plan.value;
      const date = form.date.value;
      const time = form.time.value;

      if (!name || !email || !date || !time) {
        errorEl.textContent = '必須項目（お名前・メールアドレス・ご希望日・時間帯）をご入力ください。';
        return;
      }

      summaryEl.textContent = '';
      const strong = document.createElement('strong');
      strong.textContent = name;
      summaryEl.append(
        strong,
        ' 様、体験レッスンのご予約を受け付けました。',
        document.createElement('br'),
        `プラン：${plan}`,
        document.createElement('br'),
        `ご希望日時：${date} ${time}`
      );
      modal.classList.add('open');
      modal.setAttribute('aria-hidden', 'false');
      form.reset();
    });
  }
})();
