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

  const dateInput = document.getElementById('date');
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

      const name = form.patientName.value.trim();
      const phone = form.phone.value.trim();
      const dept = form.department.value;
      const visitType = form.visitType.value;
      const date = form.date.value;
      const timeSlot = form.timeSlot.value;

      if (!name || !phone || !date || !timeSlot) {
        errorEl.textContent = '必須項目（お名前・電話番号・ご希望日・時間帯）をご入力ください。';
        return;
      }

      summaryEl.textContent = '';
      const strong = document.createElement('strong');
      strong.textContent = name;
      summaryEl.append(
        strong,
        ' 様のご予約内容（確認）',
        document.createElement('br'),
        `診療科：${dept}（${visitType}）`,
        document.createElement('br'),
        `ご希望日時：${date} ${timeSlot}`
      );
      modal.classList.add('open');
      modal.setAttribute('aria-hidden', 'false');
      form.reset();
    });
  }
})();
