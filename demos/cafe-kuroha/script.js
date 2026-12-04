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

  const beanSelect = document.getElementById('beanSelect');
  document.querySelectorAll('[data-bean]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (beanSelect) beanSelect.value = btn.getAttribute('data-bean');
    });
  });

  const dateInput = document.getElementById('pickupDate');
  if (dateInput) {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    dateInput.min = d.toISOString().slice(0, 10);
  }

  const form = document.getElementById('reserveForm');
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
      const bean = form.beanSelect.value;
      const grind = form.grind.value;
      const date = form.pickupDate.value;
      const time = form.pickupTime.value;

      if (!name || !email || !date || !time) {
        errorEl.textContent = '必須項目（お名前・メールアドレス・受取日・時間帯）をご入力ください。';
        return;
      }

      summaryEl.textContent = '';
      const strong = document.createElement('strong');
      strong.textContent = name;
      summaryEl.append(
        strong,
        ' 様、お取り置きを受け付けました。',
        document.createElement('br'),
        `珈琲豆：${bean}（${grind}）`,
        document.createElement('br'),
        `お受け取り予定：${date} ${time}`
      );
      modal.classList.add('open');
      modal.setAttribute('aria-hidden', 'false');
      form.reset();
    });
  }
})();
