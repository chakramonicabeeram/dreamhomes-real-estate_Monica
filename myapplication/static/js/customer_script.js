// Dream Homes customer portal scripts
(function () {
  function initVisitDateDefaults() {
    const now = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
    const localDt = `${today}T${pad(now.getHours())}:${pad(now.getMinutes())}`;

    document.querySelectorAll('input[type="date"][data-min-today]').forEach((input) => {
      if (!input.min) input.min = today;
      if (!input.value) input.value = today;
    });

    document.querySelectorAll('input[type="datetime-local"][data-min-today]').forEach((input) => {
      if (!input.min) input.min = localDt;
      if (!input.value) input.value = localDt;
    });
  }

  function initBookingValidation() {
    document.querySelectorAll('form[data-booking-form]').forEach((form) => {
      form.addEventListener('submit', (event) => {
        const tokenInput = form.querySelector('input[name="token_amount"], input[name="booking_amount"]');
        if (!tokenInput) return;
        const val = parseFloat(tokenInput.value);
        if (Number.isNaN(val) || val <= 0) {
          event.preventDefault();
          window.alert('Please enter a booking amount greater than 0.');
          tokenInput.focus();
        }
      });
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initVisitDateDefaults();
    initBookingValidation();
  });
})();