const paymentForm = document.querySelector('#payment-form');
const generateButton = paymentForm.querySelector('button[type="submit"]');
const refreshButton = document.querySelector('#refresh-payment');
const paymentStatus = document.querySelector('#payment-status');
const paymentMode = document.querySelector('#payment-mode');
const pixDetails = document.querySelector('#pix-details');
const pixCode = document.querySelector('#pix-code');
const paymentFeedback = document.querySelector('#payment-feedback');
const paymentLabels = JSON.parse(document.querySelector('#payment-labels').textContent);

function renderPayment(payment) {
  const status = payment === null ? 'awaiting_payment' : payment.status;
  const pending = status === 'pending';
  if (
    !Object.hasOwn(paymentLabels.status, status)
    || (payment && !Object.hasOwn(paymentLabels.mode, payment.mode))
    || (pending && !payment.pix_code)
  ) {
    throw new Error('Resposta de pagamento inválida.');
  }

  const statusLabel = paymentLabels.status[status];
  if (paymentStatus.textContent.trim() !== statusLabel) {
    paymentStatus.textContent = statusLabel;
  }
  paymentStatus.dataset.status = status;
  paymentMode.textContent = payment ? paymentLabels.mode[payment.mode] : '';
  paymentMode.hidden = payment === null;
  pixCode.textContent = pending ? payment.pix_code : '';
  pixDetails.hidden = !pending;
  generateButton.hidden = pending || status === 'approved';
  return statusLabel;
}

async function updatePayment(generate) {
  if (refreshButton.getAttribute('aria-disabled') === 'true') return;

  const fallbackMessage = generate
    ? 'Não foi possível gerar o Pix de teste. Tente novamente.'
    : 'Não foi possível consultar o pagamento. Tente novamente.';
  let focusOnGenerate = false;

  generateButton.setAttribute('aria-disabled', 'true');
  refreshButton.setAttribute('aria-disabled', 'true');
  paymentFeedback.textContent = generate ? 'Gerando Pix de teste…' : 'Consultando pagamento…';
  paymentFeedback.classList.remove('payment-error');

  try {
    const response = generate
      ? await fetch(paymentForm.action, {
        method: 'POST',
        headers: { 'X-CSRFToken': paymentForm.elements.csrfmiddlewaretoken.value },
      })
      : await fetch(paymentForm.dataset.orderUrl, { cache: 'no-store' });
    const result = await response.json();
    if (!response.ok) {
      paymentFeedback.textContent = typeof result.error === 'string' ? result.error : fallbackMessage;
      paymentFeedback.classList.add('payment-error');
      return;
    }

    const payment = generate ? result : result.payment;
    focusOnGenerate = document.activeElement === generateButton;
    const statusLabel = renderPayment(payment);
    paymentFeedback.textContent = generate && payment.status === 'pending'
      ? `${statusLabel}. Código de teste disponível.`
      : `Status consultado. ${statusLabel}.`;
  } catch {
    paymentFeedback.textContent = fallbackMessage;
    paymentFeedback.classList.add('payment-error');
  } finally {
    generateButton.removeAttribute('aria-disabled');
    refreshButton.removeAttribute('aria-disabled');
    if (focusOnGenerate && generateButton.hidden) refreshButton.focus();
  }
}

paymentForm.addEventListener('submit', (event) => {
  event.preventDefault();
  updatePayment(true);
});

refreshButton.addEventListener('click', () => updatePayment(false));
