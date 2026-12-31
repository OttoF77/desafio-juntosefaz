const orderForm = document.querySelector('#order-form');
const feedback = document.querySelector('#order-feedback');
const submitButton = orderForm.querySelector('button[type="submit"]');
const buyerFields = [orderForm.elements.buyer_name, orderForm.elements.buyer_email];

orderForm.noValidate = true;

function validationMessage(input) {
  if (!input.value.trim()) {
    return input.name === 'buyer_name' ? 'Informe seu nome.' : 'Informe seu e-mail.';
  }
  if (input.validity.typeMismatch) return 'Informe um e-mail válido.';
  return input.validationMessage;
}

function showFieldError(input, message = '') {
  const error = document.getElementById(`${input.id}-error`);
  error.textContent = message;
  error.hidden = !message;
  if (message) {
    input.setAttribute('aria-invalid', 'true');
  } else {
    input.removeAttribute('aria-invalid');
  }
}

function showBuyerErrors(messageFor) {
  for (const input of buyerFields) {
    showFieldError(input, messageFor(input));
  }
  return buyerFields.find((input) => input.hasAttribute('aria-invalid'));
}

for (const input of buyerFields) {
  input.addEventListener('input', () => showFieldError(input));
}

orderForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (submitButton.getAttribute('aria-disabled') === 'true') return;

  const invalidField = showBuyerErrors(validationMessage);
  if (invalidField) {
    feedback.textContent = 'Confira os dados do pedido.';
    invalidField.focus();
    return;
  }

  const formData = new FormData(orderForm);
  const order = {
    product_id: formData.get('product_id'),
    buyer_name: formData.get('buyer_name'),
    buyer_email: formData.get('buyer_email'),
  };

  submitButton.setAttribute('aria-disabled', 'true');
  feedback.textContent = 'Criando seu pedido…';

  try {
    const response = await fetch(orderForm.action, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': formData.get('csrfmiddlewaretoken'),
      },
      body: JSON.stringify(order),
    });
    const result = await response.json();
    if (!response.ok) {
      feedback.textContent = result.error || 'Não foi possível criar o pedido. Tente novamente.';
      showBuyerErrors((input) => result.fields?.[input.name]?.join(' '))?.focus();
      return;
    }
    window.location.assign(result.page_url);
  } catch {
    feedback.textContent = 'Não foi possível criar o pedido. Tente novamente.';
  } finally {
    submitButton.removeAttribute('aria-disabled');
  }
});
